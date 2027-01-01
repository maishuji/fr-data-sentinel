"""Fetch versioned source releases without overwriting earlier downloads."""

from __future__ import annotations

import hashlib
import json
import xml.etree.ElementTree as element_tree
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests

from .sector_pipeline import sector_rows
from .sources import (
    DATA_GOUV_DATASET_API, DEMOGRAPHY_EUROSTAT_SERIES, EUROSTAT_API, EUROSTAT_LICENSE_URL, EUROSTAT_SERIES,
    SECTOR_EUROSTAT_SERIES,
    HOUSING_DATA_GOUV_DOWNLOADS, HOUSING_FILE_DOWNLOADS, HOUSING_SOURCE_IDS,
    DREES_RSA_DOWNLOADS, DREES_SURVEY_DOWNLOAD, FILOSOFI_DOWNLOADS, INSEE_ANNUAL_POPULATION_DOWNLOADS,
    INSEE_RSA_POPULATION_DOWNLOADS,
    INTERNATIONAL_DOWNLOADS, RAW_DOWNLOADS, SURVEY_DOWNLOADS,
)
from .demography_pipeline import parse_wdi
from .drees_pipeline import extract_drees_percentages
from .rsa_pipeline import parse_insee_annual_population, parse_insee_population, validate_rsa_content
from .filosofi_pipeline import parse_filosofi_documents
from .housing_pipeline import (
    REI_TITLE, dvf_period, validate_department_boundaries, validate_dvf_archive, validate_hicp,
    validate_rei_archive,
)
from .addiction_pipeline import addiction_release_description, validate_addiction_content

USER_AGENT = "fr-data-sentinel/0.1 (open-data research dashboard)"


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
    if path.exists() and path.read_bytes() != content:
        # Distinct refreshes can share a second; never overwrite archived bytes.
        path = path.with_name(f"{path.stem}_{_sha256(content)}{path.suffix}")
        if path.exists() and path.read_bytes() != content:
            raise ValueError("Archived source filename collision.")
    path.write_bytes(content)
    release_metadata = {
        **metadata,
        "path": str(path.relative_to(raw_root)),
        "retrieved_at": metadata.get("retrieved_at") or _timestamp(),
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


def _sync_descriptive_fields(record: dict[str, Any], spec: dict[str, Any]) -> bool:
    """Align a record's publisher, landing page and licence with the registry.

    Used when a refresh returns the archived bytes unchanged: the file, its
    hash and its retrieval time stay as they are. Returns whether it changed.
    """
    changed = False
    fields = [("publisher", spec["publisher"]), ("dataset_url", spec["dataset_url"]), ("license", spec["license"])]
    fields += [(field, spec[field]) for field in ("license_url", "attribution") if field in spec]
    for field, value in fields:
        if record.get(field) != value:
            record[field] = value
            changed = True
    return changed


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


def _melodi_page(response):
    """Decode one Melodi page; a malformed page must only fail this source."""
    document = response.json()
    if not isinstance(document, dict) or not isinstance(document.get("paging") or {}, dict):
        raise ValueError("Unexpected Melodi page")
    return document


def _filosofi_documents(session, spec):
    """Fetch every configured Melodi query and its trusted pagination pages."""
    documents = []
    for geography in spec["levels"]:
        for measure in spec["measures"]:
            endpoint = spec["url"].split("?", 1)[0]
            params = {"TIME_PERIOD": "2023", "GEO": geography, "FILOSOFI_MEASURE": measure}
            response = _get_with_retries(session, endpoint, params=params, timeout=120)
            document = _melodi_page(response)
            documents.append(document)
            next_url = (document.get("paging") or {}).get("next")
            pages = 1
            while next_url:
                if urlparse(next_url).hostname != "api.insee.fr" or not next_url.startswith("https://"):
                    raise ValueError("Melodi pagination points outside the trusted Insee API")
                pages += 1
                if pages > 100:
                    raise ValueError("Melodi pagination exceeded the safety limit")
                page_response = _get_with_retries(session, next_url, timeout=120)
                document = _melodi_page(page_response)
                documents.append(document)
                next_url = (document.get("paging") or {}).get("next")
    return documents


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
    expected_countries = set(spec.get("wdi_countries", ()))
    if expected_countries:
        for row in observations:
            if row.get("countryiso3code") not in expected_countries:
                raise ValueError("Unexpected WDI country")
    vintage, rows = parse_wdi(document, spec.get("wdi_country"), spec["wdi_indicator"])
    if not any(row["value"] is not None for row in rows):
        raise ValueError("WDI series has no available observations")
    return json.dumps(document, ensure_ascii=False).encode("utf-8"), vintage


HOUSING_FILE_VALIDATORS = {
    "boundaries": validate_department_boundaries,
    "hicp": validate_hicp,
}


def _housing_periods(session, spec: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """List the dataset's current files by period, from the data.gouv.fr API."""
    response = _get_with_retries(session, DATA_GOUV_DATASET_API + spec["dataset_slug"] + "/", timeout=60)
    resources = response.json().get("resources")
    if not isinstance(resources, list):
        raise ValueError("data.gouv.fr returned no resource list")
    periods: dict[str, dict[str, Any]] = {}
    for resource in resources:
        title = str(resource.get("title", ""))
        if spec["kind"] == "dvf":
            period = dvf_period(title)
        else:
            match = REI_TITLE.match(title)
            period = match.group(1) if match and int(match.group(1)) in spec["years"] else None
        if period is None:
            continue
        url = str(resource.get("url", ""))
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname not in spec["allowed_hosts"]:
            raise ValueError(f"Resource {title} points outside the expected host")
        if period in periods:
            raise ValueError(f"Two resources for period {period}")
        periods[period] = {"title": title, "url": url, "last_modified": resource.get("last_modified", "")}
    if spec["kind"] == "rei":
        missing = [str(year) for year in spec["years"] if str(year) not in periods]
        if missing:
            raise ValueError("REI years missing from the dataset: " + ", ".join(missing))
    if not periods:
        raise ValueError("No matching file in the dataset")
    return periods


def _check_final_url(response, allowed_hosts) -> None:
    """Reject a download that was redirected off HTTPS or off the expected hosts."""
    for url in [hop.url for hop in getattr(response, "history", [])] + [response.url]:
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname not in allowed_hosts:
            raise ValueError(f"Download was redirected outside the expected hosts: {parsed.hostname}")


def _release_of(resource: dict[str, Any]) -> str:
    return resource["last_modified"] or "not provided"


def _fetch_housing_dataset(session, raw_root: Path, manifest: dict[str, Any], source_id: str,
                           spec: dict[str, Any], refresh: bool) -> tuple[bool, bool]:
    """Archive every file of a multi-file dataset (DVF years, REI years).

    A period is downloaded again when the publisher lists a new URL or release
    date for it (DVF replaces its files at each release), or on --refresh.
    Files are never deleted. A changed file is archived next to the old one,
    whose record moves to "history". A period that the publisher removed (DVF
    keeps about five years) stays in the manifest, marked "retired_at_source".
    Returns (anything fetched, anything failed).
    """
    record = manifest["sources"].setdefault(source_id, {})
    record.update({"source_id": source_id, "publisher": spec["publisher"], "dataset_url": spec["dataset_url"],
                   "license": spec["license"], "license_url": spec.get("license_url", ""), "kind": spec["kind"]})
    files = record.setdefault("files", {})
    try:
        periods = _housing_periods(session, spec)
    except (requests.RequestException, ValueError) as error:
        print(f"Failed: {source_id}: {error}")
        return False, True
    for period, entry in files.items():
        if period in periods:
            entry.pop("retired_at_source", None)
        elif "retired_at_source" not in entry:
            entry["retired_at_source"] = _timestamp()
            print(f"Retired at source, archive kept: {source_id} {period}")
    fetched = failed = False
    for period, resource in sorted(periods.items()):
        existing = files.get(period)
        old_path = raw_root / existing["path"] if existing and existing.get("path") else None
        same_release = bool(existing) and (existing.get("source_url"), existing.get("source_release")) == (
            resource["url"], _release_of(resource))
        if old_path and old_path.is_file() and not refresh and same_release:
            print(f"Already present: {source_id} {period} ({old_path.name})")
            continue
        try:
            response = _get_with_retries(session, resource["url"], timeout=600)
            _check_final_url(response, spec["allowed_hosts"])
            content = response.content
            if spec["kind"] == "dvf":
                summary = validate_dvf_archive(content, period)
            else:
                summary = validate_rei_archive(content, int(period))
            if old_path and old_path.is_file() and existing.get("sha256") == _sha256(content):
                existing.update({"source_url": resource["url"], "resource_title": resource["title"],
                                 "source_release": _release_of(resource)})
                _save_manifest(raw_root, manifest)
                print(f"Unchanged: {source_id} {period} ({old_path.name})")
                continue
            basename = Path(urlparse(resource["url"]).path).name or f"{period}.zip"
            if not basename.endswith(".zip"):
                basename += ".zip"
            filename = f"{period}_{_version_stamp()}_{basename}" if existing else f"{period}_{basename}"
            metadata = {
                "period": period, "source_url": resource["url"], "resource_title": resource["title"],
                "source_release": _release_of(resource),
                "http_status": response.status_code, "content_type": response.headers.get("content-type", ""),
                "final_url": response.url, "validation": summary,
            }
            if existing:
                record.setdefault("history", []).append(existing)
            files[period] = _write_release(raw_root, source_id, filename, content, metadata)
            _save_manifest(raw_root, manifest)
            fetched = True
            print(f"Fetched: {source_id} {period} -> {files[period]['path']}")
        except (requests.RequestException, ValueError, OSError, KeyError, element_tree.ParseError) as error:
            failed = True
            print(f"Failed: {source_id} {period}: {error}")
    _save_manifest(raw_root, manifest)
    return fetched, failed


def _fetch_housing_file(session, raw_root: Path, manifest: dict[str, Any], source_id: str,
                        spec: dict[str, Any], refresh: bool) -> tuple[bool, bool]:
    """Archive one validated housing file (boundaries, HICP)."""
    existing = manifest["sources"].get(source_id, {})
    old_path = raw_root / existing["path"] if existing.get("path") else None
    if old_path and old_path.is_file() and not refresh:
        print(f"Already present: {source_id} ({old_path.name})")
        return False, False
    try:
        response = _get_with_retries(session, spec["url"], timeout=120)
        _check_final_url(response, {urlparse(spec["url"]).hostname})
        content = response.content
        summary = HOUSING_FILE_VALIDATORS[spec["kind"]](content)
        if old_path and old_path.is_file() and existing.get("sha256") == _sha256(content):
            if _sync_descriptive_fields(existing, spec):
                _save_manifest(raw_root, manifest)
            print(f"Unchanged: {source_id} ({old_path.name})")
            return False, False
        filename = spec["filename"]
        if refresh:
            filename = f"{Path(filename).stem}_{_version_stamp()}{Path(filename).suffix}"
        metadata = {
            "source_id": source_id, "publisher": spec["publisher"], "source_url": spec["url"],
            "dataset_url": spec["dataset_url"], "license": spec["license"], "license_url": spec["license_url"],
            "source_release": summary.get("updated", spec["release"]), "http_status": response.status_code,
            "content_type": response.headers.get("content-type", ""), "final_url": response.url,
            "validation": summary,
        }
        if "attribution" in spec:
            metadata["attribution"] = spec["attribution"]
        record = _write_release(raw_root, source_id, filename, content, metadata)
        if old_path:  # keep the replaced file's record, as for DVF and REI
            record["history"] = existing.get("history", []) + [
                {key: value for key, value in existing.items() if key != "history"}]
        manifest["sources"][source_id] = record
        _save_manifest(raw_root, manifest)
        print(f"Fetched: {source_id} -> {manifest['sources'][source_id]['path']}")
        return True, False
    except (requests.RequestException, ValueError, json.JSONDecodeError) as error:
        print(f"Failed: {source_id}: {error}")
        return False, True


def fetch_all(
    raw_root: Path = Path("data/bronze"), refresh: bool = False,
    source_ids: list[str] | None = None,
) -> tuple[int, int]:
    """Archive all sources or an explicit subset; reject unknown IDs before I/O.

    The housing sources are large and only fetched when selected explicitly.
    """
    selected = set(source_ids) if source_ids is not None else None
    registered = (set(RAW_DOWNLOADS) | set(INTERNATIONAL_DOWNLOADS) | set(SURVEY_DOWNLOADS)
                      | set(DREES_SURVEY_DOWNLOAD) | set(DREES_RSA_DOWNLOADS)
                      | set(INSEE_RSA_POPULATION_DOWNLOADS) | set(INSEE_ANNUAL_POPULATION_DOWNLOADS)
                      | set(FILOSOFI_DOWNLOADS)
                      | set(EUROSTAT_SERIES) | set(DEMOGRAPHY_EUROSTAT_SERIES) | set(SECTOR_EUROSTAT_SERIES)
                      | HOUSING_SOURCE_IDS)
    if selected is not None and selected - registered:
        raise ValueError("Unknown source IDs: " + ", ".join(sorted(selected - registered)))
    raw_root.mkdir(parents=True, exist_ok=True)
    manifest = _load_manifest(raw_root)
    manifest.setdefault("sources", {})
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    failed = 0
    fetched = 0

    for source_id, spec in RAW_DOWNLOADS.items():
        if selected is not None and source_id not in selected:
            continue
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

    for source_id, spec in SURVEY_DOWNLOADS.items():
        if selected is not None and source_id not in selected:
            continue
        existing = manifest["sources"].get(source_id, {})
        old_path = raw_root / existing.get("path", "") if existing.get("path") else None
        if old_path and old_path.is_file() and not refresh:
            print(f"Already present: {source_id} ({old_path.name})")
            continue
        try:
            response = _get_with_retries(session, spec["url"], timeout=120)
            content = response.content
            if not content or content.lstrip().startswith(b"<!DOCTYPE html"):
                raise ValueError("The source returned an empty file or an HTML error page.")
            root = element_tree.fromstring(content)
            found_ids = {element.attrib.get("IDBANK") for element in root.iter("Series")}
            missing_ids = set(spec["series"]) - found_ids
            if missing_ids:
                raise ValueError("INSEE BDM response is missing expected series: " + ", ".join(sorted(missing_ids)))
            if old_path and old_path.is_file() and existing.get("sha256") == _sha256(content):
                print(f"Unchanged: {source_id} ({old_path.name})")
                continue
            metadata = {
                "source_id": source_id,
                "publisher": spec["publisher"],
                "source_url": response.url,
                "dataset_url": spec["dataset_url"],
                "license": spec["license"],
                "source_release": spec["release"],
                "retrieved_at": _timestamp(),
                "http_status": response.status_code,
                "content_type": response.headers.get("content-type", ""),
                "final_url": response.url,
            }
            filename = spec["filename"]
            if refresh:
                filename = f"{Path(filename).stem}_{_version_stamp()}{Path(filename).suffix}"
            record = _write_release(raw_root, source_id, filename, content, metadata)
            manifest["sources"][source_id] = record
            _save_manifest(raw_root, manifest)
            fetched += 1
            print(f"Fetched: {source_id} -> {record['path']}")
        except (requests.RequestException, ValueError, OSError, element_tree.ParseError) as error:
            failed += 1
            print(f"Failed: {source_id}: {error}")

    for source_id, spec in DREES_SURVEY_DOWNLOAD.items():
        if selected is not None and source_id not in selected:
            continue
        existing = manifest["sources"].get(source_id, {})
        old_path = raw_root / existing.get("path", "") if existing.get("path") else None
        if old_path and old_path.is_file() and not refresh:
            print(f"Already present: {source_id} ({old_path.name})")
            continue
        try:
            response = _get_with_retries(session, spec["url"], timeout=120)
            content = response.content
            extract_drees_percentages(content)
            if old_path and old_path.is_file() and existing.get("sha256") == _sha256(content):
                print(f"Unchanged: {source_id} ({old_path.name})")
                continue
            metadata = {
                "source_id": source_id, "publisher": spec["publisher"],
                "source_url": spec["url"], "dataset_url": spec["dataset_url"],
                "license": spec["license"], "source_release": spec["release"],
                "http_status": response.status_code,
                "content_type": response.headers.get("content-type", ""),
                "final_url": response.url,
            }
            filename = spec["filename"]
            if refresh:
                filename = f"{Path(filename).stem}_{_version_stamp()}{Path(filename).suffix}"
            record = _write_release(raw_root, source_id, filename, content, metadata)
            manifest["sources"][source_id] = record
            _save_manifest(raw_root, manifest)
            fetched += 1
            print(f"Fetched: {source_id} -> {record['path']}")
        except (requests.RequestException, ValueError, OSError) as error:
            failed += 1
            print(f"Failed: {source_id}: {error}")

    population_parsers = {
        **{source_id: parse_insee_population for source_id in INSEE_RSA_POPULATION_DOWNLOADS},
        **{source_id: parse_insee_annual_population for source_id in INSEE_ANNUAL_POPULATION_DOWNLOADS},
    }
    for source_id, spec in {**INSEE_RSA_POPULATION_DOWNLOADS, **INSEE_ANNUAL_POPULATION_DOWNLOADS}.items():
        if selected is not None and source_id not in selected:
            continue
        existing = manifest["sources"].get(source_id, {})
        old_path = raw_root / existing.get("path", "") if existing.get("path") else None
        if old_path and old_path.is_file() and not refresh:
            print(f"Already present: {source_id} ({old_path.name})")
            continue
        try:
            response = _get_with_retries(session, spec["url"], timeout=120)
            content = response.content
            rows = population_parsers[source_id](content)
            if old_path and old_path.is_file() and existing.get("sha256") == _sha256(content):
                if _sync_descriptive_fields(existing, spec):
                    _save_manifest(raw_root, manifest)
                    print(f"Unchanged, record updated from the registry: {source_id} ({old_path.name})")
                else:
                    print(f"Unchanged: {source_id} ({old_path.name})")
                continue
            metadata = {
                "source_id": source_id, "publisher": spec["publisher"],
                "source_url": spec["url"], "dataset_url": spec["dataset_url"],
                "license": spec["license"], "source_release": rows[0]["last_update"],
                "http_status": response.status_code,
                "content_type": response.headers.get("content-type", ""),
                "final_url": response.url,
            }
            filename = spec["filename"]
            if refresh:
                filename = f"{Path(filename).stem}_{_version_stamp()}{Path(filename).suffix}"
            record = _write_release(raw_root, source_id, filename, content, metadata)
            manifest["sources"][source_id] = record
            _save_manifest(raw_root, manifest)
            fetched += 1
            print(f"Fetched: {source_id} -> {record['path']}")
        except (requests.RequestException, ValueError, OSError) as error:
            failed += 1
            print(f"Failed: {source_id}: {error}")

    for source_id, spec in DREES_RSA_DOWNLOADS.items():
        if selected is not None and source_id not in selected:
            continue
        existing = manifest["sources"].get(source_id, {})
        old_path = raw_root / existing.get("path", "") if existing.get("path") else None
        if old_path and old_path.is_file() and not refresh:
            print(f"Already present: {source_id} ({old_path.name})")
            continue
        try:
            response = _get_with_retries(session, spec["url"], timeout=120)
            content = response.content
            validate_rsa_content(content, source_id)
            if old_path and old_path.is_file() and existing.get("sha256") == _sha256(content):
                print(f"Unchanged: {source_id} ({old_path.name})")
                continue
            metadata = {
                "source_id": source_id, "publisher": spec["publisher"],
                "source_url": spec["url"], "dataset_url": spec["dataset_url"],
                "license": spec["license"], "source_release": spec["release"],
                "http_status": response.status_code,
                "content_type": response.headers.get("content-type", ""),
                "final_url": response.url,
            }
            filename = spec["filename"]
            if refresh:
                filename = f"{Path(filename).stem}_{_version_stamp()}{Path(filename).suffix}"
            record = _write_release(raw_root, source_id, filename, content, metadata)
            manifest["sources"][source_id] = record
            _save_manifest(raw_root, manifest)
            fetched += 1
            print(f"Fetched: {source_id} -> {record['path']}")
        except (requests.RequestException, TypeError, ValueError, OSError) as error:
            failed += 1
            print(f"Failed: {source_id}: {error}")

    for source_id, spec in INTERNATIONAL_DOWNLOADS.items():
        if selected is not None and source_id not in selected:
            continue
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
            addiction_metadata = {}
            if "addiction_parser" in spec:
                extracted_at = _timestamp()
                api_updates = validate_addiction_content(content, source_id)
                addiction_metadata = {
                    "retrieved_at": extracted_at,
                    "source_release": addiction_release_description(source_id, extracted_at, api_updates),
                    "license_url": spec.get("license_url", ""),
                }
                if spec["addiction_parser"] == "who_gho":
                    addiction_metadata.update({"api_updated_at": api_updates, "filters": spec["filters"],
                                              "api_date_semantics": "update timestamp, not a publication date"})
                elif spec["addiction_parser"] == "eurostat_drug_mortality":
                    addiction_metadata["dataset_updated_at"] = api_updates[0]
                if "original_source_url" in spec:
                    addiction_metadata["original_source_url"] = spec["original_source_url"]
            if "wdi_indicator" in spec:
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
            metadata.update(addiction_metadata)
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

    for source_id, spec in {**EUROSTAT_SERIES, **DEMOGRAPHY_EUROSTAT_SERIES, **SECTOR_EUROSTAT_SERIES}.items():
        if selected is not None and source_id not in selected:
            continue
        existing = manifest["sources"].get(source_id, {})
        old_path = raw_root / existing.get("path", "") if existing.get("path") else None
        if old_path and old_path.is_file() and not refresh:
            print(f"Already present: {source_id} ({old_path.name})")
            continue
        timestamp = _version_stamp()
        try:
            params = {**spec["filters"], "lang": "EN", "sinceTimePeriod": spec.get("since", "2000")}
            response = _get_with_retries(session, f"{EUROSTAT_API}{spec['dataset']}", params=params, timeout=60)
            response.raise_for_status()
            document = response.json()
            if document.get("class") != "dataset" or not document.get("value"):
                raise ValueError("Eurostat returned an empty or unexpected JSON-stat response.")
            if source_id in SECTOR_EUROSTAT_SERIES:
                sector_rows(source_id, document)  # raises: the last good archive stays current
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
                "license_url": EUROSTAT_LICENSE_URL,
                "attribution": f"Source: Eurostat ({spec['dataset']})",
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

    for source_id, spec in FILOSOFI_DOWNLOADS.items():
        if selected is not None and source_id not in selected:
            continue
        existing = manifest["sources"].get(source_id, {})
        old_path = raw_root / existing.get("path", "") if existing.get("path") else None
        if old_path and old_path.is_file() and not refresh:
            print(f"Already present: {source_id} ({old_path.name})")
            continue
        try:
            documents = _filosofi_documents(session, spec)
            frame = parse_filosofi_documents(documents)
            content = json.dumps(documents, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            if old_path and old_path.is_file() and existing.get("sha256") == _sha256(content):
                print(f"Unchanged: {source_id} ({old_path.name})")
                continue
            metadata = {
                "source_id": source_id, "publisher": spec["publisher"],
                "source_url": spec["url"], "dataset_url": spec["dataset_url"],
                "license": spec["license"], "license_url": spec["license_url"],
                "attribution": spec["attribution"], "source_release": spec["release"],
                "retrieved_at": _timestamp(), "observations": len(frame),
                "queries": [
                    {"TIME_PERIOD": "2023", "GEO": geography, "FILOSOFI_MEASURE": measure}
                    for geography in spec["levels"] for measure in spec["measures"]
                ],
            }
            filename = "filosofi_2023.json"
            if refresh:
                filename = f"filosofi_2023_{_version_stamp()}.json"
            record = _write_release(raw_root, source_id, filename, content, metadata)
            manifest["sources"][source_id] = record
            _save_manifest(raw_root, manifest)
            fetched += 1
            print(f"Fetched: {source_id} -> {record['path']}")
        except (requests.RequestException, ValueError, json.JSONDecodeError, OSError) as error:
            failed += 1
            print(f"Failed: {source_id}: {error}")

    housing = [(source_id, spec, _fetch_housing_dataset) for source_id, spec in HOUSING_DATA_GOUV_DOWNLOADS.items()]
    housing += [(source_id, spec, _fetch_housing_file) for source_id, spec in HOUSING_FILE_DOWNLOADS.items()]
    for source_id, spec, fetch_one in housing:
        if selected is None or source_id not in selected:
            continue
        got, broke = fetch_one(session, raw_root, manifest, source_id, spec, refresh)
        fetched += int(got)
        failed += int(broke)

    return fetched, failed
