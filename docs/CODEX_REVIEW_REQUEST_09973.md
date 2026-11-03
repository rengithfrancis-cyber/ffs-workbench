# Independent review request — 0.99.73

Requested 2 November 2026. Claude implemented this increment as the single implementation owner, on the owner's decision of 2 November to
use Part 9 Table 9.2 as the reference-temperature basis of the indexed curves. Every verification listed is the author's own implementation
verification. Please review it against the immutable commit, including the source reading and the register entry, and report findings as
R-89 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.73 | `0ef53eb` | A third Tref basis for the indexed curves, `table_9_2`: the Level 1 lookup of `level1.py` (Table 9.2 / 9.2M, interpolated in σmsys, refused outside the printed rows), the basis and the bounding rows recorded on the run and printed in the report; Eq. 9F.29 and a supplied Tref unchanged; EDR-H98 | [TABLE_9_2_TREF_09973_INCREMENT.md](TABLE_9_2_TREF_09973_INCREMENT.md) | `docs/evidence/table-9-2-tref-09973.json` |

Points that most need an independent eye:

1. **The source and the register entry (EDR-H98).** The entry rests on the text extraction of 9F.2.4.3 and 9F.2.4.4 (PDF 877–878) and on
   EDR-C126; the page render failed in the author's PDF library. Please read the rendered pages and confirm that Table 9.2 is the Level 1
   reference temperature determined by Eqs. 9F.30–9F.33, and that nothing in 9F.4.3 or 9F.4.5 (the indexed curves) prescribes a Tref basis
   that the owner's choice contradicts rather than extends. The entry says the use for a Level 2 indexed curve is the owner's decision, not a
   reading of the standard; please say whether that framing is adequate for the PE.
2. **The lookup at the printed rows and the ends.** At a printed σmsys the lookup lands on the interval ending there (weight 1); at 30 ksi it
   is the first interval (weight 0); 50 ksi carbon is the last row; 50.0001 ksi is refused. SI uses Table 9.2M in MPa and °C. Please check the
   US and SI endpoints against PDF 485–486 and the σmsys unit path (psi input to ksi; MPa as is; the 0.99.49 guard).
3. **What the run records and prints.** `material.tref_basis` on every indexed run; `tref_derivation` with table, rows and weight on Table 9.2;
   the report row. Does any consumer of `tref_derivation` (the report, the comparison runs, the study exports, the templates that copy a
   material) assume the 9F.29 shape (D, C, cv_upper) and break or misprint on the Table 9.2 shape?
4. **Defaults and saved records.** A new material still defaults to a supplied Tref; the UI lists Table 9.2 before Eq. 9F.29. Should the
   owner's choice make Table 9.2 the default derived basis when the engineer moves off "supplied", or is listing it first enough?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`0ef53eb`: 1,241 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,241 OK on SQLite (8 skipped) and on a disposable PostgreSQL (8 skipped), JavaScript 69, contracts
passed, browser 313/313 at the first run (`.work/verification/ver140/`, untracked). `test_table_9_2_tref_09973.py` and
`table-9-2-09973.spec.cjs` both fail on a clean archive of 0.99.72 (`2485bd4`). No deployment kit is built for 0.99.73 while the 0.99.68 kit
is in your pre-deploy checks. No AWS resource, model, tag or release was created or changed.

> **Answered** by [CODEX_REVIEW_09973.md](CODEX_REVIEW_09973.md): the Table 9.2 values and interpolation verified against the rendered standard; no software
> finding; the engineering applicability of EDR-H98 to the Level 2 indexed curve remains explicitly open for the PE.
