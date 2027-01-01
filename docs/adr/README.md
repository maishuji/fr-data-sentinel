# Architecture decision records

Each record states one decision, its context and its consequences.
Status values: **Proposed** (under review), **Accepted**, **Superseded by NNNN**.
A record marked *retroactive* documents a decision the code already follows.

| ADR | Title | Status |
|---|---|---|
| [0001](0001-layered-pipeline-with-provenance.md) | Layered pipeline with checked provenance (retroactive) | Accepted |
| [0002](0002-dvf-dgfip-as-price-source.md) | DGFiP DVF files as the price source, archived at every release | Accepted |
| [0003](0003-sale-scope-and-aggregation.md) | Sale scope, mutation key and aggregation | Accepted |
| [0004](0004-owner-tax-burden-index.md) | Owner tax burden as a constant-base index | Accepted |
| [0005](0005-distinct-housing-page.md) | A distinct "Logement" page | Accepted |
| [0006](0006-department-map-and-privacy.md) | Department map and privacy limits | Accepted |
| [0007](0007-revaluation-coefficient-from-hicp.md) | Revaluation coefficient computed from HICP | Accepted |
| [0008](0008-compose-service-on-the-pi.md) | Deploy as a Compose service on the Pi, not on K3s | Accepted |
| [0009](0009-production-container.md) | Production container: gunicorn and a hardened runtime | Accepted |
| [0010](0010-gold-data-releases.md) | Gold data shipped as versioned releases | Accepted |
| [0011](0011-image-delivery.md) | Image delivery to the Pi | Accepted |
| [0012](0012-public-access-through-cloudflare-tunnel.md) | Public access through a Cloudflare Tunnel | Accepted |
| [0013](0013-sector-sections-in-economy-page.md) | Sector sections in the "Économie" page | Proposed |
| [0014](0014-value-added-from-eurostat-national-accounts.md) | Value added by industry from Eurostat national accounts | Proposed |
| [0015](0015-monthly-output-index-as-fresh-signal.md) | Monthly output index as the recent signal | Proposed |
| [0016](0016-origin-of-cars-sold.md) | Origin of cars sold in France deferred | Proposed |
