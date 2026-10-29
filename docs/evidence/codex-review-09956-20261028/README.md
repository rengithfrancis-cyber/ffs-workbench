# Independent 0.99.56 evidence

Application: `1fb51cf4d919d63d85ca00330c195e7452db8c63`. Review request: `c562678967c22dc6c5f694d36be38a85518adbff`. See [the review](../../CODEX_REVIEW_09956.md) for decisions and limitations.

## R-84 diagnostic probes

Use an isolated archive of the application commit with the project's dependencies, fixtures and Playwright configuration. Copy the three `codex-sample-*.spec.cjs` files into its `tests/browser/` and create a sibling `../evidence/` folder. Set `FFS_PYTHON` to the Python interpreter with application dependencies.

```sh
node node_modules/@playwright/test/cli.js test 'tests/browser/codex-sample-recovery-09956.spec.cjs$' --reporter=list
node node_modules/@playwright/test/cli.js test 'tests/browser/codex-sample-(old|blocked)-09956.spec.cjs$' --reporter=list
```

The recovery probe walks all 55 samples with the release's bounded-click behavior and original result/persistence assertions. It forces one stale Run-button count on sample 39: the page has Run, but the branch sees zero once. This injects the observable stale decision from R-84, not the natural DOM-detachment timing. It does not modify app code. All ten batches pass. `recovery-walks.jsonl` records five passes for 54 samples and six passes, with one caught click timeout, for sample 39.

The **two negative controls deliberately fail**:

- `old`: uses the 0.99.55 unbounded Next click against the same runtime, injects the identical stale count and stalls until the probe's 40-second timeout.
- `blocked`: suppresses progression actions, records twelve caught failures and fails the original sample-verdict assertion. The catch cannot make this permanently blocked walk pass.

These probes use a shortened 40-second batch budget to bound experiments; the original release test remains at 240 seconds. The two single-sample controls retain a generated title saying “sample projects 1–1,” but select `samples[38]`, sample 39; their source and injection JSON identify it explicitly. `negative-controls.log` and the two context files preserve the expected failures. They are not counted as release-suite regressions.

The original full suite was collected before adding these probes. `browser-full.log` is its separate result; `recovery.log` records ten passing instrumented batches.

## Other evidence

Full suite logs: `python-full.log`, `python-postgres.log`, `javascript.log`, and `contracts.log`. `kit-check.json` records both releases' local archive hashes, file counts, runtime byte comparisons, direct application-archive differences and filename screening. No AWS operation was performed.

Python probes were reused from prior reviews and may retain their original descriptive headers. They ran against 0.99.56; `closure_probe.py` checks this release's manifest. Most accept `SOURCE OUTPUT` arguments. `independent_sweep.py` expects `source/` and `evidence/` beside it. `run-pg.py` additionally expects `pg-runtime/` with pgserver and PostgreSQL test dependencies. Runtime packages and disposable databases are not duplicated here.

All requests and records are synthetic test fixtures. These checks establish the reported software behavior, not engineering acceptance.
