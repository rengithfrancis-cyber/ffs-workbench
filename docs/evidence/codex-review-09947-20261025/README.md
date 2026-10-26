# Independent review evidence — 0.99.47

Frozen source `89dfac6`; `57c0b71` changes only the review request. Working archive: `.work/codex-review-09947/source`, with sibling `evidence` output directory.

- `audit.py`, `audit.json`: independently compare every bounded list against Pydantic JSON-schema minItems/maxItems; audit 1,053 source hashes and both deployment-kit hashes.
- `python-full.log`: full strict suite, 1,195 tests, eight skipped, no failures. PDF checks ran outside the sandbox. The archive is nested under the repository, so git-based checks can find its parent `.git`.
- `javascript.log`, `contracts.log`: 69 JavaScript tests and API contract checks passed.
- `browser-run.log`: all nine author tests across .43, .45 and .47 passed; the first independent harness attempt incorrectly tried saving a still-pending assessment.
- `browser-run-final.log`, `browser-results.json`: second grouped run; the independent harness needed to open a collapsed Level 3 panel, and the older .45 R-67 test intermittently stalled on a disabled Start button. This run is not green; its failed results are retained.
- `independent-verified.log`, `independent-results.json`, `codex-09947.spec.cjs`, `mid-entry.json`: the corrected independent probe saves an assessment before editing, waits for async lists, expands the relevant panels, and verifies Method B/C mid-entry refusal and successful save after adding rows. Passed.
- `findings-and-audit.json`: closure decisions, PostgreSQL author-log hash audit, and author 232-test browser-run statistics. The full PostgreSQL and full 232-test browser runs were not independently repeated.

Repeat the Python audit from an extracted source with a sibling evidence directory. For browser checks, copy the spec into source/tests/browser, use the project's Playwright dependencies and `FFS_PYTHON=/usr/local/bin/python3`, and configure separate report/output paths. Fixtures create disposable databases and local servers. Full Python: `env -u FFS_DATABASE_URL -u FFS_PENDING_MANIFEST FFS_DB_PATH=<disposable path> /usr/local/bin/python3 -B -m unittest discover -s tests -v`. Chromium and server checks need permission outside the sandbox.
