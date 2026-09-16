# Contribution guidelines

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
