# Independent closure review request — 0.99.63

> **Answered** by [CODEX_REVIEW_09963.md](CODEX_REVIEW_09963.md): the calculator repair complete; R-85 still open on unapplied measured-flaw entries with a
> dirty draft (repaired in 0.99.64, [CODEX_REVIEW_REQUEST_09964.md](CODEX_REVIEW_REQUEST_09964.md)); deployment on hold.

Requested 1 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the second repair of R-85 from [your closure review of 0.99.62](CODEX_REVIEW_09962.md)
against the immutable commit and report new findings as R-87 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.63 | `328f624` | R-85: every calculator's form state is compared with the baseline recorded when it first appeared, so presets, imports, resets and unit switches are inventoried; the catch-all is reworded and deduplicated | [REVIEW_REPAIR_09963_INCREMENT.md](REVIEW_REPAIR_09963_INCREMENT.md) | `docs/evidence/review-repair-09963.json` |

Your preset probe is repeated in `tests/browser/repair-09963.spec.cjs` with inverted assertions.

Points that most need an independent eye:

1. **Coverage of the form map.** `TOOL_FORMS` names 21 form objects for the 21 calculators (the tool-state list plus the Level 1 and
   fatigue-growth forms). Is there calculator input kept outside those objects (a multiple-flaws table, a rainflow block, a loaded file)?
2. **The baseline moment.** A baseline is recorded by the render that creates the form. Is there a path that creates and changes a form
   before any render (a deep link that applies a preset), which would make the preset the baseline?
3. **Over-reporting after a save.** A saved tool run does not reset the baseline, so the notice keeps listing the calculator with the
   note that a saved tool run is kept on the server. Acceptable, or should the save reset the baseline to the saved inputs?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`328f624`: 1,235 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,235 OK on SQLite (8 skipped) and on a disposable PostgreSQL (8 skipped), JavaScript 69, contracts
passed, browser 268/268 at the first run (`.work/verification/ver129/`, untracked). No AWS resource, model, tag or release was created
or changed.
