# Independent review of 0.99.69

Reviewed application commit `502d092`, request `1343b6f`, on 2 November 2026 UTC. **Changes required: R-87 (P2) and R-88 (P3).** The new controls reduce repeated entry, but library application leaves inconsistent link state. The single material editor remains undelivered.

Evidence: [review artifacts](evidence/codex-review-09969-20261102/). Tests ran from an isolated archive with disposable SQLite databases and Chromium. No implementation, ledger, shared handoff, production data or AWS resource was changed. This does not alter the previous focused closure of 0.99.68 or certify a deployment kit.

## R-87 P2 Library application leaves linked yields stale and labelled independent while later edits overwrite them

**Locations:** `web/app.js:3097` (`library-apply` handler); `:1457` and `:1460` (typed-yield propagation); `:2935`–`:2955` (derived display, relink visibility and entered-value label).

Reproduction on the actual UI:

1. Add a synthetic library material with minimum yield 45000 psi, minimum tensile 70000 psi, medium-carbon group and source references.
2. Open Reference Example 9.5; select automatic Table 9B coefficients and Table 9.3 interaction. Select ASME VIII toughness and Annex 9D residual stress, supplying their source/evidence text. Both yield consumers start linked to Assessment's 38000 psi.
3. Apply the library material at the example's 50 °F. Assessment becomes **45422.44197873947 psi**; both the Annex 9F and Annex 9D yield values remain **38000 psi**.
4. The derived displays disappear. Both numeric inputs become visible. The 9F label says **“Entered: the specified minimum at ambient”**, although no independent value was entered. Neither consumer offers its relink button.
5. Run: the stale 38000 values are actually consumed. The recorded toughness is 72228.33979 psi√in and the residual coefficient row starts at 59040 psi.
6. Return to Assessment and type 46000 psi. Both supposedly independent inputs silently become **46000 psi**.

The library handler assigns `state.inputs.yield_strength` directly but neither propagates nor detaches the consumers. Their flags remain true. Rendering requires both the flag and numerical equality for a derived display, while relink visibility uses the flag alone. The UI therefore portrays independent values whose next edit still follows the Assessment field. This is observable request/result behavior, not only a display lag.

**Regression boundary:** the 9F library-update inconsistency is inherited. A separate 0.99.68 countercheck confirms that after the same library application and 46000 typed edit, its 9D residual value stays at 38000 because the old equality-based propagation has already detached. In 0.99.69, `residualYieldLinked` remains true and overwrites it. Thus the new explicit residual flag extends the inconsistency to the residual calculation. The old behavior is not proposed as the repair: numerical equality is not a valid link contract either.

**Repair direction:** route every Assessment-yield mutation, including library application, through a shared transition that honors the recorded choice. An actively linked consumer must either update consistently or explicitly detach with accurate provenance and visible controls. An independently entered value must stay independent. Keep display state, stored values and flags consistent; do not label a copied/stale value “Entered” or leave a hidden live link. This is a software-contract correction, not a recommendation that ambient, assessment and weld yield are physically interchangeable.

**Evidence:** `library-stale.json/png`, `library-overwrite.json/png`, `old-09968/library-overwrite.json`, browser scripts and logs. The independent-override control passed: entered 36000/38000 values survived library application and a later 46000 Assessment edit.

## R-88 P3 SI default cap display uses a different value from the effective engine default

**Location:** `web/app.js:2944`; compare the unchanged default resolution in `backend/ffs/properties.py:387` and its recorded `upper_shelf_toughness`.

The new derived display hardcodes **“Cap 110 MPa√m applies”**. The indexed-curve engine instead uses the converted 100 ksi√in default: **109.88434941087547 MPa√m**. The existing help correctly describes conversion from the US default, so the new display conflicts with the effective value.

Independent UI probe: Reference Example 9.5, indexed KIC/no hydrogen, supplied Tref=0 °F, T=300 °F, complete evidence; switch to SI and run. Default Kmat is 109.88434941087547. Reveal the override and type the displayed 110; run now gives Kmat=110 with user-override provenance. Clearing restores the exact default and default provenance. The difference is approximately 0.105%, so this is a low-priority effective-value/precision defect, not evidence of a new engineering formula error.

**Repair direction:** obtain the displayed default from the same conversion/effective-value source used by the resolver, using the product's display precision, or clearly label a coarse figure as approximate and expose the actual effective cap. Keep default and override provenance distinct. Do not change the engine default to match the UI constant as a cosmetic fix. The shared rendering branch is also used by the Master Curve cap; the browser counterexample exercised indexed toughness.

**Evidence:** `si-cap.json/png`; the same probe checks clearing and the restored default record.

## Answers to the review request

1. **Numerical invariance:** unchanged input requests still use unchanged engine code, but the linked-yield workflow is not invariant across library application followed by editing (R-87). Default-cap clearing preserves the default result/provenance; the SI display has R-88.
2. **Link flags:** explicit override, same-number entry, loaded independent snapshots, and the tested unit round trip work. Library application leaves a link flag set with a mismatched value. The fix must cover all mutation paths, not add another equality inference.
3. **Stale displays:** library application re-renders, but produces misleading independent-entry displays with live flags. This is more specific than an old number left in an unrefreshed DOM node.
4. **Designation:** the supplied generic-draft browser case passes and its Edit link focuses the Assessment field. Static inspection shows Reference-example drafts retain their Basis input because Assessment is read-only for designation. No new actionable designation finding in this scoped check; not every snapshot/context combination was independently exercised.

## Plan alignment and remaining work

This is a partial delivery of duplicate-field optimization. It removes some repeated input boxes while values are linked and makes the designation editor unique for the tested generic-draft path. It does **not** implement the proposed single material editor, move supplied Kmat next to its method, or move uniform residual stress next to its profile selector. It also leaves the Reference live-preview defect from the reproduction report for a later increment.

The recommendation remains to consolidate the editor. Updating browser selectors is implementation effort, not evidence that the proposed workflow is unsuitable. The prior user request explicitly prioritized minimizing duplicate fields; the remaining restructure should be presented as outstanding plan work, with its scope clear. This review does not implement it or treat a proposed plan as blanket authorization for engineering changes.

The phrase “derived” should be used carefully: using the assessment-temperature yield for an ambient minimum or a residual yield basis is a copied/shared assumption, not a physical derivation. Keep the basis visible and preserve independent entries. The broader Table 9.2 applicability decision and other engineering reviews remain separate.

One test-quality issue: the supplied first test claims the toughness resolves but asserts only that `#material-preview` contains “Kmat”. The unchanged Reference placeholder also contains that word. A resolved-preview assertion needs a numeric value and agreement with the corresponding run; this test cannot close the known Reference-preview gap.

## Verification

- Ten supplied `feedback2-09969.spec.cjs` cases passed.
- Four independent cases passed their observed-behavior assertions: library-link defect; independent override control; linked US/SI round trip plus clear/relink; SI cap discrepancy plus clear/default control.
- Combined run: **14/14**, first run, 26.4 seconds. The defect probes deliberately assert the reproduced fault; their passing does not mean the application is correct.
- One additional 0.99.68 comparison probe passed with the old residual outcome explicitly asserted.
- No Python/PostgreSQL full-suite, release-manifest qualification or AWS check was rerun for this focused frontend review. The author's broader suite counts remain author evidence.

Source commits, logs, screenshots, result records and scripts are preserved in the evidence directory with a SHA256 manifest. The independent script expects the existing browser fixtures and a sibling `codex-review-09969-evidence` output directory when run from an isolated archive.
