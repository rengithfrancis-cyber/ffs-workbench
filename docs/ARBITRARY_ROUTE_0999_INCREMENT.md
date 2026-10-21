# Arbitrary-stress (weight-function) solutions in the assessment workflow — application 0.99.9

Application **0.99.9**, engine **0.49.0**, schema 13, coverage inventory **2.0.7**; engineering report template 2.30.0. Sixth increment of
[COVERAGE_INTEGRATION_PLAN.md](COVERAGE_INTEGRATION_PLAN.md): with it every named stress-intensity solution has an assessment route (Codex
coverage audit gap 1 closed). Implementation verification by the implementing author, not independent review.

## What changed

- **Route (EDR-H48).** A new request block `arbitrary` (`ArbitraryStressOptions`) makes the eight 9B.14 arbitrary-stress solutions —
  KPSCL2, KPSCE3, KCSCLL3, KCSCLE3, KCSCCL3, KCSCCE3, KSSCCL3, KSSCCE3 with their paired reference stresses — saved-assessment solutions,
  computed by the weight-function calculator (0.98.4, outside surfaces 0.98.9) in the assessment's units. The thickness, depth, half-length
  (semi-elliptical families) and inside radius (shell families) come from the assessment; the assessment pressure feeds only σmc of the
  circumferential reference stresses. σ(x) is entered as points (x/t, σ), x from the cracked surface, spanning the wall, piecewise linear and
  integrated in closed form (EDR-C71); crack-face pressure belongs in σ(x). The KPSCE3 options (Table 9B.12 at t/Ri = 0 or the 9B.3.6 closed
  form, half-width, restraint) carry over.
- **Residual and secondary profiles through the weight function.** The calculator applies a uniform residual stress through G0; the route
  instead integrates each resolved fourth-order profile through the same weight function at each crack-front point, sampled at 2000 linear
  segments (exact for a uniform profile, relative error about 1e-8 for a quartic). The test checks a linear profile against the uniform and
  linear weight-function identities to 1e-6.
- **Not included.** The 9B.14.4 crack-front-angle forms stay a diagnostic of the weight-function tool (EDR-C123).
- **Workflow.** The solution guide's former "not implemented" arbitrary-stress candidates (cylinder longitudinal and circumferential,
  sphere, flat plate semi-elliptical) and a new infinite-length plate candidate are available routes for a declared stress-polynomial or
  membrane-and-bending loading; a declared pressure keeps the pressure solutions and reports the arbitrary route as "loading not offered".
  route_of, templates, the journey, the request check, the samples builder, relevance (inside radius unused for plates, pressure unused except
  the circumferential σmc, half-length unused for the infinite/360° families) and applicability (component, surface, orientation and shape by
  family; the solution and domain; the Level 2 crack-length rows for infinite and 360° families) follow. The form adds the component
  "Arbitrary stress σ(x) · 9B.14 weight function" with a family select and the stress-point table; the flaw figure uses the paired family's figure.
- **Reports.** The saved-run report prints the entered σ(x), G0/G1 and M1–M3 per point and the reference stress; the engineering report (2.30.0)
  re-evaluates G0/G1, M1–M3, the K integrals for σ(x) and for the profiles, Pm/Pb and the reference stress, and checks each against the record.

## Verification

`tests/test_arbitrary_route.py` (4 tests): every family reproduces the weight-function calculator to the last digit in K, Lr, residual K
(uniform profile) and Kr; profiles enter through the weight function and the worked equations re-derive every family in US and SI; a tampered
M1 fails the check; the linear-profile identity; the model refusals; the single-route refusal; relevance, the guide (five declarations), route
selection, applicability and templates; saved runs and both reports. Guide and matrix tests updated, and the solution-guide browser spec now expects "LOADING NOT OFFERED" for the arbitrary candidate under a declared pressure (it failed in the first ver67 run, after the code commit had been pushed; the manifest followed in a second commit). `tests/browser/arbitrary-route.spec.cjs`:
the component in the form, a KCSCLE3 run with five stress points, the saved record, the engineering report and a KCSCCL3 run. Engine 0.49.0:
current study fixtures regenerated in a disposable database. Inventory 2.0.7, coverage-map evidence, gap analysis, matrix (**50 routes, no
standalone-only solution, 18 sampled**) and validation records regenerated.

Manifest `docs/evidence/arbitraryroute-0999.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite. Register row EDR-H48.

## Next

0.99.10: starter cases — a guided sample for every route without one (32 at 0.99.9), representative Annex 9D weld types and Annex 9F
toughness routes, for PE review.
