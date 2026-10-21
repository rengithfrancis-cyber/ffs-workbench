# Remaining life and leak-before-break — application 0.99.20

Application **0.99.20**, engine **0.57.0**, schema 13, coverage inventory **2.0.17**, engineering report 2.37.0, saved-run report 1.4.0,
remaining-life workflow 1.1.0. Seventh increment of [PART9_COMPLETION_PLAN.md](PART9_COMPLETION_PLAN.md). Implementation verification by the
implementing author, not independent review. Register row EDR-H59.

## What changed

- **Leak-before-break for circumferential surface flaws (9.5.2).** A semi-elliptical circumferential flaw now runs the 9.5.2 steps in the
  engine: Eq. 9.21 flaw, STEP 2 critical KCTCC length, STEP 3 COA (Annex 9E.2.2) with plasticity, through the leak-before-break calculator in
  the assessment's units. The σ5/σ6 moments of the semi-elliptical polynomial form and the 360° crack are refused.
- **9.5.2.2 limitations** (leak detectable, no stress concentration or high residual stress, growth rate not high, consequences acceptable) are
  the engineer's declarations, reported with every LBB result; a limitation declared not met says the approach should not be applied, and a
  circumferential weld without PWHT is named.
- **Leak rate (9.5.2.6, STEP 4).** The leak rate at the critical size is user-supplied with its unit and model reference (Annex 9A [18] for
  gases, [32] for steam/water) and compared with the detectable rate of the leak-detection system; the leak-rate models themselves are outside
  the supplied standard and are not implemented. **9.5.2.7** records the monitoring and detection capability behind the critical leak length.
- **Remaining life (9.5.1).** STEP 6 conditions (2)–(5) are declarations (monitored by a validated technique, observed rate below the predicted
  rate, upsets avoidable, LBB if through-wall); STEP 1 names the Level 3 record; the 9.5.1.1(a)–(h) guidance and the 9.5.1.3 statement (the
  ASME VIII-3 KD-4 alternative, outside the supplied standard, not implemented) are recorded. Earlier records keep printing their
  "conditions not evaluated" lists.
- **Inventory.** Not implemented 19 → 14; partial 140 → 130.

## Verification

`tests/test_part9_lbb_life.py` (3 tests): limitations, leak-rate comparison both ways, detection basis and record shape; the circumferential
LBB flaw (2c_LBB = 2c + 2t), the warning and the refusals; STEP 6 declarations, the statements and both reports.
`tests/browser/lbb-circumferential.spec.cjs`; the circumferential engine spec now expects the LBB card. Engine 0.57.0: study fixtures
regenerated. Manifest `docs/evidence/part9lbblife-09920.json`.
