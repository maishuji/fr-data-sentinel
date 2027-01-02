"""Method, provenance and demo notes."""

from __future__ import annotations

import pandas as pd
from dash import html

from .components import panel
from .figures import COLORS, french_date, french_dates, french_text
from .international import INTERNATIONAL_INDICATORS

REPOSITORY_URL = "https://github.com/maishuji/fr-data-sentinel"
# Publisher by prefix of the source identifier, longest prefix first.
PUBLISHERS = (
    ("taiwan_hpa", "Health Promotion Administration, Taiwan (ROC)"),
    ("taiwan_dgbas", "DGBAS, Taiwan (ROC)"),
    ("taiwan_moe", "Ministère de l’Éducation, Taiwan (ROC)"),
    ("taiwan_moi", "Ministère de l’Intérieur, Taiwan (ROC)"),
    ("world_bank", "Banque mondiale"),
    ("eurostat", "Eurostat"),
    ("interior", "Ministère de l’Intérieur"),
    ("ilostat", "Organisation internationale du travail"),
    ("unesco", "Institut de statistique de l’UNESCO"),
    ("ssmsi", "SSMSI, ministère de l’Intérieur"),
    ("drees", "Drees"),
    ("dgfip", "DGFiP"),
    ("insee", "Insee"),
    ("oecd", "OCDE"),
    ("imf", "Fonds monétaire international"),
    ("who", "Organisation mondiale de la santé"),
)
READING_RULES = (
    ("Rupture de série", "La source a changé de méthode, de champ ou de définition. La ligne s’interrompt et un trait vertical marque l’année. Les niveaux de part et d’autre ne se comparent pas directement."),
    ("Année manquante", "Aucune valeur n’est publiée ou retenue. Elle reste absente : rien n’est interpolé."),
    ("Valeur provisoire ou estimée", "La source peut encore la réviser. Le statut figure au survol, sur les cartes et dans le fichier CSV."),
    ("Comparaison", "Deux séries qui évoluent ensemble ne démontrent pas un lien de cause à effet. Les comparaisons entre pays ne sont pas entièrement harmonisées."),
    ("Sécurité", "Les faits enregistrés ne sont pas tous les faits commis, et une personne mise en cause n’est pas une personne condamnée."),
)


def _publisher(source_id: str) -> str:
    return next((name for prefix, name in PUBLISHERS if source_id.startswith(prefix)), source_id)


def provenance_rows(data: pd.DataFrame, indicators: dict) -> pd.DataFrame:
    """List each source of the loaded dataset with its latest release and retrieval."""
    if data.empty:
        return pd.DataFrame(columns=["publisher", "content", "release", "retrieved_at"])
    records = []
    for source_id, rows in data.groupby("source_id"):
        latest = rows.sort_values("retrieved_at").iloc[-1]
        labels = [(indicators.get(key) or INTERNATIONAL_INDICATORS.get(key) or {"label": key})["label"] for key in rows["indicator_id"].unique()]
        records.append({
            "publisher": _publisher(source_id),
            "content": " ; ".join(labels),
            "release": latest["source_release"],
            "retrieved_at": latest["retrieved_at"],
        })
    return pd.DataFrame(records).sort_values(["publisher", "content"])


def _provenance_table(data: pd.DataFrame, indicators: dict):
    header = html.Thead(html.Tr([html.Th(label, scope="col") for label in ("Producteur", "Indicateurs", "Version de la source", "Téléchargée le")]))
    body = html.Tbody([
        html.Tr([
            html.Td(row.publisher), html.Td(french_text(row.content)),
            html.Td(french_text(french_dates(row.release))), html.Td(french_date(row.retrieved_at), style={"whiteSpace": "nowrap"}),
        ])
        for row in provenance_rows(data, indicators).itertuples()
    ])
    return html.Div(
        html.Table([header, body], className="fdv-table"), className="fdv-scroll",
        role="region", tabIndex=0, **{"aria-label": "Sources des données chargées"},
    )


def methods_layout(data: pd.DataFrame, indicators: dict, metadata: dict[str, str]) -> html.Div:
    """Explain where the figures come from and how to read them."""
    text = {"maxWidth": "920px", "lineHeight": "1.6"}
    children = [
        panel([
            html.H2("Méthode et provenance", style={"marginTop": 0}),
            html.P(
                "Chaque fichier source est archivé tel que publié, avec son adresse, sa date de téléchargement et son empreinte SHA-256. "
                "Les observations sont ensuite mises au même format et contrôlées : doublons, unités, plages de valeurs et règles propres à chaque source. "
                "Si un contrôle échoue, la table précédente est conservée.",
                style=text,
            ),
            html.P(
                "Les valeurs publiées ne sont pas modifiées. Les quelques calculs du projet, comme le taux d’homicide ou la part de la population couverte par le RSA, "
                "sont signalés dans la note de source avec leur numérateur et leur dénominateur.",
                style=text,
            ),
            html.P([
                "Version des données : ", html.Code(metadata["dataset_version"]), ". ",
                html.A("Code, audits des sources et catalogue des indicateurs ↗", href=REPOSITORY_URL, target="_blank", rel="noreferrer"),
                " (documentation en partie en anglais).",
            ], style={**text, "marginBottom": 0}),
        ]),
    ]
    if "demo_parent_version" in metadata:
        children.append(panel(
            [
                html.H3("À propos de cette démonstration", style={"marginTop": 0}),
                html.P(
                    "Cette version affiche un extrait de valeurs réelles, copiées sans modification. Rien n’est simulé. "
                    "Les sources dont les conditions de réutilisation sont restrictives ou incertaines en sont absentes : FMI, OCDE (PISA), UNESCO, "
                    "deux séries de l’OMS et plusieurs séries taïwanaises. Les faits enregistrés ne couvrent que la France et deux régions, "
                    "les comparaisons internationales commencent en 2018 et l’enquête Camme en janvier 2020. "
                    "Les séries par secteur gardent 1995 et les années depuis 2015, l’indice automobile commence en janvier 2023.",
                    style={**text, "marginBottom": 0},
                ),
            ],
            marginTop="16px", borderLeft=f"4px solid {COLORS['gold']}",
        ))
    children += [
        panel(
            [
                html.H3("Comment lire les graphiques", style={"marginTop": 0}),
                html.Dl([item for term, meaning in READING_RULES for item in (html.Dt(term), html.Dd(french_text(meaning)))], className="fdv-rules"),
            ],
            marginTop="16px",
        ),
        panel(
            [
                html.H3("Sources des données chargées", style={"marginTop": 0}),
                html.P(
                    "La rubrique Religion et l’inventaire de disponibilité utilisent des extraits cités et versionnés dans le code ; ils ne figurent pas dans ce tableau.",
                    style={"color": COLORS["muted"]},
                ),
                html.Details([
                    html.Summary(f"Afficher les {len(provenance_rows(data, indicators))} sources, leurs indicateurs et leurs dates", className="fdv-summary"),
                    _provenance_table(data, indicators),
                ]),
            ],
            marginTop="16px",
        ),
    ]
    return html.Div(children)
