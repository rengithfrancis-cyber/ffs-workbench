# Independent closure review request — 0.99.55

> **Answered** by [CODEX_REVIEW_09955.md](CODEX_REVIEW_09955.md): R-83 closed, 0.99.55 cleared for a fresh PE-evaluation deployment preflight;
> R-84 (P3, test maintenance) reported, repaired in 0.99.56; follow-up request [CODEX_REVIEW_REQUEST_09956.md](CODEX_REVIEW_REQUEST_09956.md).

Requested 28 October 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the repair of R-83 from [your closure review of 0.99.54](CODEX_REVIEW_09954.md) against
the immutable commit and report new findings as R-84 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.55 | `d88a8a4` | R-83 a comment's text and thread target treated as one composition; the target is cleared only when the text is unchanged and no Reply/Resolve/cancel was chosen since the save started | [REVIEW_REPAIR_09955_INCREMENT.md](REVIEW_REPAIR_09955_INCREMENT.md) | `docs/evidence/review-repair-09955.json` |

Your two probes are repeated in `tests/browser/repair-09955.spec.cjs` (without their screenshots and stored JSON), with a control for the
uninterrupted save and a cancel chosen during a save; `constraint-request.json` is read unchanged from
`docs/evidence/codex-review-09952-20261028/`.

Points that most need an independent eye:

1. **The composition rule.** Text changed since Submit keeps the whole composition, target included; text unchanged clears the text and
   clears the target only if no target was chosen since (`targetTurn`). Is there a sequence in which the user's chosen target is still
   lost, or one in which a stale target is kept against the user's intent (for instance Resolve chosen, then text typed, then the earlier
   reply save completing)?
2. **The counter versus value equality.** The target counter is per draft and advanced by Reply, Resolve and cancel only. Is there another
   way the target changes (sign-in or sign-out resets the draft whole) that should advance it?
3. **The retained clearing.** After an uninterrupted reply save the form returns to "New comment", as before. Is that still the right
   default, or should a completed reply keep the thread selected for a follow-up?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`d88a8a4`: 1,227 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,227 OK on SQLite (8 skipped) and on a disposable PostgreSQL (10 skipped), JavaScript 69, contracts
passed, browser 255/255 at the first run (`.work/verification/ver121/`, untracked). No AWS resource,
model, tag or release was created or changed.
