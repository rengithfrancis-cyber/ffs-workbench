# Independent closure review request — 0.99.64

Requested 1 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the third repair of R-85 from [your closure review of 0.99.63](CODEX_REVIEW_09963.md)
against the immutable commit and report new findings as R-87 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.64 | `add995c` | R-85: staged helper work (measured-flaw entries, multiple-flaw rows, policy edits, a library entry) inventoried by state with its real fate; a touched tab is never assumed covered by the draft save | [REVIEW_REPAIR_09964_INCREMENT.md](REVIEW_REPAIR_09964_INCREMENT.md) | `docs/evidence/review-repair-09964.json` |

Your helper probe is repeated in `tests/browser/repair-09964.spec.cjs` with inverted assertions.

Points that most need an independent eye:

1. **Is the staging list complete?** Measured-flaw draft, multiple-flaw rows, policy draft and library draft are the staged objects
   found (`state.*Draft` and `state.multipleFlaws`). Is there other work on the page that neither the draft save nor the calculator
   baselines nor these cover (a load-case being edited, a study case form, a template dialog)?
2. **The helper flag.** Edits inside the measured-flaw fields and the multiple-flaw table are flagged; with a dirty draft, other edits on
   the tab are taken as assessment fields the save carries. Is there an assessment-tab control whose entries the save does not carry?
3. **Fate wording.** The helper items say they are lost on reload unless applied first, and "Save the draft and reload" still reloads
   with them listed. Should that button refuse while an unapplied helper item exists, or is the explicit warning the right contract?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`add995c`: 1,235 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,235 OK on SQLite (8 skipped) and on a disposable PostgreSQL (8 skipped), JavaScript 69, contracts
passed, browser 272/272 at the first run (`.work/verification/ver130/`, untracked). No AWS resource, model, tag or release was created
or changed.

> **Answered** by [CODEX_REVIEW_09964.md](CODEX_REVIEW_09964.md): the measured-flaw repair complete; R-85 still open (primary-profile points and source and
> Charpy helper entries omitted beside a dirty draft, an untouched library form warned; the tab still taken as covered), repaired in 0.99.65
> ([CODEX_REVIEW_REQUEST_09965.md](CODEX_REVIEW_REQUEST_09965.md)); deployment on hold.
