"""Dash building blocks shared by every dashboard page."""

from __future__ import annotations

from dash import dcc, html

from .figures import COLORS, GRAPH_CONFIG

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
    """Return a graph with the shared mode bar and a loading indicator."""
    options = {} if figure is None else {"figure": figure}
    return dcc.Loading(
        dcc.Graph(id=graph_id, config=GRAPH_CONFIG, **options),
        color=COLORS["blue"],
        delay_show=300,
        overlay_style={"visibility": "visible", "opacity": 0.5},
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
