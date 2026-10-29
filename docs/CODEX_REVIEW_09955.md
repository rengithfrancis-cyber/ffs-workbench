# Independent closure review — FFS Workbench 0.99.55

Reviewed 28 October 2026 against application `d88a8a4ae11c3e66dac4c737b443ab91387bcf72`; review request `a5e8d1072c2fb7b60d6d17f83593ea64007f4fee`. Previous review/evidence commit: `8597bc89fb39061dc6ae3051445879f4594bf8fd`.

**R-83 is repaired and can close. No new application defect was identified in the reviewed changes or independent composition probes.** A low-priority test-navigation race, R-84, occurred in the full browser run and is documented below; this review does not describe that run as clean.

From this software closure review, 0.99.55 can proceed to a fresh deployment preflight for PE evaluation. R-84 is a test-maintenance follow-up; EDR-H91, H92, H94 and H95 still require PE disposition. Nothing was deployed.

The review used an isolated archive and disposable databases. Claude remains implementation owner. No shared application implementation, owner document, production database or AWS resource was changed. Review artifacts are uncommitted.

## R-83 closure

Both original independent reproductions pass unchanged:

- Text composed as a second reply while the first reply's response is pending retains the root thread ID when submitted.
- Explicitly choosing Reply again on that same thread while its prior response is pending also retains the thread ID.

The stored results now contain one root thread with both replies attached. The older stale-GET, cross-record write, review/issuance late-edit and workspace-refresh probes still pass. Review and issuance retain their 0.99.54 reset behavior.

The repair correctly distinguishes two things that field-value comparisons alone could not distinguish: new text belonging to the selected thread, and an explicit new target choice whose value may equal the old target. A successful save clears the old text only if it still equals the submitted value; it clears the target only when that text is unchanged and the target-choice counter has not advanced.

## Answers to the three review questions

**1. Composition edge sequences:** no target loss or unwanted stale-target restoration was reproduced. Eight additional browser cases cover:

| Action while the earlier reply save is pending | Independently observed result |
|---|---|
| Reply again to the same thread, without typing new text | Old text clears; Reply remains selected; a later follow-up saves to the original thread |
| Switch to another thread, without new text | Old text clears; the newly selected thread remains; later text saves there |
| Switch to another thread and type new text | New text and the new parent ID survive and persist correctly |
| Choose Resolve, then type while the earlier reply save is pending | Resolution text and target survive; the subsequent submission resolves the intended root |
| Cancel, then compose a root comment | The text survives and saves with neither parent nor resolution target |
| Cancel and reselect the original thread, without new text | Old text clears; the explicit new Reply choice remains |
| Choose Resolve, then Reply on another thread | The latest action wins; the saved follow-up is a reply to the second thread, not a resolution |
| Choose Resolve on another thread | The resolution persists against the second root |

These probes hold real POST responses, perform actual UI actions and assert the subsequent stored `parent_id` and `resolves` values. They do not infer success solely from the heading. The same-target cases without new text specifically exercise the counter, independently of the changed-text branch.

The text rule remains **value based**: editing and then restoring exactly the submitted text is treated as unchanged. The new counter tracks target choices, not text-edit history. That is consistent with the stated retained clearing rule; this review does not claim that identical replacement text is recognized as a separate composition.

**2. Counter coverage:** source inspection found Reply, Resolve and cancel to be the only explicit user actions assigning the target fields. All go through `chooseTarget`. Successful-save cleanup also assigns those fields, but is completion of the captured composition rather than a fresh user choice and should not advance that counter. Signing in/out replaces or discards the draft; record changes select a different draft. The old callback retains its original draft reference and does not replace the current global draft. No additional counter increment is required for those paths. Held authentication transitions were not separately browser-probed; the conclusion about their draft reset is from source inspection, with the existing authentication suite providing regression coverage.

**3. After an uninterrupted reply:** retain the current return to **New comment**. It preserves established behavior and makes the next thread relationship an explicit choice. Keeping Reply selected by default would be a product behavior change, not necessary for R-83. When the user composes or selects a target during a pending save, the repair appropriately honors that later intent instead. The author's control checks uninterrupted clearing and cancel-during-save behavior in the full suite.

## Independent verification

| Check | Result |
|---|---|
| Immutable manifest | All 1,360 recorded hashes match |
| Python / SQLite | 1,227 run, passed; 8 skipped |
| Python / disposable PostgreSQL | 1,227 run, passed; 10 skipped |
| JavaScript | 69 passed |
| Frontend API contracts | Passed |
| Original full browser suite | 254 passed, 1 test-navigation timeout; 15.2 minutes, no automatic retries |
| Unchanged sample 37–42 batch, isolated reruns | 5/5 passed; 39.8 seconds total, 30 sample workflows across those five batches |
| Independent browser probes | 23/23 passed: 15 prior probes plus 8 new composition cases |
| Original starter calculations | 55/55 calculate |
| Material/route sweep | 440 cases: 431 resolved with matching previews, 6 expected missing supplied-toughness refusals, 3 expected bolt/nozzle Master Curve refusals |
| Master Curve API sweep | 52 accepted and 3 expected refusals; no unexpected results, request-check 500s, hidden-c changes or neutral-value changes |
| Public-tool yield guards | 28 expected-status checks passed |
| Embedded-ring bound | 56 checks passed |

The original full suite was collected before the independent probes were added to the isolated archive. The prior probes were copied unchanged; their earlier release numbers identify their origin, not the source under test. The new composition probe is `codex-composition-09955.spec.cjs`.

## R-84 — P3: Starter test waits for a detached Next control after the page has reached Run

**Location:** `tests/browser/samples.spec.cjs:29`, following the separate visibility assertion and run-button count at `:27–28`.

The first full run timed out after four minutes in the sample 37–42 batch, while working on the infinite-length embedded longitudinal cylinder sample. The test established that either Run or Next was visible, counted zero Run buttons, and then attempted to click Next. The trace shows Next resolving to `data-step="residual"`, becoming detached during the click's actionability wait, and Playwright retrying the same Next selector. The page had meanwhile reached the run step and showed **Ready to run** with an enabled **Run & save result** control. There was no Next control left for the test to click.

The separate count and click are not atomic with asynchronous rendering. Waiting for either control before the branch does not prevent the available action changing after the count. The click uses the test's remaining timeout, so it spends nearly the whole four-minute budget waiting for a control that is no longer appropriate.

This is a test reliability finding, not evidence that users cannot run that sample or that R-83 is broken. All 96 captured HTTP responses succeeded (91 HTTP 200, five HTTP 201). The visible page was ready for the next valid user action. The application increment changes comment composition, not this sample-navigation code. The unchanged batch passed all five isolated reruns, each in 7.3–7.8 seconds. Those reruns support the intermittent navigation-race diagnosis; they do not erase the original failure or prove every possible cause excluded.

**Suggested repair:** let the test re-evaluate the currently available journey action after a render/detachment, within a bounded progression loop, and stop once the result is reached. Do not add a long fixed sleep or merely increase the four-minute timeout. Preserve the actual sample result and persistence assertions. Claude remains the implementation owner; no test implementation was changed in the shared repository.

**Evidence:** `sample-timeout-events.json` contains the relevant visibility/count/click and detachment events; `sample-timeout-context.md` and `sample-timeout.png` show the ready-to-run page; `sample-timeout-trace.zip` preserves the full trace. `samples.spec.cjs` is the unchanged source and `sample-repeat.log` records the isolated reruns.

R-84 is a non-blocking test-maintenance follow-up for PE evaluation deployment. It prevents claiming a clean independent first full-browser run, but does not reopen R-83 or establish a new calculation/application blocker.

Previous calculation and owner-feedback software closures retain their status under these regression checks. This is a scoped software review and regression verification, not proof of absence of all application defects or engineering acceptance. EDR-H91, H92, H94 and H95 remain PE items.

## Deployment artifact check

Read-only local checks confirm:

- Application archive SHA-256: `a21ff200a0e5a842653649d36de98ab6ce46066ed9075ff0aa45047fb480ae16`; **969 regular files**.
- Operators archive SHA-256: `1ff93ec49182437f6498424f1695d74aa1c8b6fdc90d047707a26dcf4971dd39`; **6 regular files**.
- All **148** matched runtime files under backend, web and scripts agree byte-for-byte with application commit `d88a8a4`.
- No filenames matched the checked database, PDF, private-key or credential patterns. This is filename screening, not a comprehensive secret-content audit.

The hashes and file counts agree with the handoff. AWS preflight, image publication, migration and the claimed upgrade rehearsal were not independently rerun. Nothing was deployed.

Evidence is under [docs/evidence/codex-review-09955-20261028](evidence/codex-review-09955-20261028/). Source and probes ran in `.work/codex-review-09955/`; shared implementation and tests remain unchanged.
