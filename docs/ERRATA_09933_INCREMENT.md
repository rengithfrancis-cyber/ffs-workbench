# Official 2023 errata — application 0.99.33

Application **0.99.33**, engine **0.62.0**, schema 14, coverage inventory **2.0.29**. Package P0 of
[the partial-completion plan](CLAUDE_PARTIAL_COMPLETION_PLAN.md): the issued corrections to the governing source are applied. Register
row EDR-H72. Implementation verification by the implementing author, not independent review.

**Source.** *Errata 1 for API 579-1/ASME FFS-1 2021 Edition*, D.A. Osage, 19 July 2023, version 4, 108 pages; ASME committee record
23-879, posted 20 July 2023. SHA-256 `c157363b…5aa425964ee873`. Downloaded by Codex during the 24 October research
([source findings](PARTIAL_COMPLETION_SOURCE_FINDINGS_20261024.md)); the local copy stays under `.work` and is not committed. Every
applied item was read from a rendered page (errata PDF pages 10, 11, 21–24), not from the extracted text. The errata does not establish
the publication status of the supplied base PDF, which stays **unverified**.

## Applied

| Item | Correction | Code | Effect on new results |
|---|---|---|---|
| 7 | Eq. 9B.56: B2 cubic coefficient 5.52318 → **5.3462** | `weight_function.plate_closed_form_coefficients` | The 9B.3.6 closed-form plate weight function (deepest point): calculator option and the arbitrary-stress plate route when the closed form is selected. Table 9B.12 routes are unaffected |
| 8 | Eq. 9B.69: γ quadratic term −0.484875 → **+0.484875**·(a/t)² | same | The closed-form surface point, as item 7 |
| 16 | Eqs. 9F.3/9F.4: leading **minus sign** | `toughness_9f.subsize_charpy` | The sub-size shift is now positive (30 ft·lb at 1/8 in, TT_ss = 0 °F: TT_std = **+63.89 °F**, was −63.89 °F). Charpy tool only; it feeds no assessment. Eq. 9F.1 is unchanged by the errata, so the workbook's inverse energy ratio (EDR-D14) stays an open decision |
| 17 | 9F.4.2.1(e) truncation refers to **9F.4.4.2(b)** | `toughness_9f4` guidance and Option B note | Text only: the 220 MPa√m (200 ksi√in) cap applies to 1.25Cr-0.5Mo with X̄ ≤ 15 and 2.25Cr-1Mo with J ≤ 150; the retired X̄ ≤ 12 / J ≤ 120 limits are no longer cited as an alternative. The chemistry choice remains the user's declaration |
| 19 | 9F.4.7.3(a)(1)(ii): post-1990 **J = 100** (was 50) | `t0_shifts.J_VINTAGE` | 2.25Cr-1Mo base metal with unknown tramp elements and post-1990 vintage: FATT = 0.8333·100 − 71.667 = 11.66 °C instead of −30 °C, so T0 and the Master-Curve toughness are more conservative. Assessments, the estimation tool and the 2.25Cr-1Mo weld fallback use it. A J entered from chemistry is unaffected |

## Already satisfied or outside the code

| Item | Disposition |
|---|---|
| 14, 15 | Tables 9C.1/9C.3 column is a/t: already read so (EDR-A04 and the circumferential equivalent) |
| 18 | 9F.70/9F.71 β condition is C_V ≥ 28 J (20 ft·lb): already applied (EDR-A06); the note now cites the errata |
| 9, 20 | Bibliography and cross-reference corrections; no calculation uses them |
| 10, 11 | Table column labels t/Ri (9B-126) and a/c (9B-150); the dataset axes were already transcribed by meaning, cells unchanged |
| 12, 13 | Figure dimension a (9B-237, 9B-242); the workbench draws its own figures from the entered depth |
| 21, 22 | Annex 9J (Level 2 MAT, not implemented): keep with a future 9J increment |
| 1–6, 23–29 | Annexes 2D/2E labels, Parts 7, 10, 10B, 14, 14B: not implemented by this application |

All dispositions are recorded in `backend/ffs/source_registry.py` (`ERRATA_SOURCES`) and the source manifest. The governing-source
record now carries `errata_status: errata_1_2023_applied`, so new results and reports name the corrected source.

## Records and versions

Engine 0.62.0; weight-function calculator 1.4.0; Charpy tool 1.1.0; estimation tool 1.1.0. Saved runs, studies and issued packages
keep their stored engine and source identity; nothing is recalculated in place. A rerun of an older record that used the closed-form
plate weight function or a defaulted post-1990 J will differ, and the rerun comparison shows the engine change. The study fixtures
were regenerated for the engine version and source record only.

Tests: `tests/test_errata_09933.py` writes the expected values from the corrected equations (three closed-form geometries, US/SI
sub-size including the full-size zero shift and the undefined-logarithm refusal, the J table, the registry); the earlier
as-printed assertions were changed to the corrected forms.

## Not done

This does not close any of the 26 partial entries: the errata lists no correction to 9.4.3.1, Eq. 9B.288 or Eq. 9B.291. Those follow
in the next packages under the owner's decisions of 24 October 2026 (EDR-H72 records them).
