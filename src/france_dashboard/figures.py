"""Shared figure style, French number formats and hover templates."""

from __future__ import annotations

import re
import textwrap
from datetime import date, datetime
from functools import wraps

import pandas as pd
import plotly.graph_objects as go

# Every pair differs by an OKLab distance of at least 8 under simulated
# protanopia and deuteranopia, and has a 3:1 contrast on white.
# tests/test_figures.py recomputes both.
COLORWAY = ("#135c8c", "#c28a16", "#853559", "#14948b", "#c95454", "#775fc9", "#35650d", "#c96cc1")
COLORS = {
    "ink": "#162d40",
    "muted": "#586b7c",
    "blue": COLORWAY[0],
    "teal": COLORWAY[3],
    "gold": COLORWAY[1],
    "paper": "#f3f6f8",
    "white": "#ffffff",
    "line": "#d9e1e7",
    "grid": "#e7edf1",
    "warning": "#8a5a00",
}
# Secondary encodings, so that series never differ by colour alone.
SYMBOLS = ("circle", "diamond", "square", "triangle-up", "x", "triangle-down", "pentagon", "star")
DASHES = ("solid", "dash", "dot", "dashdot", "longdash", "longdashdot", "solid", "dash")
PATTERNS = ("", "/", ".", "x", "-", "\\", "+", "|")
PATTERN_STYLE = {"fillmode": "overlay", "fgcolor": "rgba(255, 255, 255, 0.85)", "solidity": 0.25, "size": 9}

NARROW_SPACE = " "
SEPARATORS = "," + NARROW_SPACE
FONT_FAMILY = "Arial, sans-serif"
TITLE_WIDTH = 40
SUBTITLE_WIDTH = 54
TITLE_LINE = 21
SUBTITLE_TAG = f'<span style="font-size:12px;font-weight:400;color:{COLORS["muted"]}">'
AXIS_TITLE = {"font": {"size": 12, "color": COLORS["muted"]}}
MONTHS = (
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
)

GRAPH_CONFIG = {
    "displaylogo": False,
    "responsive": True,
    "modeBarButtonsToRemove": ["select2d", "lasso2d", "zoomIn2d", "zoomOut2d", "autoScale2d"],
    "toImageButtonOptions": {"format": "png", "scale": 2},
    "locale": "fr",
    "locales": {
        "fr": {
            "dictionary": {
                "Download plot as a PNG": "Télécharger l’image (PNG)",
                "Download plot as a png": "Télécharger l’image (PNG)",
                "Download plot": "Télécharger l’image",
                "Zoom": "Zoom",
                "Pan": "Déplacer",
                "Reset axes": "Réinitialiser les axes",
                "Double-click to zoom back out": "Double-cliquez pour réinitialiser le zoom",
            },
            "format": {"months": list(MONTHS), "decimal": ",", "thousands": NARROW_SPACE},
        }
    },
}

TEMPLATE = go.layout.Template(
    layout={
        "font": {"family": FONT_FAMILY, "color": COLORS["ink"], "size": 13},
        "paper_bgcolor": COLORS["white"],
        "plot_bgcolor": COLORS["white"],
        "colorway": COLORWAY,
        "title": {
            "x": 0, "xref": "container", "xanchor": "left",
            "y": 1, "yref": "container", "yanchor": "top", "pad": {"t": 18, "l": 4},
            "font": {"size": 16, "color": COLORS["ink"], "weight": 700},
        },
        "legend": {
            "orientation": "h", "x": 0, "xanchor": "left", "y": -0.14, "yanchor": "top",
            "title": {"text": ""}, "font": {"size": 12},
        },
        "hovermode": "closest",
        "hoverlabel": {
            "align": "left", "bgcolor": COLORS["white"], "bordercolor": COLORS["muted"],
            "font": {"family": FONT_FAMILY, "size": 13, "color": COLORS["ink"]},
        },
        "xaxis": {"title": AXIS_TITLE, "showgrid": False, "linecolor": COLORS["line"], "zeroline": False, "automargin": True},
        "yaxis": {"title": AXIS_TITLE, "gridcolor": COLORS["grid"], "linecolor": COLORS["line"], "zeroline": False, "automargin": True},
    }
)

# English publisher wording, translated for display. The CSV keeps the original.
STATUS_LABELS = {
    "": "",
    "A": "publié",
    "published": "publié",
    "final or not marked provisional": "définitif ou non signalé comme provisoire",
    "published actual or not marked provisional": "réalisé ou non signalé comme provisoire",
    "published registrations": "enregistrements publiés",
    "published national series": "série nationale publiée",
    "published; national series": "série nationale publiée",
    "published assessment result": "résultat d’évaluation publié",
    "published WDI; observation/estimate origin unspecified": "publié (WDI), origine observée ou estimée non précisée",
    "published; status=B": "rupture de série",
    "published; flags=p": "provisoire",
    "recorded consumption; may include imputation": "consommation enregistrée, peut inclure des imputations",
    "projection or estimate": "projection ou estimation",
    "modelled estimate": "estimation modélisée",
    "national survey": "enquête nationale",
}
# These mention estimation or revision only to say that it is not established.
_NEUTRAL_STATUSES = {
    "final or not marked provisional", "published actual or not marked provisional",
    "published WDI; observation/estimate origin unspecified",
}
_FLAGGED_STATUS = re.compile(r"provisoire|estim|projection|rupture|définition différente|imputation")


def format_number(value: float, digits: int = 0) -> str:
    """Format a number with a decimal comma and narrow thousands spaces."""
    if pd.isna(value):
        return "Indisponible"
    return f"{value:,.{digits}f}".replace(",", NARROW_SPACE).replace(".", ",")


def unit_digits(unit: str, values=None) -> int:
    """Return the decimals shown for a unit; rates below 0.1 keep two significant digits."""
    text = str(unit).casefold()
    rules = (
        (("100 000", "100,000"), 2),
        (("per 1,000", "litres"), 3),
        (("1 000",), 2),
        (("%", "million", "pour cent"), 1),
        (("fins d'année", "fins d’année"), 2),
        (("années",), 1),
    )
    digits = next((count for words, count in rules if any(word in text for word in words)), 0)
    if "1 000 habitants" in text and values is not None:
        largest = pd.to_numeric(pd.Series(values), errors="coerce").abs().max()
        if pd.notna(largest) and largest < 0.5:
            return 4
    return digits


def french_date(value) -> str:
    """Format an ISO date or timestamp such as ``2026-10-31`` as « 31 octobre 2026 »."""
    try:
        parsed = value if isinstance(value, date) else datetime.fromisoformat(str(value))
    except ValueError:
        return str(value)
    day = "1er" if parsed.day == 1 else str(parsed.day)
    return f"{day} {MONTHS[parsed.month - 1]} {parsed.year}"


def french_period(period) -> str:
    """Format a monthly period in French and leave annual periods unchanged."""
    match = re.fullmatch(r"(\d{4})-(\d{2})", str(period))
    return f"{MONTHS[int(match[2]) - 1]} {match[1]}" if match else str(period)


def french_dates(text) -> str:
    """Rewrite the ISO dates and months embedded in source wording."""
    text = re.sub(r"\d{4}-\d{2}-\d{2}(?:T[\d:+.Z]+)?", lambda match: french_date(match[0]), str(text))
    text = re.sub(r"(\d{4}-\d{2})/(\d{4}-\d{2})(?!\d)", "\\1 à \\2", text)
    return re.sub(r"(?<!\d)\d{4}-\d{2}(?!\d)", lambda match: french_period(match[0]), text)


def french_text(text: str) -> str:
    """Apply French punctuation spacing and age-range dashes to catalogue or source text."""
    text = re.sub(r"(?<=\S)[  ]?([;:?!])(?=\s|$)", " \\1", str(text))
    return re.sub(r"(\d+)-(\d+)(?= ans)", "\\1–\\2", text)


def describe_status(status) -> str:
    """Translate a source status for tables and notes."""
    text = "" if pd.isna(status) else str(status)
    return STATUS_LABELS.get(text, text)


def flagged_status(status, break_id="") -> str:
    """Return a hover line only for provisional, estimated or broken observations."""
    label = describe_status(status)
    parts = [label] if _FLAGGED_STATUS.search(label) and status not in _NEUTRAL_STATUSES else []
    if str("" if pd.isna(break_id) else break_id) and "rupture" not in label:
        parts.append("rupture de série")
    return f"<br>Statut : {', '.join(parts)}" if parts else ""


def status_lines(rows: pd.DataFrame) -> list[str]:
    """Return one ready-to-append status fragment per row."""
    empty = pd.Series("", index=rows.index)
    return [
        flagged_status(status, break_id)
        for status, break_id in zip(rows.get("status", empty), rows.get("break_id", empty))
    ]


def hover_template(label: str, *lines: tuple[str, str], suffix: str = "") -> str:
    """Build a French hover: bold label, then one « name : value » line each."""
    body = "".join(f"<br>{name} : {value}" for name, value in lines)
    if "%{" not in label:
        label = wrap_text(label, TITLE_WIDTH)
    return f"<b>{label}</b>{body}{suffix}<extra></extra>"


def number_token(field: str, digits: int) -> str:
    """Return a Plotly token grouping thousands with the shared separators."""
    return f"%{{{field}:,.{digits}f}}"


def wrap_text(text: str, width: int) -> str:
    """Wrap figure text, which Plotly never wraps itself, for narrow screens."""
    return "<br>".join(textwrap.wrap(str(text), width, break_long_words=False, break_on_hyphens=False))


def base_figure(figure=None, title: str = "", subtitle: str = "", value_axis: str | None = "y", height: int | None = None):
    """Apply the shared style. ``value_axis`` names the axis that carries quantities."""
    figure = go.Figure() if figure is None else figure
    title = french_text(title)
    text = wrap_text(title, TITLE_WIDTH)
    if subtitle:
        text += f"<br>{SUBTITLE_TAG}{wrap_text(subtitle, SUBTITLE_WIDTH)}</span>"
    extra = TITLE_LINE * text.count("<br>")
    figure.update_layout(
        template=TEMPLATE,
        separators=SEPARATORS,
        title={"text": text},
        # assets/figure-titles.js re-wraps these texts to the real width.
        meta={"title": title, "subtitle": subtitle, "subtitle_tag": SUBTITLE_TAG},
        margin={"l": 8, "r": 16, "t": 54 + extra, "b": 24},
        legend={"title": {"text": ""}},
        height=height or 450,
    )
    if value_axis:
        figure.update_layout({f"{value_axis}axis": {"exponentformat": "none", "separatethousands": True}})
    return figure


def add_line(  # pylint: disable=too-many-arguments
    figure, rows: pd.DataFrame, *, name: str, unit: str, digits: int, style: int = 0,
    x: str = "_year", y: str = "value", segment: str | None = None, legend: bool = False,
    period_name: str = "Année", value_name: str = "Valeur", extra: tuple[tuple[str, str], ...] = (),
    width: float = 2.5, dash: str | None = None,
):
    """Draw one series with its own colour, symbol and dash; each segment stays unconnected.

    ``extra`` maps a French label to a column holding display-ready text.
    """
    color = COLORWAY[style % len(COLORWAY)]
    # Beyond one palette cycle, open symbols and shifted dashes keep series distinct.
    cycle = style // len(COLORWAY)
    symbol = SYMBOLS[style % len(SYMBOLS)] + ("-open" if cycle else "")
    rows = rows.assign(_status=status_lines(rows))
    groups = rows.groupby(segment, sort=False) if segment else [(None, rows)]
    unit_text = f"{NARROW_SPACE}{unit}" if unit.startswith("%") else f" {unit}"
    hover = hover_template(
        french_text(name),
        (period_name, "%{customdata[0]}"),
        (value_name, number_token("y", digits) + unit_text.rstrip()),
        *((label, f"%{{customdata[{index}]}}") for index, (label, _) in enumerate(extra, start=2)),
        suffix="%{customdata[1]}",
    )
    for index, (_, points) in enumerate(groups):
        figure.add_trace(go.Scatter(
            x=points[x], y=points[y], name=french_text(name), legendgroup=name,
            mode="lines+markers", connectgaps=False, showlegend=legend and index == 0,
            line={"color": color, "width": width, "dash": dash or DASHES[(style + cycle) % len(DASHES)]},
            marker={"color": color, "symbol": symbol, "size": 8 if len(rows) <= 60 else 4},
            customdata=list(zip(points["period"].map(french_period), points["_status"], *(points[column] for _, column in extra))),
            hovertemplate=hover,
        ))
    return figure


def add_top_space(figure, pixels: int):
    """Reserve room between the title and the plot for annotations."""
    figure.update_layout(margin={"t": figure.layout.margin.t + pixels})
    return figure


def year_axis(figure, years):
    """Show whole, ungrouped years and always label the most recent one."""
    years = pd.to_numeric(pd.Series(list(years)), errors="coerce").dropna()
    settings = {"title": None, "type": "linear", "tickformat": ".0f"}
    if not years.empty:
        first, last = int(years.min()), int(years.max())
        span = last - first
        step = next(step for limit, step in ((6, 1), (14, 2), (30, 5), (70, 10), (10_000, 20)) if span <= limit)
        settings.update(tick0=last if span <= 14 else 0, dtick=step)
    figure.update_xaxes(**settings)
    return figure


def empty_figure(title: str, message: str = "Aucune observation à afficher pour cette sélection."):
    """Return a titled figure without axes that explains why nothing is drawn."""
    figure = base_figure(title=title, height=260)
    figure.add_annotation(
        text=wrap_text(message, TITLE_WIDTH), x=0.5, y=0.5, xref="paper", yref="paper",
        showarrow=False, font={"color": COLORS["muted"], "size": 15},
    )
    figure.update_xaxes(visible=False)
    figure.update_yaxes(visible=False)
    return figure


MAX_SUMMARY_SERIES = 17
MAX_LISTED_CATEGORIES = 6


def _plain(text) -> str:
    """Strip the markup and manual line breaks used in figure text."""
    return re.sub(r"<[^>]+>", "", str(text or "").replace("<br>", " ")).strip()


def _summary_digits(trace) -> int:
    """Read the decimals already chosen for the hover text."""
    match = re.search(r"%\{[xy]:,\.(\d)f\}", trace.hovertemplate or "")
    return int(match[1]) if match else 1


def _line_summary(name: str, traces: list) -> str:
    """Give the first, last and extreme values of one line, whose breaks are separate traces."""
    points = []
    for trace in traces:
        labels = [row[0] for row in trace.customdata] if trace.customdata is not None else list(trace.x)
        points.extend((str(label), float(value)) for label, value in zip(labels, trace.y) if pd.notna(value))
    if not points:
        return f"{name}{NARROW_SPACE}: aucune valeur."
    digits = _summary_digits(traces[0])
    shown = [(label, format_number(value, digits)) for label, value in points]
    if len(points) == 1:
        return f"{name}{NARROW_SPACE}: {shown[0][1]} ({shown[0][0]})."
    low = min(range(len(points)), key=lambda index: points[index][1])
    high = max(range(len(points)), key=lambda index: points[index][1])
    return (
        f"{name}{NARROW_SPACE}: {shown[0][1]} ({shown[0][0]}), {shown[-1][1]} ({shown[-1][0]})"
        f"{NARROW_SPACE}; minimum {shown[low][1]} ({shown[low][0]}), maximum {shown[high][1]} ({shown[high][0]})."
    )


def _bar_summary(name: str, trace) -> str:
    """List a short bar chart, or give the extremes of a long one."""
    labels, values = (trace.y, trace.x) if trace.orientation == "h" else (trace.x, trace.y)
    digits = _summary_digits(trace)
    bars = [(str(label), float(value)) for label, value in zip(labels, values) if pd.notna(value)]
    if not bars:
        return f"{name}{NARROW_SPACE}: aucune valeur."
    if len(bars) <= MAX_LISTED_CATEGORIES:
        return f"{name}{NARROW_SPACE}: " + ", ".join(f"{label} {format_number(value, digits)}" for label, value in bars) + "."
    low, high = min(bars, key=lambda bar: bar[1]), max(bars, key=lambda bar: bar[1])
    return (
        f"{name}{NARROW_SPACE}: {len(bars)} valeurs, de {format_number(low[1], digits)} ({low[0]}) "
        f"à {format_number(high[1], digits)} ({high[0]})."
    )


def figure_summary(figure) -> str:
    """Describe a figure in a few sentences for people who cannot see it."""
    meta = figure.layout.meta or {}
    title = _plain(meta.get("title") or figure.layout.title.text)
    parts = [title.rstrip(".") + "."]
    if not figure.data:
        return " ".join([*parts, *(_plain(note.text) for note in figure.layout.annotations)])
    if figure.data[-1].type == "choropleth":
        # A map: name the extremes of the coloured areas, read from their hover text.
        trace = figure.data[-1]
        if meta.get("subtitle"):
            parts.append(_plain(meta["subtitle"]).rstrip(".") + ".")
        if trace.colorbar.title.text:
            parts.append(f"Échelle{NARROW_SPACE}: {_plain(trace.colorbar.title.text).rstrip('.')}.")
        areas = [(_plain(str(text).split("<br>", 1)[0]), float(value)) for text, value in zip(trace.text or (), trace.z or ())]
        if areas:
            low, high = min(areas, key=lambda area: area[1]), max(areas, key=lambda area: area[1])
            parts.append(f"{len(areas)} zones, de {format_number(low[1])} ({low[0]}) à {format_number(high[1])} ({high[0]}).")
        parts.extend(_plain(note.text) for note in figure.layout.annotations)
        return " ".join(parts)
    if meta.get("subtitle"):
        parts.append(_plain(meta["subtitle"]).rstrip(".") + ".")
    axis = figure.layout.xaxis if figure.data[0].type == "bar" and figure.data[0].orientation == "h" else figure.layout.yaxis
    if axis.title.text:
        parts.append(f"Échelle{NARROW_SPACE}: {_plain(axis.title.text).rstrip('.')}.")
    series: dict[str, list] = {}
    for trace in figure.data:
        series.setdefault(_plain(trace.meta if isinstance(trace.meta, str) else trace.name), []).append(trace)
    for name, traces in list(series.items())[:MAX_SUMMARY_SERIES]:
        parts.append(_bar_summary(name, traces[0]) if traces[0].type == "bar" else _line_summary(name, traces))
    if len(series) > MAX_SUMMARY_SERIES:
        parts.append(f"{len(series) - MAX_SUMMARY_SERIES} autres séries dans le fichier CSV.")
    return " ".join(parts)


def described(callback):
    """Attach a text summary to every figure returned by a callback."""
    @wraps(callback)
    def wrapper(*args, **kwargs):
        result = callback(*args, **kwargs)
        for item in result if isinstance(result, (list, tuple)) else (result,):
            if isinstance(item, go.Figure):
                item.update_layout(meta={**(item.layout.meta or {}), "summary": figure_summary(item)})
        return result
    return wrapper
