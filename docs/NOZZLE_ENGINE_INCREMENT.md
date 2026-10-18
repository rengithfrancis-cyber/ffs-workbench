# Nozzle corner cracks in saved assessments and reports — application 0.52.0

Application **0.52.0**; engine **0.28.0**; applicability register **0.17.0**; engineering report template **2.6.0**; coverage inventory **1.38.0**. The nozzle crack calculator 1.0.0 gives unchanged results; it now also accepts an optional secondary stress (engine use). SQLite schema 4 and the study/archive envelopes are unchanged.

**Owner request (2026-10-17):** "go ahead", following the 0.51.0 nozzle tool, as the embedded (0.49/0.50) and plate (0.47/0.48) work did.

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. The assessment option

**Method & coefficients:** the **Component** selector adds **Nozzle corner crack · 9B.8**. Selecting it shows these options:

| Option | Values |
|---|---|
| Nozzle in a | Cylindrical shell (Eq. 9B.221), spherical shell (9B.220) or plate (9B.222) |
| Stress at the corner | Membrane σnom with ktn (KNCC1), or a cubic along the bisector (KNCC2, σi in stress/lengthⁱ) |
| tn, dn | Nozzle thickness; nozzle diameter between the wall mid-planes (EDR-C53) |
| Crack-face pressure | Optional |
| Pm | Optional entered value. The default is σnom (KNCC1) or Eq. 9C.4 over t (KNCC2), EDR-C55 |
| Stress source | Required: the stress analysis of the uncracked nozzle |

**Inputs taken from the assessment:**
- The crack depth field is the **corner crack radius a**.
- The thickness is the **shell thickness t**.
- Also taken from the assessment: σys, Kmat, the FAD options, and the residual and secondary profiles.
  - **KNCC1:** the profiles must be uniform.
  - **KNCC2:** the profiles may be up to cubic and are re-expressed along the bisector as σi = Pi/t^i (EDR-C57).
- **Not used:**
  - the pressure;
  - the half-length c, although the template check a ≤ c still applies;
  - the inside radius, which only feeds the Level 2 R/t row for shells.

**Points reported:**
- **KNCC1:** the bisector is the base point and the wall surfaces are the edge point.
- **KNCC2:** the bisector only, as the base point.

**Reset or refused:**
- The UI resets the cylinder-only options and remaining life, and switches published ξ to automatic Table 9.3.
- The engine refuses:
  - the other crack geometries;
  - the through-wall and infinite-length options;
  - LBB;
  - remaining life;
  - manual A0/A1;
  - Eq. 9B.187;
  - neglected pressure bending;
  - the primary-profile builder;
  - the Annex 9D weld residual profiles (the 9D.10 corner-joint profile is not implemented);
  - non-uniform profiles for KNCC1, and fourth-order profiles for KNCC2.

**Applicability (register 0.17.0):**
- New declarations: component = **Nozzle (inside corner)**, crack surface = **Inside corner (nozzle)**, crack shape = **Quarter-circular (corner)**.
- The domain check runs the nozzle solution.
- **The 9.2.2(e)(1) cross-reference:**
  - R/t is checked for shells.
  - Wall thickness is checked.
  - The discontinuity distance is **not met**, because a nozzle corner is a major structural discontinuity.
  - There is no crack-length row.

**Other places:**
- The flaw figure is Figure 9B.27, drawn with dn, tn, t and a.
- Switching units converts tn, dn, the stresses and pc, and converts σ1–σ3 as stress/lengthⁱ.
- Compare runs shows "nozzle corner".
- **Studies** work unchanged.

## 2. Reports

**Engineering report: worked equations for every nozzle branch.**
- **Reference stress:** rn (9C.113), q (9C.112) and Pm, given by its basis (σnom, Eq. 9C.4 over t, or the entered value). Then σref (9C.111).
- **KNCC1:** B (9B.220–9B.222) and Mb (9B.218). At each point: Mf (9B.217), kta (9B.219) and K (9B.216).
- **KNCC2:** the four terms of Eq. 9B.224 and K.
- **Residual and secondary K:**
  - KNCC1: the uniform value through Mf·Mb.
  - KNCC2: the re-expressed cubic through Eq. 9B.224.
- As elsewhere, every substituted value must match the record (relative 1e-6), or only the recorded values are shown.

**Details band.** It shows:
- the corner crack radius;
- "Inside corner (nozzle)" and the shell type;
- tn, dn and ktn.

It drops the pressure, the crack length and, for a plate, the diameter.

**Calculation record.** It adds a "Nozzle corner crack solution" section and marks the pressure, c and (for a plate) the inside radius as unused.

## 3. Demo

The demo seed has a new project, **Nozzle corner cracks · illustrative crack G**:
- **NZ-1:** KNCC1, σnom 12 ksi, ktn 2.5.
- **NZ-2:** KNCC2 with a cubic stress.

Both are at a 12 in nozzle in a 1 in shell. The inputs are illustrative; no published worked example exists.

## Checks (implementation verification)

- **Python:** `tests/test_nozzle_engine.py`, 8 tests.
  - **Engine equals calculator:** for KNCC1 cylinder (with pc), KNCC1 sphere (entered Pm) and KNCC2 plate (with pc), to 1e-10 in Kr, with the expected points.
  - **US/SI equivalence:** including the dimensional cubic coefficients.
  - **Profiles:**
    - A uniform secondary stress raises Kr.
    - A non-uniform profile with KNCC1 is refused, and so is a fourth-order profile with KNCC2.
    - The σi = Pi/t^i re-expression is checked against the calculator at t = 2.
  - **Applicability:**
    - The declarations are satisfied.
    - The discontinuity-distance row is not met.
    - There is no crack-length row, and no R/t row for a plate.
  - **Refused combinations** and the KNCC2 a/t limit; published ξ is not used.
  - **Study preview:** Kr increases with a.
  - **Saved runs:** all branches saved, with worked equations reproduced, Figure 9B.27 and the record section.
  - **Integrity:** a tampered record withholds the equations; records without the block are unchanged.
- **Demo seed test:** updated for the new project.
- **Browser:** `tests/browser/nozzle-engine.spec.cjs` checks:
  - the component selector, the reset options, the method note and the labels;
  - KNCC1 (two points, Figure 9B.27);
  - KNCC2 saved, with the engineering report (9C.111, Figure 9B.27, worked equations);
  - the SI switch (Kr unchanged);
  - reopening the saved run, switching to embedded and cylinder, and the 390 px layout.
- **Fixtures:** the 0.27.0 saved-study fixture is archived as `engine-0270`.
- **Full counts and freeze:** see `docs/evidence/nozzle-engine-0520.json`.

## Known limits

- **Not implemented:**
  - remaining-life growth of a corner crack;
  - the Annex 9D.10 corner-joint residual profile;
  - the weight-function forms for cracks A–F;
  - LBB at nozzles.
- **Corner stress:** the stress at the corner is the user's stress analysis; the workbench does not compute it.
- **No published worked example.**
- **Disposition:** stays not evaluated.
