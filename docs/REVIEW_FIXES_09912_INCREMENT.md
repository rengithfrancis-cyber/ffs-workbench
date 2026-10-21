# Codex review fixes R-20–R-27 — application 0.99.12

Application **0.99.12**, engine **0.51.0**, schema 13, coverage inventory **2.0.9**, engineering report 2.31.0, growth-laws calculator
1.0.2, templates 1.0.1. Fixes the eight findings of [CODEX_REVIEW_09911.md](CODEX_REVIEW_09911.md) (review of ec507f8). Implementation
verification by the implementing author, not independent review; closure is requested in
[CODEX_REVIEW_REQUEST_09912.md](CODEX_REVIEW_REQUEST_09912.md). Register row EDR-H51.

## Fixes

| Finding | Severity | Fix | Where |
|---|---|---|---|
| R-20 | High | Annex 9H no longer linearises a stress polynomial the route does not use. The pressure routes (KCSCLE1, inside and outside) take primary K from pressure, so 9H needs σm^P and σb^P supplied with their basis and refuses otherwise. Only the polynomial routes (KCSCLE2), whose primary K is the polynomial, linearise it. With a supplied basis, perturbing the unused polynomial changes nothing (Kmat, T-stress, Lr, Kr, verdict). | `backend/ffs/constraint_9h.py` `primary_coefficients` |
| R-21 | High | 9H eligibility is default-deny: only the flat plate, circumferential and longitudinal cylinder surface routes have a Table 9H.1–9H.5 dispatch. The hole and arbitrary-stress routes, and any other component block, are refused instead of receiving the axial cylinder table. Infinite, 360° and through-wall shapes stay refused. | `constraint_9h.eligible` |
| R-22 | High | One test, `through_wall_selected`, recognises every through-wall representation (cylinder option; circumferential, sphere and plate shapes; hole KPHTC1/KPHTC2). The remaining-life workflow and the fatigue-growth calculator both use it and refuse through-wall growth. | `backend/ffs/engine.py`, `remaining_life.validate`, `crack_growth.crack_growth` |
| R-23 | Medium | A request may carry at most one component block (circumferential, sphere, plate, hole, arbitrary, embedded, nozzle, bar, ring, fillet). The check runs before properties are resolved; every pair is refused with 422, including on save. The base family plus one adapter is unchanged. | `engine.validate_single_component` |
| R-24 | Medium | The template walker clears nested rows element by element when their step is not kept (the arbitrary-stress points, material-curve points), so no unkept magnitude survives; the missing-input list asks for them. A template that keeps the step round-trips unchanged. | `backend/templates.py` `clear_unkept` |
| R-25 | Low | The Collipriest equation is refused, with an explanation, where (1 − R)·K_IC ≤ ΔK_th: at equality its denominator ln((1 − R)·K_IC/ΔK_th) is zero, below it the sigmoid is inverted. The tool returns 422; R is fixed by the load block, so a growth run is refused at its first step. | `backend/ffs/growth_laws_9f5.py` |
| R-26 | High | Method D binds the extension to the dimension the solution uses. For a through-wall crack c becomes c + Δa at each step and the depth is left unchanged; a depth-only extension is refused. The record and the engineering report state which dimension was extended. | `backend/ffs/tearing.py` |
| R-27 | Medium | The engineering report treats every through-wall representation alike: the circumferential selection carries its through-wall crack type, and the dimension block never formats the blank unused depth (KCTCC1/2, KPHTC1/2). The archived request keeps the blank depth. | `backend/engineering_report.py` |

## Effect on saved records

Records are immutable and are not changed. A saved run that used Annex 9H on a pressure route without a supplied primary linearisation, a
through-wall hole or circumferential growth, a depth-only tearing extension of a through-wall crack, or two component blocks is refused when it
is re-run under 0.99.12; the re-run comparison shows the refusal. The owner's workspace was not inventoried or altered by this increment.

## Verification

`tests/test_review_fixes_09912.py` (9 tests) reproduces each counterexample: R-20 with Codex's pressure case (Ri = 20 in, t = 1 in,
a = 0.4 in, c = 0.8 in, p = 1350 psi, −100 °F) refused without a supplied basis and unchanged by the unused polynomial with one, plus the
outside family and a polynomial route; R-21 for the hole and three arbitrary families, a 360° circumferential and an infinite longitudinal
crack; R-22 for hole tc1/tc2 and circumferential and longitudinal through-wall cracks through both entry points and the API; R-23 over all
45 pairs and Codex's hole-plus-embedded request on save; R-24 on the arbitrary-stress plate template; R-25 at equality, below and just above;
R-26 with the through-wall Method D series checked point by point against an independent run at c + Δa; R-27 by replaying all 55 samples
through drafts into one project with both reports and the project report. The 9H hand check now uses the polynomial family; the Annex 9H
browser spec supplies the primary linearisation. The component refusal tests expect the single new message.

Manifest `docs/evidence/reviewfixes-09912.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full
browser suite.
