# Annex 9D part II: spheres and heads, storage tanks, corner joints, tee joints, repair welds, simulation, figures — application 0.98.14

Application **0.98.14**, engine 0.44.0, coverage inventory **1.93.0**. Twelfth increment of the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md);
Annex 9D is now complete in the inventory. Implementation verification by the implementing author; independent review and engineering
qualification remain open. Every result keeps `not_evaluated`.

## What changed

- **9D.7–9D.12 mapped with hand re-evaluations.** The Annex 9D module already computed the sphere, head and storage-tank readings (the
  cylinder equations with their clause labels and the chord radius in the attenuation), the corner-joint distributions and attenuations
  (Eqs. 9D.28–9D.44 with Ls by 9D.31–9D.33 and the pad sum rule stated), the branch-connection quartics and the austenitic uniform forms
  (9D.45–9D.48), the tee-joint main-plate and stay-plate distributions (9D.49–9D.63) and the repair-weld distribution (9D.64/9D.65). The new
  tests re-evaluate the attenuation ends, Ls, the tee values and β by thickness band and the repair form by hand, and the coverage records
  name them.
- **9D.13 welding simulation (EDR-C125):** the verification, validation and simplified-method conditions ((a)–(e)) are recorded with every
  simulation-based residual profile (basis `welding_simulation`, 0.98.13) and printed in the engineering report. The product performs no
  simulation.
- **Figures 9D.1–9D.16:** the through-wall distribution figures are covered as drawn by the resolved residual profile chart of the Material &
  stress view; the weld-location, stress-direction and attenuation figures are covered as guidance through the choices and rules stated with
  the record.

## Verification

Manifest `docs/evidence/annex9d2-09814.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite. Inventory regenerated with its hash; gap analysis regenerated.

## Next

0.98.15: Annex 9F part I — Charpy impact and fracture toughness (9F.2, 9F.3).
