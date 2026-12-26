# Contribution guidelines

## Working in this repository

- **Commands:** `make demo` (no download), `make test` (offline), `make lint` (Pylint; any message fails). Run both checks before a pull request.
- **Where things live:** [docs/architecture.md](docs/architecture.md) for the components and flows; [docs/README.md](docs/README.md) for every page, the source of truth of each fact, and which page to update with a change.
- **Data:** raw source files stay in the git-ignored `data/`. Only aggregates reach Gold or `demo/`; raw DVF never does.
- **Documentation:** update it in the same pull request as the code, following [Keeping the documentation current](docs/README.md#keeping-the-documentation-current). Design work starts with a PRD and ADRs in `docs/prd/` and `docs/adr/`.

## Vocabulary and meaning

- Use ordinary vocabulary consistently. Do not alter, narrow, broaden, or obscure a word's meaning to advance a political framing; explain specialized definitions where needed.
- A country is a territory inhabited by a population and organized under its own political institutions. This is a general definition, not a project-specific redefinition.
- If a source uses a different technical or political classification, attribute that wording to the source and keep it distinct from the ordinary meaning and the project's geographic labels.

## Taiwan terminology

- Apply the country definition consistently and refer to Taiwan as a country, using `Pays étudié` for its chart geography label.
- Do not state or imply that Taiwan is part of China, or that China has sovereignty or legitimacy over Taiwan. Do not debate or add political caveats to this terminology.

## Evidence, bias, and political framing

- Apply the same evidentiary standard to claims from every political movement, government, and institution, regardless of ideology or alignment.
- Distinguish independently verifiable facts, claims made by a source, project terminology, inference, and uncertainty. Attribute source-specific framing rather than adopting it as fact.
- Prefer primary evidence and seek independent corroboration for consequential or contested claims where feasible. Check dates, context, omissions, loaded wording, unsupported causal claims, and false equivalence; do not create false balance between claims with materially different evidence.
- If a claim cannot be verified from available evidence, say so and identify the limitation instead of repeating it as established fact.
- Do not claim perfect neutrality or immunity to propaganda. Reassess reasoning against evidence and disclose uncertainty. These standards supplement, and do not override, the project’s explicit Taiwan terminology above.

## Branch names

- Use the format `<type>/<short-kebab-case-description>`.
- Use a matching Conventional Commit type where practical: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `build`, `ci`, `perf`, or `revert`.
- If the project adopts issue IDs, put the ID before the description: `<type>/<issue-id>-<short-kebab-case-description>`.
- Use lowercase letters and hyphens in descriptions. Keep names specific and concise; do not include spaces, dates, or personal names.

Examples:

```text
feat/add-migration-overview
fix/parse-french-csv-encoding
docs/42-document-data-sources
```

## Commit messages

Follow the [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) message format:

```text
<type>[optional scope][!]: <description>
```

- Use a lowercase type. Common types for this project include `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `build`, `ci`, `perf`, and `revert`.
- Use an optional scope to identify the affected area, such as `app`, `data`, `migration`, `crime`, or `economy`.
- Write a concise description of the change after the colon. Keep each commit focused on one logical change.
- Add an optional body after a blank line when context is useful.
- Mark a breaking change with `!` before the colon, and explain the change in the body or with a `BREAKING CHANGE:` footer.
- Use footers for issue references or other metadata when relevant.

Examples:

```text
feat(migration): add residence permit trends
fix(data): handle semicolon-delimited CSV files
docs: document branch and commit conventions
feat(app)!: replace the single-page layout
```

Before committing, review the staged diff and confirm it contains only the intended changes.
