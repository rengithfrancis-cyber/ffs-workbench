# Nozzles, rings, bars and bolts, fillet welds, elbows, sleeves and clad (Annex 9B.7–9B.13, 9C.7–9C.13) — application 0.98.11

Application **0.98.11**, engine 0.44.0, nozzle calculator **1.1.0**, ring calculator **1.4.0**, bar/bolt calculator **1.1.0**, fillet-weld
calculator **1.2.0**, solution guide **1.3.0**, coverage inventory **1.90.0**. Ninth increment of the
[Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md). Implementation verification by the implementing author; independent review and
engineering qualification remain open. Every result keeps `not_evaluated`.

## What changed

- **Printed limits with every attachment result:** the notes of 9B.8.1.2/9B.8.2.2 and 9C.8.1.2/9C.8.2.2 (nozzle corner cracks: the figures,
  ktn, the KNCC2 limits a/t and a/tn ≤ 0.5 and φ = π/4, the Pm basis with the stress concentration neglected), 9B.9.1.2/9B.9.2.2 and 9C.9.1.2
  (ring-stiffened cylinders: a/t, Ar/t², the Ri/t clamp, the fillet-weld effect, the internal and external configurations, the surface-stress
  basis of Pm and Pb), 9B.11.1.2–9B.11.4.2 and 9C.11.1.2–9C.11.4.2 (bars and bolts: the ζ ranges, the F/M stress equations, the bolt notes,
  the equivalent-flaw statements) and 9B.12.1.2/9C.12.1.2 (fillet welds: a/t, a/c, rw/t, α, L/t, the stress basis), listed as satisfied/not
  satisfied with the value used; the dimensional limits were already refused beyond.
- **General-solution and scope clauses stated** (`backend/ffs/general_solutions.py`, solution guide 1.3.0, EDR-C122): 9B.7/9C.7 elbows and
  pipe bends, 9B.8.3/9C.8.3 cracks A–G at nozzles, 9B.10/9C.10 sleeve-reinforced cylinders, 9B.12.2/9C.12.1.3 tee-junction fillet welds and
  9B.13/9C.13 clad components, each with its listed K and R identifiers checked against Table 9B.1 and marked implemented (all of them are, as
  tools or assessment routes). The nozzle tool's 9B.8.3 lists now mark the weight-function solutions as implemented; the fillet-weld tool
  carries the 9B.12.2 lists.
- **Inventory 1.90.0:** the 9B.7–9B.13 and 9C.7–9C.13 clauses and sub-clauses, Eqs. 9B.216–9B.260 and 9C.111–9C.123 (mapped to the existing
  by-hand tests of the four calculators), Tables 9B.21/9B.22 and Figures 9B.26–9B.33 covered with modes and named tests; Figures 9B.26 and
  9B.29 (crack-location figures) are covered as guidance, not drawn.

## Verification

Manifest `docs/evidence/attachments-09811.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite (the nozzle, ring, bar and fillet specs extended with a limits row). Inventory regenerated with its hash; gap analysis regenerated.

## Next

0.98.12: weight functions (9B.14 completion: 9B.14.4 influence coefficients at any crack-front position, 9B.14.6 numerical integration).
