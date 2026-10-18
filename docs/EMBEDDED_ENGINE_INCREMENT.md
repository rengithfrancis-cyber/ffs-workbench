# Embedded cracks in saved assessments and reports — application 0.50.0

Application **0.50.0**; engine **0.27.0**; applicability register **0.16.0**; engineering report template **2.5.0**; coverage inventory **1.36.0**. Embedded crack calculator 1.0.0 is unchanged in its results; it now also accepts an optional secondary profile. SQLite schema 4 and the study/archive envelopes are unchanged.

**Owner request (2026-10-17):** "go ahead with embedded cracks". This increment follows the 0.49.0 tool, as the plate (0.47/0.48), sphere (0.45/0.46) and circumferential (0.42/0.43) work did.

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. The assessment option

**Method & coefficients:** the **Component** selector now offers Cylinder, Sphere, Flat plate or **Embedded crack**. Selecting Embedded crack shows these options:

| Option | Values |
|---|---|
| Embedded in | Flat plate (9B.3.7–9B.3.9), cylinder (9B.5.16–9B.5.19) or sphere (9B.6.8/9B.6.9); shells need Ri/t ≥ 5 |
| Crack orientation | Longitudinal or circumferential (cylinder only) |
| Crack shape | Elliptical (points A, B and C) or infinite length (points A and B) |
| Primary loading | Membrane and bending (KPECE1) or a stress polynomial (KPECE2; always for the infinite crack and for shells) |
| d1 | Depth of the crack centre from the reference surface x = 0 |
| Plate half-width W | Elliptical crack in a plate; blank for an infinite plate |
| Crack-face pressure | Optional |
| Stress source | Required |

**Inputs taken from the assessment:**
- The crack depth field is the **half-height a**, so the crack height is 2a, and the half-length field is c. Both labels say so.
- Also taken from the assessment: t, σys, Kmat, the residual and secondary profiles, the FAD options and, for shells, the inside radius.
- **Not used:** the assessment's pressure, and the inside radius for a plate.

**Points reported (EDR-C52):**
- The FAD uses the governing tip, A or B, whichever has the higher Kr, as the **base** point.
- End C is the **edge** point. The infinite crack has the base point only.
- The record keeps all three points and names the governing tip.

**Reset or refused:**
- The UI resets the cylinder-only options, clears remaining life and switches published ξ to automatic Table 9.3.
- The engine refuses:
  - the other crack geometries;
  - the cylinder through-wall and infinite-length options;
  - LBB;
  - remaining life (growth and surface recategorization of an embedded crack are not implemented);
  - manual A0/A1;
  - Eq. 9B.187;
  - neglected pressure bending;
  - the primary-profile builder;
  - the Annex 9D weld residual profiles.

**Applicability (register 0.16.0):**
- The declarations gain crack surface = **Embedded** and crack shape = **Elliptical (embedded)**.
- The required declarations are:
  - the component;
  - crack surface = embedded;
  - the shape;
  - the orientation, for shells.
- The domain check runs the embedded solution.
- The 9.2.2(e)(1) cross-reference treats an embedded crack in a plate like a plate, without the shell-only rows.

**Other places:**
- The flaw figure follows the selection: Figure 9B.3(a) or 9B.3(b), with d1.
- Switching units converts d1, W, the stresses and pc.
- Compare runs shows "embedded".
- **Studies** work unchanged.

## 2. Reports

**Engineering report: worked equations for every embedded branch.**
- **Reference stress (Eq. 9C.35):** Pm and Pb from the stress (Eqs. 9C.3–9C.5), with Pb taken in tension at the nearer surface. Then the ligament d to the nearer surface (EDR-C50), α from Eqs. 9C.37/9C.39/9C.40, and σref.
- **Q and fw** for the elliptical crack.
- **Table interpolation:** the Table 9B.4 or 9B.5 corners and weights.
- **KPECE1:** σme and σbe (9B.73/9B.74). At each of A, B and C: H90, H0, H270, Hφ, fφ, Mm, f90, f270, fβ, Mb (sign per EDR-A19) and K.
- **KPECL / KPECE2 and the shell identifiers:** the stress terms about the crack centre, T0–T4; G0–G4 at each point; and K. For d1/t > 0.5, the reversed-field statement.
- **Residual and secondary K:** at each point.
- As elsewhere, every substituted value must match the record (relative 1e-6), or only the recorded values are shown.
- **Formatting:** negative stresses inside an expression are parenthesised.

**Calculation record.**
- A new "Embedded crack solution" section shows the identifiers, d1, the reversed-field flag, Q and fw, the points with KP, KR and KS, and the paired reference stress.
- The input rows add the embedded block.
- The pressure, and for a plate the inside radius, are marked as unused.

## 3. Demo

The demo seed has a new project, **Embedded cracks · illustrative subsurface flaws**:
- **EM-1:** an elliptical embedded crack in a 1 in plate (KPECE1).
- **EM-2:** an infinite-length circumferential embedded crack in a 20 in inside-radius cylinder (KCECCL, d1/t = 0.6, reversed field).

The inputs are illustrative; no published worked example exists.

## Checks (implementation verification)

- **Python:** `tests/test_embedded_engine.py`, 7 tests.
  - **Engine equals calculator:** for seven branches, to 1e-10 in Kr, with the governing tip chosen correctly. The branches are plate KPECE1 (with W), KPECE1 reversed (with pc), KPECE2 reversed, KPECL, cylinder KCECCL, cylinder KCECLE and sphere KSECCE.
  - **US/SI equivalence** for all seven branches.
  - **Secondary profile:** it raises Kr.
  - **Applicability:** the declarations are satisfied, including the shell orientation.
  - **Refused combinations,** including remaining life and the Ri/t limit; published ξ is not used.
  - **Study preview:** Kr increases with a.
  - **Saved runs:** all seven branches saved, with worked equations reproduced, Figure 9B.3(a)/(b) and the record section.
  - **Integrity:** a tampered record withholds the equations; records without the block are unchanged.
- **Demo seed test:** updated for the new project.
- **Browser:** `tests/browser/embedded-engine.spec.cjs` checks:
  - the component selector, the reset options and the method note;
  - KPECE1 with Figure 9B.3(a) (pressure unused, depth labelled half-height);
  - KCECCL saved, with the engineering report (9C.35, Figure 9B.3(b), worked equations);
  - the SI switch (Kr unchanged);
  - reopening the saved run, switching to plate and cylinder, and the 390 px layout.
- **Fixtures:** the 0.26.0 saved-study fixture is archived as `engine-0260`.
- **Full counts and freeze:** see `docs/evidence/embedded-engine-0500.json`.

## Known limits

- **Not implemented:**
  - remaining-life growth of an embedded crack and its recategorization when it nears a surface (9.3.6.6);
  - the weight-function forms;
  - embedded cracks in other components;
  - LBB for embedded cracks.
- **Source sign:** the Eq. 9B.86 sign (EDR-A19) still needs a source check.
- **No published worked example.**
- **Disposition:** stays not evaluated.
