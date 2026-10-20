# Annex 9B.5.1–9B.5.6 and 9C.5.1–9C.5.6: cylinders I — application 0.98.7

Application **0.98.7**, engine 0.44.0, through-wall calculator **1.2.0**, infinite-crack calculator **1.2.0**, coverage inventory
**1.86.0**. Fifth increment of the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md). Implementation verification by the
implementing author; independent review and engineering qualification remain open. Every result keeps `not_evaluated`. No
calculation changes.

## What changed

The through-wall (KCTCL, KCTCC1, KCTCC2) and infinite-length (KCSCLL1, KCSCLL2, KCSCLL3) cylinder solutions with their
reference stresses were implemented in 0.27.0–0.36.0 and 0.59.0 (Eqs. 9B.157–9B.178 and 9C.47–9C.66, Tables 9B.6–9B.10 and
9C.1, Figures 9B.11–9B.13). This increment closes the inventory for them:

- **Printed notes and limits with every result (EDR-C115):** the λ project limits, the loading form in use, the σm/σb/σgb basis
  for pressure with axial force and moment, θ < π, the Pm/Pb basis and the U·Pm,eq rule, the zero-moment rule, and for the
  infinite-length crack a/t ≤ 0.8, the t/Ri range and the shell/heavy-wall split. Shown as a table on the tool screens and printed
  in the tool-run reports.
- **Eqs. 9B.158 and 9B.163 (the linear σ0 + σ1·x/t forms)** are recorded as implemented through the σ0, σ1 entry of 0.92.0
  (EDR-C103); new tests check the entered form against the printed equation with the Table 9B.6–9B.9 coefficients.
- **Inventory 1.86.0:** every 9B.5.1–9B.5.6 and 9C.5.1–9C.5.6 clause, Eqs. 9B.157–9B.178 and 9C.47–9C.66 and Figures 9B.11–9B.13
  covered with modes and named tests.

## Verification

Manifest `docs/evidence/cylinders1-0987.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the
full browser suite (infinite-crack spec extended). Inventory regenerated with its hash; gap analysis regenerated.

## Next

0.98.8 per the plan: cylinders II — surface, embedded and heavy wall (9B.5.7–9B.5.19, 9C.5.7–9C.5.19, 9C.14).
