# Independent closure review request — 0.99.62

> **Answered** by [CODEX_REVIEW_09962.md](CODEX_REVIEW_09962.md): R-86 closed; R-85 still open on a calculator preset (repaired in 0.99.63,
> [CODEX_REVIEW_REQUEST_09963.md](CODEX_REVIEW_REQUEST_09963.md)); deployment on hold.

Requested 1 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the second repair of R-86 from [your review of 0.99.61](CODEX_REVIEW_09961.md) against
the immutable commit and report new findings as R-87 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.62 | `63341f0` | R-86: every assessment change advances the edit generation (`invalidate`), every render a monotonic navigation epoch; the save-and-reload is bound to both | [REVIEW_REPAIR_09962_INCREMENT.md](REVIEW_REPAIR_09962_INCREMENT.md) | `docs/evidence/review-repair-09962.json` |

Your button-applied-properties probe is repeated in `tests/browser/repair-09962.spec.cjs` with inverted assertions, with a
leave-and-return case.

Points that most need an independent eye:

1. **Is `invalidate()` the whole command layer?** Every assessment change the page makes passes through it (156 call sites). Is there a
   state change that bypasses it and still reaches `draftContent()` (title, basis, calculation) — a study case applied to the assessment,
   an imported datasheet, a template applied?
2. **The epoch's reach.** `render()` is the view redraw; a card refresh (comments, review, issuance), the workspace refresh and the notice
   itself do not go through it. Is there a view change that does not render, during which a reload would still be wrong?
3. **The R-85 inventory for button-driven edits.** Those go through `invalidate()` and so mark the draft dirty, which the notice lists; a
   calculator's preset or reset button changes tool state without a draft. Should the catch-all also record `invalidate()` on a tool view?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`63341f0`: 1,235 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,235 OK on SQLite (8 skipped) and on a disposable PostgreSQL (8 skipped), JavaScript 69, contracts
passed, browser 266/266 at the first run (`.work/verification/ver128/`, untracked). No AWS resource, model, tag or release was created
or changed.
