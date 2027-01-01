"""Eurostat JSON-stat helpers: flags, series breaks and multi-dimension cubes."""

from __future__ import annotations

from itertools import product
from typing import Any

EUROSTAT_FLAG_LABELS = {
    "b": "rupture de série",
    "c": "confidentiel",
    "d": "définition différente",
    "e": "estimé",
    "f": "prévision",
    "m": "manquant",
    "n": "non significatif",
    "p": "provisoire",
    "r": "révisé",
    "s": "estimation Eurostat",
    "u": "peu fiable",
    "z": "sans objet",
}
# Flags that explain why a value is absent; "p" or "b" only qualify a value that exists.
MISSING_FLAGS = frozenset("cmnuz")
MISSING_LABELS = tuple(EUROSTAT_FLAG_LABELS[flag] for flag in sorted(MISSING_FLAGS))


def explains_missing(flags: str) -> bool:
    """Whether the flags of an absent value say why it is absent."""
    return any(flag in MISSING_FLAGS for flag in normalize_flags(flags))


def normalize_flags(flags: str) -> str:
    """Return Eurostat flags in lower case, without separators or repeats.

    The API writes the observation status and the confidentiality status as
    ``"p"`` or ``"|C"``: ``C`` and ``c`` mean the same, confidential.
    """
    normalized = ""
    for flag in (flags or "").replace("|", "").replace(" ", "").lower():
        if flag not in normalized:
            normalized += flag
    return normalized


def eurostat_status(flags: str) -> str:
    """Translate Eurostat flags, keeping the raw code when one is unknown."""
    flags = normalize_flags(flags)
    if not flags:
        return "published"
    if any(flag not in EUROSTAT_FLAG_LABELS for flag in flags):
        return flags
    return ", ".join(EUROSTAT_FLAG_LABELS[flag] for flag in flags)


def eurostat_segments(
    series: list[tuple[str, float | None, str]], source_id: str
) -> list[tuple[str, float, str, str]]:
    """Attach a break ID wherever the source breaks or changes its definition.

    A flag published on a period without a value is carried to the next
    observed period, otherwise the break would vanish with the missing value.
    """
    segments = []
    pending_break = False
    previous_definition = None
    for period, value, flags in series:
        flags = normalize_flags(flags)
        pending_break = pending_break or "b" in flags
        if value is None:
            continue
        definition = "d" in flags
        break_id = ""
        if pending_break:
            break_id = f"{source_id}_{period}_rupture"
        elif previous_definition is not None and definition != previous_definition:
            break_id = f"{source_id}_{period}_définition"
        segments.append((period, value, flags, break_id))
        pending_break = False
        previous_definition = definition
    return segments


def parse_jsonstat_cube(document: dict[str, Any]) -> list[dict[str, Any]]:
    """Return every cell of a JSON-stat response, with its codes, value and flags.

    Unlike ``parse_jsonstat_series``, dimensions may hold several values. Cells
    without a value are kept (value ``None``) so that their flags are not lost;
    cells with neither a value nor a flag are left out.
    """
    dimension_ids = document.get("id", [])
    sizes = document.get("size", [])
    if "time" not in dimension_ids or len(sizes) != len(dimension_ids):
        raise ValueError("Eurostat response does not have a usable time dimension.")
    codes_by_dimension = []
    for dimension_id in dimension_ids:
        category = document.get("dimension", {}).get(dimension_id, {}).get("category", {})
        # JSON-stat may omit the index of a one-value dimension and give only its label.
        indexes = category.get("index") or {code: position for position, code in enumerate(category.get("label", {}))}
        if isinstance(indexes, list):
            indexes = {code: position for position, code in enumerate(indexes)}
        ordered = [code for code, _ in sorted(indexes.items(), key=lambda item: item[1])]
        if len(ordered) != sizes[len(codes_by_dimension)]:
            raise ValueError(f"Eurostat dimension {dimension_id} does not match its declared size.")
        codes_by_dimension.append(ordered)

    values = document.get("value", {})
    statuses = document.get("status", {})

    def lookup(container: Any, position: int) -> Any:
        if isinstance(container, dict):
            return container.get(str(position))
        return container[position] if position < len(container) else None

    cells = []
    for position, codes in enumerate(product(*codes_by_dimension)):
        value = lookup(values, position)
        flags = normalize_flags(lookup(statuses, position) or "")
        if value is None and not flags:
            continue
        cell = dict(zip(dimension_ids, codes))
        cell["value"] = None if value is None else float(value)
        cell["flags"] = flags
        cells.append(cell)
    return cells
