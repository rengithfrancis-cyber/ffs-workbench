# Annex 9B.4 and 9C.4: plates with holes — application 0.98.6

Application **0.98.6**, engine 0.44.0, hole calculator **1.2.0**, coverage inventory **1.85.0**. Fourth increment of the
[Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md). Implementation verification by the implementing author; independent review
and engineering qualification remain open. Every result keeps `not_evaluated`. No calculation changes.

## What changed

The four hole solutions (KPHTC1, KPHTC2, KPHSC1, KPHSC2 with RPHTC1, RPHTC2, RPHSC1, RPHSC2) were already implemented in full
(0.60.0, Eqs. 9B.97–9B.156 and 9C.41–9C.46, Figures 9B.7–9B.10). This increment closes the inventory for the family:

- **Printed limits with every result (EDR-C114):** ζ ≥ 0 and the infinite-plate basis for the through-wall solutions; a/t
  (1.0 for tension, 0.8 for bending), a/c, Rh/t, (Rh + c)/W and φ for the bore and corner cracks; the one-crack estimate and the
  strength-of-materials stress basis. Shown as a table on the tool screen and printed in the tool-run report.
- **Inventory 1.85.0:** every 9B.4 and 9C.4 clause, Eqs. 9B.97–9B.156 and 9C.41–9C.46 and Figures 9B.7–9B.10 covered with modes
  and named tests (the existing by-hand and refusal tests plus `tests/test_hole_coverage.py`).

## Verification

Manifest `docs/evidence/holes-0986.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full
browser suite (hole spec extended). Inventory regenerated with its hash; gap analysis regenerated.

## Next

0.98.7 per the plan: cylinders I — through-wall and infinite-length (9B.5.1–9B.5.6, 9C.5.1–9C.5.6).
