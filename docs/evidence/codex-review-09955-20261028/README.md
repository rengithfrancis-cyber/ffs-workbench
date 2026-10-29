# Independent 0.99.55 evidence

Application: `d88a8a4ae11c3e66dac4c737b443ab91387bcf72`. Review request: `a5e8d1072c2fb7b60d6d17f83593ea64007f4fee`. See [the review](../../CODEX_REVIEW_09955.md) for decisions and limitations.

## Browser probes

Use an isolated archive of the application commit with the project's existing dependencies, fixtures and Playwright configuration. Copy this folder's seven `codex-*.spec.cjs` files into its `tests/browser/`, and put `constraint-request.json` in a sibling `../evidence/` folder. Other fixture references use unchanged evidence already included in the application archive. Set `FFS_PYTHON` to the Python interpreter with the application dependencies.

```sh
node node_modules/@playwright/test/cli.js test 'tests/browser/codex-.*\.spec\.cjs$' --reporter=list
```

All **23** pass on 0.99.55: the 15 prior independent probes, copied unchanged, and eight new composition cases in `codex-composition-09955.spec.cjs`. The new cases check both the editor state and the actual persisted parent/resolution target after submission. The same-target cases without new text exercise the counter rather than relying on changed text to preserve the target.

`reply-target.json` and `explicit-reply-target.json` are the original R-83 probes' stored API results, now showing the correct parent ID and one root thread. Screenshots reflect the current passing behavior. `browser-independent.log` contains all 23 results. Successful writes use real local servers; only the cross-record rejection variants deliberately inject held HTTP 422 responses. No app code was changed.

The original browser suite was collected before these probes were added to the isolated copy. Its results are separate in `browser-full.log`.

## Full-suite timeout and reruns

The full suite finished with 254 passes and one timeout in the sample 37–42 batch. Its trace shows a Next button becoming detached while the page reaches the run step; the test keeps waiting for Next rather than taking the now-visible Run action. See R-84 in the review. `sample-timeout-events.json`, `sample-timeout-context.md`, `sample-timeout.png` and `sample-timeout-trace.zip` preserve the failure. The trace contains only disposable test records.

The unchanged batch then passed five isolated reruns (`sample-repeat.log`):

```sh
node node_modules/@playwright/test/cli.js test 'tests/browser/samples.spec.cjs$' --grep 'sample projects 37–42' --repeat-each=5 --reporter=list
```

`samples.spec.cjs` is an evidence copy of the original test. Its passing reruns are reported separately; the original full run is not relabelled as clean.

## Other evidence

Full suite logs: `python-full.log`, `python-postgres.log`, `javascript.log`, and `contracts.log`. `kit-check.json` records local archive hashes, regular-file counts, runtime byte comparisons and filename screening. No AWS operation was performed.

Python probes were reused from prior reviews and may retain their original descriptive headers. They ran against 0.99.55; `closure_probe.py` checks this release's manifest. Most accept `SOURCE OUTPUT` arguments. `independent_sweep.py` expects `source/` and `evidence/` beside it. `run-pg.py` additionally expects `pg-runtime/` with pgserver and the PostgreSQL test dependencies. Runtime packages and disposable databases are not duplicated here.

All requests and records are synthetic test fixtures. These checks establish the reported software behavior, not engineering acceptance.
