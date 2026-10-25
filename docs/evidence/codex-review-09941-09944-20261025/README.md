# Independent review evidence — cce96d5

See [the review and action plan](../../CODEX_REVIEW_09941_09944.md). These files are independent review artifacts, not application changes or engineering acceptance records.

The immutable working archive is `.work/review-09944-37ums5sz/snapshot`, extracted from `cce96d5`. `baseline.json` identifies the full revision. All app-importing probes set a disposable SQLite path before importing the app and remove an inherited `FFS_DATABASE_URL`. Tests use their own disposable storage. Nothing uses `data/workbench.sqlite`.

| Evidence | Purpose |
|---|---|
| `independent-probe.py`, `independent-probe.json` | Original numerical fixtures, hole residual pair, route checks, 55 derived declarations and malformed template HTTP matrix |
| `correct-empty-circ-template.json`, `correct-empty-circ-api.json`, `defaulted-block-engine.json` | R-67: correctly declared template, accepted API record, valid model defaults and KCSCCE1 execution |
| `independent-ui.spec.cjs`, `browser-evidence.json`, `independent-browser-results.json` | R-67 browser reproduction and positive reference-template countercheck; the defect test intentionally expects the page error |
| `malformed-exceptions.json` | R-68 minimal malformed requests and exception types |
| `python-full.log`, `validation-records.diff` | R-69 final-release freshness failure |
| `javascript.log`, `contracts.log`, `browser-run.log`, `browser-results.json` | Independent JS, contracts and 18 repair browser checks |
| `manifest-audit*.json` | Frozen commit/file hash comparison and audit of author logs |
| `growth-unit-probe.py`, `growth-ui-input.json`, `growth-unit-confirm.json`, `growth-unit-summary.json` | Replayed independent dimensions/branch checks and old remaining-life counterexample |
| `manual-xi-confirm.json` | Manual endpoint ξ does not complete the interior front; the chosen fixture already fails at an endpoint, so its overall status correctly remains outside rather than incomplete |

For a repeat, extract the immutable commit to a new temporary directory and set `FFS_REVIEW_SOURCE` to that directory. Set `FFS_REVIEW_OUTPUT` to a new writable temporary output directory before running `independent-probe.py`. The growth probe reads its adjacent immutable input file and writes JSON to stdout. The browser probe requires the repository's Playwright dependencies, `FFS_PYTHON=/usr/local/bin/python3` (or the intended test interpreter), `FFS_REVIEW_SOURCE`, one worker, and a separate output/report directory. Its fixtures launch isolated test servers. Do not point it at a running user workspace.

The full suite command was `FFS_DB_PATH=<disposable path> /usr/local/bin/python3 -B -m unittest discover -s tests -v`, from the frozen source. The final committed artifact has one failure, documented as R-69. Browser checks ran after the Python suite. Exploratory harness corrections and the disproved reference-save hypothesis are described in the review; the final browser evidence contains the correctly exercised workflow.
