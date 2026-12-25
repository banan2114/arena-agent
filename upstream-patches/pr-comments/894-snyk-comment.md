## Snyk checks on this PR

The Snyk checks are red, but **not because of this change**.

### `security/snyk`

Reports **9 known CVEs** in `requirements-security.lock`:

| Package | Version in lock | Fixed in | Pulled in by |
|---|---|---|---|
| mcp | 1.29.0 | 1.30.0 / 2.2.0 | semgrep |
| opentelemetry-api | 1.37.0 | 1.45.1 / 1.45.2 | semgrep |
| wcmatch | 8.5.2 | 11.2 / 13.0.0 | semgrep |

These come from the CI-only security scanner `semgrep 1.186.0`, which pins them. This PR does not touch these dependencies.

### `code/snyk`

Reports **"Code test limit reached"**. This looks like a plan/quota limit rather than a code finding.
