"""Sections « Secteurs d’activité » and « Industrie automobile » of the Économie page.

PRD: docs/prd/economy-sectors.md; decisions in ADRs 0013 to 0016.
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from dash import dcc, html

from .components import EMPTY_MESSAGE, control, control_grid, graph, panel, source_panel
from .figures import (
    COLORWAY, NARROW_SPACE, PATTERN_STYLE, PATTERNS, add_line, base_figure, empty_figure, describe_status, format_number, french_date,
    french_period, hover_template, year_axis,
)
from .sector_pipeline import (
    CAR_EMPLOYMENT_SHARE, CAR_INDUSTRY, CAR_PRODUCTION_INDEX, CAR_VALUE_ADDED_SHARE, SECTOR_LABELS,
    SECTOR_PARTITION, SECTOR_SHARE,
)
from .sources import SECTOR_COUNTRIES

FRANCE = "FR"
EUROPE = "EU27_2020"
BASE_YEAR = "1995"
INDEX_MONTHS = 36
DEFAULT_SECTOR = "B-E"
# Axis labels that fit a phone; the official label stays in the hover, the selector and the table.
SHORT_LABELS = {
    "A": "Agriculture", "B-E": "Industrie", "C": "Industrie manufacturière", "F": "Construction",
    "G-I": "Commerce, transports,<br>hébergement", "J": "Information,<br>communication",
    "K": "Finance, assurance", "L": "Immobilier", "M_N": "Services<br>aux entreprises",
    "O-Q": "Administration,<br>enseignement, santé", "R-U": "Arts et<br>autres services",
}
SHORT_MONTHS = ("janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc.")
COMPARISONS = {"voisins": "France, Allemagne, Espagne, Italie", "france": "France seule"}
DEFAULT_COMPARISON = "voisins"
METHOD_LINK = "https://github.com/maishuji/fr-data-sentinel/blob/main/docs/prd/economy-sectors.md"
EUROSTAT_SOURCES = {
    SECTOR_SHARE: ("Eurostat, comptes nationaux par branche (nama_10_a10)",
                   "https://ec.europa.eu/eurostat/databrowser/view/nama_10_a10/default/table?lang=fr"),
    CAR_VALUE_ADDED_SHARE: ("Eurostat, valeur ajoutée par branche A*64 (nama_10_a64)",
                            "https://ec.europa.eu/eurostat/databrowser/view/nama_10_a64/default/table?lang=fr"),
    CAR_EMPLOYMENT_SHARE: ("Eurostat, emploi par branche A*64 (nama_10_a64_e)",
                           "https://ec.europa.eu/eurostat/databrowser/view/nama_10_a64_e/default/table?lang=fr"),
    CAR_PRODUCTION_INDEX: ("Eurostat, production industrielle mensuelle (sts_inpr_m)",
                           "https://ec.europa.eu/eurostat/databrowser/view/sts_inpr_m/default/table?lang=fr"),
}
INSEE_FILIERE = ("Insee Première n° 2083 : « Le poids de la filière automobile française : 329 000 salariés "
                 "et 1,1 % du PIB » (données 2023)", "https://www.insee.fr/fr/statistiques/8676117")
PRICE_EFFECT = ("En prix courants, la part d’une industrie peut baisser sans que sa production baisse : les prix "
                "des biens manufacturés montent moins vite que ceux des services.")


# --- Rows ----------------------------------------------------------------------------------------

_COLUMNS = ("indicator_id", "period", "geography_id", "geography_name", "category", "value", "count",
            "status", "break_id", "source_release")


def _rows(data: pd.DataFrame, indicator_id: str) -> pd.DataFrame:
    if data.empty or "indicator_id" not in data:
        return pd.DataFrame(columns=list(_COLUMNS))
    rows = data[data["indicator_id"].eq(indicator_id)]
    rows = rows.reindex(columns=list(dict.fromkeys([*rows.columns, *_COLUMNS, "denominator_value"])))
    rows["value"] = pd.to_numeric(rows["value"], errors="coerce")
    return rows


def _flagged(row) -> bool:
    """A missing value the source explains with a flag, shown as « non publié »."""
    return row is not None and pd.isna(row["value"]) and str(row["status"]) not in {"", "published", "nan", "None"}


def _drawn(rows: pd.DataFrame) -> pd.DataFrame:
    """Rows with a value, plus flagged missing ones: they stay as gaps, never joined across."""
    flagged = ~rows["status"].fillna("").astype(str).isin({"", "published", "nan", "None"})
    return rows[rows["value"].notna() | flagged]


def _with_segments(rows: pd.DataFrame) -> pd.DataFrame:
    """Sort by period and number the segments: a break or a skipped year or month starts a new one.

    Full Gold never skips a period (the pipeline refuses unflagged gaps), but the demo keeps 1995 and
    the years from 2015 only: the line must not join them.
    """
    rows = rows.sort_values("period").copy()
    period = rows["period"].astype(str)
    rows["_year"] = pd.to_numeric(period.str[:4], errors="coerce")
    months = pd.to_numeric(period.str[5:7], errors="coerce").fillna(0)
    step = rows["_year"] * 12 + months if period.str.len().gt(4).any() else rows["_year"]
    rows["_skipped"] = step.diff().gt(1)
    breaks = rows["break_id"].fillna("").astype(str).ne("") | rows["_skipped"]
    rows["_segment"] = breaks.cumsum()
    return rows


def sector_year(data: pd.DataFrame, geography_id: str = FRANCE) -> str:
    """Latest year where every sector of the partition has a value."""
    rows = _rows(data, SECTOR_SHARE)
    rows = rows[rows["geography_id"].eq(geography_id) & rows["category"].isin(SECTOR_PARTITION) & rows["value"].notna()]
    complete = rows.groupby("period")["category"].nunique()
    complete = complete[complete.eq(len(SECTOR_PARTITION))]
    return str(max(complete.index)) if not complete.empty else ""


def _sector_values(data: pd.DataFrame, geography_id: str, period: str) -> dict[str, pd.Series]:
    rows = _rows(data, SECTOR_SHARE)
    rows = rows[rows["geography_id"].eq(geography_id) & rows["period"].astype(str).eq(period)]
    return {row["category"]: row for _, row in rows.iterrows()}


def _share_text(row, digits: int = 1) -> str:
    if row is None or pd.isna(row["value"]):
        return "non publié" if _flagged(row) else "—"
    return f"{format_number(row['value'], digits)}{NARROW_SPACE}%"


def _status_note(row) -> str:
    if row is None:
        return ""
    label = describe_status(row["status"])
    return "" if label in {"", "publié"} else f" ({label})"


# --- Sectors ---------------------------------------------------------------------------------------

def build_sector_bars(data: pd.DataFrame):
    year = sector_year(data)
    title = "Part de chaque secteur dans la valeur ajoutée en France"
    if not year:
        return empty_figure(title, EMPTY_MESSAGE)
    latest = _sector_values(data, FRANCE, year)
    base = _sector_values(data, FRANCE, BASE_YEAR)
    codes = sorted(SECTOR_PARTITION, key=lambda code: latest[code]["value"])
    labels = [SHORT_LABELS[code] for code in codes]
    full = [SECTOR_LABELS[code] for code in codes]
    figure = go.Figure()
    if base:
        figure.add_trace(go.Bar(
            x=[base[code]["value"] if code in base else None for code in codes], y=labels, orientation="h",
            name=BASE_YEAR, marker={"color": COLORWAY[1], "pattern": {"shape": PATTERNS[1], **PATTERN_STYLE}},
            customdata=[[_status_note(base.get(code)), label] for code, label in zip(codes, full)],
            hovertemplate=hover_template("%{customdata[1]}", (BASE_YEAR, f"%{{x:,.1f}}{NARROW_SPACE}%%{{customdata[0]}}")),
        ))
    figure.add_trace(go.Bar(
        x=[latest[code]["value"] for code in codes], y=labels, orientation="h", name=year,
        marker={"color": COLORWAY[0]},
        customdata=[[_status_note(latest[code]), label] for code, label in zip(codes, full)],
        hovertemplate=hover_template("%{customdata[1]}", (year, f"%{{x:,.1f}}{NARROW_SPACE}%%{{customdata[0]}}")),
    ))
    base_figure(figure, title, f"{BASE_YEAR} (hachuré) et {year}, en % de la valeur ajoutée, prix courants",
                value_axis="x", height=620)
    figure.update_xaxes(title="% de la valeur ajoutée", rangemode="tozero")
    figure.update_yaxes(title=None, automargin=True)
    figure.update_layout(barmode="group", legend={"orientation": "h", "y": -0.1, "traceorder": "reversed"})
    return figure


def build_sector_trend(data: pd.DataFrame, code: str):
    code = code if code in SECTOR_LABELS else DEFAULT_SECTOR
    title = f"{SECTOR_LABELS[code]} : part dans la valeur ajoutée"
    rows = _rows(data, SECTOR_SHARE)
    rows = _drawn(rows[rows["category"].eq(code)])
    figure = go.Figure()
    years, skipped = [], False
    for style, (geography_id, name) in enumerate(((FRANCE, "France"), (EUROPE, "Union européenne (27 pays)"))):
        series = _with_segments(rows[rows["geography_id"].eq(geography_id)])
        if series.empty:
            continue
        add_line(figure, series, name=name, unit="%", digits=1, style=style, legend=True, segment="_segment",
                 value_name="Part")
        years.extend(series.loc[series["value"].notna(), "_year"])
        skipped |= bool(series["_skipped"].any())
    if not years:
        return empty_figure(title, EMPTY_MESSAGE)
    first, last = int(min(years)), int(max(years))
    base_figure(figure, title, f"{first}–{last}, en % de la valeur ajoutée, prix courants" + _gap_note(rows, skipped))
    year_axis(figure, years)
    figure.update_yaxes(title="% de la valeur ajoutée", rangemode="tozero")
    return figure


def sector_table(data: pd.DataFrame):
    year = sector_year(data)
    if not year:
        return html.P(EMPTY_MESSAGE)
    europe_year = sector_year(data, EUROPE)
    columns = [(FRANCE, BASE_YEAR), (FRANCE, year), (EUROPE, BASE_YEAR), (EUROPE, europe_year)]
    values = {key: _sector_values(data, *key) for key in columns if key[1]}
    header = html.Tr([html.Th("Secteur"), *(html.Th(f"{'France' if geo == FRANCE else 'UE 27'} {period}")
                                             for geo, period in columns if period)])
    body = [
        html.Tr([html.Td(label), *(html.Td(_share_text(values[key].get(code)) + _status_note(values[key].get(code)))
                                   for key in columns if key[1])])
        for code, label in SECTOR_LABELS.items()
    ]
    caption = html.Caption("Part dans la valeur ajoutée, prix courants. L’industrie manufacturière est comprise dans "
                           "l’industrie : elle n’est pas ajoutée aux autres lignes.")
    return html.Div(html.Table([caption, html.Thead(header), html.Tbody(body)], className="fdv-table"),
                    className="fdv-table-scroll")


def _gap_note(rows: pd.DataFrame, skipped: bool = False) -> str:
    note = " · valeurs non publiées laissées vides" if rows["value"].isna().any() else ""
    return note + (" · périodes absentes non reliées" if skipped else "")


def _latest_release(data: pd.DataFrame, indicator_id: str) -> str:
    rows = _rows(data, indicator_id)
    releases = sorted(rows["source_release"].dropna().astype(str).unique()) if not rows.empty else []
    return french_date(releases[-1]) if releases else ""


def _release(data: pd.DataFrame, indicator_id: str) -> str:
    date = _latest_release(data, indicator_id)
    return f"Mise à jour Eurostat : {date}." if date else ""


def car_releases(data: pd.DataFrame) -> str:
    """One date per Eurostat dataset: the three car series are not published together."""
    dates = [(label, _latest_release(data, indicator_id)) for indicator_id, label in (
        (CAR_VALUE_ADDED_SHARE, "valeur ajoutée"), (CAR_EMPLOYMENT_SHARE, "emploi"),
        (CAR_PRODUCTION_INDEX, "indice mensuel"))]
    dates = [f"{label} {date}" for label, date in dates if date]
    return ("Mises à jour Eurostat : " + ", ".join(dates) + ". Les données annuelles paraissent environ un an "
            "après l’année, l’indice mensuel environ deux mois après le mois.") if dates else ""


# --- Car industry ----------------------------------------------------------------------------------

def _countries(comparison: str) -> tuple[str, ...]:
    return (FRANCE,) if comparison == "france" else SECTOR_COUNTRIES


# Title end, unit and subtitle end of each car share indicator.
CAR_SHARES = {
    CAR_VALUE_ADDED_SHARE: ("la valeur ajoutée", "% de la valeur ajoutée", ", prix courants"),
    CAR_EMPLOYMENT_SHARE: ("l’emploi", "% de l’emploi", ""),
}


def build_car_share_figure(data: pd.DataFrame, indicator_id: str, comparison: str):
    subject, unit, prices = CAR_SHARES[indicator_id]
    title = f"Part de la fabrication automobile dans {subject}"
    rows = _rows(data, indicator_id)
    rows = _drawn(rows[rows["category"].eq(CAR_INDUSTRY) & rows["geography_id"].isin(_countries(comparison))])
    figure = go.Figure()
    years, skipped = [], False
    for style, geography_id in enumerate(_countries(comparison)):
        series = _with_segments(rows[rows["geography_id"].eq(geography_id)])
        if series.empty:
            continue
        name = str(series["geography_name"].iloc[0])
        add_line(figure, series, name=name, unit="%", digits=2, style=style, legend=True, segment="_segment",
                 value_name="Part")
        years.extend(series.loc[series["value"].notna(), "_year"])
        skipped |= bool(series["_skipped"].any())
    if not years:
        return empty_figure(title, EMPTY_MESSAGE)
    first, last = int(min(years)), int(max(years))
    subtitle = f"Division C29, {first}–{last}, en {unit}{prices} · chaque pays jusqu’à sa dernière année publiée"
    subtitle += _gap_note(rows, skipped)
    base_figure(figure, title, subtitle)
    year_axis(figure, years)
    figure.update_yaxes(title=unit, rangemode="tozero")
    return figure


def index_window(data: pd.DataFrame) -> pd.DataFrame:
    """The 36 calendar months up to the last published month, flagged missing months included."""
    rows = _rows(data, CAR_PRODUCTION_INDEX)
    rows = _drawn(rows[rows["geography_id"].eq(FRANCE)]).sort_values("period")
    published = rows.loc[rows["value"].notna(), "period"]
    if published.empty:
        return rows.iloc[0:0]
    last = pd.Period(str(published.iloc[-1]), freq="M")
    months = pd.PeriodIndex(rows["period"].astype(str), freq="M")
    return rows[(months > last - INDEX_MONTHS) & (months <= last)]


def full_year_averages(rows: pd.DataFrame) -> dict[int, float]:
    """Average of each calendar year whose twelve months all have a value in the window."""
    rows = rows[rows["value"].notna()]
    years = rows["period"].astype(str).str[:4].astype(int)
    counts = years.value_counts()
    return {int(year): float(rows.loc[years.eq(year), "value"].mean())
            for year in sorted(counts.index) if counts[year] == 12}


def build_car_index_figure(data: pd.DataFrame):
    title = "Production de l’industrie automobile en France"
    rows = index_window(data)
    if rows.empty:
        return empty_figure(title, EMPTY_MESSAGE)
    rows = _with_segments(rows)
    rows["_month"] = pd.to_datetime(rows["period"].astype(str) + "-01")
    figure = go.Figure()
    add_line(figure, rows, name="Indice mensuel", unit="", digits=1, x="_month", segment="_segment", legend=True,
             period_name="Mois", value_name="Indice")
    for index, (year, average) in enumerate(full_year_averages(rows).items()):
        figure.add_trace(go.Scatter(
            x=[pd.Timestamp(year=year, month=1, day=1), pd.Timestamp(year=year, month=12, day=1)],
            y=[average, average], mode="lines", name="Moyenne de l’année civile", legendgroup="average",
            showlegend=index == 0, line={"color": COLORWAY[1], "width": 2, "dash": "dash"},
            hovertemplate=hover_template(f"Moyenne {year}", ("Indice", f"{format_number(average, 1)}")),
        ))
    last = rows.iloc[-1]
    base_figure(figure, title, "Indice de volume, base 100 en 2021, corrigé des variations saisonnières et des jours "
                f"ouvrables · {french_period(rows['period'].iloc[0])} à {french_period(last['period'])}"
                + _gap_note(rows, bool(rows["_skipped"].any())))
    ticks = [month for month in rows["_month"] if month.month in (1, 7)]
    figure.update_xaxes(title=None, tickvals=ticks,
                        ticktext=[f"{SHORT_MONTHS[month.month - 1]} {month.year}" for month in ticks])
    figure.update_yaxes(title="Indice")
    return figure


def index_note(data: pd.DataFrame):
    rows = index_window(data)
    if rows.empty:
        return html.P(EMPTY_MESSAGE)
    last = rows[rows["value"].notna()].iloc[-1]
    period = str(last["period"])
    year_before = f"{int(period[:4]) - 1}{period[4:]}"
    all_rows = _rows(data, CAR_PRODUCTION_INDEX)
    previous = all_rows[all_rows["period"].astype(str).eq(year_before)]
    text = [f"Dernier mois publié : {french_period(period)}, indice ", html.Strong(format_number(last["value"], 1))]
    if not previous.empty and pd.notna(previous.iloc[0]["value"]):
        text += [f" ({french_period(year_before)} : {format_number(previous.iloc[0]['value'], 1)})"]
    averages = full_year_averages(rows)
    if averages:
        text.append(". Moyenne des années complètes : " + " ; ".join(
            f"{format_number(value, 1)} en {year}" for year, value in averages.items()))
    text.append(". Les valeurs récentes peuvent être révisées par l’Insee.")
    return html.P(text)


def _latest_row(rows: pd.DataFrame, geography_id: str):
    """Latest published or flagged year: a confidential last year reads « non publié », not an older value."""
    rows = _drawn(rows[rows["geography_id"].eq(geography_id)]).sort_values("period")
    return rows.iloc[-1] if not rows.empty else None


def _amount(row, digits: int, column: str = "count") -> str:
    return "—" if row is None or pd.isna(pd.to_numeric(row[column], errors="coerce")) else format_number(row[column], digits)


def car_table(data: pd.DataFrame, comparison: str):
    value_added = _rows(data, CAR_VALUE_ADDED_SHARE)
    employment = _rows(data, CAR_EMPLOYMENT_SHARE)
    if value_added.empty and employment.empty:
        return html.P(EMPTY_MESSAGE)
    header = html.Tr([html.Th(text) for text in (
        "Pays", "Année", "Part de la valeur ajoutée", "Valeur ajoutée C29 (M€ courants)",
        "Valeur ajoutée totale (M€ courants)", "Année", "Part de l’emploi", "Emploi C29 (milliers de personnes)",
        "Emploi total (milliers de personnes)")])
    body = []
    for geography_id in _countries(comparison):
        added = _latest_row(value_added, geography_id)
        jobs = _latest_row(employment, geography_id)
        if added is None and jobs is None:
            continue
        name = str((added if added is not None else jobs)["geography_name"])
        body.append(html.Tr([
            html.Td(name),
            html.Td("" if added is None else str(added["period"])),
            html.Td(_share_text(added, 2) + _status_note(added)),
            html.Td(_amount(added, 0)),
            html.Td(_amount(added, 0, "denominator_value")),
            html.Td("" if jobs is None else str(jobs["period"])),
            html.Td(_share_text(jobs, 2) + _status_note(jobs)),
            html.Td(_amount(jobs, 1)),
            html.Td(_amount(jobs, 1, "denominator_value")),
        ]))
    caption = html.Caption("Dernière année disponible par pays (publiée ou signalée non publiée), division C29. Part = montant C29 ÷ total du même pays "
                           "et de la même année.")
    return html.Div(html.Table([caption, html.Thead(header), html.Tbody(body)], className="fdv-table"),
                    className="fdv-table-scroll")


# --- Layouts ---------------------------------------------------------------------------------------

def _intro(heading: str, text: str, colors: dict[str, str], see_also=None):
    children = [html.H2(heading, style={"marginTop": 0}),
                html.P(text, style={"color": colors["muted"], "maxWidth": "960px", "lineHeight": "1.55"})]
    if see_also:
        children.append(html.P(see_also, className="fdv-see-also", style={"marginBottom": 0}))
    return children


def _links(*links: tuple[str, str]):
    return [html.P(html.A(f"{label} ↗", href=href, target="_blank", rel="noreferrer")) for label, href in links]


def sectors_layout(data: pd.DataFrame, colors: dict[str, str], see_also=None):
    options = [{"label": label, "value": code, "title": label} for code, label in SECTOR_LABELS.items()]
    return html.Div([
        panel([
            *_intro("Secteurs d’activité", (
                "Quelle part de la valeur créée en France vient de chaque secteur ? La valeur ajoutée est la "
                "production moins les achats de biens et services nécessaires pour la réaliser ; ce n’est pas le "
                "PIB, qui ajoute les impôts nets sur les produits."), colors, see_also),
            html.Div(control_grid(control("Secteur suivi dans le temps", dcc.Dropdown(
                id="sector-code", options=options, value=DEFAULT_SECTOR, clearable=False)), width=320),
                style={"marginTop": "16px"}),
        ]),
        panel(graph("sector-bars", build_sector_bars(data)), marginTop="16px"),
        panel(graph("sector-chart", build_sector_trend(data, DEFAULT_SECTOR)), marginTop="16px"),
        panel(sector_table(data), marginTop="16px"),
        source_panel(
            html.Div([
                html.P(PRICE_EFFECT),
                html.P("Les activités immobilières comprennent les loyers que paieraient les propriétaires qui "
                       "occupent leur logement (loyers imputés) : c’est l’essentiel de leur poids."),
                html.P("L’administration publique, l’enseignement et la santé comptent les établissements publics et "
                       "privés. Chaque part est calculée par le projet à partir des montants en millions d’euros."),
                html.P(_release(data, SECTOR_SHARE)),
                *_links(EUROSTAT_SOURCES[SECTOR_SHARE], ("Méthode : PRD et décisions du projet", METHOD_LINK)),
            ]),
            ("Télécharger les données (CSV)", "sector-download-button", "sector-download"),
        ),
    ])


def car_layout(data: pd.DataFrame, colors: dict[str, str]):
    options = [{"label": label, "value": value} for value, label in COMPARISONS.items()]
    return html.Div([
        panel([
            *_intro("Industrie automobile", (
                "La construction de véhicules automobiles, de remorques et de semi-remorques (division C29, "
                "équipements automobiles compris) : son poids dans l’économie et dans l’emploi depuis 1995, comparé "
                "à l’Allemagne, l’Espagne et l’Italie, trois autres grands pays producteurs de l’Union, puis "
                "l’évolution récente de sa production, mois par mois."), colors),
            control_grid(control("Pays", dcc.RadioItems(id="car-comparison", options=options, value=DEFAULT_COMPARISON)),
                         width=320),
        ]),
        panel(graph("car-value-added-chart", build_car_share_figure(data, CAR_VALUE_ADDED_SHARE, DEFAULT_COMPARISON)),
              marginTop="16px"),
        panel(graph("car-employment-chart", build_car_share_figure(data, CAR_EMPLOYMENT_SHARE, DEFAULT_COMPARISON)),
              marginTop="16px"),
        panel(html.Div(car_table(data, DEFAULT_COMPARISON), id="car-table"), marginTop="16px"),
        panel([graph("car-index-chart", build_car_index_figure(data)), index_note(data)], marginTop="16px"),
        source_panel(
            html.Div([
                html.P("Champ : division C29 seulement, équipementiers classés en C29 compris. Les intérimaires des "
                       "usines sont comptés dans les services, pas ici. " + PRICE_EFFECT),
                html.P(["La filière automobile mesurée par l’Insee est plus large : elle compte aussi des fournisseurs "
                        "classés dans d’autres branches. ", html.A(f"{INSEE_FILIERE[0]} ↗", href=INSEE_FILIERE[1],
                                                                  target="_blank", rel="noreferrer")]),
                html.P("Les parts de marché par marque (groupes français, marques chinoises) ne sont pas affichées : "
                       "elles sont publiées par la PFA et des sociétés privées, sans licence ouverte trouvée. "
                       "Une marque française n’est pas une voiture fabriquée en France."),
                html.P("La valeur de l’Union européenne pour C29 est confidentielle depuis 2015 : elle n’est pas "
                       "affichée."),
                html.P(car_releases(data)),
                *_links(EUROSTAT_SOURCES[CAR_VALUE_ADDED_SHARE], EUROSTAT_SOURCES[CAR_EMPLOYMENT_SHARE],
                        EUROSTAT_SOURCES[CAR_PRODUCTION_INDEX], ("Méthode : PRD et décisions du projet", METHOD_LINK)),
            ]),
            ("Valeur ajoutée (CSV)", "car-value-added-download-button", "car-value-added-download"),
            ("Emploi (CSV)", "car-employment-download-button", "car-employment-download"),
            ("Indice mensuel (CSV)", "car-index-download-button", "car-index-download"),
        ),
    ])
