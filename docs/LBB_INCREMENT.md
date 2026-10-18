# Leak-before-break numerical steps (9.5.2) — application 0.34.0

Application **0.34.0**; LBB calculator **1.0.0** (new); coverage inventory **1.20.0**. The engine (0.19.0), register (0.11.0), report template (1.0.11), SQLite schema and archives are **unchanged**, so no fixture was regenerated.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review. New decisions are recorded in the [engineering decisions register](ENGINEERING_DECISIONS_REGISTER.md) (EDR-G10 to G14).

## Source (supplied 2021 PDF 477–479; Eq. 9.21 checked on the rendered page)

9.5.2.3 gives four steps:
- **STEP 1:** the largest initial flaw does not lead to fracture.
- **STEP 2:** the critical length of a full through-wall crack.
- **STEP 3:** the leak area at that critical length.
- **STEP 4:** the leak rate, and that the leak is detectable.

9.5.2.4 defines the LBB flaw as **2c_LBB = 2c + 2t** (Eq. 9.21), more restrictive than the 9.3.6.6 recategorization. 9.5.2.5 refers to Annex 9E for the COA, and 9.5.2.6 to Annex 9A references for leak rates. 9.5.2.2(a)–(d) lists the limitations.

## What changed

A new tab, **Leak-before-break · 9.5.2**, and `POST /api/leak-before-break` provide a stateless calculator for a longitudinal crack in a cylinder:

| Step | Implemented |
|---|---|
| LBB flaw | c_LBB = c + t (Eq. 9.21), assessed with the KCTCL/RCTCL through-wall solution: Lr, Kr at both surfaces, inside or outside the envelope |
| STEP 1 | **Not evaluated**: use the main assessment for every load case |
| STEP 2 | Critical half-length: the smallest through-wall c at which either surface's FAD point leaves the envelope. Geometric scan of 240 points up to the λ ≤ 9 limit, then bisection to relative 1e-9. Reports `below_scan` (no length acceptable) or `beyond_limit` (still acceptable at λ = 9). |
| STEP 3 | Leak area from the Annex 9E.2.1 COA for the primary loading at c_crit and at c_LBB: the **smaller of the inside and outside COA**, with the 9E.2.4 plasticity correction at the through-wall Lr (optional; elastic when Lr > 1.2) |
| STEP 4 | **Not evaluated** (no leak-rate model). Optional numerical comparison of the leak area at c_crit with a **user-supplied detectable leak area** and its basis |
| 9.5.2.2 | The four limitations are listed with every result as conditions to establish |

This joins the previously separate pieces: the through-wall K and FAD (0.33.0) now supply the through-wall Lr that the COA plasticity correction needs (0.23.0).

## Decisions (need engineering approval)

- **EDR-G10:** the critical length is the smallest c leaving the envelope, found by scan and bisection. A window narrower than the scan spacing could be missed.
- **EDR-G11:** the leak area is the smaller surface COA (the throat controls flow).
- **EDR-G12:** the COA uses the primary loading only; residual crack-face rotation (9E.1.2.4) is not included.
- **EDR-G13:** the detectable leak area is a user input, standing in for an absent leak-rate calculation.
- **EDR-G14:** one load case at a time.

## Inventory 1.20.0

- 9.5.2, 9.5.2.1–9.5.2.5 and 9.5.2.7 are `partial`; 9.5.2.6 (leak rate) stays `not_implemented`.
- Eq. 9.21 is `partial`.
- Counts: 789 not implemented, 237 partial, 584 mapping pending, 24 reference only, 18 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/lbb-0340.json](evidence/lbb-0340.json).

- **`tests/test_lbb.py` (6 tests):**
  - Eq. 9.21 and the LBB-flaw FAD equal a direct through-wall calculation.
  - **Independent check: at the critical length the governing Kr lies on the Eq. 9.22 curve within 1e-6, and c·(1 + 1e-6) is outside.** Checked for pressure, pressure with residual stress, and membrane/bending loading.
  - The `beyond_limit` and `below_scan` cases.
  - The leak area equals the smaller surface COA computed directly with the through-wall Lr; elastic is smaller than corrected.
  - The detectability comparison (met, not met, absent) and the unevaluated steps.
  - Validation and the API, including a 422.
- **Browser, `lbb.spec.cjs`:**
  - Example 9.5 with zero residual: c_LBB = 2.6 in is outside the envelope; c_crit = 2.348 in (c_crit/c_LBB = 0.90).
  - Leak area 0.0237 in² with plasticity; the detectable-area comparison is met.
  - The limitations are shown; elastic mode works; 390 px layout.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **362 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`, final run after a checkbox layout fix: start **2026-10-16T15:18:37.408Z**, 146.3 s, **85 passed**, 0 skipped/unexpected/flaky, **85 empty browser-error logs**. The preceding full run also passed 85/85.

## Open

- Leak-rate models (9.5.2.6; Annex 9A references [18], [32]).
- STEP 1 linkage to saved assessments, and multiple load cases.
- Circumferential cracks and other geometries.
- Engineering evidence for the 9.5.2.2 limitations.
