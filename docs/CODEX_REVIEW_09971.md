# Independent closure review of 0.99.71

Reviewed application commit `f1567a1`, review request `a3d234b`, on 2 November 2026. **R-87 is closed on both repairs and the additional controls below. No new actionable finding in this focused review.** R-88 and the tested Reference-preview gap remain closed from the 0.99.70 review.

## Closure evidence

The two supplied regressions reproduce the exact previously failing sequences with corrected expectations:

- Learn sample-01: filling Material and toughness now changes the actively linked Annex 9D yield from 30000 to 38000 psi along with Assessment. Saving records 38000 for both quantities.
- Learn sample-06: replacing the linked residual profile with the sample's own 38000 psi profile clears the old link. Its input is visible and independent, with an explicit relink action. A subsequent Assessment edit to 41000 leaves it at 38000.

Both passed against the immutable 0.99.71 runtime. The sample handler replaces material/profile objects and clears their link flags before calling `assessmentYieldChanged` for a filled Assessment yield. This addresses both direct-write bypass and inherited-object-link defects recorded in the previous review.

Three additional independent browser controls passed:

1. **Independent residual through sample fill, save and reload.** Enter 32000 psi independently; fill sample-01's material values to set Assessment to 38000. Residual remains 32000 in the saved calculation. Reopen the draft and change Assessment to 41000: residual remains 32000.
2. **Replacement profile through units and deliberate relink.** After sample-06 replaces the residual profile, round-trip US → SI → US and edit Assessment to 41000. The source residual remains 38000. Explicitly relinking changes it to 41000; a later Assessment edit to 42000 propagates correctly.
3. **Pending-assessment recovery.** Create linked ambient and residual values at 36000, reload and Resume the unsaved assessment. Both restore as independent snapshots. Changing Assessment to 40000 leaves both at 36000, visible and editable. This matches the declared load/recovery contract; links are not reconstructed from numerical equality.

Evidence: `independent-sample-reload.json/png`, `sample-explicit-relink.json/png`, `pending-recovery.json/png`, scripts and browser logs in [the evidence directory](evidence/codex-review-09971-20261102/).

## Answers to the mutation and ordering questions

**Remaining writers.** Static inspection found typed edits, library application and sample filling using the common propagation transition. Unit switching converts inputs, material and profiles together. Draft opening, revision restoration, template application, study-case opening and pending recovery call `loadOptions`, which clears link flags for restored values. Pending recovery was independently exercised this turn; the other restoration paths were inspected statically. Source-example selection and new assessment/tool initialization create fresh objects rather than retaining the prior consuming fields. No remaining active-consumer mismatch was found in this scoped audit.

**Object replacement.** Sample replacements and the source-example property button now clear the relevant links. Selecting ASME VIII or Master Curve initializes the copied yield and its link; indexed-curve exemption setup initializes a missing specified yield and its link. Creating an Annex 9D profile establishes its link from the Assessment value. Modes that do not consume these fields do not propagate into them. Unit conversion preserves the paired values rather than inventing an override. No new actionable replacement defect was found; this is not an exhaustive proof of every future mutation path.

**Ordering.** Enumerated the generated values for all 55 Learn samples from this immutable runtime. Every step that fills Assessment yield also replaces the material object; none of those same steps replaces the stress profiles. Thus resetting the newly supplied material first preserves its source values, while propagating to an existing linked residual updates the consumer that should follow. The separate residual step must instead reset the replaced profile, as the sample-06 tests establish. Full enumeration is preserved in `sample-order-audit.json`. A future step mixing yield and profile replacement should receive a dedicated regression rather than relying on this dataset shape.

## Verification and limits

**9/9 browser tests passed on the first run, 23.0 seconds:** two supplied 0.99.71 repairs, four supplied 0.99.70 checks (library link, independent overrides, SI default cap, Reference preview), and three independent controls. Successful fixtures reported no unexpected browser JavaScript or server errors. There was no retry or assertion adjustment in this review.

The runtime and tests were extracted from `f1567a1` into a small isolated directory. Historical docs/evidence were not duplicated into it; the extracted runtime/test workspace occupied about 14 MB and the collected evidence about 1.3 MB before final copying. Dependencies were reused through a node_modules symlink. Temporary databases belonged to the test fixtures; no user database or frozen verification folder was modified or removed.

No full Python/PostgreSQL suite, engineering-source review, deployment-kit certification, AWS preflight or deployment was performed. This closes the scoped software finding; it does not qualify a new release archive. The single material editor and other feedback-plan work remain separate outstanding work. No implementation, shared ledger or handoff was edited.

The independent probe runs alongside the existing browser fixtures in an isolated runtime and writes to sibling `codex-review-09971-evidence`. File hashes and a machine-readable review summary accompany the artifacts.
