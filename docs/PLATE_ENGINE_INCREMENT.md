# Plate cracks in saved assessments and reports — application 0.48.0

Application **0.48.0**; engine **0.26.0**; applicability register **0.15.0**; engineering report template **2.4.0**; coverage inventory **1.34.0**. Plate crack calculator 1.0.0 is unchanged. SQLite schema 4 and the study/archive envelopes are unchanged.

**Owner request (2026-10-17):** "go ahead with flat plates", then "go ahead". This increment follows the 0.47.0 tool, as the sphere (0.45/0.46) and circumferential (0.42/0.43) work did.

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. The assessment option

**Method & coefficients:** the **Component** selector now offers Cylinder, Sphere or **Flat plate**. Selecting Flat plate shows these options:

| Option | Values |
|---|---|
| Crack shape | Semi-elliptical (KPSCE1/2), infinite length (KPSCL1) or through-wall (KPTC) |
| Primary loading | Membrane and bending stress, or a stress polynomial (KPSCE2; always for KPSCL1) |
| Plate half-width W | Measured from the crack centre line; blank for an infinite plate |
| Crack-face pressure | Optional |
| Restraint | Pin-jointed by default, bending restraint, or normal restraint (semi-elliptical crack) |
| Stress source | Required |

**Inputs taken from the assessment:** t, a, c, σys, Kmat, the residual and secondary profiles, and the FAD options. The assessment's **inside radius and pressure are not used** (EDR-C46).

**Points reported:** KPTC crack tip (base); deepest point (base); surface point (edge).

**Reset or refused:** the UI resets the cylinder-only options and switches published ξ to automatic Table 9.3. The engine refuses them, together with the cylinder weld residual profiles.

**Applicability (register 0.15.0):**
- The component declaration gains "Flat plate".
- The required declarations are component = plate, the crack shape, and the through-wall surface for KPTC.
- The domain check (a/t, a/c, c/W, fw) runs the plate solution.
- The 9.2.2(e)(1) cross-reference omits the shell-only R/t and Lmsd rows.

**Other places:**
- The flaw figure follows the selection: Figure 9B.2(a), 9B.2(b) or 9B.1, with W.
- Switching units converts W, the stresses and pc.
- Compare runs shows "plate".
- **Studies** work unchanged.
- **Remaining life (9.5.1)** grows plate surface cracks (the infinite-length crack in depth only) and refuses KPTC.

## 2. Reports

**Engineering report: worked equations for every plate branch.**
- **RPTC:** α = c/W and σref (9C.27); for KPTC, ψ, Mb (9B.9), fw (9B.11) and K (9B.8).
- **RPSCL1:** α = a/t and Eq. 9C.31; for KPSCL1, G0–G4 from the Table 9B.2 equation form (re-evaluated) and K (9B.12).
- **RPSCE1/2:** α (9C.33/9C.34), with Eq. 9C.31 or Eq. 9C.30 with g, by restraint; Q and fw (9B.19).
- **KPSCE1:** at both points, M1–M3, g, fφ, Mm, H1, H2, q, H, Mb and K (9B.14).
- **KPSCE2:** the Table 9B.12 corners at t/Ri = 0, G0–G4 and K (9B.43).
- **Residual and secondary K:** as recorded.
- As elsewhere, every substituted value must match the record (relative 1e-6), or only the recorded values are shown.

**Calculation record.** It adds a "Plate crack solution" section and marks the inside radius and pressure inputs as unused.

**Details band.** It shows "Flat plate", the half-width and the restraint, and drops the pressure and diameter rows.

## 3. Demo

The demo seed has a new project, **Flat plate · illustrative plate cracks**: PL-1, a semi-elliptical crack (KPSCE1, W = 8 in), and PL-2, a through-wall crack (KPTC). The inputs are illustrative; no published worked example exists.

## Checks (implementation verification)

- **Python:** `tests/test_plate_engine.py`, 7 tests.
  - The engine equals the stand-alone calculator for all five branches, including restraint, crack-face pressure and the narrow-plate α, to 1e-10 in Kr.
  - US/SI equivalence.
  - Applicability declarations, no shell-only rows, and the c/W refusal on the Applicability tab.
  - Refused combinations, and published ξ not used.
  - Remaining life (surface crack grows; infinite-length depth only; KPTC refused) and a study preview.
  - All five branches saved, with worked equations reproduced, the right figure, and the record section.
  - A tampered record withholds the equations; records without the block are unchanged.
- **Demo seed test:** updated for the new project.
- **Browser:** `tests/browser/plate-engine.spec.cjs` checks:
  - the component selector and the reset options, and KPSCE1 with W (Figure 9B.2(a), pressure input marked unused);
  - KPTC saved, with the engineering report (9C.3.1, Figure 9B.1, worked equations);
  - KPSCL1 and the SI switch (Kr unchanged);
  - reopening the saved run, switching to sphere and cylinder, and the 390 px layout.
- **Fixtures:** the 0.25.0 saved-study fixture is archived as `engine-0250`.
- **Full counts and freeze:** see `docs/evidence/plate-engine-0480.json`.

## Known limits

- **Not implemented:**
  - embedded cracks;
  - KPSCL2/KPSCE3;
  - the Table 9B.3 fits;
  - the 9B.41/9B.42 width forms;
  - plate joint residual profiles;
  - LBB for plates.
- **No published worked example.**
- **Disposition:** stays not evaluated.
