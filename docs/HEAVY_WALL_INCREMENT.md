# Heavy-wall reference stress — application 0.17.0

Application **0.17.0**, engine **0.10.0**, applicability register **0.7.0**, study report template **1.0.7**, coverage inventory **1.3.0**. SQLite schema 3 and study/archive envelopes are unchanged.

Implemented by Claude as the temporary development owner. Checks here are **implementation verification by the author**, not independent review. Engineering acceptance remains separate.

## What changed

Full inside-pressure mode (Eq. 9B.187) previously refused t/Ri ≥ 1, because its paired 9C.85 shell reference stress has no stated heavy-wall basis. It now pairs **Eq. 9C.124** with **Table 9C.2** for **1 ≤ t/Ri ≤ 3**:

σref = F_ref · p

F_ref is the "internal crack" column of Table 9C.2 (semi-elliptical axial surface crack), and the source states it already includes crack-face pressure for an inside crack (9C.14.1, PDF 799). It is therefore paired consistently with 9B.187, which also includes crack-face pressure once. Pm, Pb, Ms, λa, Mt, α and g are not used in this branch; the trace keeps Pm and Pb labelled "context only" and adds an F_ref row.

| t/Ri | Reference stress | Domain |
|---|---|---|
| 0 < t/Ri < 1 | 9C.85 shell branch (unchanged) | 0 < a/t ≤ 0.8, 0.03125 ≤ a/c ≤ 1 |
| 1 ≤ t/Ri ≤ 3 | Eq. 9C.124 with Table 9C.2 | **0.2 ≤ a/t ≤ 0.8**, 0.03125 ≤ a/c ≤ 1 |

Table 9C.2 starts at a/t = 0.2 and is **never extrapolated**: a heavy-wall case with a/t < 0.2 is refused before calculation, as an unsatisfied coefficient-binding check, a 422 from the API and a blocked study case. The SIF and every result outside full mode are unchanged. The original G0 reproduction mode does not use this branch.

## Source

Supplied `API 579-ASME-FFS-1_2021.pdf`, SHA-256 `1935bc58…8545a66`, publication status unverified.

| Item | PDF | Notes |
|---|---|---|
| 9C.14 heading, 1 ≤ t/Ri ≤ 3; 9C.14.1, Eq. 9C.124 | 799 | F_ref from Tables 9C.1–9C.4 by crack type; p is internal pressure; F_ref includes inside crack-face pressure, zero for outside cracks |
| 9C.14.2 notes | 800 | Table 9C.2 is the semi-elliptical axial crack (Figure 9B.15) |
| Table 9C.2 | 806–810 (printed 9C-34 to 9C-38) | 5 t/Ri × 7 a/c × 4 a/t = 140 rows, internal and external columns |

### Transcription

- **Primary:** PDFKit text-layer rows, parsed with a strict five-number pattern. All 140 (t/Ri, a/c, a/t) keys are present exactly once.
- **Independent cross-check:** Apple Vision OCR of each of the five columns, tiled vertically at 6×, compared column by column in vertical order. **All 280 F_ref values (internal and external) match exactly.** The only differences were OCR artefacts in label columns: one "02" for "0.2", and three t/Ri labels unread on PDF 806.
- **Evidence:** `.work/verification/heavy-wall-0170/` (`table-9c2-text.json`, `ocr-crosscheck.json`).
- **Dataset:** `backend/ffs/data/table_9c_2_2021.json`, SHA-256 `b0b3f22c…6434`, pinned in `backend/ffs/heavy_wall.py`.

**Interpolation:** trilinear over adjacent nodes, with the same exact-node snapping as Tables 9B.12/13 (roundoff only). The source gives no interpolation rule for Table 9C.2, so this is a **project choice pending engineering approval**. The table is not monotonic in places (for example t/Ri = 2.5, a/c = 1: 0.772 at a/t = 0.4, 0.752 at 0.6), and interpolation follows the printed values.

## Engineering observation: discontinuity at t/Ri = 1

The two printed methods do not agree where they meet. At the same a/c and a/t, I compared σref from Eq. 9C.124 at t/Ri = 1 with 9C.85 just below 1 (`.work/verification/heavy-wall-0170/branch-switch-comparison.txt`):

| a/c \ a/t | 0.2 | 0.4 | 0.6 | 0.8 |
|---|---|---|---|---|
| 0.03125 | 1.015 | 0.917 | 0.876 | 0.880 |
| 0.0625 | 1.028 | 0.920 | 0.935 | 1.141 |
| 0.125 | 0.982 | 0.931 | 0.958 | 1.475 |
| 0.25 | 0.947 | 0.899 | 0.926 | 1.548 |
| 0.5 | 0.966 | 0.904 | 0.904 | 1.226 |
| 1 | 0.992 | 0.961 | 0.949 | 1.082 |

The ratio runs from **0.88 to 1.55**: the heavy-wall method is up to 12 % less conservative or 55 % more conservative than the shell method at the switch. The project uses each method only in the range its source heading states. Whether 9C.85 should also be acceptable above t/Ri = 1, or 9C.124 below it, is recorded in the reference-stress review requirement as an engineering question; it is not decided here.

## Records, reports and compatibility

- `pressure_solution` now carries `reference_branch` (`shell_9c85` or `heavy_wall_9c14`). The heavy branch records F_ref, the pressure, σref and the full lookup: dataset ID, version, hash, column, source pages, requested and evaluated ratios, and the eight corners with printed values, pages and weights.
- Reports print the heavy-wall reference table with labels and a "Recorded Table 9C.2 lookup" section. Shell records print as before.
- Compared with the frozen 0.16.0 engine over 45 variants (nine templates; published, SI, automatic, changed geometry, include-bending and zero pressure; plus full mode at t/Ri 0.2, 0.5 and 0.99): **points, Lr, FAD, trace and reference-stress values are identical**. The differences are the versions and fingerprints, the register's reference-stress requirement text, and, for full-mode shell cases, the new `reference_branch` key, the scope sentence and one limitation sentence.
- The previous current fixture is preserved as `docs/fixtures/engine-090-register-060-saved-study-response.json`; it reopens and prints without recalculation and without heavy-wall content.

## Inventory 1.3.0

- 9C.14 and 9C.14.1 are `partial`, mapped to `heavy_wall.py`; 9C.14.2 remains `not_implemented`.
- Equation 9C.124 is `partial`.
- Table 9C.2 is `implemented_pending_review` in package 9C-HEAVY-WALL.
- Counts: 866 not implemented, 62 partial, 696 mapping pending, 24 reference only, 4 implemented pending review.
- Tables 9C.1, 9C.3, 9C.4, the external column, and heavy-wall use outside full mode remain open.

## Verification (implementation verification)

Recorded in [evidence/heavy-wall-0170.json](evidence/heavy-wall-0170.json).

- **`tests/test_heavy_wall.py` (8 tests):**
  - Dataset structure and six values read from the rendered pages; outside-column lookup.
  - Hand-calculated mid-cell trilinear value (mean of eight printed corners).
  - No-extrapolation and roundoff snapping.
  - σref = F_ref·p and Lr; trace rows; SIF unchanged versus a direct 9B.187 call.
  - US/SI, geometric scaling and pressure linearity.
  - Branch boundaries at t/Ri = 1 and 3 and a/t = 0.2; pre-calculation refusal.
  - G0 mode unaffected; report content; preserved archive.
- **Updated tests:**
  - The 0.15 heavy-wall rejection test now asserts heavy-wall calculation at t/Ri = 1 and table-domain refusals.
  - The full-pressure saved-study browser test now saves shell, heavy-wall and out-of-table cases and prints the Table 9C.2 lookup.
  - A new browser scenario runs a heavy-wall case in the editor and checks the trace and the a/t refusal.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **255 tests, OK**. `npm run test:unit`: **56 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`, final run: start **2026-10-16T04:34:07.895Z**, 122.1 s, **73 passed**, 0 skipped/unexpected/flaky, **73 empty browser-error logs**.
- An earlier run (04:31:41Z) had one failure in the new editor scenario: it expected the Table 9C.2 message in the error banner, but the app correctly stops the case at the pre-calculation applicability check and shows the message in the coefficient-binding row. The assertion was corrected; that run is kept as `browser-run1-results.json`.
- `full-pressure-study-report.pdf` (36 pages) visually checked on pages 30–31: heavy-wall case with F_ref = 1.383 (printed node t/Ri 1, a/c 0.125, a/t 0.2), p = 0.275 ksi, σref = 0.380325 ksi and the lookup record.

## Open

- Engineering approval of the discontinuity at t/Ri = 1 and of interpolating Table 9C.2.
- Tables 9C.1 (infinite-length axial), 9C.3 and 9C.4 (circumferential) and the external-crack column, each needing its paired SIF.
- Publication status and corrections; independent review of this increment.
