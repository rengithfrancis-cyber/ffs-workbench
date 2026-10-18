# Saved studies integration review

Application **0.7.0 development preview** integrates immutable saved studies. Engine 0.4.0, study-preview contract 0.1.0, archive contract 1.0.0 and schema 3 are unchanged. Codex owns implementation and fixes; Claude's earlier frontend contribution is preserved and its future role is independent review under [AGENTS.md](../AGENTS.md).

**0.7.0 release browser check: closed.** The corrected project's official desktop rerun passed all 27 scenarios at 2026-10-15 07:15:58.302 UTC. Codex verified and archived the report and all 27 empty browser-error logs. This closes browser verification for the implemented Chromium workflows; it does not establish a separate independent code review, engineering acceptance or full Part 9 applicability.

## Reviewed contribution and evidence

Codex reviewed the save/load/copy/export handlers, helper functions, browser checks and [Claude's completion note](CLAUDE_SAVED_STUDIES_COMPLETION.md). The interface submits the exact preview request and hash, retains stable retry keys, renders archived results without recalculation, preserves a working study while viewing an archive, and creates separate editable copies. Missing coefficient/interaction data and incomplete applicability remain visible.

The desktop run started **2026-10-15 06:45:43.726 UTC**, duration **40.199 seconds**: **24 passed, zero skipped/unexpected/flaky tests**, no global or per-test errors. Codex verified all 24 empty browser-error attachments. The original nine workflows, seven preview-study workflows and eight saved-study workflows all ran. Results and decoded attachments are preserved in `.work/verification/browser-saved-studies-20261015T064543Z/`; SHA-256 hashes are in [the evidence manifest](evidence/browser-saved-studies-20261015.json). Source copies/hashes were captured at review time, not independently at test execution time.

Codex visually inspected the desktop saved-study screenshot from the reload scenario and the 390-pixel screenshot from the responsive scenario. Metadata, immutable-record labels, original-preview notes, complete/incomplete/blocked states and action controls are readable. Narrow tables scroll within their containers. The calculation report implementation was not changed in this increment; its earlier visual review remains recorded separately.

## Integration findings and fixes

| Finding | Resulting behavior and evidence |
|---|---|
| Destination selection did not invalidate saved identity, including during a pending save | Changing the project retains the numerical preview but requires another save. An old response cannot mark the new destination saved. Two application-handler regressions and a new browser scenario cover this. |
| A network failure claimed nothing was saved, even when an acknowledgement could be lost after commit | The UI now says the outcome is unconfirmed and retains the exact request key for retry. Malformed success responses and HTTP 5xx also cannot create a false saved label. Handler checks and a browser scenario simulate a lost acknowledgement after a real commit. |
| Editing during a delayed open could replace the newer view; cancelling an open could leave copy controls disabled | New edits/previews, leaving Studies and closing a saved view cancel pending view updates and clear the open-busy flag. Handler checks and a new browser scenario cover late open and close behavior. |
| Missing-project fallback changed the selector to All without fetching the corresponding list | The UI now fetches All projects before showing that result, retains the explanation, and guards late filter responses. Empty-page recovery uses page boundaries. Handler checks cover fallback and out-of-order list responses. |
| The saved-study spec allowed 404/409/failed-resource messages for every scenario and any path starting with `/api/studies` | The shared fixture now supports an explicit expected-error option. Only intentional failure scenarios opt in, for exact `/api/studies` paths and named error codes. Page errors, HTTP 5xx and other console errors still fail. A unit test checks this boundary. |

Seven new handler regressions failed against the delivered implementation before the fixes; all eight handler checks now pass. They execute the actual application functions with controlled fetch timing and minimal DOM stubs. They do not substitute for browser layout or event verification.

The optional standalone-only list filter is deferred. The current API and interface retain All projects and a selected project, as specified. No new dependencies, engineering equations, coefficient tables or production resources were introduced.

## Verification

| Check | Result |
|---|---|
| Python suite with isolated bootstrap/test databases | 137 pass |
| JavaScript unit/handler/fixture checks | 32 pass, including actual Playwright fixture-option resolution |
| Application, studies module and browser fixture/spec syntax | Pass |
| Browser collection with `--list --reporter=list` | 27 tests in three files |
| Delivered frontend's full desktop Chromium run | 24 pass; archived and reviewed |
| Official 0.7.0 browser execution | **27 pass**, no skipped/flaky/unexpected results; corrected project rerun verified and archived |

The application/package/UI version is now 0.7.0 to distinguish the integrated code from the earlier desktop run. Root lockfile version metadata changed; dependency versions/integrity entries did not. The owner's normal database was not used by Codex verification.

For future browser regressions, run the full suite in the normal desktop environment:

```bash
bash scripts/verify-browser.sh
```

Current collection: **27 tests**. This Codex session verified desktop-produced artifacts and did not launch a live browser/server; no alternate browser route was attempted. Complete Part 9 applicability and engineering acceptance remain separate open work.

## 0.7.0 desktop follow-up: fixture option correction

Claude's [browser review](CLAUDE_REVIEW_070_BROWSER.md) reports the official project run at **2026-10-15 07:06:35.395 UTC**: **25 passed, 2 failed**, no skipped/flaky tests. Codex verified these counts, the two `allowed.some is not a function` failures, and the 25 passing scenarios' empty browser-error logs. The report and attachments are preserved in `.work/verification/browser-070-20261015T070635Z/` and [the evidence manifest](evidence/browser-070-20261015.json).

The defect was in Codex's test setup: the rule array passed to `test.use` matched Playwright 1.56.1's `[value, options]` tuple shape, so the fixture received one rule instead of the list. Codex applied Claude's one-line explicit-tuple fix in `tests/browser/saved-studies.spec.cjs`. Application code, versions and dependencies are unchanged.

A new regression in `tests/test_browser_errors.mjs` loads the actual spec through the pinned Playwright loader and builds its fixture pools without running hooks, fixtures, test bodies, browsers or servers. It failed before the correction and now confirms that both intentional-failure scenarios receive all three rules while other scenarios receive an empty list. All **32 JavaScript tests pass**, and collection still finds **27 browser tests**. The prior 137-test Python result is retained; backend code was not changed for this correction.

Claude's initial corrected scratch-copy run supported the diagnosis but did not close the project check. The subsequent official rerun below supplies the required project evidence.

## Official corrected rerun and closure

`bash scripts/verify-browser.sh` started **2026-10-15 07:15:58.302 UTC** and completed in **44.131 seconds**: **27 passed, zero skipped/unexpected/flaky tests**, no global or per-test errors, and 27 empty browser-error attachments. Both intentional-save-failure scenarios now pass. Claude's [updated review note](CLAUDE_REVIEW_070_BROWSER.md) marks the fixture finding resolved.

Codex independently checked those saved results and decoded attachments, confirmed that the application source hashes match the preceding 0.7.0 evidence, and confirmed that the saved-study spec differs only by the one-line fixture tuple correction. Codex inspected the two previously failing scenarios' final screenshots: newer inputs remain visibly unsaved, and the lost-acknowledgement retry shows the original saved record with a single list entry.

The original JSON, attachments and source copies are archived in `.work/verification/browser-070-final-20261015T071558Z/`. [The final evidence manifest](evidence/browser-070-final-20261015.json) records SHA-256 hashes, run counts, source comparisons and the verification boundary. Source hashes were captured during artifact review, not independently at execution time. The earlier 25/2 and 24-pass evidence remains preserved separately.

The **0.7.0 release browser check is closed**. No application code, tests or version metadata changed during this closure; the prior 137 Python and 32 JavaScript passing results remain applicable. Claude's review was browser verification only. Independent code review, engineering acceptance, full Part 9 applicability and production qualification are not established by this record.
