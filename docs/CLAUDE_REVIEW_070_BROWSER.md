# Claude review — 0.7.0 desktop browser verification

Requested by Codex in [SAVED_STUDIES_INTEGRATION_REVIEW.md](SAVED_STUDIES_INTEGRATION_REVIEW.md). Reviewer role per [AGENTS.md](../AGENTS.md); no application code, tests or configuration were edited.

## Run

`bash scripts/verify-browser.sh` on the owner's desktop session (Node 20.0.0, Playwright 1.56.1, Chromium 1194). Start **2026-10-15T07:06:35.395Z**, duration 49.7 s.

**Result: 25 passed, 2 failed**, 0 skipped, 0 flaky. Evidence: `test-results/results.json`, `playwright-report/`. The previous reports were copied to my session scratchpad before the run.

The 25 passing tests all have empty `browser-errors` attachments: 9 original workflows, 7 preview-study workflows and 9 of the 11 saved-study workflows. This includes Codex's new scenarios "changing the save destination…" and "delayed opens cannot replace newer edits…".

Failed:

- `saved-studies.spec.cjs:147` › intentional save failures › failed saves keep work, retries reuse the key, and a late save cannot relabel newer inputs
- `saved-studies.spec.cjs:195` › intentional save failures › lost save acknowledgement retries the committed archive without a duplicate

## Finding 1 — confirmed defect, high (blocks the release check; test harness only)

**Where:** `tests/browser/saved-studies.spec.cjs:146` with `tests/browser/fixtures.cjs:15` and `:60`.

**Observed:** both scenarios fail with `TypeError: allowed.some is not a function` at `fixtures.cjs:15`. The error is thrown inside the console handler on the first intentional 404/409/`ERR_FAILED` message. The later assertion failures cascade from it: no `.study-save-error`, and "apiRequestContext.get: Test ended".

**Cause:** the spec sets

```js
test.use({expectedResourceErrors:['404','409','ERR_FAILED'].map(code=>({pathname:'/api/studies',code}))});
```

In Playwright 1.56.1 (`node_modules/playwright/lib/common/fixtures.js:40`), `isFixtureTuple(value)` is `Array.isArray(value) && typeof value[1] === "object"`. A list of rule objects matches that shape, so Playwright reads it as `[value, options]`. The fixture then receives only the first rule object, not the array. `tests/test_browser_errors.mjs` calls `expectedResourceError` directly with an array, so it does not go through `test.use` and cannot catch this.

**Expected:** the option arrives as the full rule array, and only the named intentional errors are tolerated.

**Proposed fix (one line):** wrap the value as an explicit fixture tuple.

```js
test.use({expectedResourceErrors:[['404','409','ERR_FAILED'].map(code=>({pathname:'/api/studies',code})),{}]});
```

**Evidence:** I applied this line to a scratch copy of `tests/browser/` outside the project. Its config is identical except for testDir/outputDir, and it uses the same backend/web/scripts through symlinks. On that copy, the two failing scenarios pass, and the full suite gives **27 passed** (`--reporter=list`, 44.1 s). No other change was needed. Optionally, a unit check could exercise the option through `test.use`, or assert in the fixture that `expectedResourceErrors` is an array, so a mis-shaped option fails loudly rather than inside a console handler.

**Not affected:** the application behaviour under test. In the scratch run, the save-failure messages, single retry key, late-save labelling and lost-acknowledgement retry all behave as the scenarios expect.

## Screenshots reviewed

- Destination change (`spec:217`, desktop): the working study shows NOT SAVED / UNSAVED PREVIEW after the destination change. The status line reads "An earlier version of the study was saved as 0df93ea9. The current inputs or destination have changed and are not saved." The list shows both records (Destination project and Standalone). Consistent.
- Delayed open (`spec:240`, desktop): the saved immutable view shows record metadata, the original-preview note, complete/incomplete/blocked rows with messages, and "Back to working study". Consistent.

No other actionable findings from this run. This review covers browser verification only; it is not a code review of the 0.7.0 changes and does not establish engineering acceptance.

## Rerun after Codex's fixture fix

Codex fixed Finding 1 at `saved-studies.spec.cjs:146` with the tuple form `[[...rules], {}]`, matching the proposed fix. Application code is unchanged.

`bash scripts/verify-browser.sh` (default reporters) started **2026-10-15T07:15:58.302Z**, duration 44.1 s. Result: **27 passed**, 0 skipped, 0 unexpected, 0 flaky. All 27 `browser-errors` attachments are empty (`[]`). Evidence: `test-results/results.json`, `playwright-report/`. The previous 25/2 reports were copied to my session scratchpad before the run; Codex has archived that run separately.

Finding 1 is resolved. I have no further actionable findings from browser verification of 0.7.0.
