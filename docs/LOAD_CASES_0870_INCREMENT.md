# Multiple load cases — application 0.87.0

Application **0.87.0**, **engine 0.38.0** (the request carries an optional `load_cases` block), workspace schema 10
(unchanged), coverage inventory 1.61.0. Second increment of phase D of [PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md)
(owner: "go ahead with next").

## What changed

### Load cases (backend/ffs/models.py, engine.py; EDR-C98)

- `load_cases`: a basis statement and 1–20 cases; each case names itself and overrides any of pressure, temperature, the
  five primary-stress coefficients, the uniform residual stress and the secondary stress polynomial. A blank field keeps the
  base-case input. The entered inputs are always case 1.
- The engine runs every case through the full solution with the same flaw, coefficients and material (temperature-indexed
  toughness follows the case temperature; remaining life is not re-run per case). Per case: Lr, Kr, envelope status, FAD
  utilisation, the LBB STEP 2 status when LBB options are present, the fingerprint, or the refusal text when the engine
  blocks the case (an impossible temperature, for example).
- The governing case is the highest FAD utilisation among the complete cases, where utilisation is the scale of the
  assessment point along its ray from the origin to the Part 9 curve or the Lr cut-off (with a material FAD curve,
  max(Kr/Kr,limit, Lr/Lr,max)). Ties keep the earlier case. A governing case other than the base case, and any blocked case,
  adds a limitation to the record.
- The record's STEP tables remain the base case; the Load Cases block names the governing case.

### Report and web form

- Engineering report (template 2.17.0): a **Load Cases (9.4.3.2 STEP 1)** table after the operating conditions — case,
  changes from the base case, Lr, Kr, utilisation, envelope — with the basis, the governing marker, the rule and blocked cases.
- Assessment tab: a *Load cases* card with an editable table (label, pressure, temperature, residual, primary σ0…σ4),
  the basis text, add/remove; after a run, the results table with Lr, Kr, utilisation, envelope and the GOVERNING chip.
  A saved run shows its cases read-only.
- The demo through-wall record (Demethanizer CD1-1) carries an upset case.

### Register

EDR-C98 records the per-case re-run, the utilisation ranking and the per-case LBB evaluation; EDR-G14 (one load case per
calculation for LBB) is recorded as superseded in the triage, with the applicability of the listed cases remaining a user
statement.

## Checks (implementation verification — not an independent review)

- `tests/test_load_cases.py` (3): the ray utilisation (1 on the curve, linear scaling, cut-off), cases with pressure,
  residual, secondary and an impossible temperature (governing, blocked, limitations, base case unchanged), the saved run and
  report, an empty case list refused, bare records unchanged.
- Browser `load-cases.spec.cjs`: an upset case added, run, governing, saved, printed, read-only on reopen.
- Saved-study fixtures regenerated for engine 0.38.0 (hashes and engine version only).
- Python 654, JavaScript 62, contracts 9, browser 127 on the final tree. See `docs/evidence/loadcases-0870.json`.

## Next in the plan

0.88.0 guided solution selection: from the declarations to the applicable Annex 9B/9C solutions and Annex 9D clauses.
