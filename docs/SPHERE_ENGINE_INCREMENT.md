# Sphere cracks in saved assessments and reports — application 0.46.0

Application **0.46.0**; engine **0.25.0**; applicability register **0.14.0**; engineering report template **2.3.0**; coverage inventory **1.32.0**. Sphere crack calculator 1.0.0 is unchanged. SQLite schema 4 and the study/archive envelopes are unchanged.

**Owner request (2026-10-17):** "add sphere cracks to saved assessments and the report".

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. The assessment option

**Method & coefficients** has a new **Component** selector: Cylinder (the template solutions) or Sphere. Selecting Sphere shows these options:

| Option | Values |
|---|---|
| Crack shape | Surface semi-elliptical (KSSCCE1/2), surface 360° (KSSCCL1/2) or through-wall (KSTC) |
| Cracked surface | Inside or outside (surface cracks) |
| Primary loading | Internal pressure, a stress polynomial σ0–σ4 (surface cracks), or σm/σb (through-wall crack), with its source |

**Inputs taken from the assessment:** Ri is the sphere inside radius. Geometry, pressure, yield strength, resolved toughness, residual and secondary profiles and the FAD options also come from the assessment.

**Points reported:** deepest (base) and surface (edge); the deepest point only for 360°; inside surface (base) and outside surface (edge) for KSTC.

**Reset or refused:** the UI resets the cylinder-only options and switches published ξ to automatic Table 9.3. The engine refuses manual A0/A1, Eq. 9B.187, LBB, the primary-profile builder, the cylinder through-wall and infinite modes, a circumferential block, and the cylinder weld residual profiles (EDR-C40, EDR-C41).

**Applicability (register 0.14.0):**
- The component declaration gains "Sphere".
- The required declarations are component = sphere, the crack surface and shape, and orientation = circumferential for the surface cracks.
- The domain check runs the sphere solution itself, so the table ranges, unprinted blocks and λ limits appear on the Applicability tab.

**Unit switch:** the sphere stresses convert with the assessment units.

**Other places:**
- The flaw figure follows the selection: Figure 9B.23, 9B.22 or 9B.21.
- Compare runs shows "sphere" and notes when the component differs.
- **Studies** recalculate full requests, so they work unchanged.
- **Remaining life (9.5.1)** grows the sphere surface cracks; the 360° crack grows in depth only, and the through-wall crack is refused.

## 2. Reports

**Engineering report: worked equations for every sphere branch.**
- **RSTC:** Pm/Pb (Eqs. 9C.109/9C.110 or the entered σm/σb), λ, Mt (9C.15) and σref (9C.47); G0/G1/Gp at both surfaces with the t/Ri rows and weights; K from Eq. 9B.205 or 9B.203; residual and secondary K as membrane/bending equivalents.
- **RSSCCL:** α, Ms = 1/(1 − α) and σref (9C.64); the Table 9B.18 corners and the interpolated G0–G4; K from Eqs. 9B.208/9B.209 or 9B.210.
- **RSSCCE:** λa, Mt(λa), Ms (9C.18), α, g and σref (9C.85); Q and the Table 9B.19/9B.20 corners; G0–G4 at both points; K from Eqs. 9B.211/9B.212 or 9B.215.
- **All branches:** then the existing interaction and FAD steps. As elsewhere, every substituted value must match the record (relative 1e-6), or only the recorded values are shown.

**Calculation record.** It adds a "Sphere crack influence coefficients" section with the lookups, the points and the reference-stress terms.

**Details band.** It shows "Sphere" as the crack direction and "spherical shell" for the component.

## 3. Demo

The demo seed has a new project, **Spherical vessel · illustrative sphere cracks**: SP-1, a semi-elliptical inside crack, and SP-2, a through-wall crack. Both use illustrative inputs; no published worked example exists.

## Checks (implementation verification)

- **Python:** `tests/test_sphere_engine.py`, 7 tests.
  - The engine equals the stand-alone calculator for all six branches (three shapes × pressure/stress forms), to 1e-10 in Kr.
  - US/SI equivalence.
  - Applicability declarations, and the λ-limit refusal shown on the Applicability tab.
  - Refused combinations, and published ξ not used.
  - Remaining life (sphere surface crack, 360° depth-only, through-wall refused) and a study preview.
  - All six branches saved, with worked equations reproduced, the right figure, and the calculation-record section.
  - A tampered record withholds the equations; records without the block are unchanged.
- **Demo seed test:** updated for the new project.
- **Browser:** `tests/browser/sphere-engine.spec.cjs` checks:
  - the component selector and the reset options, and KSSCCE1 (Figure 9B.23);
  - KSTC with σm/σb, saved, with the engineering report (9C.6.1, Figure 9B.21, worked equations);
  - the 360° outside crack (single point) and the SI switch (Kr unchanged);
  - reopening the saved run, switching back to cylinder, and the 390 px layout.
- **Fixtures:** the 0.24.0 saved-study fixture is archived as `engine-0240`.
- **Full counts and freeze:** see `docs/evidence/sphere-engine-0460.json`.

## Known limits

- **Not implemented:**
  - KSSCCL3/KSSCCE3;
  - embedded cracks;
  - a/c < 0.03125 (and a/c > 1 through the input schema);
  - the Annex 9D sphere joint residual profiles;
  - LBB for spheres.
- **No published worked example.**
- **Disposition:** stays not evaluated.
