# Annex 9E crack opening area — application 0.20.0

Application **0.20.0**; COA calculator **1.0.0**; coverage inventory **1.6.0**. The assessment engine (0.12.0), applicability register (0.9.0), report templates, SQLite schema and archives are **unchanged**: no existing calculation, fingerprint or record changes.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review.

## Scope

A new **Crack opening · 9E** tab calculates the crack opening area (COA) of a **through-wall longitudinal crack in a cylinder** (9E.2.1). It is a stateless calculator: inputs and results are shown and can be exported from the API response, but nothing is saved, and no leak rate or leak-before-break conclusion is drawn (`disposition: not_evaluated`).

| Item | Source (PDF) | Implemented |
|---|---|---|
| Eq. 9E.1 internal pressure | 860 | COA = Hp(pRo/t)(2πc²/E) |
| Eq. 9E.5 membrane and through-wall bending | 860 | COA = (σm·H0 + σb(H0 − 2H1))·2πc²/E |
| Inside and outside surfaces | 860; Tables 9E.1/9E.2, PDF 865–866 | Both computed. Their difference is the crack taper (9E.1.2.3); a non-positive value is flagged as closure, with the source warning that complete closure rules out LBB. |
| Eq. 9E.31/9E.32 plasticity | 863 | γp(Lr) for 0 ≤ Lr ≤ 1.2, applied only when a through-wall Lr and its basis are supplied. The surface-crack Lr from the Assessment tab is not copied. |
| H = (A0 + A1λ + A2λ² + A3λ³)/(1 + A4λ + … + A7λ⁴), λ = 1.818c/√(Ri·t) | 865–866 notes | As printed; a non-positive denominator is refused |
| Ri/t > 100 uses 100 | table note 2 | Implemented |
| Ri/t between rows (1, 3, 5, 10, 20, 60, 100) | not stated | Linear interpolation of H between bracketing rows: **project choice pending approval**. Ri/t < 1 is refused. |

Pressure and stress loading are superposed linearly (both linear-elastic). The inputs use the assessment unit system; any consistent set works, and COA is returned in length².

Not implemented: circumferential cracks (9E.2.2, Tables 9E.3/9E.4), meridional sphere cracks (9E.2.3, Tables 9E.5/9E.6), global bending, through-wall reference stress (Lr must be supplied), leak rate and leak-before-break.

## Table transcription

- **Primary:** PDFKit text-layer parse of all 42 rows (inside/outside × Hp/H0/H1 × seven Ri/t rows × eight coefficients).
- **Independent cross-check:** Apple Vision OCR of the rendered pages, cells assigned by position. **All 336 coefficients match** (`.work/verification/coa-0200/ocr-crosscheck.json`).
- **Physics check:** as c → 0 each fit tends to A0. A0 agrees with the printed limits: Hp within 2–2.5 % of Eqs. 9E.2/9E.3, H0 within 1.5 % of 1, outside H1 within 0.5 % of 1, inside H1 exactly 0 (Eqs. 9E.6–9E.9). This confirms the inside/outside assignment (`table-parse.log`).
- **Dataset:** `backend/ffs/data/table_9e_1_2_2021.json`, SHA-256 `16858da8…4455`, pinned in `backend/ffs/coa.py`.

## Inventory 1.6.0

- 9E.2.1, 9E.2.1.1, 9E.2.1.2 and 9E.2.4 are `partial`.
- Equations 9E.1–9E.9, 9E.31 and 9E.32 are `partial`.
- Tables 9E.1 and 9E.2 are `implemented_pending_review`.
- Counts: 854 not implemented, 106 partial, 662 mapping pending, 24 reference only, 6 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/coa-0200.json](evidence/coa-0200.json).

- **`tests/test_coa.py` (7 tests):**
  - c → 0 limits for all 42 rows; spot values.
  - Fit at λ = 0, mid-row interpolation, exact rows, Ri/t > 100 cap and Ri/t < 1 refusal.
  - γp values and range.
  - Eq. 9E.1 by hand.
  - Eq. 9E.5 by hand, superposition and closure.
  - k² scaling, 1/E linearity, US/SI (×25.4²), γp application.
  - API status codes.
- **`tests/browser/coa.spec.cjs`:** tab inputs from the assessment, US calculation by hand, γp, table labels, SI recalculation and 390 px layout.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **278 tests, OK**. `npm run test:unit`: **57 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`: start **2026-10-16T06:32:43.258Z**, 122.8 s, **76 passed** on the first run, 0 skipped/unexpected/flaky, **76 empty browser-error logs**. The screenshot shows Example 9.5 geometry with E = 29,000 ksi: inside COA 0.0093788 in² elastic, 0.0106788 in² with γp = 1.138608 at Lr = 0.45; outside 0.0100392 / 0.0114307 in².

## Open

- Circumferential and sphere COA, global bending, leak rate and LBB.
- Engineering approval of the Ri/t interpolation.
