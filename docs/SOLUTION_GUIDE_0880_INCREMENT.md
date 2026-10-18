# Guided solution selection — application 0.88.0

Application **0.88.0**, **engine 0.39.0** (the request carries an optional `solution_selection` block), workspace schema 10
(unchanged), coverage inventory 1.62.0. Third increment of phase D of [PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md)
(owner: "go ahead").

## What changed

### The guide (backend/ffs/solution_guide.py; EDR-C99)

- A **declaration**: component (cylinder, sphere, plate, nozzle, round bar, bolt, ring-stiffened cylinder, fillet-weld tee
  joint), crack (surface, through-wall, embedded, corner), orientation, extent (finite or 360°/infinite), surface, loading
  (pressure, membrane and bending, stress polynomial, force and moment), weld joint at the flaw, and for a fillet weld the
  9B.12.2 junction or for a nozzle the shell.
- The **candidates**: every Annex 9B route this product offers for the declaration, with its Annex 9C reference-stress pair.
  Titles, clauses and pages are read from the coverage inventory. Each candidate has a status: *available*, *loading not
  offered* (with the supported loadings), *tool only* (circumferential through-wall cylinder) or *not implemented* (the
  arbitrary-stress …3 solutions, which the 9B.14 weight-function tool covers).
- The **Annex 9D clause** for the joint, with the editor settings it implies, or the statement that no weld applies
  (or that Annex 9D gives none, for bars, bolts and an embedded crack at a repair).
- For a **fillet-weld toe crack** KFWSCE1 (9B.12.1, Table 9B.22) and the 9B.12.2 general route are listed side by side with
  a comparison note.
- `POST /api/solution-guide` returns the guide for a declaration.

### Recording the choice

`solution_selection` on the request holds the declaration, the chosen candidate and the reason. The engine recomputes the
guide, refuses an unknown, unavailable or not-followed route (the geometry, options or 9B.12.2 junction of the run differ from
the route), and records the chosen route, the solution actually used, the reason, every alternative with its status, the
Annex 9D clause and whether the run's Annex 9D profile matches it (a mismatch adds a limitation).

### Report and web form

- Engineering report (template 2.18.0): a **Solution Selection (Annex 9B/9C, 9D)** band after STEP 3 with the declaration,
  the chosen route and its solutions and pairs, the solution used, the reason, each alternative, the Annex 9D clause and the
  fillet-weld comparison.
- Method & coefficients tab: a *Solution guide* card with the declaration form, the candidate list with status chips and
  *Apply this route* (sets the component, orientation, crack type, length, shape, loading and the 9B.12.2 junction; a route
  that needs another template says which), the Annex 9D clause, and the reason field that records the selection.
- The demo fillet-weld records state why KFWSCE1 was chosen over the 9B.12.2 route.

## Checks (implementation verification — not an independent review)

- `tests/test_solution_guide.py` (5): inventory titles and clauses, statuses and loadings; the Annex 9D clause by joint and
  orientation; the fillet-weld side-by-side routes for all four junctions; the selection recorded and checked (followed,
  not followed, not a candidate, not implemented, fillet and sphere); the endpoint, a saved run and the report band.
- Browser `solution-guide.spec.cjs`: candidates, the fillet-weld comparison, a 360° girth-weld declaration applied, the
  reason recorded, the run saved and printed.
- Saved-study fixtures regenerated for engine 0.39.0 (hashes and engine version only).
- Python 659, JavaScript 62, contracts 9, browser 128 on the final tree. See `docs/evidence/solutionguide-0880.json`.

## Next in the plan

0.89.0 remaining Annex 9F/9D levers: 9F.4.5 dynamic and crack-arrest toughness, 9F.4.6/9F.4.7 degradation adjustments, the
9D.4.2 pressure-test reduction and the Figure 9.19 note 3 factor as explicit, justified inputs.
