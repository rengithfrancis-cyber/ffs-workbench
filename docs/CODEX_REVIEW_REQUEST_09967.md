# Independent closure review request — 0.99.67

Requested 1 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the sixth repair of R-85 from [your closure review of 0.99.66](CODEX_REVIEW_09966.md)
against the immutable commit and report new findings as R-87 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.67 | `86cb561` | R-85: owner baselines taken where the clean object is created (after the prefill, before any command); Reply, Resolve and cancel refresh the notice; a submitted comment resets the baseline to what remains | [REVIEW_REPAIR_09967_INCREMENT.md](REVIEW_REPAIR_09967_INCREMENT.md) | `docs/evidence/review-repair-09967.json` |

Your four probes (`docs/evidence/codex-review-09966-20261101/baseline-probes.spec.cjs`) are repeated in `tests/browser/repair-09967.spec.cjs`
with inverted assertions, without the tab render your probes needed, plus a reply added during the notice.

Points that most need an independent eye:

1. **Other commands that mutate an owner without an input event.** The target commands were the ones found; the review card's dispositions
   and the issuance form are input-driven. Is there another button-driven mutation of a declared owner (a preset, a "use this" link, a
   dialog returning a value) between its creation and the first notice, or while the notice is visible?
2. **The post-submit baseline for comments.** After a successful add the clean state is the retained draft with an empty body and no
   target. Is that the right contract when the author name or anchor was changed during the save (they are then treated as clean although
   the comment just added carried the earlier values)?
3. **Owners created outside the sites instrumented.** The baseline falls back to first observation. Is there a creation path for the five
   in-place owners other than the review card, the comments card, the issuance card, the profile button and the helper binding?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`86cb561`: 1,235 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,235 OK on SQLite (8 skipped) and on a disposable PostgreSQL (8 skipped), JavaScript 69, contracts
passed, browser 285/285 at the first run (`.work/verification/ver133/`, untracked). No AWS resource, model, tag or release was created or
changed.

> **Answered** by [CODEX_REVIEW_09967.md](CODEX_REVIEW_09967.md): the thread-target cases repaired; R-85 still open (the post-submit comment baseline
> took post-await state and the open draft: a name or role edited during the save read as clean, a save on record A rebaselined record B), repaired
> in 0.99.68 ([CODEX_REVIEW_REQUEST_09968.md](CODEX_REVIEW_REQUEST_09968.md)); deployment on hold.
