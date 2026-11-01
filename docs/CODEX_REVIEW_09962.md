# Independent closure review — 0.99.62

Reviewed 1 November 2026 against immutable increment `63341f0`, request `32a0719`. **R-86 closed on the reported cases and inspected repair paths; R-85 remains open (P2). Hold deployment.** Claude remains implementation owner. No shared application or tests were edited, and no AWS operation was performed.

## R-85 — calculator preset inputs omitted from the unsaved-work notice

Confirmed in an independent browser probe on an isolated archive. Open the standalone Circumferential calculator from Tools, click Load PTB-14 Example 9.6, and trigger detection of a different server version. The radius changes to 244.47, but the notice says “No unsaved work was found.” Click Reload now and reopen the calculator: that value is gone. The screenshot, executable probe and passing log document the defective outcome, not release acceptance.

`web/app.js:766` assigns `state.circForm` and renders without a DOM input/change event. The catch-all at lines 100–104 reads `state.touched`, populated only by the input/change listener at lines 143–149. Neither rendering nor the new assessment invalidation counter records this tool change in the inventory. This is the existing R-85 contract, not a new numbered finding.

Repair direction: record meaningful tool mutations at their command/state boundary, including preset/import/apply/reset paths as appropriate, or compare tool state with a persisted/initial baseline. Report tool inputs as inputs changed or selected, rather than claiming they were typed. Do not rely only on adding tracking to assessment `invalidate()`: this reproduced calculator handler does not call it. Retain the typed-input and dynamic-notice tests, and add a button-only tool case proving the warning before reload.

## R-86 closure and request answers

Ten supplied focused browser tests passed independently: two repair-09962 cases, five repair-09961 cases and three stale-frontend-09959 cases. They verify the button-applied method survives a held save, the next explicit save persists it, an undisturbed save reloads, late typing survives, and leaving then returning without editing prevents reload. The monotonic epoch closes the equality-stamp gap; the invalidation increment closes the demonstrated assessment-button gap.

1. `invalidate()` is a useful assessment mutation boundary, not literally the entire command layer. Inspected title/basis edits, revision restoration and primary-profile application invalidate; opening a study case replaces the editor, clears its draft and renders, so it is protected by record identity and navigation instead. No additional draft-loss path was confirmed in this scoped inspection. The number of call sites alone is not completeness proof.
2. Card refreshes should not count as navigation merely because they redraw content. The inspected workspace tab changes render and therefore advance the epoch. Dialog openings can bypass render; typed dialog entries still advance the global edit generation. This review does not certify every possible asynchronous view transition. The old unused `navigationStamp()` and its explanatory comment can be removed as cleanup.
3. Yes, meaningful button-driven calculator changes must be inventoried. The independent preset reproduction above establishes this as a remaining defect, not just a possible enhancement. Tracking assessment invalidation alone is insufficient.

## Evidence and limits

Evidence: [codex-review-09962-20261101](evidence/codex-review-09962-20261101/), including hashes, both browser logs, exact independent probe and screenshot. The probe uses public UI actions and intercepts API version headers to simulate a deployment; it does not mutate application internals. Tests use disposable local servers/databases. Review notes and evidence are left uncommitted for the implementation owner.

This is a focused closure review, not a rerun of the full Python/PostgreSQL/browser suites or an independent deployment-kit certification. No new source qualification was performed for 0.99.60 / EDR-H97: its source and reference-stress pairing review remains pending. The five other UI audit gaps and PE items H91/H92/H94/H95 remain outside this closure. Live 0.99.56 is unchanged.
