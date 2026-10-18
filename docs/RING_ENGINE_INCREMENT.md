# Ring-stiffened cylinders in saved assessments and reports — application 0.56.0

Application **0.56.0**; engine **0.30.0**; applicability register **0.19.0**; engineering report template **2.8.0**; coverage inventory **1.42.0**. The ring crack calculator 1.0.0 gives unchanged results. SQLite schema 4 and the study/archive envelopes are unchanged.

**Owner request (2026-10-17):** "go ahead with next", following the 0.55.0 ring-stiffened tool.

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. The assessment option

**Method & coefficients:** the **Component** selector adds **Ring-stiffened cylinder · 9B.9**. Selecting it shows these options:

| Option | Values |
|---|---|
| Cracks | At one fillet-weld toe (KRCSCCL1) or at both toes (KRCSCCL2) |
| Ring cross-sectional area Ar | In the assessment length unit squared |
| σs,ID, σs,OD | Axial surface stresses at the ring in the uncracked cylinder, for the reference stress |
| Stress source | Required: the stress analysis of the uncracked cylinder |

**Inputs from the assessment (EDR-C66):**
- Ri, t, the crack depth a and — unlike the other alternative geometries — the **internal pressure**, which enters K directly (K = p·Mp·√πa).
- Also: σys, Kmat and the FAD options.
- Residual and secondary stresses must be **uniform** and enter through G0 of the 360° circumferential crack (EDR-C64).
- **Not used:** the half-length c (the template check a ≤ c still applies) and the hoop polynomial.

**Point reported:** one point, the 360° front at the weld toe, as the base.

**Reset or refused:** the same set as the other geometries, including remaining life, LBB, manual A0/A1, Eq. 9B.187 and the Annex 9D weld profiles (seam-weld profiles; the fillet-toe residual stress is entered as a uniform value).

**Applicability (register 0.19.0):**
- New declaration: component = **Ring-stiffened cylinder**.
- Required: inside surface, circumferential orientation, full circumference.
- The domain check runs the ring solution (a/t, Ar/t², the Ri/t clamp).
- **The 9.2.2(e)(1) cross-reference:** R/t and wall thickness are checked; the crack length (360°) and the discontinuity distance (the crack is at the ring attachment) are not met.

**Other places:**
- The flaw figure is Figure 9B.28(a) with the crack(s) drawn at the toe(s).
- Switching units converts Ar (in² ↔ mm²) and the ring stresses.
- Compare runs shows "ring-stiffened".
- **Studies** work unchanged.

## 2. Reports

**Engineering report: worked equations.**
- **Reference stress:** Pm and Pb (9C.114/9C.115), σmc, Z (9C.79), the equivalent σm (9C.78), u (9C.84) and σref (9C.77).
- **K:** the Table 9B.21 interpolation corners with weights, Ri/t (and its clamp when used), Ar/t², Mp, and K = p·Mp·√(πa).
- **Residual and secondary K:** the G0 of Table 9B.11 and the uniform stress.
- Every substituted value must match the record (relative 1e-6), or only the recorded values are shown.

**Details band.** It shows the ring area, the ring surface stresses, the toe count and "Circumferential, ring-stiffened cylinder"; it drops the crack-length row.

**Calculation record.** It adds a "Ring-stiffened cylinder crack solution" section; the pressure row is labelled as the Eq. 9B.226/9B.227 input and c as unused.

## 3. Demo

The demo seed has a new project, **Ring-stiffened cylinder · illustrative ring-toe cracks**:
- **RG-1:** one toe, Ar = 4 in².
- **RG-2:** both toes, Ar = 8 in².

Both at a 100 in ID column with a 1 in wall. The inputs are illustrative; no published worked example exists.

## Checks (implementation verification)

- **Python:** `tests/test_ring_engine.py`, 7 tests.
  - **Engine equals calculator** for both crack counts, to 1e-10 in Kr.
  - **US/SI equivalence,** with Ar converted as an area.
  - **Profiles:** a uniform secondary stress raises Kr; non-uniform and negative secondary stresses are refused (the 0.54.1 tensile-branch rule).
  - **Applicability:** the declarations; R/t satisfied; the crack-length and Lmsd rows not met.
  - **Refused combinations,** the a/t and Ar/t² limits, the Ri/t clamp note, and published ξ not used.
  - **Study preview:** Kr increases with a.
  - **Saved runs:** both branches, with worked equations reproduced, Figure 9B.28(a), the Table 9B.21 corners and the record section.
  - **Integrity:** a tampered record withholds the equations; records without the block are unchanged.
- **Demo seed test:** updated for the new project.
- **Browser:** `tests/browser/ring-engine.spec.cjs` checks the component option, labels (pressure used, c unused), both crack counts, the saved run with its engineering report, the SI switch, reopening, and the 390 px layout.
- **Fixtures:** the 0.29.1 saved-study fixture is archived as `engine-0291`.
- **Full counts and freeze:** see `docs/evidence/ring-engine-0560.json`.

## Known limits

- **Not implemented:** the external ring under vacuum (9B.9.1.2(f)); remaining-life growth of the ring-toe crack.
- **Open interpretations:** Ar/t² (EDR-C63) and the residual-stress treatment (EDR-C64).
- **No published worked example.**
- **Disposition:** stays not evaluated.
