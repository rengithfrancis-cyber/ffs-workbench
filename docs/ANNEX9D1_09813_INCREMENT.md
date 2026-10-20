# Annex 9D part I: applicability, data, heat input, modifying factors, girth and seam welds — application 0.98.13

Application **0.98.13**, engine 0.44.0, coverage inventory **1.92.0**. Eleventh increment of the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md).
Implementation verification by the implementing author; independent review and engineering qualification remain open. Every result keeps
`not_evaluated`.

## What changed

- **9D.1–9D.6 covered in the inventory.** The Annex 9D residual-stress module already computed the effective yield (Eqs. 9D.1/9D.2), the
  uniform PWHT values (9D.3/9D.4), the quantified pressure-test reduction (9D.4.2), the heat-input class from the welding parameters
  (Eqs. 9D.5/9D.6), from an entered rate or from Table 9D.1/9D.1M, the girth-weld distributions (Eqs. 9D.7–9D.21 with the 9D.5.1(c)
  attenuation and its thin-wall reversal) and the longitudinal-seam distributions (Eqs. 9D.22–9D.27). This increment maps every clause,
  equation and table to named tests: Table 9D.1/9D.1M is asserted value by value against the printed tables, the heat-input classes are
  checked at the printed thresholds in both unit systems, and the attenuation branches are evaluated by hand.
- **9D.2.7 / 9D.2.8 recorded routes (EDR-C124):** a polynomial residual profile takes an optional basis (literature, measurement,
  experimental analysis, numerical analysis, welding simulation, other). The record and the engineering report print the clause the route
  falls under and its conditions. The field is dropped from serialized records when absent, so earlier records keep their shape and hash.
- The scope, applicability and data clauses (9D.1.x, 9D.2.1, 9D.2.3–9D.2.5, 9D.3.1/9D.3.2) are covered as guidance tied to the inputs and
  statements of the Annex 9D record.

## Verification

Manifest `docs/evidence/annex9d1-09813.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite (Annex 9D spec extended with the polynomial route). Inventory regenerated with its hash; gap analysis regenerated.

## Next

0.98.14: Annex 9D part II — spheres and heads, storage tanks, corner joints, tee joints, repair welds, the simplified simulation-based method
(9D.7–9D.13) and Figures 9D.1–9D.16.
