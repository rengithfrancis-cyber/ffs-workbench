# Circumferential through-wall cracks in the assessment workflow — application 0.99.7

Application **0.99.7**, engine **0.47.0**, schema 13, coverage inventory **2.0.5**; engineering report template 2.28.0. Fourth increment of
[COVERAGE_INTEGRATION_PLAN.md](COVERAGE_INTEGRATION_PLAN.md) (Codex coverage audit gap 1, the two circumferential through-wall solutions).
Implementation verification by the implementing author, not independent review.

## What changed

- **Route (EDR-H46).** `CircumferentialOptions.shape` gains `through_wall`: KCTCC1/KCTCC2 with RCTCC1/RCTCC2 (9B.5.2/9B.5.3 with 9C.5.2/9C.5.3)
  are saved-assessment solutions, computed by the through-wall calculator of 0.98.7 in the assessment's units. The pressure form takes the
  internal pressure with its end-cap axial stress, the net-section axial force F and crack-face pressure (Eqs. 9B.164/9B.167) and, with a
  net-section moment M, the σgb·G5 term (Eqs. 9B.170/9B.175, KCTCC2) with the Eq. 9C.61 reference-stress term (RCTCC2); the polynomial form
  reduces the entered axial polynomial to its membrane and bending equivalents (Eqs. 9B.4/9B.5) with crack-face pressure p (Eq. 9B.162), as
  the longitudinal through-wall template does, and the axial force is then to be included in σ0. The reference stress is Eq. 9C.51 with Z
  (Eqs. 9C.52–9C.56) and, under pressure, Pm = U·Pm,eq (Eqs. 9C.57–9C.60) with U at a/t = 1 (the project reading of EDR-C30). K and the FAD
  are reported at the inside (base) and outside (edge) surfaces; the depth and the cracked-surface choice are not used (relevance marks the
  depth unused). Residual and secondary profiles enter as membrane and bending equivalents.
- **Workflow.** The solution guide offers `cyl_circ_through` as an available route (pressure → KCTCC1/KCTCC2; membrane/bending or polynomial
  → KCTCC1); `route_of` reports the through-wall crack type; applicability declares the through-wall surface and shape; templates and the
  start dialog follow; the circumferential form offers the shape with its loading labels, the net-section moment and the surface control
  hidden; the flaw figure takes the circumferential through-wall figure.
- **Reports.** The saved-run report prints the Tables 9B.8/9B.9 lookups (G0, G1, G5) with Z, θ, α, U and σgb; the engineering report
  (2.28.0) re-derives λ, Z, Pm,eq, U, the Eq. 9C.51 (and 9C.61) reference stress, the K of both surfaces and the residual/secondary
  equivalents, and checks each against the record.

## Verification

`tests/test_circ_through_wall.py` (3 tests): the route reproduces the through-wall calculator to the last digit in K at both surfaces, Lr and
Kr for pressure, pressure with axial force, pressure with a net-section moment (KCTCC2) and the polynomial form; a secondary polynomial enters;
an SI run derives and a tampered K fails the check; the model refusals (Mx/My with a through-wall crack, an axial force with the polynomial
form), the request-level through-wall conflict and the half-circumference limit; relevance, the guide, applicability declarations, route
selection and templates; saved runs and both reports. `tests/browser/circ-through-wall.spec.cjs`: the shape in the form, a KCTCC2 run, the
saved record, the engineering report and the polynomial form. Engine 0.47.0: the current study fixtures regenerated in a disposable database.
Inventory 2.0.5 texts, coverage-map evidence, gap analysis, matrix (**38 routes / 12 tool-only / 18 sampled**) and validation records regenerated.

Manifest `docs/evidence/circthroughwall-0997.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite. Register row EDR-H46.

## Next

0.99.8: plates with holes (KPHTC1/KPHTC2/KPHSC1/KPHSC2) in the assessment workflow.
