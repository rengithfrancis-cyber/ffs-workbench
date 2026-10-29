# Independent 0.99.53 evidence

Application commit: `8f6a9f24f5ca1306614c13ac69497f27e3012afb`. Review request: `d66cea34b53bfd233f382072571f2094a263af3b`.

See [the review](../../CODEX_REVIEW_09953.md) for the decisions and limits. These are Codex's independent results, separate from the author manifest `review-repair-09953.json`.

## Browser reproductions

Copy the four `codex-*.spec.cjs` files into `tests/browser/` of an isolated archive of the application commit. Keep this directory's `constraint-request.json` in a sibling `../evidence/` directory. The new probes also read the unchanged fixture already included under `docs/evidence/codex-review-09952-20261028/` in the application archive. Install the project's existing browser dependencies and use its `fixtures.cjs` and Playwright configuration.

Run each group with `FFS_PYTHON` pointing to the Python interpreter with the project dependencies:

```sh
node node_modules/@playwright/test/cli.js test 'codex-(write-race|comments-race)' --reporter=list
node node_modules/@playwright/test/cli.js test codex-card-matrix-09953 --reporter=list
node node_modules/@playwright/test/cli.js test codex-late-edits-09953 --reporter=list
```

The first group passes 2 tests; the second passes 6. The last group deliberately asserts preservation of later edits and **fails 2 tests** on 0.99.53, reproducing R-82. Both writes reach the real local server before the response is held. Each test waits for the resulting refreshed state before checking the unsaved draft. Failure contexts and screenshots show the emptied fields. The six-case matrix injects HTTP 422 only for its rejection variants; its successful variants use the real server.

`late-edits-verified.log` contains the actual application failures. An earlier sandboxed launch could not bind a test-server socket and was rerun with authorization; that setup failure is not counted as an application defect.

## Broader checks

`python-verified.log`, `python-postgres.log`, `javascript.log`, and `contracts.log` contain the full suite results. `browser-verified.log` is the original browser suite, collected before the independent probes were added to the isolated copy. The probes therefore do not change its test count.

The independent Python scripts were reused from prior reviews; their original descriptive headers may name those earlier releases. They ran against 0.99.53. `closure_probe.py` checks this release's manifest. Most take `SOURCE OUTPUT` arguments; `independent_sweep.py` expects `source/` and `evidence/` beside the script. `run-pg.py` also expects an installed `pg-runtime/` there, containing pgserver and the PostgreSQL test dependencies. Runtime packages are not duplicated here.

`kit-check.json` records local archive hashes, regular-file counts, runtime byte comparisons and filename screening. No AWS command or deployment was performed. Generated fixture databases, Playwright traces and dependency directories remain outside the repository evidence. JSON requests are synthetic test inputs, not production records.
