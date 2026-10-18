# Fillet-weld cracks in saved assessments and reports — application 0.58.0

Application **0.58.0**; engine **0.31.0**; applicability register **0.20.0**; engineering report template **2.9.0**; coverage inventory **1.44.0**. The fillet crack calculator 1.0.0 gives unchanged results. SQLite schema 4 and the study/archive envelopes are unchanged.

**Owner request (2026-10-17):** "finish the gap first" — the saved-assessment integration of the 0.57.0 fillet tool.

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. The assessment option

**Method & coefficients:** the **Component** selector adds **Fillet-weld tee joint · 9B.12**. The block supplies rw, α (degrees), L, optional W, σm, σb, pc and the 9C.3.4 restraint; the assessment supplies t, a, c, σys, Kmat, the FAD options and **uniform** residual/secondary stresses (through Mkm·Mm, EDR-C67). The inside radius and pressure are not used (EDR-C70).

**Points:** the deepest point (the source's B) is the base and the surface point (A) the edge.

**Reset or refused:** the standard set (other geometries, through-wall/infinite, LBB, remaining life, manual A0/A1, Eq. 9B.187, neglected pressure bending, the profile builder, Annex 9D seam-weld profiles, non-uniform profiles).

**Applicability (register 0.20.0):** component = **Fillet-welded tee joint**; required crack shape semi-elliptical; the domain check runs KFWSCE1 (a/t, a/c, rw/t, α, L/t). The 9.2.2(e)(1) cross-reference checks the plate-like wall-thickness and crack-length rows and reports the discontinuity distance as **not met** (the crack is at a welded attachment).

**Other places:** Figure 9B.33 with the entered dimensions; unit switching converts rw, L, W and the stresses; Compare runs shows "fillet weld"; studies work unchanged; the page header names KFWSCE1 (0.56.1 activeMethod).

## 2. Reports

**Engineering report (worked equations):** the 9C.3.4.1 reference stress (α by 9C.33/9C.34, pin or restrained g); Q, fw; per point the Newman–Raju Mm/Mb, the Mk factors with their F1–F4, and Eq. 9B.250; residual and secondary K through Mkm·Mm. Every substituted value must match the record (1e-6) or only the recorded values are shown.

**Details band:** rw, α, L, W and the restraint; the pressure and diameter rows are dropped.

**Calculation record:** a "Fillet-weld tee-joint crack solution" section (geometry, Q/fw, both points' Mk/Mm/Mb/K, the reference stress); the pressure, radius and polynomial inputs are marked unused.

## 3. Demo

A new project, **Fillet-weld tee joint · illustrative toe cracks**: FW-1 (a/t = 0.05, notch-amplified) and FW-2 (a/t = 0.3, where the deepest-point Mk floors at 1 and K matches the plate solution).

## Checks (implementation verification)

- **Python:** `tests/test_fillet_engine.py`, 7 tests — engine equals calculator (pin and restrained-with-W branches) to 1e-10 in Kr; US/SI; uniform secondary raises Kr, non-uniform and negative refused; declarations and the Lmsd not-met row; refusals and limits; studies; saved runs with worked equations, Figure 9B.33 and the record section; tampered record; unchanged plain records.
- **Demo seed test** updated.
- **Browser:** `tests/browser/fillet-engine.spec.cjs` — the component option, the KFWSCE1 header, the shallow-crack amplification, Figure 9B.33, the saved run with its engineering report, the SI switch, reopening, 390 px.
- **Fixtures:** the 0.30.0 fixture is archived as `engine-0300`.
- **Full counts and freeze:** see `docs/evidence/fillet-engine-0580.json`.

## Known limits

- Remaining-life growth at the weld toe is refused (the Mk field changes with a).
- The 9B.12.2 / 9C.12.1.3 general tee-junction guidance is not implemented.
- No published worked example; tensile branch only; disposition stays not evaluated.
