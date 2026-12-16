"""Dash building blocks shared by every dashboard page."""

from __future__ import annotations

from dash import dcc, html

from .figures import COLORS, GRAPH_CONFIG, figure_summary

CARD_STYLE = {
    "background": COLORS["white"],
    "border": f"1px solid {COLORS['line']}",
    "borderRadius": "12px",
    "padding": "20px",
    "boxShadow": "0 2px 8px rgba(22, 45, 64, .04)",
}
EMPTY_MESSAGE = "Ces données ne sont pas encore disponibles dans cette version du tableau de bord."


def panel(children, **style):
    """Return a white card; keyword arguments override its style."""
    return html.Div(children, className="fdv-panel", style={**CARD_STYLE, **style})


def graph(graph_id: str, figure=None):
    """Return a graph with the shared mode bar, a loading indicator and a text summary.

    The summary of a chart filled by a callback comes from ``figures.described``.
    """
    options = {} if figure is None else {"figure": figure}
    return html.Figure(
        [
            dcc.Loading(
                dcc.Graph(id=graph_id, config=GRAPH_CONFIG, **options),
                color=COLORS["blue"],
                delay_show=300,
                overlay_style={"visibility": "visible", "opacity": 0.5},
            ),
            html.Figcaption(
                "" if figure is None else figure_summary(figure),
                id=f"{graph_id}-summary", className="fdv-sr-only",
            ),
        ],
        className="fdv-figure",
    )


def control(label: str, component):
    """Label a control. assets/interface.js ties the label to the inner input of a dropdown."""
    radio = isinstance(component, dcc.RadioItems)
    label_id = f"{component.id}-label"
    tag = html.Label if isinstance(component, dcc.Dropdown) else html.Div
    if radio:
        component.className = "fdv-radios"
    return html.Div(
        [tag(label, id=label_id, className="fdv-label"), component],
        role="radiogroup" if radio else "group",
        className="fdv-control",
        **{"aria-labelledby": label_id},
    )


def control_grid(*controls, width: int = 220):
    """Lay controls out on as many columns as the screen allows."""
    return html.Div(
        list(controls), className="fdv-controls",
        style={"gridTemplateColumns": f"repeat(auto-fit, minmax(min({width}px, 100%), 1fr))"},
    )


def download_button(label: str, button_id: str, download_id: str):
    """Return a secondary CSV button with its download target."""
    return html.Span([
        html.Button(label, id=button_id, n_clicks=0, className="fdv-button"),
        dcc.Download(id=download_id),
    ])


def source_panel(note, *downloads):
    """Group the source note and the CSV downloads at the end of a section."""
    return html.Section(
        [
            html.H3("Source et données", className="fdv-source-title"),
            note,
            html.Div([download_button(*download) for download in downloads], className="fdv-actions"),
        ],
        className="fdv-panel fdv-source",
        style={**CARD_STYLE, "marginTop": "16px"},
    )


def empty_state(topic: str):
    """Tell visitors that a topic has no data without exposing operator commands."""
    return panel(
        [html.H3(f"Données {topic} indisponibles", style={"marginTop": 0}), html.P(EMPTY_MESSAGE, style={"marginBottom": 0})],
        borderLeft=f"4px solid {COLORS['gold']}",
        marginBottom="16px",
    )
