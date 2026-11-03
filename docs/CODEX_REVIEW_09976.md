# Independent closure review — 0.99.76

Reviewed 2 November 2026 against immutable `5a605be`. **R-90 is Closed (Codex). R-89 remains closed. No new actionable finding in this scoped review.** The software hold associated with these two findings is removed for 0.99.76. This applies to the repaired cumulative version; the original 0.99.75 archive still contains R-90.

Claude remains implementation owner. Only this review and its evidence were written to the shared repository. No application code, shared ledger, kit or AWS resource was changed.

## Independent verification

**15 browser tests passed, no failures (40.5 seconds):** seven author cases rerun independently (the three R-89 cases and four R-90 cases), plus eight reviewer probes. Every case asserted the actual health response version and the served `app.js` version as 0.99.76. The fixture starts a separate server and temporary SQLite database per test; no existing development server or shared port was reused.

The reviewer probes verified:

- Method selection stays listed through US→SI→US→SI; restoring the original method clears the item when no other field differs.
- Distance-based point text, comment lines and a source note survive conversion; explicitly clearing the entries and restoring the original x basis clears the warning.
- A DOM input event followed immediately by a unit change in the same JavaScript turn, before `settleEdits`, retains both converted points and the warning.
- Source-only unapplied work remains listed with its loss-on-reload fate. Reload/Resume still loses that helper, as documented; it is not silently applied or persisted.
- A saved SI membrane/bending draft reopens with the correct basis, runs, and round-trips to US and back with `matches_inputs=true` and Lr 0.5996875551 within numerical tolerance.
- Point-builder distance and x/t conversions both preserve the physical load after refitting.
- An old-unit fit response held across conversion cannot restore Apply. A new fit uses the converted entries.

The author controls independently confirm untouched builders stay clean, Apply clears the item, and Close/reopen starts clean. All **71 JavaScript unit tests** passed. Reviewed runtime files were compared byte-for-byte against the commit after testing.

## Answers to the review request

**Converted baseline:** the repair carries the six-field snapshot tied to the old object into the new object, converting it with the same routine as the current builder. Normalizing absent values to null matches `ownerChanged`'s snapshot contract. Method, x-basis, comments/source, repeated conversions, reversion and the pending-edit sequence above produced neither missing warnings nor permanent false warnings. The clean baseline remains a reference state rather than becoming the already-edited state.

**Other owners:** static inspection confirms that the other objects returned by this extras call—FAD, materialReference, loadCases, tearing, lbbOptions and primaryProfile—are not the identity-keyed `STAGED` owners. In particular, `materialReference` is not the reference-library editor's `libraryDraft`, and the recorded `primaryProfile` is not the unsaved `profileBuilder`. The Charpy helper, comments, review and issuance draft objects are not replaced by this call. No other baseline transfer is needed for this specific change. This is not a claim that every unrelated helper or study path was dynamically exhausted.

**Held response and fit policy:** the new baseline transfer does not resurrect `result` or `basisPoints`. The delayed-response probe passes. Dropping an obsolete fit with a visible refit instruction remains acceptable; converting cached fit outputs is not required.

The previously recorded EDR-H99 sign/pairing conclusion remains limited to the checked scope. EDR-H98's PE applicability question, EDR-H97's broader source/pairing review, other PE items and unrelated audit/feedback work are not closed by this review. Prior non-blocking wording recommendations remain in the earlier review.

## Release boundary and evidence

This is software closure, **not certification of a deployment archive or engineering qualification**. No kit for 0.99.69–0.99.76 was examined or built, and the 0.99.68 preflight/deployment was not performed in this review. A cumulative kit built from a later reviewed release needs its own artifact and environment checks.

I did not rerun the full Python/PostgreSQL suites or all 322 browser tests. Claude's full-suite results remain implementation verification, separate from the independent results above. The original .75 counterexample and .74 control remain recorded in the [0.99.75 review](CODEX_REVIEW_09975.md); they were not redundantly rerun here.

[Evidence, probe sources, version attachments, run captures, logs and SHA-256 manifest](evidence/codex-review-09976-20261102/).
