# Assessment levels, actions and the limiting flaw size — application 0.99.18

Application **0.99.18**, engine **0.55.0**, schema 13, coverage inventory **2.0.15**, engineering report 2.35.0. Fifth increment of
[PART9_COMPLETION_PLAN.md](PART9_COMPLETION_PLAN.md). Implementation verification by the implementing author, not independent review.
Register row EDR-H57.

## What changed

- **Level outcome (9.4.1, 9.4.2.2 STEP 7, 9.4.3.2 STEP 12.2, Figures 9.10/9.11).** Every run records its level (1, 2 or 3) and the level's
  numerical criterion at every crack-front point evaluated — met, not met or incomplete — with the actions of 9.4.2.4 (Level 1) or 9.4.3.6
  (Level 2) when it is not met. The disposition stays "not evaluated": a criterion is not an acceptance (owner policy).
- **Recorded next action.** The basis gains an optional next action (refine the data, rerate, repair, replace, retire, Level 2, Level 3, none
  required) with its reason, on the Basis tab and in the report.
- **Level 1 by the Level 2 calculation (9.4.2.3).** "Level 1" is a declarable assessment level, refused (as a declaration) unless the
  9.2.2(e)(1) limits are met; the (e)(2)/(e)(3) load and material limits are stated as the engineer's.
- **Limiting flaw size (9.4.3.5).** An optional run block grows the flaw by the aspect ratio (c only for a through-wall flaw, a only for an
  unbounded one), repeats the Level 2 steps and bisects to the size whose point reaches the FAD (bracket ≤ 0.01 %). A flaw already outside the
  FAD gives a smaller limiting size; where the solution's domain ends first, or the load ratio exceeds the cut-off at every size, the record says
  so. Shown on the Assessment tab and in the report.
- **9.4.3.3** is mapped to the Annex 9H implementation. **9.4.3.4 (Annex 9I)** is the next increment: Annex 9I is in the supplied standard and
  can be computed for the semi-elliptical routes.

## Inventory

Not implemented 28 → 20; partial 145 → 140.

## Verification

`tests/test_part9_levels.py` (6 tests): the criterion and actions; Level 1 by the Level 2 calculation; the next-action record; the limiting size
bracketed by independent runs inside and outside the FAD; a flaw outside the FAD, the collapse case, a through-wall flaw and the range limit;
the report bands. `tests/browser/limiting-flaw.spec.cjs`. Engine 0.55.0: study fixtures regenerated. Manifest
`docs/evidence/part9levels-09918.json`.
