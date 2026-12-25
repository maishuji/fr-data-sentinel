# Department boundaries: licence and attribution

`departements-1000m-2026.geojson` is « Contours administratifs » 2026,
departments at 1000 m generalization, published by Etalab from IGN ADMIN
EXPRESS: <https://www.data.gouv.fr/fr/datasets/contours-administratifs/>.

- **Licence:** [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
  It is not covered by the repository's MIT License.
- **Attribution:** Contours administratifs 2026 (Etalab, d'après IGN ADMIN
  EXPRESS), ODbL. The dashboard shows it on the map itself, so it stays on
  a downloaded image, and in the source panel.
- **Source file:** downloaded on 2026-12-21 from
  `https://contours-administratifs.s3.rbx.io.cloud.ovh.net/2026/geojson/departements-1000m.geojson`,
  SHA-256 `2a766d5c163988e7851447406eda266dd9edbc58754199b3dffc62832eba3b19`,
  unchanged (the Bronze copy has the same checksum).
- **Derived data:** at runtime the app keeps metropolitan departments and
  rounds coordinates to 0.01°. This derived database is sent to browsers
  inside the map figure and stays under the ODbL.

Decision: housing PRD, owner decision 1, and ADR 0006.
