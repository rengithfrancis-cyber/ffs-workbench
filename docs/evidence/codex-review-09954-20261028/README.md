# Independent 0.99.54 evidence

Application: `5007f0336b28bc2e6becb83364e5d56408f12d19`. Review request: `7bf5068524661baf4a7e1b5576cb32584b8ad328`. See [the review](../../CODEX_REVIEW_09954.md) for decisions and limitations.

## Browser reproduction

Use an isolated archive of the application commit with the project's existing dependencies, fixtures and Playwright configuration. Copy this folder's six `codex-*.spec.cjs` files to its `tests/browser/`, and put `constraint-request.json` in a sibling `../evidence/` folder. Other fixture references use the unchanged evidence already included in the application archive. Set `FFS_PYTHON` to a Python interpreter with the application dependencies.

The main group comprises the original R-79/R-81 probes, original R-82 probes, the six-case cross-record success/error matrix and four new completion probes:

```sh
node node_modules/@playwright/test/cli.js test 'tests/browser/codex-(card-matrix|comments-race|write-race|late-edits|completion)-.*\.spec\.cjs$' --reporter=list
```

On 0.99.54, 13 pass and one deliberately fails: the pending reply save clears the preserved second reply's parent ID. The explicit new Reply action variant is separate:

```sh
node node_modules/@playwright/test/cli.js test 'tests/browser/codex-explicit-reply-09954.spec.cjs$' --reporter=list
```

It fails on the persisted second comment's `parent_id`, expected the root UUID, received null. `reply-target.json` and `explicit-reply-target.json` contain real stored API results from disposable databases. The before screenshot shows the second text under Reply; the after screenshot shows it as a separate thread. Logs and failure contexts preserve the assertions. The app was not modified. Successful writes use the real server; the cross-record rejection cases deliberately inject a held HTTP 422 response.

The original full suite was collected before adding the probes. An initial independent-run filter `codex-` also matched the enclosing archive directory and selected all tests; that extra runner was stopped and replaced with a path-anchored filter. Its incomplete output is excluded. The canonical independent log is `browser-independent-verified.log`, plus `explicit-reply.log` for the additional case.

## Other evidence

Full suite logs: `python-full.log`, `python-postgres.log`, `javascript.log`, `contracts.log`, and `browser-full.log`. `kit-check.json` records local archive hashes, file counts, runtime comparisons and filename screening; no AWS operation was performed.

Python probes were reused from prior reviews and may retain their original descriptive headers. They ran against 0.99.54; `closure_probe.py` checks this release's manifest. Most accept `SOURCE OUTPUT` arguments. `independent_sweep.py` expects `source/` and `evidence/` beside it. `run-pg.py` additionally expects `pg-runtime/` with pgserver and the PostgreSQL test dependencies. Runtime packages, disposable databases and Playwright traces are not duplicated in the evidence folder.

All requests and records are synthetic test fixtures. These checks establish the reported software behavior, not engineering acceptance.
