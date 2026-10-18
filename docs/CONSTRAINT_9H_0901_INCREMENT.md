# Annex 9H constraint-modified toughness — application 0.90.1

Application **0.90.1**, **engine 0.42.0**, workspace schema 10 (unchanged), coverage inventory 1.65.0 (version only; Annex 9H
lies outside the 9A–9F inventory and is tracked in the register). Second part of the Level 3 increment of
[PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md); phase D is complete. Source: Annex 9H (PDF 957–966), equations read from the
rendered pages 958–959, Tables 9H.1 and 9H.4 checked on the rendered pages.

## What changed

### The procedure (backend/ffs/constraint_9h.py; EDR-C102)

`constraint_9h` on the Master Curve toughness applies 9H.1.3 STEPs 1–10:

1. Primary, secondary and residual stresses linearised over 0 ≤ x ≤ a (Eqs. 9H.1/9H.2); the deviation of each profile from
   its line is printed. The primary profile is derived where the product holds it as a polynomial or membrane/bending
   (flat plate, longitudinal templates, circumferential axial polynomial); otherwise σm^P and σb^P are supplied with a basis.
2. τm, τb from Tables 9H.1–9H.5 by geometry and surface, interpolated (linear in a/t, in ln(c/a) and ln(t/Ri)), floored at −1.
3–5. T-stress (Eqs. 9H.3–9H.7) with T^SR = max(T^S + T^R, −0.4σys).
6–7. ΔT0 = Tσ/(10 MPa/°C) or Tσ/(0.806 ksi/°F) when Tσ < 0 (Eqs. 9H.8–9H.11), T0CM (9H.12), from the Master Curve T0 after any
   temper-embrittlement or hydrogen shift.
8–10. K_median (9H.13/14), L (9H.15), K_mat (9H.16/17), capped at the Master Curve upper-shelf value.

Refusals: geometries other than semi-elliptical surface flaws in plates and cylinders; combination with the dynamic or arrest
shifts; table ranges; the blank and the suspect cells of Table 9H.4 (EDR-B21).

### Report, flags and web form

The STEP 4 toughness section prints a **Constraint-Modified Toughness, Annex 9H** band with every step. The run carries the
review flag `constraint_9h`. Material & stress → Master Curve gains *Apply the Annex 9H constraint adjustment* (Pf, optional
supplied primary σm/σb with basis, material and linearity statements). Engineering report template 2.21.0.

## Checks (implementation verification — not an independent review)

- `tests/test_constraint_9h.py` (5): printed nodes, the −1 floor, interpolation in ln(c/a), range, blank and suspect-cell
  refusals; Eqs. 9H.1/9H.2 on a linear profile; US and SI runs agreeing and a hand check of Tσ, ΔT0 and K_mat; the raised
  toughness and the review flag; the refusal rules, a supplied primary stress and a flat plate; the report band.
- Browser `constraint-9h.spec.cjs`: the adjustment applied, saved and printed with its flag.
- Saved-study fixtures regenerated for engine 0.42.0 (hashes and engine version only).
- Python 679, JavaScript 62, contracts 9, browser 131 on the final tree. See `docs/evidence/constraint9h-0901.json`.

## Next

Phase E of the plan (platform).
