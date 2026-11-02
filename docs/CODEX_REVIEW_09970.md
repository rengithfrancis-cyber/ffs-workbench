# Independent closure review of 0.99.70

Application commit `381e13a`; review request `ec8a138`. Reviewed 2 November 2026 UTC using an isolated archive, Chromium and disposable SQLite databases.

**Disposition: R-88 closed; F2-3d closed on the tested Reference paths; R-87 remains open (P2), with the original library path repaired but the sample-fill paths incomplete.** This is a continuation of the same linked-yield finding, not a new R-89. No deployment qualification is implied.

## R-87 remains open because sample filling bypasses the transition and link resets

**Locations:** `web/app.js:2746`, `:2752`, `:2753` in `fillSampleStep`; the linked display around `:2942`; `assessmentYieldChanged` around `:2959`.

The typed-input and library handlers now share a transition and their supplied regression tests pass. However, the Learn panel's **Fill these values for me** command still writes Assessment inputs directly and replaces material/profile objects without resetting their link flags.

### Reproduction A Assessment yield changes but the linked residual yield stays stale

1. Start Learn sample `sample-01`, complete its walk and initial run.
2. Change Assessment yield to **30000 psi**.
3. Choose Annex 9D residual stress. Its new linked yield is 30000 psi. Enter synthetic source and applicability evidence.
4. Select journey step **Material and toughness**, then **Fill these values for me**. The sample restores Assessment yield to **38000 psi** and supplied toughness.
5. Return to Material & stress. Annex 9D still contains **30000 psi**, with its input hidden and the display explicitly saying **“Base-material yield = 30,000 psi, the Assessment yield strength”**.
6. Save the draft. The accepted saved calculation contains `inputs.yield_strength=38000` and `stress_profiles.residual.yield_strength=30000`.

This is not merely a stale DOM line: the conflicting values are persisted. Different yield quantities can legitimately have different values, but this control explicitly claims a live link to the Assessment value. That contract is broken here.

Evidence: `sample-stale-link.json` contains the saved draft response and display text; `sample-stale-link.png` shows the sample's 38000 value alongside the derived residual display. The independent browser probe captures both input values before saving.

### Reproduction B A replacement profile inherits a previous profile's link

1. Complete Learn sample `sample-06`.
2. Set Assessment yield to **30000 psi** and explicitly relink the residual yield using **Use the Assessment yield strength**.
3. Select journey step **Weld residual**, then **Fill these values for me**. The source profile replaces the current profile with its own **38000 psi**, but the earlier live-link flag survives. Assessment remains 30000.
4. The display now claims **“38,000 psi, the Assessment yield strength”** even though Assessment is 30000.
5. Type **41000 psi** in Assessment. The just-applied sample profile's 38000 value becomes **41000**, because it inherited the prior object's flag.

Evidence: `sample-profile-replacement.json/png` and the second sample browser probe. Resetting links in **Load this example’s property methods** does not cover this separate Learn command.

**Repair direction:** make `fillSampleStep` use the same Assessment-yield transition when it changes that input; after replacing material/profile objects, establish their link state from an explicit source contract rather than carrying the old object's flags. Treat application of the whole sample step as one ordered transition so a later replacement cannot undo propagation or inherit an unintended binding. Maintain independent entered values. Add both sequences to the regression suite. Do not restore equality-based linking or merely change the label to conceal the mismatch.

The claim that every Assessment-yield change now passes through the transition is therefore not yet true. The missing paths already existed; this review does not claim the helper itself introduced the whole defect. Rendering by flags alone now makes correct mutation coverage especially important.

## R-88 closed on independent numeric comparison

The cap display derives from `100000 * sifFactor` and shows **109.88 MPa√m**, identifying the converted 100 ksi√in basis. The independently executed SI indexed-curve run retains the exact effective default **109.88434941087547 MPa√m**. The live Kmat preview displays **109.9** using its existing four-significant-figure formatter; that is consistent rounding, not the old hardcoded 110 default.

Evidence: `preview-and-cap.json/png`, the supplied R-88 test, and the independent preview/run comparison. No engine-default change was needed.

## F2-3d closed on the tested Reference workflows

All nine Reference examples opened, calculated their initial published case, and displayed a populated material completeness strip and numeric Kmat. Each strip reported its material inputs ready; no spurious missing material item appeared. The nine-case local browser sweep completed in 4.5 seconds, which is functional evidence, not a production-performance benchmark.

On edited Reference Example 9.5, indexed KIC/no hydrogen with supplied Tref=0 °F and T=50 °F showed **89.56 ksi√in** before Run; the run gave **89.5600166064646 ksi√in**. Raising temperature and switching to SI also produced a preview consistent with the capped run above. The new supplied test now checks a numeric preview rather than just the word Kmat.

Evidence: `reference-initial-sweep.json/png`, `preview-and-cap.json/png` and browser logs. This closure addresses the reported live-toughness/completeness gap; it does not certify every possible Reference editing combination or engineering assumption.

## Mutation audit answers

- Typed input and library application: repaired on the supplied linked and independent-override cases.
- Learn sample filling: two uncovered transitions above; R-87 cannot close yet.
- Unit conversion: inspected the paired conversion of inputs/material/profiles; it preserves values together rather than calling the typed-value helper. No new counterexample found in this review; the earlier unit-round-trip control remains relevant.
- Draft loading, revision restoration, template application and study-case opening: inspected their calls to `loadOptions`, which clears the link flags for loaded snapshots. These were static checks, not independent end-to-end tests of each path this turn.
- Source-example property methods: now clear both flags and override visibility. Learn's separate source-profile replacement still needs the corresponding ownership/reset rule.

## Verification and scope

The combined initial browser run had **16 passed and one failed**. The failure was my independent probe expecting two decimal places in the Kmat preview, whose existing formatter uses four significant figures: it correctly showed 109.9 rather than 109.88. After correcting that assertion, the numeric comparison passed. A new profile-replacement probe passed its fault-reproduction assertions in the same follow-up run (**2/2**).

Across those runs: **14 supplied tests passed and four independent scenarios completed**. Two independent scenarios deliberately assert the remaining fault; their passing does not mean R-87 is fixed. Logs preserve the initial harness mismatch and follow-up. No full Python/PostgreSQL suite, release-kit check, source qualification or AWS operation was performed for this focused review.

The single material editor remains planned work, distinct from these repairs. The recommendation remains to complete it with separate engineering quantities and clear provenance. This review changes no implementation, ledger, handoff or user data.

Evidence directory: [codex-review-09970-20261102](evidence/codex-review-09970-20261102/). The independent script runs beside the existing browser fixtures in an isolated archive and writes to sibling `codex-review-09970-evidence`.
