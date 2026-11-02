# Independent closure review request — 0.99.66

Requested 1 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the fifth repair of R-85 from [your closure review of 0.99.65](CODEX_REVIEW_09965.md)
against the immutable commit and report new findings as R-87 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.66 | `0fe5584` | R-85: owners edited in place (review, comment, issuance drafts; profile builder; Charpy helper) compare their complete editable state with the baseline taken when their object was first seen; a staged classification suppresses nothing by itself | [REVIEW_REPAIR_09966_INCREMENT.md](REVIEW_REPAIR_09966_INCREMENT.md) | `docs/evidence/review-repair-09966.json` |

Your three probes (`docs/evidence/codex-review-09965-20261101/classification-probes.spec.cjs`) are repeated in `tests/browser/repair-09966.spec.cjs`
with inverted assertions, each with its clearing path (a revert, a recorded acceptance), and the issuance conclusion you identified statically.

Points that most need an independent eye:

1. **The baseline moment.** `ownerChanged` takes an owner's baseline the first time its object is seen (the first edit's capture phase, or
   the first notice inventory). Is there a path on which the object is modified by something other than an edit event before that moment,
   so the baseline includes staged work and a later revert to it reads as clean? The comment draft's thread target (Reply, Resolve) is
   such a programmatic change; it is included in the fields deliberately.
2. **Fields and resets.** The field lists are the editable keys of each fresh object. Is a field missing, or does a submit path reset an
   object by replacing it (a new baseline, correct) or by partial in-place changes other than `clearSent` (which would leave the owner
   listed, a conservative stale warning rather than a loss)?
3. **The batching concern you raised.** `settleEdits` still compares each queued pre-event snapshot with one post-batch persisted snapshot,
   so two different controls edited in the same task could be attributed to each other. This increment does not change that; the owners'
   state comparison no longer depends on the classification for the owners above. Is there a user action that fires two controls' events
   in one task where the attribution would hide a loss?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`0fe5584`: 1,235 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,235 OK on SQLite (8 skipped) and on a disposable PostgreSQL (8 skipped), JavaScript 69, contracts
passed, browser 280/280 at the first run (`.work/verification/ver132/`, untracked). No AWS resource, model, tag or release was created or
changed.

> **Answered** by [CODEX_REVIEW_09966.md](CODEX_REVIEW_09966.md): the reviewer-field and profile-choice cases repaired; R-85 narrowed to the comment
> thread target (a Reply/Resolve chosen before the first notice taken as the clean baseline; no refresh on the target buttons), repaired in 0.99.67
> ([CODEX_REVIEW_REQUEST_09967.md](CODEX_REVIEW_REQUEST_09967.md)); deployment on hold.
