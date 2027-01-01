# Eurostat sector fixtures

Eurostat API responses frozen on 2027-01-01 (updates of 2 to 23 December 2026),
one file per source of `SECTOR_EUROSTAT_SERIES` in `src/france_dashboard/sources.py`.
The tests rebuild the figures quoted in
[ADR 0014](../../../docs/adr/0014-value-added-from-eurostat-national-accounts.md) and
[ADR 0015](../../../docs/adr/0015-monthly-output-index-as-fresh-signal.md) from them.

Source: Eurostat (`nama_10_a10`, `nama_10_a64`, `nama_10_a64_e`, `sts_inpr_m`),
reused under the [Eurostat copyright notice](https://ec.europa.eu/eurostat/help/copyright-notice).
