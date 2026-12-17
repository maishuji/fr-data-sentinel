"""Country identities and display labels for international comparisons."""

from __future__ import annotations

import re
import unicodedata


COUNTRIES = {
    "FR": {
        "display_name": "France",
        "group": "Europe",
        "source_aliases": ("France", "FR", "FRA"),
    },
    "DE": {
        "display_name": "Allemagne",
        "group": "Europe",
        "source_aliases": ("Germany", "DE", "DEU"),
    },
    "IT": {
        "display_name": "Italie",
        "group": "Europe",
        "source_aliases": ("Italy", "IT", "ITA"),
    },
    "ES": {
        "display_name": "Espagne",
        "group": "Europe",
        "source_aliases": ("Spain", "ES", "ESP"),
    },
    "GB": {
        "display_name": "Royaume-Uni",
        "group": "Europe",
        "source_aliases": ("United Kingdom", "UK", "GB", "GBR"),
    },
    "BE": {
        "display_name": "Belgique",
        "group": "Europe",
        "source_aliases": ("Belgium", "BE", "BEL"),
    },
    "NL": {
        "display_name": "Pays-Bas",
        "group": "Europe",
        "source_aliases": ("Netherlands", "NL", "NLD"),
    },
    "SE": {
        "display_name": "Suède",
        "group": "Europe",
        "source_aliases": ("Sweden", "SE", "SWE"),
    },
    "DK": {
        "display_name": "Danemark",
        "group": "Europe",
        "source_aliases": ("DK", "DNK", "Denmark"),
    },
    "CH": {
        "display_name": "Suisse",
        "group": "Europe",
        "source_aliases": ("Switzerland", "CH", "CHE"),
    },
    "PL": {
        "display_name": "Pologne",
        "group": "Europe",
        "source_aliases": ("Poland", "PL", "POL"),
    },
    "TW": {
        "display_name": "Taiwan (ROC)",
        "group": "Asia",
        "source_aliases": (
            "Taiwan",
            "Taiwan (ROC)",
            "Taiwan, Province of China",
            "Taiwan Province of China",
            "Chinese Taipei",
            "TW",
            "TWN",
            "TAP",
        ),
    },
    "JP": {
        "display_name": "Japon",
        "group": "Asia",
        "source_aliases": ("Japan", "JP", "JPN"),
    },
    "KR": {
        "display_name": "Corée du Sud",
        "group": "Asia",
        "source_aliases": (
            "South Korea",
            "Korea",
            "Republic of Korea",
            "Korea, Republic of",
            "KR",
            "KOR",
        ),
    },
    "CN": {
        "display_name": "Chine (RPC)",
        "group": "Asia",
        "source_aliases": (
            "China",
            "China, People's Republic of",
            "People's Republic of China",
            "People’s Republic of China",
            "CN",
            "CHN",
        ),
    },
}

COUNTRY_GROUPS = {
    "Europe": tuple(code for code, country in COUNTRIES.items() if country["group"] == "Europe"),
    "Asia": tuple(code for code, country in COUNTRIES.items() if country["group"] == "Asia"),
}

PISA_SCOPE_LABELS = {
    "TW": "Taiwan (ROC)",
    "CN": "Chine (RPC) — certaines juridictions seulement",
}


def _normalise_source_label(label: str) -> str:
    """Make source labels comparable without changing their displayed form."""
    normalised = unicodedata.normalize("NFKC", str(label)).casefold()
    normalised = normalised.replace("’", "'")
    normalised = re.sub(r"[(),]", " ", normalised)
    return " ".join(normalised.split())


_SOURCE_LABEL_TO_CODE = {
    _normalise_source_label(alias): code
    for code, country in COUNTRIES.items()
    for alias in country["source_aliases"]
}


def country_code_from_source_label(label: str) -> str | None:
    """Return the internal country code for a known source label."""
    return _SOURCE_LABEL_TO_CODE.get(_normalise_source_label(label))


def display_country_name(country_code: str, source_label: str | None = None) -> str:
    """Return the user-facing name while retaining source-specific scope."""
    code = str(country_code).upper()
    if code not in COUNTRIES:
        raise KeyError(f"Unknown international country code: {country_code}")
    if code == "CN" and source_label and "B-S-J-Z" in source_label:
        return "Chine (RPC) — B-S-J-Z (juridictions sélectionnées)"
    return COUNTRIES[code]["display_name"]


def display_source_entity(country_code: str, source_label: str | None = None) -> str:
    """Return a neutral visible source-entity label without changing raw lineage."""
    code = str(country_code).upper()
    source = str(source_label or "").strip()
    if code == "TW":
        return "Taiwan (ROC)"
    if source:
        return source
    return display_country_name(code)
