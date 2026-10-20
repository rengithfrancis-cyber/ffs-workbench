# Spheres (Annex 9B.6, 9C.6) — application 0.98.10

Application **0.98.10**, engine 0.44.0, sphere calculator **1.1.0**, flaw figures **2.14.0**, coverage inventory **1.89.0**. Eighth increment
of the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md). Implementation verification by the implementing author; independent review and
engineering qualification remain open. Every result keeps `not_evaluated`.

## What changed

- **Printed limits with every sphere result:** the notes of 9B.6.1.2 (KSTC: Figure 9B.21, the Table 9B.16/9B.17 fits and the per-row λ project
  limit of EDR-C36), 9B.6.2.2/9B.6.3.2 (360°: a/t ≤ 0.8, 0.001 < t/Ri ≤ 0.3333), 9B.6.5.2/9B.6.6.2 (semi-elliptical: tables and 9B.14.3, Q,
  the four dimensional limits, the long-crack note) and 9C.6.1.2, 9C.6.2.2, 9C.6.5.2 (Pm/Pb by Eqs. 9C.109/9C.110, Mt and Ms readings
  EDR-C37–C39), listed as satisfied/not satisfied with the value used and refused beyond the dimensional limits.
- **KSSCCE1/KSSCCE2 long cracks, 9B.6.5.2(e):** for a/c < 0.03125 the G0/G1 coefficients blend linearly in a/c between the Table 9B.19/9B.20
  values at a/c = 0.03125 and the long-flaw values G^L·(2φ/π)^6 with G^L from Table 9B.18 (Eqs. 9B.191/9B.192, the EDR-C116 reading applied
  to spheres; EDR-C121). The blend tends to the 360° solution at the deepest point; t/Ri < 0.001 and the unprinted (t/Ri, 0.03125) nodes refuse.
- **Figures 9B.24/9B.25** drawn for embedded cracks in spheres (KSECCL/KSECCE; 9B.6.8.2/9B.6.9.2 note (a)).
- **Inventory 1.89.0:** the 9B.6 and 9C.6 clauses and sub-clauses, Eqs. 9B.203–9B.215 and 9C.109/9C.110, Tables 9B.16–9B.20 and Figures
  9B.21–9B.25 covered with modes and named tests. The pressure forms (Eqs. 9B.208/9B.209/9B.211/9B.212), Eq. 9C.110 and the Eq. 9B.204
  linear form are re-evaluated by hand from the printed forms in the new tests.

## Verification

Manifest `docs/evidence/spheres-09810.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite (sphere spec extended with a limits row). Inventory regenerated with its hash; gap analysis regenerated.

## Next

0.98.11: nozzles, ring-stiffened cylinders, bars and bolts, fillet welds, elbows, sleeves and clad components (9B.7–9B.13, 9C.7–9C.13).
