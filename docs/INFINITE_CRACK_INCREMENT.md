# Infinite-length longitudinal crack (KCSCLL1 / RCSCLL1) — application 0.27.0

Application **0.27.0**; infinite-crack calculator **1.0.0** (new); coverage inventory **1.13.0**. The assessment engine (0.15.0), register (0.10.0), report template (1.0.10), SQLite schema and archives are **unchanged**, so no saved-study fixture was regenerated.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review.

## What changed

A new tab, **Infinite crack · KCSCLL1**, and endpoint `POST /api/infinite-crack` assess a surface crack of unlimited length along a cylinder under internal pressure. It is a stateless calculator, like the COA and growth tabs; it does not change the main assessment or saved runs.

| Item | Source (PDF) | Implemented |
|---|---|---|
| K, inside crack | Eq. 9B.176 (547) | pRo²/(Ro² − Ri²)·[2G0 − 2G1(a/Ri) + 3G2(a/Ri)² − 4G3(a/Ri)³ + 5G4(a/Ri)⁴]·√(πa); crack-face pressure is included in the bracket |
| K, outside crack | Eq. 9B.177 (547) | pRi²/(Ro² − Ri²)·[2G0 + 2G1(a/Ro) + 3G2(a/Ro)² + 4G3(a/Ro)³ + 5G4(a/Ro)⁴]·√(πa) |
| Residual stress | Eq. 9B.178 | Optional **uniform** σ0 only: K = G0·σ0·√(πa). General profiles remain. |
| G0–G4 | Table 9B.10 (595–596) | 14 t/Ri values (0.001 to 3) × a/t = 0, 0.2, 0.4, 0.6, 0.8; inside and outside; bilinear interpolation (project choice); no extrapolation |
| σref, t/Ri < 1 | Eqs. 9C.64–9C.66 with 9C.48–9C.50 (787) | Pm = pRi/t, Pb = +p/2 inside or −p/2 outside, α = a/t, Ms = 1/(1 − α) |
| σref, 1 ≤ t/Ri ≤ 3 | Eq. 9C.124, Table 9C.1 (799, 805) | σref = F_ref·p, internal or external column, bilinear interpolation |
| FAD point | Part 9 (as in the engine) | Lr = σref/σys; Kr = (KP + Φ·K_residual)/Kmat with Φ0 (plane strain/stress) and ξ from Table 9.3; Lr cut-off ≤ 1 user-supplied |

Domain checks: 0 < a < t, a/t ≤ 0.8 (9B.5.4.2), and Table 9B.10/9C.1 ranges. Results carry the table corners, weights, PDF pages and dataset hashes. Disposition is always `not_evaluated`.

## Transcription

- **Table 9B.10** (`table_9b_10_2021.json`, SHA-256 `21540037…8e22`): 700 values read from PDF word positions (`words.swift`) on pages 595/596, parsed by column position. All 700 were corroborated by Apple Vision OCR (29 only on a tiled second pass). The a/t = 0 rows equal the flat-plate edge-crack values (1.12, 0.682, 0.5245, 0.4404, 0.379075) for every t/Ri, as expected.
- **Probable source typo:** at t/Ri = 1/3, a/t = 0.2, inside G4 is printed **0.359594**, below its a/t = 0 value 0.379075 and below the neighbouring rows (0.398757 at t/Ri = 1/5, 0.391564 at 1). It is **used as printed** and flagged in the dataset and in each affected result.
- **Table 9C.1** (`table_9c_1_2021.json`, SHA-256 `98d3285a…2972`): 20 rows, checked against the rendered page.

## Source interpretations (need engineering approval)

1. **Table 9C.1 "a/c" column read as a/t.** The table is titled for an infinite-length axial crack, which has no c; its values 0.2–0.8 match the a/t grid of Table 9C.2. This is stated in every heavy-wall result.
2. **Branch split at t/Ri = 1**, matching the semi-elliptical full-pressure mode. The shell and heavy-wall reference stresses are not continuous at the switch (recorded in 0.17.0 as 0.88–1.55×); this is not smoothed.
3. **Bilinear interpolation** in both tables.
4. **Residual stress** is limited to a uniform value entered with the Table 9.3 interaction.

## Inventory 1.13.0

- Clauses 9B.5.4, 9B.5.4.1, 9B.5.4.2, 9C.5.4, 9C.5.4.1, 9C.5.4.2 and solutions KCSCLL1/RCSCLL1 are `partial`.
- Equations 9B.176–9B.178, 9C.50 and 9C.64–9C.66 are `partial`.
- Tables 9B.10 and 9C.1 are `implemented_pending_review`.
- Counts: 818 not implemented, 200 partial, 594 mapping pending, 24 reference only, 16 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/infinite-crack-0270.json](evidence/infinite-crack-0270.json).

- **`tests/test_infinite_crack.py` (8 tests):** table structure and printed values, the flagged typo, Table 9C.1 bilinear lookup and extrapolation refusal; Eqs. 9B.176 and 9C.64 by hand; the thin-wall shallow limit (within 3 % of 1.12(pR/t + p)√(πa)); Eq. 9B.177 with Pb = −p/2; the heavy-wall branch and domain refusals; residual interaction and US/SI equivalence; the API with a 422 refusal.
- **Browser:** `infinite-crack.spec.cjs` calculates the default shell case, a heavy-wall case (F_ref = 1.425 and the a/t note) and an outside crack, and checks the 390 px layout.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **319 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`: start **2026-10-16T07:41:07.695Z**, 130.8 s, **80 passed** on the first run, 0 skipped/unexpected/flaky, **80 empty browser-error logs**.
- Transcription evidence: `.work/verification/infinite-crack-0270/` (`words.swift`, `table-9b10-words.json`, `table-parse.log`, `ocr-crosscheck.json`).

## Open

- General stress profiles (Eq. 9B.178 with σ0–σ4) and membrane/bending inputs to 9C.64.
- Engine integration (selecting KCSCLL1 for a saved assessment).
- Tables 9C.3/9C.4 (circumferential heavy-wall families) with their paired K solutions.
- Engineering approval of the interpretations above and a source check of the flagged G4 value.
