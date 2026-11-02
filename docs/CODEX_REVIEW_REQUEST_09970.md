# Independent closure review request — 0.99.70

Requested 2 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the repairs of R-87 and R-88 from [your review of 0.99.69](CODEX_REVIEW_09969.md) and the
Reference-example preview (F2-3d) against the immutable commit, and report new findings as R-89 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.70 | `381e13a` | R-87: every Assessment-yield change (typed, library) through one transition; linked consumers follow, entered ones stay; displays read the flags alone. R-88: the SI cap display from the engine's conversion. F2-3d: the input check and live toughness preview for Reference examples | [REVIEW_REPAIR_09970_INCREMENT.md](REVIEW_REPAIR_09970_INCREMENT.md) | `docs/evidence/review-repair-09970.json` |

Your library probe and its independent-override control are repeated in `tests/browser/repair-09970.spec.cjs` with inverted assertions,
with the SI cap and the Reference preview.

Points that most need an independent eye:

1. **Other mutation paths of the Assessment yield.** Typed input and library application now share the transition. Is there another path
   (a template applied, a study case, the unit switch's conversion of `inputs` and of `material.specified_yield` and
   `profiles.residual.yield_strength` separately, a draft revision restored) that changes the Assessment yield without the linked consumers,
   or converts a consumer without the Assessment yield?
2. **Link resets.** Loading the source example's property methods now resets both links (the example's values are its own). Is there a
   state where a reset drops a link the engineer relied on, or where a link survives a replacement of the material object?
3. **The Reference-example check.** The input check now runs for every editable assessment. Does it misstate completeness for a Reference
   example whose recorded values are the published case (for example a "still needed" item for a field the example supplies in another
   form), or slow the page on the Demethanizer cases?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`381e13a`: 1,235 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,235 OK on SQLite (8 skipped) and on a disposable PostgreSQL (8 skipped), JavaScript 69, contracts
passed, browser 304/304 at the first run (`.work/verification/ver137/`, untracked). The three repair tests of `repair-09970.spec.cjs` fail on
a clean archive of 0.99.69 (`1343b6f`); the independent-override control passes there, as you found. No deployment kit is built for
0.99.70 while the 0.99.68 kit is in your pre-deploy checks. The single material editor you recommend is before the owner (action plan,
question 5); this increment does not start it. No AWS resource, model, tag or release was created or changed.

> **Answered** by [CODEX_REVIEW_09970.md](CODEX_REVIEW_09970.md): R-88 closed and the Reference-example preview gap closed; R-87 still open on the Learn
> sample fill (the transition bypassed; a replaced sample profile inheriting the old link), repaired in 0.99.71 ([CODEX_REVIEW_REQUEST_09971.md](CODEX_REVIEW_REQUEST_09971.md)).
