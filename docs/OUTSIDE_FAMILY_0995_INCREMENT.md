# Outside-surface longitudinal cylinder families — application 0.99.5

Application **0.99.5**, engine **0.45.0**, schema 13, coverage inventory **2.0.3**; engineering report template 2.26.0, saved-run report 1.3.0.
Second increment of [COVERAGE_INTEGRATION_PLAN.md](COVERAGE_INTEGRATION_PLAN.md) (after the 0.99.4 review fix). Implementation verification by
the implementing author, not independent review.

## What changed

Until 0.99.4 an outside-surface longitudinal cylinder crack existed in the assessment workflow only as the Demethanizer report
reproductions (fixed geometry, fixed primary polynomial, uniform residual stress only, no templates), while the longitudinal crack
calculator (0.98.9) and the infinite-length calculator (0.98.7) already covered the outside surface in general. The gap Codex's coverage
audit named second is closed: two method families, `new-pressure-outside` (KCSCLE1) and `new-stress-outside` (KCSCLE2), carry the
outside surface through the start dialog, saved assessments, reports, studies and templates like the inside families.

- **Coordinate and loading conventions (EDR-C132).** x = 0 at the outside (cracked) surface (9B.2.2.3); Table 9B.13 G0/G1 rows at the
  entered ratios (`coefficient_table` 9B.13, `stress_coordinate` outside_x_over_t); pressure by the full printed Eq. 9B.188 with no
  crack-face pressure; Pb = −p/2 (Eq. 9C.50) with Pm = p·Ri/t in Eq. 9C.85, or the polynomial's Pm/Pb (Eqs. 9C.4/9C.5) of either sign
  (a compressive Pm is still refused, as in the calculator); the heavy-wall branch takes the external column of Table 9C.2; the
  infinite-length forms take Eq. 9B.177 and the outside column of Table 9B.10 (Table 9C.1 external column when heavy); the entered hoop
  stress, residual and secondary polynomials use the same coordinate, Annex 9D profiles being reflected by their recorded reference surface
  (the model's `reference_surface` is already defined in the crack frame). The G0 approximation (`pressure_sif = example_g0`) is refused
  for the outside pressure family with a message naming Eq. 9B.188: it is Example 9.5's inside-surface simplification.
- **Engine.** `backend/ffs/engine.py` finite, infinite, through-wall and leak-before-break branches; `coefficients.py`, `pressure.py`,
  `properties.py`, `infinite_crack.py`, `through_wall_engine.py`, `relevance.py`, `applicability.py` (a satisfied `outside_surface_family`
  check replaces the reproduction gate for the families; the reproductions keep `outside_coordinate_source`). The through-wall KCTCL form has
  no crack surface and gives the same result from either family. The outside report reproductions keep every refusal they had.
- **Workflow.** `backend/templates.py` accepts the families (a reproduction still cannot be a template); `scripts/build_samples.py` maps
  outside routes to the families; the start dialog (`web/app.js`) offers the outside longitudinal route as startable, picks the outside
  family, selects the full pressure method (the only one offered, labelled Eq. 9B.188), labels Pb = −p/2 (9C.50) and the stress coordinate
  "x from the outside (cracked) surface", and swaps the Annex 9D reference-surface labels; the reproduction-only restrictions (fixed
  geometry and coefficients, uniform profiles only, hidden crack-type, crack-length, LBB and characterization controls) now apply to the
  reproductions alone.
- **Reports.** The saved-run report prints the Eq. 9B.188 terms in a/Ro (1.3.0); the engineering report derives Eq. 9B.188 / 9B.177 with
  Pb = −p/2 and the external Table 9C.2/9C.1 columns and re-checks them against the stored result (2.26.0).

## Verification

`tests/test_outside_family.py` (8 tests): the engine's outside families reproduce the longitudinal calculator's outside route to the last
digit at both crack-front points and in Lr for pressure (thin wall and the heavy-wall Table 9C.2 node), for a polynomial with positive and
with negative Pb, and the infinite-crack calculator for pressure (Eq. 9B.177) and polynomial (Eq. 9B.178, no crack-face pressure); residual
Annex 9D profiles enter in the same coordinate (K_residual equal to the tool's for the resolved polynomial); through-wall and LBB are
surface-independent; the G0 approximation, the inside manual rows and the reproductions' refusals; the record, applicability, relevance,
template and API paths. `tests/browser/outside-family.spec.cjs`: the start dialog offers the outside route, the family runs with Eq. 9B.188
and Table 9B.13, and the run becomes a template. Coverage inventory 2.0.3 texts, the coverage map evidence, the gap analysis and the
integration matrix regenerated (counts unchanged at 36 routes / 14 tool-only / 18 sampled: the outside routes were already offered; what
changed is that they now start from families rather than reproductions).

The engine version moved to 0.45.0, so the current saved-study fixtures (`docs/fixtures/study-preview-response.json`, `saved-study-request.json`,
`saved-study-response.json`, `saved-study-list-response.json`) were regenerated in a disposable database; the archived engine fixtures are unchanged.

Manifest `docs/evidence/outsidefamily-0995.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite. Register rows EDR-C132 and EDR-H44.

## Next

0.99.6: assessment options the tools already have (plate Table 9B.3 route, width correction and shell modification; stress-analysis
net-section and crack-area inputs).
