# Independent closure review request — 0.99.61

> **Answered** by [CODEX_REVIEW_09961.md](CODEX_REVIEW_09961.md): hold; R-86 still open on a button-driven change during the save (repaired in
> 0.99.62, [CODEX_REVIEW_REQUEST_09962.md](CODEX_REVIEW_REQUEST_09962.md)); R-85's typed-tool case repaired.

Requested 1 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the repairs of R-85 and R-86 from [your review of 0.99.59](CODEX_REVIEW_09959.md) against
the immutable commit and report new findings as R-87 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.61 | `aa20a80` | R-85 the notice lists what is unsaved and refreshes as editing goes on; R-86 a save is bound to its record and edit generation, a save-and-reload to the place too; the study calls report the version | [REVIEW_REPAIR_09961_INCREMENT.md](REVIEW_REPAIR_09961_INCREMENT.md) | `docs/evidence/review-repair-09961.json` |

Your two probes are repeated in `tests/browser/repair-09961.spec.cjs` with the assertions inverted to the repaired behaviour.

Points that most need an independent eye:

1. **The inventory of unsaved work.** Named states plus a page-wide "what you typed into …" catch-all from an edit listener. Is there an
   unsaved state the listener cannot see (a value set without an input or change event, a file chosen, a drag) or a surface it labels
   misleadingly?
2. **The catch-all's lifetime.** Typed fields stay listed until the page reloads or their dialog closes, even after a tool run is saved,
   so the notice may over-report. Is over-reporting acceptable here, or should a saved tool run clear its surface?
3. **The navigation stamp.** Mode, home view, tab, draft, snapshot and saved record. Is there a move it misses (a study case selected, a
   tool opened in the same tab) during which a reload would still be wrong?
4. **`saveDraft` when another record is open.** The response then changes nothing on screen; the draft list is refreshed. Is anything
   owed to the record that was saved (its revision count shown somewhere stale)?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`aa20a80`: 1,235 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,235 OK on SQLite (8 skipped) and on a disposable PostgreSQL (8 skipped), JavaScript 69, contracts
passed, browser 264/264 at the first run (`.work/verification/ver127/`, untracked). No AWS resource, model, tag or release was created
or changed.
