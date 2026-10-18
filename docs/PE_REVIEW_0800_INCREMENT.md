# PE review of the fillet-weld report — application 0.80.0

Application **0.80.0**, engine **0.36.0** (coverage inventory 1.54.0). Source: the PE's annotated PDF of the 0.73.0 report
"Fillet-weld tee joint · illustrative toe cracks · Engineering report_HB" (five comments by user "harsh", 2026-10-17).

## The five comments and their status

| # | Page, line | Comment | Status |
|---|---|---|---|
| 1 | Cover, "assessed with KFWSCE1" | There should be an option to select based on loading; 9B.12.2 is also for fillet tee joints, with junction types and cases. | **Done in 0.80.0** (EDR-C94). The fillet form offers the 9B.12.2 general solution: pick the junction (flat plate, longitudinal or circumferential cylinder, sphere); the component switches to that geometry, a tee-junction declaration records the weld, the uncracked-junction basis of σ(x) and the stiffness condition, and the listed component solution runs with the entered σ(x). The record carries the clause and listed solutions; the report prints the route; applicability flags it for review. |
| 2 | Step 2, residual stress | Not a user input; determined from geometry and weld type, Annex 9D. | **Done in 0.77.0** (EDR-C87/C90): 9D.11.1 tee-joint distribution applied through the weld-toe factors; demo runs re-seeded. |
| 3 | Step 4, Kmat "supplied by the user" | Can be a user input; generally calculated from other inputs, Annex 9F. | **Done in 0.77.0 and 0.80.0.** Step 4 prints the recorded evidence or a review flag (0.77.0); the Annex 9F routes now available are 9F.4.2 lower-bound curves, 9F.4.3 Master Curve, **9F.4.4.2 Option A upper shelf from Charpy energy** and **9F.4.12 Table 9F.2 austenitic values** (new, EDR-C95/C96). The demo fillet runs use the 9F.4.2 curve. |
| 4 | Step 9 | We also need K<sub>I</sub><sup>SR</sup>. | **Done in 0.77.0 and 0.80.0.** Step 9 prints the residual and secondary K rows whenever a profile is recorded (0.77.0); when nothing is recorded it now states K<sub>I</sub><sup>SR</sup> = 0 explicitly with the 9.3.4.3 review flag instead of printing nothing (EDR-H17). |
| 5 | Step 10, "(Plane Strain Conditions)" | Should be a user input: plane strain or plane stress. | **It is a user input** (Method & coefficients, per crack-front point, since 0.1x); the report did not say so. Step 10 now states the selection and names both options with their equations (EDR-H17). |

## What changed

- **backend/ffs/models.py, engine.py, applicability.py** — `tee_junction` option (junction, weld description, σ(x) basis, stiffness
  note); validation of the junction against the component block and the stress form; `general_solution` record and limitation;
  review check; records without the option keep their shape.
- **backend/ffs/properties.py** — `estimated_toughness` for the `upper_shelf_charpy` and `austenitic_table` modes with Eq. 9F.36,
  the Table 9F.2/9F.2M values (transcribed from the rendered page), band logic and interpolation.
- **backend/engineering_report.py** — details row for the 9B.12.2 route; Step 4 blocks for the two estimates; Step 9 explicit
  K<sub>I</sub><sup>SR</sup> = 0 block for every geometry (cylinder, fillet, ring, bar, nozzle paths); Step 10 constraint statement.
- **web/app.js** — the 9B.12.2 chooser on the fillet form, the tee-junction card beside the component selector, the two
  toughness editors.

## Checks (implementation verification — not an independent review)

- `tests/test_pe_feedback.py` (9 tests): route records and refusals for plate, sphere, circumferential and cylinder; Eq. 9F.36;
  every Table 9F.2 value, band, interpolation and refusal; Option A median and lower-bound in both unit systems; resolution in
  a calculation; report text for Steps 9 and 10, the route and the toughness bases, with worked equations reproducing.
- Browser: `pe-feedback.spec.cjs` (fillet form → general solution → plate with the tee-junction card → run → record; austenitic
  toughness mode; report text).
- Python 631, JavaScript 62, contracts 9, browser 120 on the final tree. See `docs/evidence/pereview-0800.json`.

## Not changed

- KFWSCE1 remains the default for a toe crack; the 9B.12.2 route lists the weight-function forms (KPSCE3 …), which this
  project applies in their fourth-order polynomial forms within the saved assessment (the 9B.14 weight-function tool takes
  point data). Table 9F.2 dJ/da columns and the JR-curve assessment (9F.4.13) are not used.
