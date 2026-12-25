"""The « Logement » page: sale prices, property tax, and both side by side (housing PRD, M4).

Every value comes from the Gold aggregates built in M3; the app never reads
a sale. The department map is drawn once and only its values change, because
the boundaries weigh about 250 KB.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import Patch, dcc, html

from .components import EMPTY_MESSAGE, control, control_grid, graph, panel, source_panel
from .figures import (
    COLORS, COLORWAY, NARROW_SPACE, SUBTITLE_TAG, SUBTITLE_WIDTH, TITLE_WIDTH, add_line, base_figure, empty_figure,
    figure_summary, format_number, hover_template, wrap_text, year_axis,
)

GEO_DIR = Path(__file__).resolve().parent / "geo"
BOUNDARIES_PATH = GEO_DIR / "departements-1000m-2026.geojson"
BOUNDARIES_ATTRIBUTION = "Contours administratifs 2026 (Etalab, d’après IGN ADMIN EXPRESS), ODbL"
UNCOVERED = ("57", "67", "68", "976")
UNCOVERED_TEXT = "Non couvert par DVF (Livre foncier d’Alsace-Moselle, Mayotte)"
SUPPRESSED_TEXT = "Moins de 30 ventes : non publié"
GREY_MEANING = "non couvert par DVF, moins de 30 ventes ou sans donnée"
# Neutral grey, 2.7:1 against the lightest blue so an uncovered area never reads as the cheapest; it has the
# lightness of the mid blue, so hue, the hover and the subtitle tell them apart.
GREY = "#8c959d"
ATTRIBUTION = {"text": f"Fond de carte : {BOUNDARIES_ATTRIBUTION}", "x": 1, "y": 0, "xref": "paper",
               "yref": "paper", "xanchor": "right", "yanchor": "bottom", "showarrow": False,
               "font": {"size": 10, "color": "#5f6b76"}}
FRANCE_DVF = "FRANCE-DVF"
LOW_SALES = 100

KINDS = {"house": "Maisons", "apartment": "Appartements"}
MEASURES = {"median": "Prix médian", "median_m2": "Prix médian au m²"}
LEVELS = {"DEP": "Départements", "REG": "Régions"}
PRICE_INDICATORS = {
    (kind, measure): f"housing_{kind}_{'median_price' if measure == 'median' else 'median_price_m2'}"
    for kind in KINDS for measure in MEASURES
}
MEAN_INDICATORS = {kind: f"housing_{kind}_mean_price" for kind in KINDS}
OWNER_INDEX, RATE_INDEX, AVERAGE_RATE = "housing_tfpb_owner_index", "housing_tfpb_rate_index", "housing_tfpb_average_rate"
COEFFICIENT = "housing_revaluation_coefficient"
HICP_RATE = "hicp_inflation_rate"
TAX_FRANCE = "FR"
BASE_YEAR = "2022"

DVF_SOURCE = ("Demandes de valeurs foncières (DVF), DGFiP", "https://www.data.gouv.fr/fr/datasets/demandes-de-valeurs-foncieres/")
REI_SOURCE = ("Fichier REI de la fiscalité directe locale, DGFiP",
              "https://www.data.gouv.fr/fr/datasets/impots-locaux-fichier-de-recensement-des-elements-dimposition-a-la-fiscalite-directe-locale-rei-4/")
METHOD_LINK = "https://github.com/maishuji/fr-data-sentinel/blob/main/docs/prd/housing.md"


# --- Data selection --------------------------------------------------------------------------

def _rows(data: pd.DataFrame, indicator_id: str) -> pd.DataFrame:
    if data.empty:
        return data
    rows = data[data["indicator_id"].eq(indicator_id)].copy()
    rows["value"] = pd.to_numeric(rows["value"], errors="coerce")
    for column in ("count", "value_lower", "value_upper"):
        rows[column] = pd.to_numeric(rows[column], errors="coerce") if column in rows else float("nan")
    return rows


def price_years(data: pd.DataFrame) -> list[str]:
    rows = _rows(data, PRICE_INDICATORS["house", "median"])
    return sorted(rows["period"].astype(str).unique()) if not rows.empty else []


def price_rows(data: pd.DataFrame, kind: str, measure: str, year: str, level: str) -> pd.DataFrame:
    """Rows shared by the ranking, the table and the CSV export."""
    rows = _rows(data, PRICE_INDICATORS.get((kind, measure), ""))
    if rows.empty:
        return rows
    rows = rows[rows["period"].astype(str).eq(str(year)) & rows["geography_id"].astype(str).str.startswith(f"{level}-")]
    return rows.sort_values(["value", "geography_name"], ascending=[False, True], na_position="last")


def france_price(data: pd.DataFrame, kind: str, measure: str, year: str) -> pd.Series | None:
    rows = _rows(data, PRICE_INDICATORS.get((kind, measure), ""))
    if rows.empty:
        return None
    rows = rows[rows["period"].astype(str).eq(str(year)) & rows["geography_id"].eq(FRANCE_DVF)]
    return None if rows.empty else rows.iloc[0]


def tax_geographies(data: pd.DataFrame) -> list[tuple[str, str]]:
    rows = _rows(data, OWNER_INDEX)
    if rows.empty:
        return [(TAX_FRANCE, "France")]
    names = rows.drop_duplicates("geography_id").set_index("geography_id")["geography_name"]
    departments = sorted((code for code in names.index if code.startswith("DEP-")), key=lambda code: names[code])
    return [(TAX_FRANCE, "France")] + [(code, f"{names[code]} ({code[4:]})") for code in departments]


# --- Formatting ------------------------------------------------------------------------------

def _euros(value) -> str:
    return "–" if pd.isna(value) else f"{format_number(float(value))}{NARROW_SPACE}€"


def _unit(measure: str) -> str:
    return "€/m²" if measure == "median_m2" else "€"


def _amount(value, measure: str) -> str:
    return "–" if pd.isna(value) else f"{format_number(float(value))}{NARROW_SPACE}{_unit(measure)}"


def _flag(row) -> str:
    if row.get("status") != "published":
        return "Moins de 30 ventes : non publié"
    return "Moins de 100 ventes" if row["count"] < LOW_SALES else ""


# --- Map -------------------------------------------------------------------------------------

def _rounded(coordinates, digits: int = 2):
    if coordinates and isinstance(coordinates[0], list):
        return [_rounded(part, digits) for part in coordinates]
    return [round(coordinates[0], digits), round(coordinates[1], digits)]


@lru_cache(maxsize=1)
def metropolitan_boundaries() -> dict:
    """Metropolitan departments only, rounded to about 1 km: overseas ones are in the table."""
    document = json.loads(BOUNDARIES_PATH.read_text(encoding="utf-8"))
    features = []
    for feature in document["features"]:
        code = str(feature["properties"]["code"])
        if code.startswith(("97", "98")):
            continue
        geometry = feature["geometry"]
        features.append({"type": "Feature", "id": code, "properties": {"code": code, "nom": feature["properties"]["nom"]},
                         "geometry": {"type": geometry["type"], "coordinates": _rounded(geometry["coordinates"])}})
    return {"type": "FeatureCollection", "features": features}


def _map_title(kind: str, measure: str, year: str, values: list[float]) -> tuple[str, str]:
    title = f"{MEASURES[measure]} des {KINDS[kind].lower()} par département" + (f", {year}" if year else "")
    subtitle = f"Gris : {GREY_MEANING}"
    if values:
        subtitle = f"Teinte la plus foncée : {_amount(_scale(values)[1], measure)} et plus · gris : {GREY_MEANING}"
    return title, subtitle


def _scale(values: list[float]) -> tuple[float, float]:
    """Colour range from the 5th to the 95th percentile, so one department does not flatten the others."""
    series = pd.Series(values)
    return float(series.quantile(0.05)), float(series.quantile(0.95))


def _map_values(data: pd.DataFrame, kind: str, measure: str, year: str):
    """Coloured departments, then grey ones (not covered, under 30 sales or no row) with their reason."""
    rows = price_rows(data, kind, measure, year, "DEP")
    by_code = {str(row["geography_id"])[4:]: row for _, row in rows.iterrows()} if not rows.empty else {}
    shown = {"locations": [], "z": [], "text": []}
    grey = {"locations": [], "z": [], "text": []}
    for feature in metropolitan_boundaries()["features"]:
        code, name = feature["id"], feature["properties"]["nom"]
        row = by_code.get(code)
        if code in UNCOVERED or row is None or pd.isna(row["value"]):
            reason = (UNCOVERED_TEXT if code in UNCOVERED else SUPPRESSED_TEXT if row is not None
                      else "Aucune donnée pour cette sélection")
            grey["locations"].append(code)
            grey["z"].append(0)
            grey["text"].append(f"<b>{name} ({code})</b><br>{reason}")
            continue
        shown["locations"].append(code)
        shown["z"].append(float(row["value"]))
        note = " · moins de 100 ventes" if row["count"] < LOW_SALES else ""
        shown["text"].append(f"<b>{row['geography_name']} ({code})</b><br>{_amount(row['value'], measure)}"
                             f"<br>{format_number(row['count'])} ventes{note}<br>Écart interquartile : "
                             f"{_amount(row['value_lower'], measure)} – {_amount(row['value_upper'], measure)}")
    return shown, grey


def _empty_annotations(values: list[float]) -> list[dict]:
    if values:
        return []
    return [{"text": wrap_text(EMPTY_MESSAGE, TITLE_WIDTH), "x": 0.5, "y": 0.5, "xref": "paper", "yref": "paper",
             "showarrow": False, "font": {"color": COLORS["muted"], "size": 15}, "bgcolor": "rgba(255,255,255,0.85)"}]


def _map_summary(title: str, subtitle: str, measure: str, shown: dict, annotations: list[dict]) -> str:
    figure = go.Figure(go.Choropleth(locations=shown["locations"], z=shown["z"], text=shown["text"],
                                     colorbar={"title": {"text": _unit(measure)}}))
    figure.update_layout(meta={"title": title, "subtitle": subtitle}, annotations=annotations)
    return figure_summary(figure)


def build_price_map(data: pd.DataFrame, kind: str, measure: str, year: str):
    """The full map: boundaries, grey departments and values. Sent once; always two traces so it can be patched."""
    shown, grey = _map_values(data, kind, measure, year)
    title, subtitle = _map_title(kind, measure, year, shown["z"])
    boundaries = metropolitan_boundaries()
    zmin, zmax = _scale(shown["z"]) if shown["z"] else (0, 1)
    figure = go.Figure()
    figure.add_trace(go.Choropleth(
        geojson=boundaries, **grey, colorscale=[[0, GREY], [1, GREY]], showscale=False,
        marker={"line": {"color": "#ffffff", "width": 0.6}}, name="Gris", hovertemplate="%{text}<extra></extra>",
    ))
    figure.add_trace(go.Choropleth(
        geojson=boundaries, **shown, hovertemplate="%{text}<extra></extra>", zmin=zmin, zmax=zmax,
        colorscale=[[0, "#e8f1f7"], [0.5, "#5b9cc6"], [1, COLORWAY[0]]], showscale=bool(shown["z"]),
        marker={"line": {"color": "#ffffff", "width": 0.6}}, name=MEASURES[measure],
        colorbar={"title": {"text": _unit(measure)}, "thickness": 12, "len": 0.7, "tickformat": ",.0f"},
    ))
    base_figure(figure, title, subtitle, value_axis=None, height=520)
    figure.update_geos(fitbounds="locations", visible=False, projection_type="mercator")
    annotations = _empty_annotations(shown["z"])
    figure.update_layout(margin={"l": 0, "r": 0, "b": 0}, annotations=[*annotations, ATTRIBUTION])
    figure.layout.meta["summary"] = _map_summary(title, subtitle, measure, shown, annotations)
    return figure


def patch_price_map(data: pd.DataFrame, kind: str, measure: str, year: str):
    """Change only the values, title and colour bar of the map already in the page."""
    shown, grey = _map_values(data, kind, measure, year)
    title, subtitle = _map_title(kind, measure, year, shown["z"])
    update = Patch()
    for index, trace in enumerate((grey, shown)):
        for key, value in trace.items():
            update["data"][index][key] = value
    update["data"][1]["zmin"], update["data"][1]["zmax"] = _scale(shown["z"]) if shown["z"] else (0, 1)
    update["data"][1]["showscale"] = bool(shown["z"])
    update["data"][1]["name"] = MEASURES[measure]
    update["data"][1]["colorbar"]["title"]["text"] = _unit(measure)
    annotations = _empty_annotations(shown["z"])
    update["layout"]["annotations"] = [*annotations, ATTRIBUTION]
    update["layout"]["title"]["text"] = f"{wrap_text(title, TITLE_WIDTH)}<br>{SUBTITLE_TAG}{wrap_text(subtitle, SUBTITLE_WIDTH)}</span>"
    # The title space depends on its line count: take it from the same layout a fresh build would get.
    update["layout"]["margin"]["t"] = base_figure(go.Figure(), title, subtitle, value_axis=None, height=520).layout.margin.t
    update["layout"]["meta"]["title"] = title
    update["layout"]["meta"]["subtitle"] = subtitle
    update["layout"]["meta"]["summary"] = _map_summary(title, subtitle, measure, shown, annotations)
    return update


# --- Ranking, table, headline ---------------------------------------------------------------

def build_price_ranking(data: pd.DataFrame, kind: str, measure: str, year: str, level: str):
    rows = price_rows(data, kind, measure, year, level)
    title = f"{MEASURES[measure]} des {KINDS[kind].lower()}, {LEVELS[level].lower()}, {year}"
    rows = rows[rows["value"].notna()] if not rows.empty else rows
    if rows.empty:
        return empty_figure(title, EMPTY_MESSAGE)
    rows = rows.sort_values("value")
    labels = rows["geography_name"].astype(str)
    figure = go.Figure(go.Bar(
        x=rows["value"], y=labels, orientation="h", marker={"color": COLORWAY[0]}, name=MEASURES[measure],
        customdata=list(zip(rows["count"].map(format_number), rows["value_lower"].map(lambda value: _amount(value, measure)),
                            rows["value_upper"].map(lambda value: _amount(value, measure)))),
        hovertemplate=hover_template("%{y}", ("Valeur", f"%{{x:,.0f}}{NARROW_SPACE}{_unit(measure)}"),
                                     ("Ventes", "%{customdata[0]}"),
                                     ("Écart interquartile", "%{customdata[1]} – %{customdata[2]}")),
    ))
    subtitle = "Classement : la surface d’une carte ne dit rien du nombre de ventes"
    base_figure(figure, title, subtitle, value_axis="x", height=max(360, 18 * len(rows) + 150))
    figure.update_xaxes(title=_unit(measure))
    figure.update_yaxes(title=None, dtick=1, showgrid=False)
    return figure


def price_table(data: pd.DataFrame, kind: str, measure: str, year: str, level: str):
    rows = price_rows(data, kind, measure, year, level)
    if rows.empty:
        return html.P(EMPTY_MESSAGE)
    header = html.Tr([html.Th(text) for text in (LEVELS[level][:-1], MEASURES[measure], "Ventes", "1er quartile",
                                                 "3e quartile", "Remarque")])
    body = [
        html.Tr([
            html.Td(str(row["geography_name"])), html.Td(_amount(row["value"], measure)),
            html.Td(format_number(row["count"])), html.Td(_amount(row["value_lower"], measure)),
            html.Td(_amount(row["value_upper"], measure)), html.Td(_flag(row)),
        ])
        for _, row in rows.iterrows()
    ]
    uncovered = "Bas-Rhin, Haut-Rhin, Moselle, Mayotte" if level == "DEP" else "Grand Est, Mayotte"
    body.append(html.Tr([html.Td(uncovered), html.Td(UNCOVERED_TEXT, colSpan=5)]))
    return html.Div(html.Table([html.Thead(header), html.Tbody(body)], className="fdv-table"), className="fdv-table-scroll")


def price_headline(data: pd.DataFrame, kind: str, measure: str, year: str):
    row = france_price(data, kind, measure, year)
    if row is None:
        return panel(html.P(EMPTY_MESSAGE, style={"margin": 0}))
    mean = None
    if measure == "median":
        means = _rows(data, MEAN_INDICATORS[kind])
        means = means[means["period"].astype(str).eq(str(year)) & means["geography_id"].eq(FRANCE_DVF)]
        mean = None if means.empty or pd.isna(means.iloc[0]["value"]) else means.iloc[0]["value"]
    details = [f"{format_number(row['count'])} ventes",
               f"la moitié entre {_amount(row['value_lower'], measure)} et {_amount(row['value_upper'], measure)}"]
    if mean is not None:
        details.append(f"moyenne {_euros(mean)}")
    return panel([
        html.Div(f"France hors Alsace, Moselle et Mayotte · {KINDS[kind].lower()} · {year}", className="fdv-card-unit"),
        html.Div(_amount(row["value"], measure), className="fdv-headline-value"),
        html.Div(" · ".join(details), className="fdv-card-unit"),
    ])


def price_download_rows(data: pd.DataFrame, kind: str, measure: str, year: str) -> pd.DataFrame:
    """France, regions and departments for the selection, with counts and quartiles."""
    rows = _rows(data, PRICE_INDICATORS.get((kind, measure), ""))
    if rows.empty:
        return rows
    return rows[rows["period"].astype(str).eq(str(year))]


# --- Property tax ----------------------------------------------------------------------------

def _tax_series(data: pd.DataFrame, indicator_id: str, geography_id: str) -> pd.DataFrame:
    rows = _rows(data, indicator_id)
    if rows.empty:
        return rows
    rows = rows[rows["geography_id"].eq(geography_id)].copy()
    rows["_year"] = pd.to_numeric(rows["period"], errors="coerce")
    return rows.sort_values("_year")


def build_tax_figure(data: pd.DataFrame, geography_id: str):
    names = dict(tax_geographies(data))
    name = names.get(geography_id, "France")
    title = f"Taxe foncière sur le bâti pour un bien inchangé — {name}"
    owner = _tax_series(data, OWNER_INDEX, geography_id)
    if owner.empty:
        return empty_figure(title, EMPTY_MESSAGE)
    figure = go.Figure()
    add_line(figure, owner, name="Montant payé (revalorisation et taux)", unit="", digits=1, style=0, legend=True,
             value_name="Indice")
    add_line(figure, _tax_series(data, RATE_INDEX, geography_id), name="Taux votés seuls", unit="", digits=1, style=1,
             legend=True, value_name="Indice")
    if geography_id != TAX_FRANCE:
        add_line(figure, _tax_series(data, OWNER_INDEX, TAX_FRANCE), name="France, montant payé", unit="", digits=1,
                 style=3, legend=True, value_name="Indice", width=1.5)
    base_figure(figure, title, f"Indice base 100 en {BASE_YEAR}, TEOM exclue")
    year_axis(figure, owner["_year"])
    figure.update_yaxes(title="Indice")
    return figure


def tax_note(data: pd.DataFrame, geography_id: str):
    owner = _tax_series(data, OWNER_INDEX, geography_id)
    rates = _tax_series(data, RATE_INDEX, geography_id)
    coefficients = _rows(data, COEFFICIENT)
    if owner.empty or rates.empty or coefficients.empty:
        return html.P(EMPTY_MESSAGE)
    last = owner.iloc[-1]
    year = str(last["period"])
    used = coefficients[pd.to_numeric(coefficients["period"], errors="coerce").between(int(BASE_YEAR) + 1, int(year))]
    revaluation = float(used["value"].prod()) if not used.empty else 1.0
    same_year = rates[rates["period"].astype(str).eq(year)]
    if same_year.empty or len(used) != int(year) - int(BASE_YEAR):
        return html.P(EMPTY_MESSAGE)
    rate_factor = float(same_year.iloc[0]["value"]) / 100
    return html.P([
        f"De {BASE_YEAR} à {year}, pour un bien dont rien n’a changé, la taxe a été multipliée par ",
        html.Strong(format_number(last["value"] / 100, 3)), " : ",
        html.Strong(f"× {format_number(revaluation, 3)}"),
        " par la revalorisation nationale des valeurs locatives (fixée par la loi, d’après l’inflation), et ",
        html.Strong(f"× {format_number(rate_factor, 3)}"),
        " par les taux votés localement (commune, intercommunalité, syndicats, taxes spéciales).",
    ])


def build_rate_ranking(data: pd.DataFrame, year: str | None = None):
    rows = _rows(data, AVERAGE_RATE)
    title = "Taux moyen de taxe foncière par département"
    if rows.empty:
        return empty_figure(title, EMPTY_MESSAGE)
    year = year or str(max(rows["period"].astype(str)))
    rows = rows[rows["period"].astype(str).eq(year) & rows["geography_id"].astype(str).str.startswith("DEP-")]
    rows = rows.sort_values("value")
    figure = go.Figure(go.Bar(
        x=rows["value"], y=rows["geography_name"], orientation="h", marker={"color": COLORWAY[3]}, name="Taux moyen",
        hovertemplate=hover_template("%{y}", ("Taux moyen", f"%{{x:.1f}}{NARROW_SPACE}%")),
    ))
    base_figure(figure, f"{title}, {year}", "Produit de la taxe / base nette, toutes collectivités ; un taux "
                "s’applique à des valeurs locatives de 1970, pas au prix du bien", value_axis="x",
                height=18 * len(rows) + 150)
    figure.update_xaxes(title="%")
    figure.update_yaxes(title=None, dtick=1, showgrid=False)
    return figure


def tax_download_rows(data: pd.DataFrame) -> pd.DataFrame:
    if data.empty:
        return data
    return data[data["indicator_id"].isin({OWNER_INDEX, RATE_INDEX, AVERAGE_RATE, COEFFICIENT})]


# --- Price and tax ---------------------------------------------------------------------------

def _indexed(rows: pd.DataFrame) -> pd.DataFrame:
    rows = rows.copy()
    rows["_year"] = pd.to_numeric(rows["period"], errors="coerce")
    rows = rows.sort_values("_year")
    base = rows.loc[rows["period"].astype(str).eq(BASE_YEAR), "value"]
    if base.empty or pd.isna(base.iloc[0]) or not base.iloc[0]:
        return rows.iloc[0:0]
    rows["value"] = 100 * rows["value"] / float(base.iloc[0])
    return rows


def comparison_series(data: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Each series at base 100 in 2022, on the departments DVF covers."""
    series = {}
    for kind, label in KINDS.items():
        rows = _rows(data, PRICE_INDICATORS[kind, "median"])
        if not rows.empty:
            series[f"Prix médian des {label.lower()}"] = _indexed(rows[rows["geography_id"].eq(FRANCE_DVF)])
    owner = _rows(data, OWNER_INDEX)
    if not owner.empty:
        series["Taxe foncière, bien inchangé"] = _indexed(owner[owner["geography_id"].eq(FRANCE_DVF)])
    hicp = _rows(data, HICP_RATE)
    if not hicp.empty:
        hicp = hicp[hicp["geography_id"].eq("FR")].copy()
        hicp["_year"] = pd.to_numeric(hicp["period"], errors="coerce")
        hicp = hicp[(hicp["_year"] >= int(BASE_YEAR)) & hicp["value"].notna()].sort_values("_year")
        # Chain only consecutive years: a gap or a missing value would silently join two years.
        hicp = hicp[hicp["_year"].diff().fillna(1).eq(1).cummin()]
        if not hicp.empty and hicp["_year"].iloc[0] == int(BASE_YEAR):
            factors = (1 + hicp["value"] / 100).tolist()
            levels, level = [], 100.0
            for index, factor in enumerate(factors):
                level = 100.0 if index == 0 else level * factor
                levels.append(level)
            series["Prix à la consommation (IPCH)"] = hicp.assign(value=levels)
    return {name: rows for name, rows in series.items() if not rows.empty}


def build_comparison_figure(data: pd.DataFrame):
    title = "Prix de vente, taxe foncière et inflation"
    series = comparison_series(data)
    if len(series) < 2:
        return empty_figure(title, EMPTY_MESSAGE)
    figure = go.Figure()
    years = []
    for style, (name, rows) in enumerate(series.items()):
        add_line(figure, rows, name=name, unit="", digits=1, style=style, legend=True, value_name="Indice",
                 width=1.5 if "IPCH" in name else 2.5, dash="dot" if "IPCH" in name else None)
        years.extend(rows["_year"])
    base_figure(figure, title, f"Indices base 100 en {BASE_YEAR} · France hors Alsace, Moselle et Mayotte "
                "(IPCH : France entière, moyenne annuelle)")
    year_axis(figure, years)
    figure.update_yaxes(title="Indice")
    return figure


def comparison_download_rows(data: pd.DataFrame) -> pd.DataFrame:
    frames = [rows.assign(series=name)[["series", "period", "value"]] for name, rows in comparison_series(data).items()]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["series", "period", "value"])


# --- Layouts ---------------------------------------------------------------------------------

def _intro(heading: str, text, colors: dict[str, str], see_also=None):
    children = [html.H2(heading, style={"marginTop": 0}),
                html.P(text, style={"color": colors["muted"], "maxWidth": "960px", "lineHeight": "1.55"})]
    if see_also:
        children.append(html.P(see_also, className="fdv-see-also", style={"marginBottom": 0}))
    return panel(children)


def _source(lines, link: tuple[str, str]):
    label, href = link
    return html.Div([*(html.P(line) for line in lines),
                     html.P(html.A(f"{label} ↗", href=href, target="_blank", rel="noreferrer")),
                     html.P(html.A("Méthode : PRD et décisions du projet ↗", href=METHOD_LINK, target="_blank",
                                   rel="noreferrer"))])


def price_layout(data: pd.DataFrame, colors: dict[str, str], see_also=None):
    years = price_years(data)
    year = years[-1] if years else ""
    return html.Div([
        _intro("Prix de vente des logements", (
            "Prix médian des ventes d’une seule maison ou d’un seul appartement, terrain et dépendances compris, "
            "d’après les actes notariés transmis à la DGFiP. Une médiane n’est pas le prix d’un bien type : elle "
            "suit aussi ce qui se vend chaque année. Maisons et appartements ne sont jamais mélangés."), colors, see_also),
        panel(control_grid(
            control("Type de bien", dcc.RadioItems(id="housing-kind", options=[{"label": label, "value": kind} for kind, label in KINDS.items()], value="house")),
            control("Mesure", dcc.RadioItems(id="housing-measure", options=[{"label": label, "value": measure} for measure, label in MEASURES.items()], value="median")),
            control("Année", dcc.Dropdown(id="housing-year", options=[{"label": value, "value": value} for value in years], value=year, clearable=False)),
            control("Classement", dcc.RadioItems(id="housing-level", options=[{"label": label, "value": level} for level, label in LEVELS.items()], value="DEP")),
        ), marginTop="16px"),
        html.Div(price_headline(data, "house", "median", year), id="housing-headline", style={"marginTop": "16px"}),
        html.Div([
            html.Div(panel(graph("housing-map", build_price_map(data, "house", "median", year))), className="fdv-housing-map"),
            # The ranking scrolls beside the map on wide screens: focusable so the keyboard can scroll it.
            html.Div(panel(graph("housing-ranking")), className="fdv-housing-side", tabIndex="0",
                     role="region", **{"aria-label": "Classement, défilant"}),
        ], className="fdv-housing-grid"),
        panel(html.Div(id="housing-table"), marginTop="16px"),
        source_panel(
            _source([
                "Ventes retenues : nature « Vente », un seul bien du type, sans autre local bâti, valeur supérieure à 1 000 €. "
                "Une valeur n’est publiée qu’à partir de 30 ventes ; sous 100 ventes, elle est signalée.",
                "Alsace-Moselle (Livre foncier) et Mayotte ne sont pas dans DVF : ces départements n’ont pas de prix, et le "
                "Grand Est n’a pas de valeur régionale. Les départements d’outre-mer figurent dans le classement et le tableau.",
                f"Carte : {BOUNDARIES_ATTRIBUTION}.",
            ], DVF_SOURCE),
            ("Télécharger les données (CSV)", "housing-download-button", "housing-download"),
        ),
    ])


def tax_layout(data: pd.DataFrame, colors: dict[str, str]):
    options = [{"label": label, "value": value} for value, label in tax_geographies(data)]
    return html.Div([
        _intro("Taxe foncière des propriétaires", (
            "Combien paie de plus, chaque année, le propriétaire d’un bien qui n’a pas changé ? L’indice multiplie la "
            "revalorisation nationale des valeurs locatives par l’évolution des taux votés, communes pondérées par "
            "leur base de 2022. La taxe d’enlèvement des ordures ménagères n’est pas comprise."), colors),
        panel(control_grid(control("Territoire", dcc.Dropdown(id="housing-tax-geography", options=options, value=TAX_FRANCE, clearable=False))),
              marginTop="16px"),
        panel([graph("housing-tax-chart", build_tax_figure(data, TAX_FRANCE)),
               html.Div(tax_note(data, TAX_FRANCE), id="housing-tax-note")], marginTop="16px"),
        panel(graph("housing-rate-chart", build_rate_ranking(data)), marginTop="16px"),
        source_panel(
            _source([
                "Indice : coefficient de revalorisation cumulé × taux total voté (commune, syndicats, EPCI, taxes spéciales, "
                "GEMAPI), pondéré par la base nette 2022 des communes présentes chaque année.",
                "Le coefficient est recalculé depuis l’IPCH de novembre (article 1518 bis du CGI) et vérifié contre les "
                "valeurs publiées. Le taux moyen rapporte le produit de la taxe à la base nette, sans lien avec le prix du bien.",
            ], REI_SOURCE),
            ("Télécharger les données (CSV)", "housing-tax-download-button", "housing-tax-download"),
        ),
    ])


def comparison_layout(data: pd.DataFrame, colors: dict[str, str]):
    return html.Div([
        _intro("Prix et taxe foncière depuis 2022", (
            "Les séries partent de 100 en 2022, sur les mêmes départements, avec l’inflation pour repère. "
            "Une évolution commune ne prouve pas que l’une cause l’autre : la taxe dépend de valeurs locatives "
            "fixées en 1970, pas du prix de marché."), colors),
        panel(graph("housing-compare-chart", build_comparison_figure(data)), marginTop="16px"),
        source_panel(
            _source(["Prix : médianes DVF. Taxe : indice pour un bien inchangé. IPCH : Eurostat, moyenne annuelle."], DVF_SOURCE),
            ("Télécharger les données (CSV)", "housing-compare-download-button", "housing-compare-download"),
        ),
    ])
