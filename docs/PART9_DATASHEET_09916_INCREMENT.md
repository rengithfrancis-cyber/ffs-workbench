# Data requirements and the Table 9.1 datasheet — application 0.99.16

Application **0.99.16**, engine 0.53.0 (unchanged), schema 13, coverage inventory **2.0.13**, engineering report 2.34.0, datasheet 1.0.0.
Third increment of [PART9_COMPLETION_PLAN.md](PART9_COMPLETION_PLAN.md). Implementation verification by the implementing author, not
independent review. Register row EDR-H55.

## What changed

- **The datasheet (Table 9.1, 9.3.1.3).** The assessment basis gains an optional datasheet: equipment type, component and location, flaw
  location and orientation to the weld, PWHT, design code, material specifications, MAWP, environment, design conditions, cyclic loading, the
  inspection methods for length, depth and depth below surface, and the Level 2 items (weld and HAZ properties with their source, the
  probability-of-failure category). Values the calculation already carries (pressure, temperature, flaw type and size, crack orientation,
  thickness, strengths, toughness, embedded depth) are shown from it and not entered twice.
- **The 9.3.2–9.3.5 data requirements** are recorded in the same place: the five history determinations of 9.3.3.2, the stress computation
  method, linearization, elastic-plastic use and joint efficiency of 9.3.4.2(b)–(e), the secondary-stress classification of 9.3.4.3(b), the
  strength basis and the residual-stress yield basis of 9.3.5.1, the toughness basis and degradation of 9.3.5.2, the growth model of 9.3.5.3
  (asked for when remaining life is evaluated), the physical constants of 9.3.5.4 and the uncertainty treatment of 9.3.1.2.
- **Completeness by level.** `POST /api/datasheet`, the "Check the datasheet" button on the Basis tab and a new engineering-report band list
  what is recorded, what is missing for the level and what does not apply (embedded depth only for embedded flaws, weld or HAZ properties only
  for a flaw there). Departures from a clause (joint efficiency other than 1.0, a secondary stress kept secondary) are noted. The check
  documents; it never blocks a calculation and adds no review flag, so existing records and their reviews are unchanged.
- **Source reading (EDR-H55).** 9.3.1.3 prints "Table 9.2"; Table 9.2 is the Level 1 reference temperature, and the datasheet is Table 9.1.

## Inventory

Not implemented 59 → 44 (9.3.1–9.3.5 and Table 9.1).

## Verification

`tests/test_datasheet.py` (3 tests): basis shape and validation; completeness by level with the conditional items, the growth model and the
notes; the API, a draft and run carrying the datasheet, and both report cases. `tests/browser/datasheet.spec.cjs`: recording, checking and
saving with the run. Access matrix regenerated for the new route. Manifest `docs/evidence/part9datasheet-09916.json`.
