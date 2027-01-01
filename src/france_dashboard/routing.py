"""Shareable addresses: pages, sections and main indicators of the dashboard."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from urllib.parse import parse_qs, urlencode

QUERY_KEY = "indicateur"
SITE_TITLE = "La France en données"


@dataclass(frozen=True)
class Section:
    """One labelled sub-section. ``block`` lets several sections share controls."""

    slug: str
    label: str
    control: str | None = None
    block: str = ""

    @property
    def block_slug(self) -> str:
        """Return the layout block that this section shows."""
        return self.block or self.slug


@dataclass(frozen=True)
class Page:
    """One entry of the main navigation, with at least one section."""

    slug: str
    label: str
    sections: tuple[Section, ...] = field(default_factory=tuple)

    @property
    def blocks(self) -> tuple[str, ...]:
        """Return the distinct layout blocks in display order."""
        return tuple(dict.fromkeys(section.block_slug for section in self.sections))


PAGES = (
    Page("accueil", "Accueil", (Section("accueil", "Accueil"),)),
    Page("economie", "Économie", (
        Section("indicateurs", "Indicateurs", "economy-indicator"),
        Section("secteurs", "Secteurs d’activité", "sector-code"),
        Section("automobile", "Industrie automobile", "car-comparison"),
    )),
    Page("niveau-de-vie", "Niveau de vie", (
        Section("territoires", "Revenus et pauvreté par territoire", "filosofi-indicator"),
        Section("pauvrete", "Évolution de la pauvreté"),
        Section("logement", "Coût du logement"),
        Section("aides-sociales", "Aides sociales (RSA)", "rsa-profile-dimension"),
    )),
    Page("logement", "Logement", (
        Section("prix", "Prix de vente", "housing-kind"),
        Section("taxe-fonciere", "Taxe foncière", "housing-tax-geography"),
        Section("prix-et-taxe", "Prix et taxe"),
    )),
    Page("societe", "Société", (
        Section("esperance-de-vie", "Espérance de vie"),
        Section("education", "Niveau d’études", "attainment-indicator"),
    )),
    Page("population", "Population", (
        Section("immigration", "Population et immigration", "migration-indicator"),
        Section("enfants-scolarises", "Nationalité des enfants scolarisés", "education-age-group"),
    )),
    Page("securite", "Sécurité", (
        Section("faits-enregistres", "Faits enregistrés", "crime-category"),
        Section("nationalite", "Victimes et mis en cause par nationalité", "crime-nationality-category"),
    )),
    Page("opinions", "Opinions", (Section("enquetes", "Enquêtes", "survey-indicator"),)),
    Page("international", "International et comparaisons", (
        Section("economie", "Pays : économie, travail, éducation", "international-indicator", "pays"),
        Section("demographie", "Pays : démographie", "international-indicator", "pays"),
        Section("addictions", "Pays : addictions", "international-indicator", "pays"),
        Section("religion", "Religion"),
        Section("series-francaises", "Deux séries françaises", "comparison-series-a"),
    )),
    Page("sources", "Sources et méthodes", (
        Section("methode", "Méthode et provenance"),
        Section("disponibilite", "Disponibilité des données", "availability-area"),
    )),
)
PAGE_BY_SLUG = {page.slug: page for page in PAGES}
HOME = PAGES[0]
INTERNATIONAL_FAMILIES = {"economie": "existing", "demographie": "demography", "addictions": "addiction"}
CONTROLS = tuple(dict.fromkeys(
    section.control for page in PAGES for section in page.sections if section.control
))
BLOCKS = tuple((page.slug, block) for page in PAGES for block in page.blocks)

# Values offered by each section's main control, and its default.
Choices = dict[tuple[str, str], tuple[tuple[str, ...], str]]


@dataclass(frozen=True)
class Route:
    """A resolved address. ``known`` is false when part of it was replaced by a default."""

    page: Page
    section: Section
    value: str | None = None
    known: bool = True

    @property
    def title(self) -> str:
        """Return the document title, from the most specific part to the site name."""
        parts = [self.page.label, SITE_TITLE]
        if self.section != self.page.sections[0]:
            parts.insert(0, self.section.label)
        return " — ".join(parts) if self.page != HOME else SITE_TITLE


def slugify(value: str) -> str:
    """Turn a control value such as « Vols avec armes » into an address fragment."""
    ascii_text = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9_]+", "-", ascii_text.lower()).strip("-")


def page_path(page: str, section: str | None = None) -> str:
    """Return the shortest address of a section, without the deployment prefix."""
    target = PAGE_BY_SLUG[page]
    if target == HOME:
        return "/"
    if section is None or section == target.sections[0].slug:
        return f"/{page}"
    return f"/{page}/{section}"


def query_string(route: Route, value: str | None, choices: Choices) -> str:
    """Return the query naming a main indicator; the default needs none."""
    values, default = choices.get((route.page.slug, route.section.slug), ((), ""))
    if value not in values or value == default:
        return ""
    return "?" + urlencode({QUERY_KEY: slugify(value)})


def resolve(path: str | None, search: str | None, choices: Choices) -> Route:
    """Map an address to a page, section and indicator; anything unknown gets a default."""
    parts = [part for part in str(path or "").split("/") if part]
    page = PAGE_BY_SLUG.get(parts[0]) if parts else HOME
    if page is None:
        return Route(HOME, HOME.sections[0], known=False)
    section = next((item for item in page.sections if item.slug == parts[1]), None) if len(parts) > 1 else page.sections[0]
    known = section is not None and len(parts) <= 2
    section = section or page.sections[0]
    values, default = choices.get((page.slug, section.slug), ((), None))
    requested = parse_qs(str(search or "").lstrip("?")[:500]).get(QUERY_KEY, [])
    value = default
    if requested:
        value = {slugify(item): item for item in values}.get(requested[0])
        known = known and value is not None
        value = value or default
    return Route(page, section, value, known)
