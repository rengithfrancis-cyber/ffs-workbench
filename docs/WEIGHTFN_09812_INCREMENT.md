# Weight functions (Annex 9B.14) — application 0.98.12

Application **0.98.12**, engine 0.44.0, weight-function calculator **1.3.0**, coverage inventory **1.91.0**. Tenth increment of the
[Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md). Implementation verification by the implementing author; independent review and
engineering qualification remain open. Every result keeps `not_evaluated`.

## What changed

- **9B.14.1–9B.14.3 and 9B.14.5 covered:** the weight-function integral (Eq. 9B.261) with the endpoint weight functions (9B.262/9B.263),
  M/N from G0/G1 (9B.267–9B.272), the polynomial superposition (9B.273/9B.274) and the G2–G4 closed forms (9B.275–9B.280) were already the
  tool's method for the eight …3 families; the new tests show the uniform and linear identities (Eqs. 9B.264–9B.266) hold to 1e-10 and that
  the closed forms equal the integrals of x², x³, x⁴ through the weight function.
- **9B.14.4 / 9B.14.5(c) crack-front forms (Eqs. 9B.281–9B.300)** transcribed from the rendered pages (M1–M4 with z = sin φ, δ, ω, η; the
  weight functions h1/h2 and the two-part integral of Eq. 9B.300, integrated in closed form segment by segment and checked against an
  independent quadrature). The weight-function tool accepts a crack-front angle φ (0–90° exclusive, semi-elliptical families) and reports
  the block as a **diagnostic that does not enter the FAD**: as transcribed, the printed forms reproduce a uniform stress at only 0.66–0.85
  of G0·σ0·√(πa/Q) and a linear stress at 0.84–0.96 of G1·σ1·(a/t)·√(πa/Q), and the printed G2–G4 differ from the integrals of the same weight
  function by 3–10 %. The identity ratios, both K estimates and the printed and integrated G2–G4 are printed with every result for independent
  review of the source (possible errata or a transcription difference; EDR-C123). 9B.14.4 and Eqs. 9B.281–9B.300 stay **partial**.
- **9B.14.6** stated as guidance (numerical integration per references [42]/[43]; this product integrates the piecewise-linear σ(x) exactly).
- **Inventory 1.91.0:** 9B.14 and its sub-clauses and Eqs. 9B.261–9B.300 covered with modes and named tests.

## Verification

Manifest `docs/evidence/weightfn-09812.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite (weight-function spec extended with the φ diagnostic). Inventory regenerated with its hash; gap analysis regenerated.

## Next

0.98.13: Annex 9D I — applicability, data, heat input, modifying factors, girth and seam welds (9D.1–9D.6).
