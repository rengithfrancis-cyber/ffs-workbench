# Longitudinal through-wall crack (KCTCL / RCTCL) — application 0.33.0

Application **0.33.0**; engine **0.19.0** (characterization note text only); through-wall calculator **1.0.0** (new); coverage inventory **1.19.0**. The register (0.11.0), report template (1.0.11), SQLite schema and archives are unchanged.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review. New decisions are recorded in the [engineering decisions register](ENGINEERING_DECISIONS_REGISTER.md) (EDR-A12, A13, B10, C13–C16).

## Why this increment

Since 0.18.0 the flaw characterization has reported flaws that are through-wall (a ≥ t) or must be recategorized as through-wall (a/t > 0.8, ct = c + (t − a), Eq. 9.10), but nothing could assess them. Through-wall solutions are also the basis for leak-before-break with the existing Annex 9E COA. The longitudinal through-wall crack is the cylinder case the app already handles.

## Source (supplied 2021 PDF; equations checked on the rendered pages)

| Item | Source | Implemented |
|---|---|---|
| K, membrane and bending | Eq. 9B.157 (PDF 545) | K = [(σm + pc)G0 + σb(G0 − 2G1)]√(πc) at each surface |
| K, internal pressure | Eq. 9B.159 (546) | K = (pRo/t)·Gp·√(πc), crack-face pressure included |
| G0, G1, Gp | Eqs. 9B.160/9B.161; Tables 9B.6 (inside), 9B.7 (outside), PDF 591–592 | G = (A0 + A1λ + A2λ² + A3λ³)/(1 + A4λ + A5λ² + A6λ³), λ = 1.818c/√(Ri·t); 7 rows t/Ri = 1/100 … 1/1 |
| Reference stress | Eq. 9C.47 (785) | σref = [Pb + (Pb² + 9(Mt·Pm)²)^0.5]/3 |
| Mt | Eq. 9C.8 (776) | Folias data fit, "recommended for use in all assessments" |
| Pm, Pb for pressure | Eqs. 9C.48/9C.49 | Pm = pRi/t, Pb = p/2 |

The residual stress is entered as membrane and bending components and evaluated with Eq. 9B.157 without crack-face pressure. The FAD point at each surface uses Φ0 with c, Table 9.3 ξ, Kr and a common Lr; the governing surface is reported. A new tab, **Through-wall · KCTCL**, and `POST /api/through-wall` provide a stateless calculator. When the current characterization recategorizes the flaw, **Use recategorized c** applies ct from Eq. 9.10.

## Transcription and checks

- **Dataset:** `table_9b_6_7_2021.json` (SHA-256 `bf6c37f4…ced5a`), 294 values from the text layer. 280 matched Apple Vision OCR; both 1/60 G1 rows (14 values), which OCR missed, were confirmed on the rendered pages.
- **Flat-plate limits:** as λ → 0, G0 − 2G1 = +0.977 to +1.007 (inside) and −0.989 to −1.009 (outside), so bending K → ±σb√(πc). G0 → 0.99–1.01.
- **Independent check:** for thin shells the surface-average membrane G0 stays within 1–8 % above the Folias Mt (Eq. 9C.8) for λ up to 10 (`.work/verification/through-wall-0330/lambda-behaviour.txt`).

## Decisions and observations (need engineering approval)

1. **λ ≤ 9 project limit (EDR-C14).** No range is printed. The outside t/Ri = 1 fits decrease from λ ≈ 9.3, and the inside t/Ri = 0.01 G0 has a pole at λ = 17.29.
2. **Linear interpolation of G in t/Ri (EDR-B10)**, with exact fractional axes. The table note permits interpolation but doesn't give its order. No extrapolation.
3. **Pressure-mode Pb = +p/2 (EDR-C13).** 9C.49/9C.50 define Pb for internal (+p/2) and external (−p/2) cracks. A through-wall crack is neither, so the larger +p/2 is used.
4. **Pressure versus membrane forms at the outside surface (EDR-C15).** With σm = pRi/t, σb = p/2 and pc = p, Eq. 9B.157 and Eq. 9B.159 agree within 3 % at the inside surface. At the **outside** surface, the pressure form (Gp) is up to **36 % lower** for thin shells (t/Ri = 0.01, λ = 2.7). TWI (2007) also reported deviations between solutions at the outer surface. The tables are used as printed, and pressure mode at the outside surface is flagged as possibly non-conservative.
5. **Basis of the tables (EDR-A12).** TWI (2007) reported that the API 579:2000 tables for this solution were in terms of Rm/t, not Ri/t. The 2021 tables are labelled t/Ri and Eq. 9B.161 uses Ri, so they are used as printed, pending verification.
6. **A0–A6 (EDR-A13).** Note 9B.5.1.2(b) names A1 → A6, but Eq. 9B.160 and the tables use seven constants; all seven are used.
7. **Stateless only (EDR-C16).** The engine and saved runs still cover surface flaws only. The characterization notes now point to this calculator.

## Inventory 1.19.0

- 9B.5.1, 9B.5.1.1, 9B.5.1.2, 9C.5.1, 9C.5.1.1, 9C.5.1.2 and KCTCL/RCTCL are `partial`.
- Eqs. 9B.157, 9B.159–9B.161 and 9C.47 are `partial`.
- Tables 9B.6/9B.7 are `implemented_pending_review`.
- Counts: 796 not implemented, 229 partial, 585 mapping pending, 24 reference only, 18 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/through-wall-0330.json](evidence/through-wall-0330.json).

- **`tests/test_through_wall.py` (8 tests):**
  - Dataset structure and render-checked rows.
  - Flat-plate limits and bending sign for all rows.
  - Interpolation and limits.
  - Eq. 9B.159 and Eq. 9C.47 with Eq. 9C.8 by hand.
  - Eq. 9B.157 by hand.
  - **The Folias Mt cross-check.**
  - Residual interaction (Φ0 with c, ξ from Table 9.3) and US/SI equivalence.
  - Refusals; the API with a 422.
- **Browser, `through-wall.spec.cjs`:** characterize a deep flaw (a/t = 0.9 → ct = 2.1 in), use the recategorized c, calculate pressure and membrane/bending, refuse λ > 9 with the message shown, check the 390 px layout.
- **Engine 0.19.0:** the 0.18.0 fixture is archived as `docs/fixtures/engine-0180-saved-study-response.json`; current fixtures were regenerated, and the reopen-without-recalculation test now uses it.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **356 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`, final run after a results-table layout fix: start **2026-10-16T15:07:47.554Z**, 146.3 s, **84 passed**, 0 skipped/unexpected/flaky, **84 empty browser-error logs**. The preceding full run also passed 84/84. Two targeted runs of the new spec, one failing on a wrong test assumption about which surface governs, preceded it.

## Open

- Engine integration (saved through-wall assessments; automatic recategorization).
- Circumferential through-wall cracks (KCTCC1/2).
- Leak-before-break (9.5.2) using these K solutions with the 9E COA.
- Engineering resolution of EDR-C15 and EDR-A12.
