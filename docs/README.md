# Documentation

Start with the [project README](../README.md) to run the demo. This page lists
every documentation page and says which page to update when the code changes.
Pages marked (French) are written in French, like the dashboard.

## Reading paths

- **Understand the system:** [Architecture](architecture.md), then the
  [architecture decision records](adr/README.md).
- **Run or deploy it:** [Running and refreshing the dashboard](operations.md),
  [dependency security](dependency-security.md), [K3s](../deploy/k3s/README.md),
  [Airflow](../dags/README.md), [demo sample](../demo/README.md).
- **Check a figure:** [Indicator catalogue](indicator-catalog.md),
  [data coverage](data-coverage.md), then the source audit of its domain.

## Pages

### Design

| Page | Content |
| --- | --- |
| [Architecture](architecture.md) | Context and container views, page view, data build and data release |
| [Architecture decision records](adr/README.md) | One decision per record, with its status |
| [Housing PRD](prd/housing.md) | Requirements and milestones of the Logement page |
| [Economy by sector PRD](prd/economy-sectors.md) | Requirements and milestones of the sector and car industry sections |
| [Deployment PRD](prd/deployment.md) | Requirements of the Raspberry Pi deployment |
| [Research roadmap](research-roadmap.md) | Candidate extensions, not yet approved for publication |

### Data

| Page | Content |
| --- | --- |
| [Indicator catalogue](indicator-catalog.md) | Definition, source series and scope of each indicator |
| [Data coverage](data-coverage.md) | What each domain covers, and its caveats |
| [Data availability catalogue](data-availability.md) | Comparable data by country (French) |
| [Availability audit: Taiwan, Japan, South Korea, China](audit-disponibilité.md) | Documentary audit behind the catalogue (French) |

### Source audits

| Page | Domain |
| --- | --- |
| [Demography](demography-sources.md) | Births, deaths and natural change (French) |
| [Addictions](addiction-sources.md) | Tobacco, alcohol and drug indicators |
| [Surveys](surveys.md) | Insee Camme and DREES barometer (French) |
| [Social assistance](social-assistance.md) | RSA indicators and limits (French) |
| [Pupil nationality](primary-pupil-nationality.md) | Enrolled children by nationality (French) |
| [Filosofi](filosofi-source-audit.md) | Territorial living standards |
| [Religion](religion-source-audit.md) and [its source matrix](religion-source-matrix.md) | Published religion figures |
| [Housing](housing-source-audit.md) | DVF prices, REI property tax, boundaries (French) |

### Operations

| Page | Content |
| --- | --- |
| [Running and refreshing the dashboard](operations.md) | Commands, variables, refreshes, Compose, public deployment |
| [Dependency security](dependency-security.md) | Audit policy for the locked dependencies |

## Keeping the documentation current

These rules apply to people and to coding agents. They keep the pages short
enough to check and stop them from drifting away from the code.

### Where the facts live

The code is the source of truth. A page explains a fact and links to its
source; it does not keep a second copy that has to be maintained.

| Fact | Source of truth |
| --- | --- |
| Tabs, sections and addresses | `src/france_dashboard/routing.py` |
| Indicators: label, unit, scope, calculation, limits | `src/france_dashboard/catalog.py` |
| Sources: URL, licence, retrieval | `src/france_dashboard/sources.py` |
| Commands | `Makefile` |
| Runtime settings | `gunicorn.conf.py` and the variables table in [operations](operations.md) |
| Decisions and why | [ADRs](adr/README.md); a record is superseded, not rewritten |

### What to update with a change

| When you change | Update |
| --- | --- |
| A tab or section | The Coverage table in the [README](../README.md#coverage) |
| An indicator | [Indicator catalogue](indicator-catalog.md) and [data coverage](data-coverage.md) |
| A source or its licence | The source audit of its domain, [data coverage](data-coverage.md), and [demo/README.md](../demo/README.md) if the demo uses it |
| Tests, lint or CI | Development / Testing in the [README](../README.md#development--testing) |
| A command or variable | [Operations](operations.md) and, for the main path, the [README](../README.md) |
| A component, store or flow | [Architecture](architecture.md) and its diagrams |
| A decision | A new ADR, or an implementation note in the existing one |
| A new page | This index |

### Writing rules

- Write what is implemented. Mark proposed work as proposed, and give a date
  to any measured result, such as "checked on 2026-12-26".
- Do not copy counts that the code can change (number of tabs, cards or
  indicators); name the thing or link to its source instead.
- Use relative links. `tests/test_docs_links.py` checks every link in every
  page, and that this index, the ADR index and the README Coverage table are
  complete.
- Diagrams are Mermaid: `flowchart TB` for structure, `sequenceDiagram` for
  flows, short labels, details in a table under the diagram, no styling.
  Check them in GitHub's renderer before merging.
- One page per purpose. Move details out of the README into the page of its
  domain, and link to it.
