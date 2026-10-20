# Annex 9E complete coverage and the coverage framework — application 0.98.3

Application **0.98.3**, engine 0.44.0, schema 10, COA calculator **1.3.0**, coverage inventory **1.82.0**. First increment of the
[Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md) (owner decision of 19 October 2026: cover the annexes before the platform
increments). Implementation verification by the implementing author; independent review and engineering qualification remain
open. Every result keeps the disposition `not_evaluated`.

## What changed

**Coverage framework (EDR-H38).** `backend/ffs/coverage_map.py` declares, item by item, how a covered inventory entry is
reproduced: a coverage mode (`calculation`, `rule_check`, `guidance`, `data`, `verification`, `figure`, `reference`), the
implementing files and the named tests. `scripts/build_coverage_inventory.py` applies the map and stamps a `coverage_mode` on
every entry (rows the map does not name get the mode their status and kind imply); the per-area summary counts the modes;
`tests/test_coverage_map.py` checks that every declared file and test exists and that the inventory carries the map. The gap
analysis shows the modes per area and per 9D/9E/9F clause, and the Reference library card shows the status counts per area.

**Annex 9E is covered completely** (60 items: 58 implemented pending review, 2 reference only; no partial, mapping-pending or
not-implemented item). What the COA calculator (Crack opening · 9E) and the LBB workflow gained:

- **9E.1 scope and conditions on every result** (`conditions`, printed in the tool-run report): the 9E.1.1 scope statement;
  the engineer's declarations for 9E.1.2.1 (crack remote from structural discontinuities) and 9E.1.2.2 (mean material
  properties), recorded as met, not met or not declared and never refused; the 9E.1.2.3 crack taper (outside/inside elastic
  COA) with closure at one surface reported as a warning (zero leak area there) and closure at both as "a LBB analysis cannot
  be justified"; the 9E.1.2.4 residual-stress rotation as the engineer's statement (or "not stated"); the 9E.1.2.5 net-section
  moment orientation: the sign of Mx states it (positive opens the crack, EDR-C104), a closing moment's reduction of the opening
  is reported with partial or complete closure.
- **Annex 9B stress distributions for the COA (9E.2.x.2, EDR-C105).** Besides σm and σb the stress normal to the crack can
  be entered as the linear coefficients σ0 + σ1·x/t (Eqs. 9E.4/9E.13/9E.25 directly; x from the inside surface as in
  EDR-C103) or as a fourth-order polynomial σ0 … σ4 (Eq. 9B.3), replaced by its statically equivalent membrane and bending
  stresses (Eqs. 9B.4/9B.5). The linear form reproduces the σm/σb form exactly (test); the equivalence and the convention
  are recorded on the result.
- **Through-wall load ratio from the Part 9 reference stress (9E.2.4).** With a yield strength instead of an entered Lr, the
  calculator computes Lr from RCTCL (Eq. 9C.47 with Eqs. 9C.48/9C.49 and the Eq. 9C.8 Folias factor; the entered membrane and
  bending superposed on the pressure terms), RCTCC1/RCTCC2 (Eqs. 9C.51–9C.63 through the through-wall module; the entered
  membrane stress as the net-section axial force; the moment magnitude) or RSTC (Eq. 9C.47 with Eqs. 9C.109/9C.110 and 9C.15).
  Lr > 1.2 reports the elastic COA with an "outside range" condition. Combinations the reference-stress branches do not take
  (circumferential crack with pressure or moment and a through-wall bending stress) refuse with the instruction to enter Lr.
- **Limit equations as data checks.** Eqs. 9E.2/9E.3/9E.6–9E.9, 9E.11/9E.12/9E.15–9E.18/9E.20/9E.21 and 9E.23/9E.24/9E.27–9E.30
  (the c → 0 limits of Hp, H0, H1, H5) are the tests that check every transcribed row of Tables 9E.1–9E.6 and identify the
  Table 9E.3/9E.4 row groups (EDR-A05); they are recorded with mode `verification`.

The `/api/crack-opening-area` request gains `stress_distribution`, `yield_strength`, `remote_from_discontinuity`,
`mean_properties` and `residual_rotation` (all optional; existing requests are unchanged); the result gains `conditions`,
`stress_basis`, `load_ratio_basis`, `taper` and `closed_surfaces`. Tool runs saved before 0.98.3 keep their stored payloads;
a re-run shows the added fields in its difference table.

## Decisions (register)

- **EDR-H38** — the coverage modes and what "covered" means.
- **EDR-C104** — net-section moment sign as its orientation for the COA; asymmetric opening not modelled (extends EDR-C21).
- **EDR-C105** — the fourth-order polynomial replaced by its equivalent membrane and bending stresses for the COA; the
  superposition of entered membrane/bending with the pressure terms in the through-wall reference stress.

## Verification

Manifest `docs/evidence/annex9e-0983.json`: Python on SQLite (full suite) and on a local PostgreSQL server with the retained
log, JavaScript units, API contracts and the full browser suite (the COA spec extended with the conditions table, the computed
Lr and the linear stress form). Inventory 1.82.0 regenerated with its integrity hash; `docs/PART9_GAP_ANALYSIS.md` regenerated.

## Next

0.98.4 per the plan: the Annex 9B.1–9B.2 and 9C.1–9C.2 stress analysis and surface-correction clauses (a stress-distribution
module, the Folias factors and surface-crack methods, the solution identifier scheme and Figure 9C.1).
