"""Fetch versioned source releases without overwriting earlier downloads."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from .sources import (
    DEMOGRAPHY_EUROSTAT_SERIES, EUROSTAT_API, EUROSTAT_SERIES,
    INTERNATIONAL_DOWNLOADS, RAW_DOWNLOADS,
)
from .demography_pipeline import parse_wdi

USER_AGENT = "fr-data-vigilante/0.1 (open-data research dashboard)"


def _timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _version_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _write_release(
    raw_root: Path,
    source_id: str,
    filename: str,
    content: bytes,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    source_dir = raw_root / source_id
    source_dir.mkdir(parents=True, exist_ok=True)
    path = source_dir / filename
    path.write_bytes(content)
    release_metadata = {
        **metadata,
        "path": str(path.relative_to(raw_root)),
        "retrieved_at": _timestamp(),
        "sha256": _sha256(content),
        "size_bytes": len(content),
    }
    return release_metadata


def _load_manifest(raw_root: Path) -> dict[str, Any]:
    path = raw_root / "manifest.json"
    if not path.exists():
        return {"sources": {}}
    with path.open(encoding="utf-8") as manifest_file:
        return json.load(manifest_file)


def _save_manifest(raw_root: Path, manifest: dict[str, Any]) -> None:
    raw_root.mkdir(parents=True, exist_ok=True)
    temporary = raw_root / "manifest.json.tmp"
    temporary.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(raw_root / "manifest.json")


def _get_with_retries(session, url, **kwargs):
    for attempt in range(3):
        try:
            response = session.get(url, **kwargs)
            response.raise_for_status()
            return response
        except requests.RequestException:
            if attempt == 2:
                raise
    raise RuntimeError("Unreachable retry state")


def _wdi_content(session, content, spec):
    document = json.loads(content)
    if not isinstance(document, list) or len(document) != 2 or not isinstance(document[0], dict):
        raise ValueError("Unexpected WDI response")
    metadata, observations = document
    pages = int(metadata.get("pages", 1))
    if pages > 20 or int(metadata.get("page", 1)) != 1:
        raise ValueError("Unexpected WDI pagination")
    page_metadata = [metadata.copy()]
    if pages > 1:
        if not isinstance(observations, list):
            raise ValueError("Invalid WDI paginated observations")
        for page in range(2, pages + 1):
            response = _get_with_retries(session, spec["url"] + f"&page={page}", timeout=120)
            extra = json.loads(response.content)
            if not isinstance(extra, list) or len(extra) != 2 or not isinstance(extra[1], list):
                raise ValueError("Invalid WDI page")
            if int(extra[0].get("page", 0)) != page or any(
                extra[0].get(key) != metadata.get(key) for key in ("lastupdated", "sourceid", "pages", "total")
            ):
                raise ValueError("WDI pagination vintage mismatch")
            page_metadata.append(extra[0])
            observations.extend(extra[1])
        metadata = {**metadata, "pages": 1, "original_pages": page_metadata}
        document = [metadata, observations]
    vintage, rows = parse_wdi(document, spec["wdi_country"], spec["wdi_indicator"])
    if not any(row["value"] is not None for row in rows):
        raise ValueError("WDI series has no available observations")
    return json.dumps(document, ensure_ascii=False).encode("utf-8"), vintage


def fetch_all(raw_root: Path = Path("data/bronze"), refresh: bool = False) -> tuple[int, int]:
    """Fetch registered CSV/JSON sources, recording each file in a manifest."""
    raw_root.mkdir(parents=True, exist_ok=True)
    manifest = _load_manifest(raw_root)
    manifest.setdefault("sources", {})
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    failed = 0
    fetched = 0

    for source_id, spec in RAW_DOWNLOADS.items():
        existing = manifest["sources"].get(source_id, {})
        old_path = raw_root / existing.get("path", "") if existing.get("path") else None
        if old_path and old_path.is_file() and not refresh:
            print(f"Already present: {source_id} ({old_path.name})")
            continue
        stamp = _version_stamp() if refresh else "source-release"
        filename = spec["filename"]
        if refresh:
            stem, suffix = Path(filename).stem, Path(filename).suffix
            filename = f"{stem}_{stamp}{suffix}"
        try:
            response = session.get(spec["url"], timeout=60)
            response.raise_for_status()
            content = response.content
            if not content or content.lstrip().startswith(b"<!DOCTYPE html"):
                raise ValueError("The source returned an empty file or an HTML error page.")
            if old_path and old_path.is_file() and existing.get("sha256") == _sha256(content):
                print(f"Unchanged: {source_id} ({old_path.name})")
                continue
            metadata = {
                "source_id": source_id,
                "publisher": spec["publisher"],
                "source_url": spec["url"],
                "dataset_url": spec["dataset_url"],
                "license": spec["license"],
                "source_release": spec["release"],
                "http_status": response.status_code,
                "content_type": response.headers.get("content-type", ""),
                "final_url": response.url,
            }
            record = _write_release(raw_root, source_id, filename, content, metadata)
            manifest["sources"][source_id] = record
            _save_manifest(raw_root, manifest)
            fetched += 1
            print(f"Fetched: {source_id} -> {record['path']}")
        except (requests.RequestException, ValueError) as error:
            failed += 1
            print(f"Failed: {source_id}: {error}")

    for source_id, spec in INTERNATIONAL_DOWNLOADS.items():
        existing = manifest["sources"].get(source_id, {})
        old_path = raw_root / existing.get("path", "") if existing.get("path") else None
        if old_path and old_path.is_file() and not refresh:
            print(f"Already present: {source_id} ({old_path.name})")
            continue
        stamp = _version_stamp() if refresh else "source-release"
        filename = spec["filename"]
        if refresh:
            stem, suffix = Path(filename).stem, Path(filename).suffix
            filename = f"{stem}_{stamp}{suffix}"
        try:
            response = _get_with_retries(session, spec["url"], timeout=120)
            content = response.content
            if not content or content.lstrip().startswith(b"<!DOCTYPE html"):
                raise ValueError("The source returned an empty file or an HTML error page.")
            vintage = None
            if "wdi_country" in spec:
                content, vintage = _wdi_content(session, content, spec)
            if old_path and old_path.is_file() and existing.get("sha256") == _sha256(content):
                print(f"Unchanged: {source_id} ({old_path.name})")
                continue
            metadata = {
                "source_id": source_id,
                "publisher": spec["publisher"],
                "source_url": spec["url"],
                "dataset_url": spec["dataset_url"],
                "license": spec["license"],
                "source_release": spec["release"],
                "http_status": response.status_code,
                "content_type": response.headers.get("content-type", ""),
                "final_url": response.url,
            }
            if vintage is not None:
                metadata.update({"source_release": vintage.get("lastupdated", "not provided"),
                                 "wdi_metadata": vintage})
            elif source_id.startswith("wdi_metadata_"):
                document = json.loads(content)
                if not isinstance(document, list) or len(document) != 2 or not document[1]:
                    raise ValueError("Invalid WDI indicator metadata")
            record = _write_release(raw_root, source_id, filename, content, metadata)
            manifest["sources"][source_id] = record
            _save_manifest(raw_root, manifest)
            fetched += 1
            print(f"Fetched: {source_id} -> {record['path']}")
        except (requests.RequestException, ValueError) as error:
            failed += 1
            print(f"Failed: {source_id}: {error}")

    for source_id, spec in {**EUROSTAT_SERIES, **DEMOGRAPHY_EUROSTAT_SERIES}.items():
        existing = manifest["sources"].get(source_id, {})
        old_path = raw_root / existing.get("path", "") if existing.get("path") else None
        if old_path and old_path.is_file() and not refresh:
            print(f"Already present: {source_id} ({old_path.name})")
            continue
        timestamp = _version_stamp()
        try:
            params = {**spec["filters"], "lang": "EN", "sinceTimePeriod": "2000"}
            response = _get_with_retries(session, f"{EUROSTAT_API}{spec['dataset']}", params=params, timeout=60)
            response.raise_for_status()
            document = response.json()
            if document.get("class") != "dataset" or not document.get("value"):
                raise ValueError("Eurostat returned an empty or unexpected JSON-stat response.")
            content = json.dumps(document, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            if old_path and old_path.is_file() and existing.get("sha256") == _sha256(content):
                print(f"Unchanged: {source_id} ({old_path.name})")
                continue
            filename = f"{spec['dataset']}_{timestamp}.json"
            metadata = {
                "source_id": source_id,
                "dataset": spec["dataset"],
                "publisher": "Eurostat",
                "source_url": response.url,
                "dataset_url": spec["source_url"],
                "license": "Eurostat reuse policy",
                "source_release": document.get("updated", "not provided"),
                "http_status": response.status_code,
                "content_type": response.headers.get("content-type", ""),
                "final_url": response.url,
            }
            record = _write_release(raw_root, source_id, filename, content, metadata)
            manifest["sources"][source_id] = record
            _save_manifest(raw_root, manifest)
            fetched += 1
            print(f"Fetched: {source_id} -> {record['path']}")
        except (requests.RequestException, ValueError, json.JSONDecodeError) as error:
            failed += 1
            print(f"Failed: {source_id}: {error}")

    return fetched, failed
