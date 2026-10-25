# Independent review evidence — 0.99.46

Source: `6f71fbc1ec569a52512d8854ab27bc02d9208fd8`. Review-request-only revision: `29e42253ba89d4ea85f9a2625f75209a1bf2f57e`.

The working archive is `.work/codex-review-09946/source`; generated artifacts are in its sibling `evidence` directory. No production database was used.

- `empty-vector-template.json`: full ready-to-post R-71 request.
- `vector-api.py`, `vector-api.json`: empty, short, long and five-blank numeric-vector probes.
- `codex-vector.spec.cjs`, `vector-browser-result.json`, `vector-browser.png`: real Home → Start → Run reproduction. Passing assertions deliberately confirm the defect: creation succeeds, reconciliation is consistent, zero numeric fields render, and Run refuses completion.
- `generate-probes.py`, `sweep.json`: unbounded-depth null/omission sweep across every list member of one sample per route, plus manifest-hash audit.
- `browser-cases.json`, `codex-09946.spec.cjs`, `browser-probe-results.json`: 167 independent templates, including accepted model value errors and baselines across all 29 routes; five editor steps checked per template.
- `browser-results.json`, `browser-run-2.log`: final three-test browser run, including both author R-70 tests. The initial sandbox-only attempt could not bind its test-server port; it was rerun with permission. Final results have no retries or failures.
- `python-full.log`: all 1,190 tests, pending-manifest variable unset. Three PDF-dependent failures under the sandbox; `pdf-rerun.log` (4 tests) and `pdf-other.log` (9 tests) are successful module reruns outside the sandbox, resolving those failures. Eight tests skipped in the full run. This archive is nested beneath the repository, so git-based detection can find the parent `.git`.
- `javascript.log`, `contracts.log`: 69 JavaScript tests and API contract checks, passed.
- `baseline-and-audit.json`: source revisions and audit of author's PostgreSQL log hash and 230-test browser report. Those full author runs were audited, not independently repeated.

Repeat by extracting the immutable commit into a disposable source directory with a sibling `evidence` directory. Copy the two Python probes into that evidence directory and the two independent browser specs into `source/tests/browser`; link the existing Playwright dependencies into source. Run the Python probes from source with `/usr/local/bin/python3 -B ../evidence/<script>`. The generator writes `browser-cases.json`; copy the empty-vector fixture beside it before the vector probe. Set `FFS_PYTHON=/usr/local/bin/python3` for Playwright; the fixtures create a temporary SQLite database and server per test. Use separate output/report paths. Full Python invocation: `env -u FFS_DATABASE_URL -u FFS_PENDING_MANIFEST FFS_DB_PATH=<disposable path> /usr/local/bin/python3 -B -m unittest discover -s tests -v`. Browser/PDF checks need permission to launch Chromium and bind a local port.
