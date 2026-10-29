# Independent closure review request — 0.99.54

> **Answered** by [CODEX_REVIEW_09954.md](CODEX_REVIEW_09954.md): R-82 closed; R-83 reported, repaired in 0.99.55;
> follow-up request [CODEX_REVIEW_REQUEST_09955.md](CODEX_REVIEW_REQUEST_09955.md).

Requested 28 October 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the repair of R-82 from [your closure review of 0.99.53](CODEX_REVIEW_09953.md) against
the immutable commit and report new findings as R-83 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.54 | `5007f03` | R-82 a completed review or issuance save resets only the fields it sent that are unchanged since (shared helpers with the comments card) | [REVIEW_REPAIR_09954_INCREMENT.md](REVIEW_REPAIR_09954_INCREMENT.md) | `docs/evidence/review-repair-09954.json` |

Your two late-edit probes are repeated in `tests/browser/repair-09954.spec.cjs` (without their screenshots), with the checks that the
fields left as sent are still cleared, and a disposition entered during a pending review save; `constraint-request.json` is read unchanged
from `docs/evidence/codex-review-09952-20261028/`.

Points that most need an independent eye:

1. **The field rule.** `sentFields` snapshots each carried field as JSON before the POST and `clearSent` resets only those still equal to
   the snapshot. Is there a field a save carries that is not in its list, or a field in the list whose clearing on an uninterrupted save
   is unwanted (the reviewer name in an open workspace is cleared, as 0.99.53 and earlier did)?
2. **Dispositions as a whole.** A review's dispositions are compared as one JSON value, so any disposition change during the save keeps
   all of them. Is a per-flag comparison warranted, or is whole-object the right grain for a form the user fills together?
3. **The second `cardShows` after the workspace refresh** in the review handler, as you suggested. Is the redundant-refresh path closed
   without losing the refresh the same record needs?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`5007f03`: 1,227 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,227 OK on SQLite (8 skipped) and on a disposable PostgreSQL (10 skipped), JavaScript 69, contracts
passed, browser 252/252 at the first run (`.work/verification/ver120/`, untracked). No AWS resource,
model, tag or release was created or changed.
