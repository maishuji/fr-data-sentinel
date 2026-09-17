# Dependency security policy

GitHub Actions exports the locked dependencies from `uv.lock` and runs
`pip-audit` on pull requests, pushes to `main`, and weekly. A known
vulnerability fails the workflow by default.

If an upgrade cannot be made immediately, record a temporary exception in the
pull request and in this file with:

- the affected package and vulnerability identifier;
- the reason an upgrade or workaround is not currently safe;
- the mitigation or exposure assessment;
- an owner and an expiry date no more than 30 days away.

Exceptions expire automatically. The dependency must be upgraded, removed, or
the exception renewed with a new review before that date. Do not suppress the
entire audit or commit credentials to justify an exception.
