# Independent review request — 0.99.69

Requested 2 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review it against the immutable commit and report findings as R-87 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.69 | `502d092` | Owner feedback round 2, F2-1 and F2-3c: the Annex 9F specified minimum yield, the Annex 9D base-material yield and the upper-shelf cap are shown as derived while linked, with explicit override and relink; the 9D link is an explicit flag | [FEEDBACK2_09969_INCREMENT.md](FEEDBACK2_09969_INCREMENT.md) | `docs/evidence/feedback2-09969.json` |

This increment follows the reuse and override rules of your [implementation plan](CODEX_FEEDBACK_2_IMPLEMENTATION_PLAN.md) for the three
fields; it does not move fields between tabs (your first increment's single material editor is put to the owner as question 5 of the
[action plan](USER_FEEDBACK_2_ACTION_PLAN.md)).

Points that most need an independent eye:

1. **Numerical invariance.** No request value should change for unchanged inputs: the hidden inputs keep their values, the engine reads the
   same fields. Please check a derived-then-entered-then-relinked σmsys, a 9D yield across a unit round trip, and a cap override cleared
   (blank, the default cap applies, provenance "default") against the recorded run.
2. **The link flags.** `yieldLinked` (0.99.49–0.99.51) and the new `residualYieldLinked`: set when the value is copied from the Assessment
   yield, cleared by any entry and on loading a record, restored only by the relink button. Is there a path (library apply, preset, unit
   change, method switch, draft load) that leaves a flag set while the value is independent, or clears it while the value should follow?
3. **Stale derived displays.** The derived line is rendered from state at render time; the Assessment yield edits re-render through
   `invalidate`. Is there an edit of the Assessment yield that does not re-render the Material & stress tab while it is open, leaving a
   derived value shown that the request no longer carries?
4. **The designation reference (your audit).** Basis & revisions now refers to the designation for a new assessment or a general draft and
   keeps its input for a Reference-example draft, whose Assessment tab shows the designation read-only. Is there a state in which neither
   view offers an editor, or both do?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`502d092`: 1,235 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,235 OK on SQLite (8 skipped) and on a disposable PostgreSQL (8 skipped), JavaScript 69, contracts
passed, browser 300/300 at the first run on the final tree (`.work/verification/ver136/`, untracked; `ver135`, 298/298 on the tree before the
designation reference and the two audit tests were added, is superseded). All ten tests of `feedback2-09969.spec.cjs` fail on a clean archive
of 0.99.68 (`b0625f9`). No deployment kit is built for 0.99.69 while the 0.99.68 kit is in your pre-deploy checks. No AWS resource, model,
tag or release was created or changed.

> **Answered** by [CODEX_REVIEW_09969.md](CODEX_REVIEW_09969.md): R-87 (P2, a library material left the linked yields stale and still linked) and R-88 (P3, the SI
> default-cap display) found; the ten tests passed; the single material editor still recommended. Repaired in 0.99.70 ([CODEX_REVIEW_REQUEST_09970.md](CODEX_REVIEW_REQUEST_09970.md));
> the editor is before the owner (action plan, question 5).
