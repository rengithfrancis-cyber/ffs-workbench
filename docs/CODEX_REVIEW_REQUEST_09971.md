# Independent closure review request — 0.99.71

Requested 2 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the second repair of R-87 from [your review of 0.99.70](CODEX_REVIEW_09970.md) against the
immutable commit and report new findings as R-89 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.71 | `f1567a1` | R-87: the Learn sample fill is one ordered transition; a replaced material or profile starts unlinked (the sample's own values) and a filled Assessment yield passes through `assessmentYieldChanged` | [REVIEW_REPAIR_09971_INCREMENT.md](REVIEW_REPAIR_09971_INCREMENT.md) | `docs/evidence/review-repair-09971.json` |

Your two reproductions (sample-01 Material step; sample-06 Weld residual step) are repeated in `tests/browser/repair-09971.spec.cjs` with
inverted assertions.

Points that most need an independent eye:

1. **The remaining writers of the Assessment yield.** Typed input, library application and the sample fill now share the transition. Your
   mutation audit inspected the unit conversion (paired), draft loading, revision restoration, template application and study-case opening
   (through `loadOptions`, which clears the flags) statically. Is there a writer left, for instance the own-template "start from this
   assessment" path, a study case applied to the inputs, or the pending-assessment recovery after a reload, that sets `inputs.yield_strength`
   with a consumer still flagged?
2. **Object replacement elsewhere.** The sample fill and the source example's property methods now reset the links when they replace
   `state.material` or `state.profiles`. Is there another replacement of those objects (the toughness-method change creates a new material
   object and re-prefills σmsys with the flag set; the residual-mode change creates a new profile) that keeps a flag the new object did not
   earn?
3. **The ordering claim.** A sample step that fills both the Assessment yield and a material or profile applies the replacements first, then
   the propagation. Is there a sample whose step mixes them where the result would differ from a user doing the same by hand?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`f1567a1`: 1,235 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,235 OK on SQLite (8 skipped) and on a disposable PostgreSQL (8 skipped), JavaScript 69, contracts
passed, browser 306/306 at the first run (`.work/verification/ver138/`, untracked). Both tests of `repair-09971.spec.cjs` fail on a clean
archive of 0.99.70 (`ec8a138`). No deployment kit is built for 0.99.71 while the 0.99.68 kit is in your pre-deploy checks. No AWS resource, model, tag or release was created or changed.

> **Answered** by [CODEX_REVIEW_09971.md](CODEX_REVIEW_09971.md): R-87 closed on both sample-fill repairs and the additional controls (saved/reopened
> overrides, unit changes, deliberate relinking, pending-assessment recovery); no new actionable finding. Not a certification of a deployment kit or of
> engineering applicability; the single material editor remains the owner's decision.
