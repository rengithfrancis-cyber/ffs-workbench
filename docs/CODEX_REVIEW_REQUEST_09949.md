# Independent review request — 0.99.49

> **Answered** by [CODEX_REVIEW_09949.md](CODEX_REVIEW_09949.md): three points verified, R-72–R-76 reported; repaired in 0.99.50;
> follow-up request [CODEX_REVIEW_REQUEST_09950.md](CODEX_REVIEW_REQUEST_09950.md).

Requested 28 October 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the repairs from the owner's feedback document (`docs/evidence/owner-feedback-20261028/`)
against the immutable commit, and report new findings as R-72 onward (R-72 onward is also reserved for your review of 0.99.48 if it is
still open).

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.49 | `38f336b` | Owner feedback: one place for each input; σmsys unit guard; toughness preview; offered loadings; Annex 9D from the declared weld and the pressure method | [OWNER_FEEDBACK_09949_INCREMENT.md](OWNER_FEEDBACK_09949_INCREMENT.md) | `docs/evidence/review-repair-09949.json` |

Points that most need an independent eye:

1. **The σmsys floor (EDR-H91).** 10 ksi / 69 MPa refuses a unit mistake without touching any real steel. Is a floor the right instrument,
   and is the value right? The 0.99.48 behaviour for Figure 2 (Tref −78 °F, Kmat at the cap) is reproduced by the new test.
2. **Adopting full Eq. 9B.187 with the profile (EDR-H92).** The method changes on the user's choice of a profile, with a status message
   and a note, and only when both coefficient rows are present. Is that within "never silently changed"? The engine refusal is unchanged.
3. **The toughness preview.** It stands in for the evidence texts and sets the profiles aside. Can a preview differ from the run's
   toughness for any method (Annex 9H constraint, Master Curve length L from c, the upper-shelf cap)?
4. **The 9D weld from the declaration** when the route does not accept that weld (the choice falls back to the route's typical weld, as
   before). Is the no-weld note the right answer when the declaration says *No weld*?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`38f336b`: 1,207 run, no failures, 9 skipped; the extra skip needs a `.git` directory). The first full
browser run found a fifth test that needed the folded derivation opened (`browser-run-first.log`); the frozen run is the clean rerun.
No AWS resource, model, tag or release was created or changed.
