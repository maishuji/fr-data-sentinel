"""National annual series: charts with visible breaks, latest values and changes."""

from __future__ import annotations

import pandas as pd

from .figures import (
    COLORS, NARROW_SPACE, add_line, add_top_space, base_figure, empty_figure, format_number,
    unit_digits, year_axis,
)

DIFFERENT_DEFINITION = "définition différente"
CHANGE_WINDOW_YEARS = 10
MAX_LABELLED_MARKERS = 2


def series_rows(data: pd.DataFrame, indicator_id: str, max_gap_years: int = 1) -> pd.DataFrame:
    """Return the national rows of a series with its unbroken segments.

    A new segment starts after a missing year, at a break flagged by the source,
    and where the source starts or stops flagging a different definition.
    """
    rows = data[data["indicator_id"].eq(indicator_id)] if not data.empty else data
    if rows.empty:
        return pd.DataFrame()
    rows = rows[rows["geography_id"].eq("FR")].copy()
    rows["_year"] = pd.to_numeric(rows["period"], errors="coerce")
    rows = rows.sort_values("_year")
    if "break_id" not in rows:
        rows["break_id"] = ""
    rows["break_id"] = rows["break_id"].fillna("").astype(str)
    status = rows["status"].fillna("").astype(str) if "status" in rows else pd.Series("", index=rows.index)
    different = status.str.contains(DIFFERENT_DEFINITION)
    rows["_gap"] = rows["_year"].diff().gt(max_gap_years) | rows["_year"].diff().lt(1)
    rows["_definition"] = different.ne(different.shift(fill_value=False)) & rows["_year"].ne(rows["_year"].min())
    rows["_break"] = rows["break_id"].ne("") | rows["_definition"]
    rows["_segment"] = (rows["_gap"] | rows["_break"]).cumsum()
    return rows


def discontinuity_text(rows: pd.DataFrame) -> str:
    """List breaks and missing years, for charts with too many of them to label."""
    breaks = [str(int(year)) for year in rows.loc[rows["_break"], "_year"]]
    missing = []
    previous = rows["_year"].shift()
    for year, before in zip(rows.loc[rows["_gap"], "_year"], previous[rows["_gap"]]):
        first, last = int(before) + 1, int(year) - 1
        missing.append(str(first) if first == last else f"{first}–{last}")
    parts = [f"Ruptures de série{NARROW_SPACE}: {', '.join(breaks)}."] if breaks else []
    if missing:
        parts.append(f"Sans valeur{NARROW_SPACE}: {', '.join(missing)}.")
    return " ".join(parts)


def add_discontinuity_markers(figure, rows: pd.DataFrame, series_name: str = ""):
    """Make source breaks and missing-year gaps visible on time-series charts."""
    suffix = f" ({series_name})" if series_name else ""
    marked = rows[(rows["_gap"] | rows["_break"]) & rows["_year"].notna()]
    if marked.empty:
        return figure
    compact = len(marked) > MAX_LABELLED_MARKERS
    # Labels must not widen the axis on narrow screens. The range covers every
    # trace: the marked series can end before the others.
    years = [float(year) for trace in figure.data for year in trace.x if pd.notna(year)]
    first_year, last_year = min(years), max(years)
    middle_year, margin = (first_year + last_year) / 2, max(0.5, (last_year - first_year) * 0.03)
    figure.update_xaxes(range=[first_year - margin, last_year + margin])
    add_top_space(figure, 26 if len(marked) == 1 else 48)
    for index, row in enumerate(marked.itertuples()):
        year = float(marked["_year"].iloc[index])
        labels = []
        if marked["_gap"].iloc[index]:
            labels.append("année manquante")
        if marked["_break"].iloc[index]:
            definition = marked["_definition"].iloc[index] or "définition" in row.break_id.casefold()
            labels.append("changement de définition" if definition else "rupture de série")
        text = str(int(year)) if compact else f"{int(year)} · {' · '.join(labels)}{suffix}"
        figure.add_vline(x=year, line_dash="dash", line_color=COLORS["gold"], line_width=1.5, opacity=0.9)
        figure.add_annotation(
            x=year, y=1, yshift=4 + (index % 2) * 22, xref="x", yref="paper", text=text, showarrow=False,
            xanchor="right" if year > middle_year else "left", yanchor="bottom",
            font={"size": 10, "color": COLORS["warning"]}, bgcolor="rgba(255, 255, 255, 0.9)",
            bordercolor=COLORS["gold"], borderwidth=1, borderpad=3,
        )
    return figure


def build_series_figure(data: pd.DataFrame, indicators: dict, names: dict[str, str], title: str = ""):
    """Draw one or several national series; ``names`` maps indicator IDs to legend labels."""
    first = next(iter(names))
    unit = indicators[first]["unit"]
    title = title or indicators[first]["label"]
    max_gap = indicators[first].get("max_gap_years", 1)
    series = {key: rows for key in names if not (rows := series_rows(data, key, max_gap)).empty}
    if not series:
        return empty_figure(title)
    years = pd.concat([rows["_year"] for rows in series.values()])
    reference = next(iter(series.values()))
    subtitle = f"France, {int(years.min())}–{int(years.max())}"
    if (reference["_gap"] | reference["_break"]).sum() > MAX_LABELLED_MARKERS:
        subtitle += f". {discontinuity_text(reference)}"
    figure = base_figure(title=title, subtitle=subtitle)
    for style, (key, rows) in enumerate(series.items()):
        add_line(
            figure, rows, name=names[key], unit=unit, digits=unit_digits(unit), style=style,
            segment="_segment", legend=len(names) > 1,
        )
    year_axis(figure, years)
    figure.update_yaxes(title=unit)
    return add_discontinuity_markers(figure, reference)


def latest_change(rows: pd.DataFrame) -> tuple[int, float] | None:
    """Return the start year and change over at most ten years of the latest unbroken segment."""
    segment = rows[rows["_segment"].eq(rows["_segment"].iloc[-1])].dropna(subset=["value"])
    if segment.empty:
        return None
    latest = segment.iloc[-1]
    window = segment[segment["_year"].ge(latest["_year"] - CHANGE_WINDOW_YEARS)]
    start = window.iloc[0]
    if start["_year"] == latest["_year"]:
        return None
    return int(start["_year"]), float(latest["value"] - start["value"])


def change_text(start_year: int, change: float, unit: str) -> str:
    """Describe a change without judging its direction."""
    digits = unit_digits(unit)
    rounded = round(change, digits)
    plural = "s" if abs(rounded) >= 2 else ""
    if unit.startswith("%"):
        suffix = f" point{plural}"
    elif unit.startswith("année"):
        suffix = f" an{plural}"
    else:
        suffix = f"{NARROW_SPACE}€" if unit.startswith("€") else ""
    sign = "+" if rounded > 0 else "−" if rounded < 0 else ""
    return f"{sign}{format_number(abs(rounded), digits)}{suffix} depuis {start_year}"
