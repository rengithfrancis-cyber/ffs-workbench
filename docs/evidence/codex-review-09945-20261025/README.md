# Independent review evidence — 0.99.45

See [the closure review](../../CODEX_REVIEW_09945.md). The immutable source is `f919e26`; the working archive is `.work/review-09945-znctdqwt/snapshot`. `bd62472` changes only the review request. `baseline.json` contains the full revision.

| Evidence | Purpose |
|---|---|
| `partial-probe.py`, `partial-probe.json` | Null/omitted structural values and positive partial-template controls; isolated HTTP create/read/reconciliation |
| `null-load-case-template.json` | Full minimal-change R-70 request |
| `independent-partial.spec.cjs`, `browser-reproductions.json` | Four real-browser Start failures; assertions intentionally expect the defect |
| `browser-results.json`, `browser-run.log` | Final sequential run: 20 repair tests plus four defect assertions |
| `pending-manifest-probe.py`, `pending-manifest-confirm.json` | Strict, intended pre-freeze, already-frozen and wrong-name cases |
| `python-full.log`, `javascript.log`, `contracts.log` | Independent full Python, JS and API contract checks |
| `manifest-audit.json` | 999 source hashes and author-log audit |
| `independent-probe.json` | Previous independent numerical/template fixture replay; original helper's hardcoded old revision label corrected and the probe origin recorded |
| `findings.json` | Structured R-70 and closure decisions |

Repeat Python probes with `FFS_REVIEW_SOURCE` pointing to a newly extracted immutable source and `FFS_REVIEW_OUTPUT` pointing to a new writable temporary directory. `partial-probe.py` sets a disposable SQLite path and removes an inherited `FFS_DATABASE_URL` before importing the app. `pending-manifest-probe.py` uses a disposable layout for the prospective manifest list and never alters the source record.

The browser probe reads its adjacent fixture JSON and imports fixtures from `FFS_REVIEW_SOURCE`. Use the project's Playwright dependencies, an appropriate `FFS_PYTHON`, one worker, and a separate output/report directory. The fixtures start isolated servers and databases; do not point them at a user workspace. To verify a fix, change the assertions to require successful refusal/normalization and safe application; a passing defect assertion currently proves the defect persists.

Full Python command: `FFS_DB_PATH=<temporary SQLite path> /usr/local/bin/python3 -B -m unittest discover -s tests -v`, from the immutable source, with `FFS_PENDING_MANIFEST` unset. No production database or external service was used.
