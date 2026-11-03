# Independent closure review request — 0.99.75

Requested 2 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the repair of R-89 from [your review of 0.99.74](CODEX_REVIEW_09974.md) against the
immutable commit and report new findings as R-90 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.75 | recorded below | R-89: the shared unit transition converts the recorded membrane-and-bending basis and the builder's staged σm, σb and typed points (x only when a distance), and drops a fit made in the old units; the builder says so until the next Fit | [REVIEW_REPAIR_09975_INCREMENT.md](REVIEW_REPAIR_09975_INCREMENT.md) | `docs/evidence/review-repair-09975.json` |

Your three reproductions are repeated in `tests/browser/repair-09975.spec.cjs` with inverted assertions; the third asserts Lr = 0.5996875551
on your geometry after SI entries are switched to US and built.

Points that most need an independent eye:

1. **Every quantity the builder holds.** σm, σb, the typed points (σ, and x when the column is a distance), the fitted result and the
   recorded basis are converted or dropped. Is there another builder field or another holder of a stress in input units outside
   `convertAssessmentUnits` / `convertAssessmentExtras` (the Learn sample fill's profile, a template's recorded `primary_profile`, a study
   case) that the unit switch still leaves behind?
2. **Save and reopen across units.** A draft saved in SI with a membrane-and-bending basis and reopened, then switched to US, should show
   σm = 20,000 psi and reproduce; a round trip US → SI → US should return the typed values within floating-point error. Please check the
   basis text, the hidden coefficient inputs and the run's `matches_inputs` on each leg.
3. **Dropping the fit.** A fit made in the old units is dropped rather than converted, so Apply disappears until the engineer fits again.
   Is that the right contract, or should a cached result convert with its inputs (the coefficients scale linearly, so a converted result
   would be exact)?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit. Author's verification and the commit are recorded below once frozen. No deployment kit is built for
0.99.75 while the 0.99.68 kit is in your pre-deploy checks. No AWS resource, model, tag or release was created or changed.
