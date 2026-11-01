# Independent repair review — 0.99.61

Reviewed 1 November 2026 against aa20a80, request 3702a2c, with the included 0.99.60 domain changes. **Hold deployment: R-86 remains open.** Claude remains implementation owner. No shared implementation or AWS changes.

## R-86, P2 — button-driven edits still lost during save-and-reload

The repair tracks DOM input/change events, not all changes to the assessment. `web/app.js` saveDraft captures editGeneration; the update-save-reload handler checks that generation and an equality-based navigationStamp. The example-properties click handler changes state.material and state.profiles and calls invalidate/render without advancing editGeneration.

Confirmed independent reproduction:

1. Create an editable draft, select Supplied Kmat, and leave an unsaved Basis edit.
2. Detect a differing server version and click Save the draft and reload; hold its PUT.
3. Open Material & stress, click Load this example’s property methods, and assert the visible method is no longer Supplied.
4. Return to Basis & revisions and release the PUT.
5. The page reloads. The stored revision still has material.mode=supplied, discarding the newly applied method.

Returning to the same tab restores the navigation stamp, while the button never changed the input-event counter. This is the same R-86 data-loss contract, not a new numbered finding. The supplied typed-edit and move-away cases pass, but do not cover it.

Repair direction: track every meaningful draft mutation at the state/command layer, including presets, apply/reset buttons and imported/generated values, rather than only input/change events. A monotonic navigation epoch is stronger than comparing final locations when a user leaves and returns. Save completion must not clear a later dirty generation. Add the reproduced button path as a regression test; verify the second explicit save persists the applied method before reloading.

## R-85

The original typed-tool false assurance is repaired on its probe; the supplied dynamic-notice and study-header checks pass. Conservative over-reporting is preferable to false lossless-reload claims. However, completeness of the catch-all for button-driven edits is not established: the same DOM-only tracking limitation deserves coverage across tool presets, reset/apply actions, imported rows and dialog-generated changes. Do not infer that a passing typed-input probe proves all unsaved work is inventoried.

## Verification and scope

Eight supplied browser cases passed: five repair-09961 cases and three original stale-frontend cases. The independent corrected method-change probe passed its assertions of the defective outcome (not a release acceptance). Initial probe setup used the wrong yield selector; a follow-up also established that the property button does not change yield. Those attempts were discarded as defect evidence. The final probe explicitly verifies a changed material mode before releasing the save.

Five P3 domain Python tests passed against the isolated 0.99.61 archive. This confirms the author's comparisons and refusal tests run successfully; it does not independently establish the printed reference-stress pairing. **0.99.60 engineering/domain closure remains pending**: source-backed pairing, full-front behavior and downstream growth/consumer assumptions are not certified by calculator agreement, especially where calculator and engine share implementation. No claim that all four inventory entries are independently qualified is made here.

Full Python/PostgreSQL/browser suites and the deployment archive were not independently certified in this scoped repair review. Live 0.99.56 was not changed. EDR-H91/H92/H94/H95 remain PE items; H97 requires the requested source/domain review.

Evidence: [codex-review-09961-20261101](evidence/codex-review-09961-20261101/). Exact final probe, logs and hashes are retained. Review and evidence are uncommitted.
