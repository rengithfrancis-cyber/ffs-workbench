# Circumferential cracks in saved assessments and reports — application 0.43.0

Application **0.43.0**; engine **0.23.0**; applicability register **0.13.0**; engineering report template **2.1.0**; coverage inventory **1.29.0**. Circumferential crack calculator 1.0.0 is unchanged. SQLite schema 4 and the study/archive envelopes are unchanged.

**Owner request (2026-10-17):** "add circumferential cracks to saved assessments and the report".

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. The assessment option

**Method & coefficients** has a new **Crack orientation** selector: Longitudinal (the template solution) or Circumferential. Selecting Circumferential shows these options:

| Option | Values |
|---|---|
| Crack shape | Semi-elliptical (KCSCCE1/2) or 360° (KCSCCL1/2) |
| Cracked surface | Inside or outside. The default is the template's surface; any template may be used. |
| Primary loading | Pressure and net-section loads, or an axial stress polynomial σ0–σ4 measured from the cracked surface (with its source) |
| Loads | Axial force F, plus one of: the moment M (360° pressure form), or the moments Mx/My (semi-elliptical polynomial form) |
| Polynomial | Option: the polynomial includes the end-cap and axial-force stress (EDR-C25) |

**Inputs taken from the assessment:** geometry, pressure, yield strength, resolved toughness (supplied, indexed or Master Curve), the residual and secondary profiles, and the FAD options.

**Points evaluated:**
- **Semi-elliptical crack:** the deepest point is reported as the base. Both surface tips are evaluated, and the tip with the larger Kr is reported as the edge. Both tips are recorded (EDR-C31).
- **360° crack:** only the deepest point is evaluated.

**Options reset or refused:**
- The UI resets options that belong to the longitudinal solution: manual A0/A1, Eq. 9B.187, LBB and the primary-profile builder. It also switches published ξ to automatic Table 9.3.
- The engine refuses any of these options in a request, and it also refuses the weld residual methods, which are for longitudinal flaws (EDR-C29, EDR-C30).

**Applicability:**
- The register requires the declared orientation to be *circumferential*, and the crack shape to be *full circumference* for a 360° crack.
- The geometry and table-domain check runs the solution itself, so domain refusals appear on the Applicability tab.
- A 360° crack does not meet the 2c limit of 9.2.2(e)(1)(iv) under its literal reading.

**Unit switch:** switching between US and SI converts the forces (lbf ↔ N), the moments (lbf·in ↔ N·mm) and the axial stresses together with the assessment inputs.

**Other places that now show the orientation:** the flaw figure follows the selection (Figure 9B.16 or 9B.14), and Compare runs shows the orientation and notes when it differs between runs. Parametric studies need no change: they recalculate full requests.

## 2. Reports

**Engineering report.** Each circumferential run's section shows:
- the crack direction, net-section loads, the matching code figure, and the axial stress profile;
- **worked equations** for all four branches:

| Branch | Steps shown |
|---|---|
| RCSCCE1/RCSCCE2 | σml, σmc, Pm,eq, α, θ, A, ψ, Z, U, σref (9C.87), and the net-section moment term (9C.101/9C.102) |
| RCSCCL1 | σml, σmc, Pbg, Σml, Mr, U, Nr, σref (9C.67) |
| RCSCCL2 | Pm, Pb, Z, σm, U, σref (9C.77) |
| All | Q, the Table 9B.14/9B.15 or 9B.11 corners, G0–G6 at the reported points, K<sup>P</sup> (Eqs. 9B.179/9B.186/9B.194–9B.196 with σ5/σ6), K<sup>R</sup>/K<sup>S</sup>, then the existing interaction and FAD steps |

Every substituted value is recomputed from the recorded inputs and must match the record (relative 1e-6). Otherwise only the recorded values are shown, as for the other branches. Two branches always fall back to recorded values: the RCSCCL2 interpolation for 1 ≤ Ri/t < 2 and the 9C.105 moment branch.

**Calculation record.** It gains a "Circumferential crack influence coefficients" section. It also lists the axial loads and the axial stress polynomial, and marks the template's hoop polynomial as unused.

**Report formatting.** Two fixes apply to every branch:
- Negative zero is no longer printed ("-0").
- Stresses between 100 and 1,000 now show one decimal. For example, σref 121.9 MPa was previously shown as 122.

## 3. Demo

The demo seed has a new project, **Circumferential cracks · PTB-14 Examples 9.6 and 9.7**:
- CC-1 (Example 9.7, KCSCCE2): Kr 0.3217 at the base and 0.2154 at the edge.
- CC-2 (Example 9.6, KCSCCL1): Kr 0.4025.
- A five-case depth study on CC-1.

Its project report has 16 sheets: both flaw sections are worked, the study page is included, and no sheet overflows.

## Checks (implementation verification)

- **Python:** `tests/test_circumferential_engine.py`, 11 tests.
  - PTB-14 Examples 9.7 and 9.6 through the engine (Kr 0.3217 / 0.2154 and 0.40245; σref 121.92 MPa).
  - US/SI equivalence.
  - Governing tip with My of either sign (mirror images).
  - Applicability declarations, refused combinations, and published ξ not used.
  - Records without a circumferential block are unchanged.
  - A study preview.
  - Saved-run engineering and calculation reports for all four branches, with worked equations reproduced and Figures 9B.16/9B.14.
  - A tampered record withholds the worked equations.
- **Browser:** `tests/browser/circumferential-engine.spec.cjs` checks the selector and the reset options, KCSCCE1, then KCSCCE2 with a moment. It saves the run, opens the engineering report (9C.5.14, Figure 9B.16, worked equations), switches to 360° (single point, Figure 9B.14), switches units (Kr unchanged), reopens the saved run and checks the 390 px layout.
- **Fixtures:** the 0.22.0 saved-study fixture is archived as `docs/fixtures/engine-0220-saved-study-response.json`, and the current fixtures are regenerated in a disposable database.
- **Full counts and freeze:** see `docs/evidence/circ-engine-0430.json`.

## Known limits

- **Not implemented:** KCSCCE3/KCSCCL3 (arbitrary stress), the 9C.14 heavy-wall reference stress, a/c < 0.03125, and a/c > 1 (input schema).
- **Residual stress:** the circumferential girth-weld residual profile (Annex 9D for a circumferential flaw) is not implemented, so the residual stress must be entered as a uniform value or a polynomial.
- **LBB:** leak-before-break is not combined with a circumferential surface crack in the assessment. The circumferential LBB tool remains separate.
- **Branch:** only the tensile interaction branch is implemented.
- **Disposition:** stays not evaluated.
