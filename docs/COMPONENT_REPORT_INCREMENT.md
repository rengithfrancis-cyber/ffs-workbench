# Worked equations for every branch, component and brittle fracture pages, paginated report — application 0.39.0

Application **0.39.0**; engine **0.21.0** (optional `component` block); engineering report template **2.0.0**; coverage inventory **1.25.0** (versions only). The applicability register (0.12.0), study report template (1.0.12), calculators and SQLite schema 4 are unchanged.

The 0.20.0 saved-study fixture is archived as `docs/fixtures/engine-0200-saved-study-response.json`, and the current fixtures were regenerated in a disposable database. Requests without a `component` block give the same numerical results and the same request-record shape as before.

**Owner request (2026-10-17):** "go ahead and cover all". This covers the three open items from 0.38.0:
1. substituted equations for the remaining branches;
2. page numbers in the contents;
3. the vessel (component) pages and the Part 3 brittle fracture check of the reference report.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review.

## 1. Worked equations for every branch

The report now writes STEPs 4–12 as equations with the values substituted for every implemented branch:

| Branch | Reference stress | Primary K |
|---|---|---|
| KCSCLE2, finite surface crack (inside and outside) | 9C.4/9C.5, λa, Mt, Ms, α, g, 9C.85 | Eq. 9B.193 with G0–G4 from the A0/A1 rows (9B.189/190, M/N 9B.267–272, 9B.275–280) |
| KCSCLE1, worked-example form | Pm = pRi/t, Pb = p/2, or Pb neglected as in Example 9.5 | 2pRo²/(Ro² − Ri²)·G0·(πa/Q)^½, the G0-only form reproduced in PTB-14 |
| KCSCLE1, full pressure | 9C.85 shell, or heavy wall σref = F_ref·p (Eq. 9C.124, Table 9C.2 corners) | Eq. 9B.187 |
| KCSCLL1 / KCSCLL2, infinite length | Eq. 9C.64 with Ms = 1/(1 − a/t), or heavy wall with Table 9C.1 | Eqs. 9B.176 / 9B.178 with the Table 9B.10 corners |
| KCTCL, through-wall | λ (9B.161), Mt (9C.8), Eq. 9C.47 | Eqs. 9B.159 / 9B.157 with the Tables 9B.6/9B.7 corners; residual and secondary as membrane and bending equivalents |

**Shared steps.** Residual and secondary K, the effective dimensions (Eq. 9.13 or 9.14), Φ0, KJ, X, ξ with its Table 9.3 corners, Φ, Kr and the FAD (Eq. 9.22) are common to all branches. The single-point infinite crack is reported as the "Deepest" point.

**SI runs.** SI runs keep the equations in SI. Lengths inside the square roots are in metres, and a note says so.

**Reproduction guard.** As in 0.38.0, every substituted value is recomputed and compared with the saved result (relative 10⁻⁶); if any value differs, the report withholds the substitution. All 14 checked combinations reproduce in the tests:
- the branches above, including outside, polynomial-profile, heavy-wall and three SI cases.

## 2. Component (Annex 2C) and brittle fracture (Part 3)

### Engine

The engine has a new optional `component` block (`backend/ffs/component.py`, `component_engine.py`).

**Annex 2C, 2C.3.3.1:**
- Equations: circumferential and longitudinal t_min, MAWP and σm (Eqs. 2C.9–2C.20), with final values from Eqs. 2C.21–2C.23.
- Branch choice: by the printed limits, or the exponential (b)/(d) forms at every pressure. 2C.3.3 permits these as the VIII-2 4.3 alternative.
- Dimensions: the corroded assessment Ri and t are used.
- Inputs entered: nominal thickness, LOSS, FCA and t_sl.

**Part 3:**
- **Screening:** the 3.1.5(h) check (σ_max > 8 ksi and t ≥ 2 in).
- **Level 1 (3.4.2.1):**
  - Option A: Figure 3.5 Curves A–D from the Table 3.4 equations, with the Eq. 3.1 PWHT reduction and the t_g and yield limits.
  - Option B: the impact test temperature.
- **Level 2 Method A (3.4.3.1):**
  - Rts by Eq. 3.2, 3.3 or 3.4.
  - The Figure 3.7 curve and threshold are chosen from the room-temperature allowable stress (Notes 2–4); Method A is not applicable above 25 ksi.
  - T_R from Table 3.4, the reduced MAT by Eqs. 3.5–3.8, and STEP 5 by Eq. 3.9.
- **Decisions recorded:** EDR-D08 (a reduced MAT is never warmer than its start), EDR-D09 (Annex 2C inputs) and EDR-D10 (scope).
- **Display units:** values are calculated in °F, psi and in, as Table 3.4 Note 2 requires, and shown in the request's units.

### Validation against independent sources

**PTB-14 Example 3.4 (printed pp. 3-7 to 3-9):**
- MAT versus pressure, −29, −32, −43, −85, −155 and −155 °F: reproduced within 1 °F. The example rounds its starting MAT to 31 °F; Table 3.4 gives 30.6 °F.
- Level 1 MAT with the PWHT reduction: 1 °F.
- t_min at 250 psi (Eq. 2C.9): 0.611 in.
- Finding: the example prints T_R = 58 °F at Rts 0.418, which disagrees with Table 3.4 (≈ 94 °F). The example's own MAT agrees with 94 °F, so 58 °F is taken as a typo (EDR-A16).

**Demethanizer report:**

| Quantity | Source | Workbench |
|---|---|---|
| Cylinder #1 t_min | 2.2695 in | 2.2695 in |
| MAWP | 575.84 psi | 575.84 psi |
| σm hoop / axial | 23,183.68 / 11,343.64 psi | 23,183.68 / 11,343.64 psi |
| MAT | −200 °F, impact test | −200 °F (Level 1 Option B) |
| Nozzle N9 MAWP | 10,894.26 psi | 10,894.46 psi |

- **Nozzle MAWP:** the template rounds the corroded t to 2.2188 in (EDR-D07). With the source's 2.21875 in the module gives 10,894.26 psi.
- **Level 2 Method A:** reported as not applicable because S = 26.7 ksi exceeds 25 ksi. The VIII-2 2007+ note (3.4.2.1(a)) is shown. The reference used VIII-2 3.11.2, which is not in the source set.

### UI

The Material & stress tab has a **Component and brittle fracture** card:
- an Include switch with Annex 2C inputs, and an Include switch for Part 3;
- the Part 3 inputs: construction code, CET, Option A or B, curve, t_g, room-temperature allowable stress, Rts basis, PWHT and P1 group;
- a "Fill typical demo values" button, whose values are labelled as typical;
- values convert when the unit system changes.

The assessment column shows a **Component** result card. The demo seed records Cylinder #1 and the Nozzle N9 barrel with the reference data.

## 3. Paginated report with page numbers

- **Sheets:** the engineering and project reports are now laid out on the server into Letter sheets (7.5 × 10 in printable). Each sheet has a header (document and section) and a footer reading "n/N".
- **Splitting:** tables split across sheets with "(continued)", and a step label stays with at least three rows of its table.
- **Contents:** the project report's contents page lists every component, flaw and parametric-study section with its page number.
- **Print layout:** title bands keep their colour when printed without background graphics (`print-color-adjust`).
- **Verification:**
  - In print layout no sheet overflows.
  - Printed to PDF in Chromium (Letter), the Demethanizer package has **35 pages for 35 sheets**, and Example 9.5 has 9 for 9.
  - The browser test checks both conditions on a freshly saved run, and a Python test checks that each contents entry points at the sheet holding that section.
- **Project report order:** cover and contents, component pages (Cylinder #1, Nozzle N9 barrel), the flaw sections, then the parametric studies. This matches the reference report's order.

## Checks (implementation verification)

- **Python:** 399 passed. That includes a new `tests/test_component.py` and a rewritten `tests/test_engineering_report.py`.
  - Annex 2C against the source report and PTB-14; branch limits; the Table 3.4 curves and Figure 3.7 notes.
  - The PTB-14 MAT table; the impact-test start, the guard, the Rts bases and the curve limits.
  - Engine block units, hash, default payload, validation and API.
  - Every branch's worked equations; the tampered-record and no-FAD fallbacks; pagination splitting and step labels.
  - The seeded project report: contents-to-sheet mapping, no orphaned step labels and the source values.
- **Unchanged checks:** JavaScript 59 passed. Contracts passed.
- **Browser:** `tests/browser/figures-report.spec.cjs` adds a third test. It covers the component inputs, the result card, the report sections, zero print overflow, the PDF page count equal to the sheet count, and unit-switch conversion.
- **Full suite:** **90/90** browser tests passed (start 2026-10-17T01:41:24Z). Frozen as `docs/evidence/component-report-0390.json`.

## Known limits

- **Part 3 coverage:** pressure-vessel Level 1 and Level 2 Method A only (EDR-D10). VIII-2 (2007+) toughness rules, Methods B and C, piping, tanks, bolting and flanges are not implemented.
- **Out of scope:** the reference's VIII-2 design pages (extreme-fibre elongation, out-of-roundness, local inward deviation, MAP, weights) are VIII-2 construction checks, not API 579 assessments, and are not reproduced.
- **Pagination:** the page numbers are exact for Letter paper at default margins in Chromium. Other browsers or paper sizes may paginate differently (EDR-H09).
- **Unchanged status:** engineering acceptance and publication status remain open, and the disposition is `not_evaluated`.
