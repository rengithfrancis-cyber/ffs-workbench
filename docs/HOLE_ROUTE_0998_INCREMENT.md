# Plates with holes in the assessment workflow — application 0.99.8

Application **0.99.8**, engine **0.48.0**, schema 13, coverage inventory **2.0.6**; engineering report template 2.29.0. Fifth increment of
[COVERAGE_INTEGRATION_PLAN.md](COVERAGE_INTEGRATION_PLAN.md) (Codex coverage audit gap 1, the four hole solutions). Implementation
verification by the implementing author, not independent review.

## What changed

- **Route (EDR-H47).** A new request block `hole` (`HoleOptions`) makes KPHTC1/KPHTC2 (through-wall single and double edge cracks) and
  KPHSC1/KPHSC2 (surface crack in the bore, corner crack) with RPHTC1/RPHTC2/RPHSC1/RPHSC2 (9B.4 with 9C.4) saved-assessment solutions,
  computed by the plate-with-hole calculator of 0.98.6 in the assessment's units. The plate thickness, the crack depth a (surface and corner
  cracks) and the crack half-length c (the crack length from the hole edge for the through-wall solutions) come from the assessment inputs;
  the hole radius Rh, the plate half-width W, the biaxiality ratio B (through-wall) and the stresses are entered in the hole block. The
  residual and secondary profiles enter through their membrane equivalents (Eq. 9B.4) via the membrane factor, as the calculator applies a
  uniform residual stress (EDR-C76). The assessment's inside radius and pressure are not used (and the depth is unused for the through-wall
  solutions); the relevance rules say so. The model refuses the solution/crack-count mismatches, a half-width with the through-wall fits, a
  bending stress with KPHSC1 and a biaxiality ratio with the surface solutions before the calculator does.
- **Workflow.** The solution guide offers `hole_kphtc1`/`hole_kphtc2` for a through-wall crack and `hole_kphsc1`/`hole_kphsc2` for a surface
  crack of the `plate_with_hole` component (the Level 2 declaration gains that component); `route_of`, templates, the journey, the request check
  and the samples builder know the block; applicability requires the component, a through-wall or outside crack surface and the matching shape,
  checks the solution and its domain (`coefficient_binding`) and treats the hole as a major structural discontinuity for 9.2.2(e)(1)(v) (Lmsd =
  0), as the nozzle and fillet routes do. The form adds the component "Plate with a hole · 9B.4" with the hole options; the flaw figure takes
  the hole figures of the tool.
- **Reports.** The saved-run report prints the hole solution (radius, half-width, biaxiality, factors per point, the reference stress); the
  engineering report (2.29.0) re-evaluates the Bowie-type factors F1/F2/Mb, the KPHSC1 Mm, the KPHSC2 Mm/Mb = Mm(μ)·H, the one-crack factor,
  the reference stress (Eq. 9C.27 with α by 9C.41/9C.42/9C.46 or Eq. 9C.43) and the residual/secondary membrane terms, and checks each
  against the record.

## Verification

`tests/test_hole_route.py` (3 tests): five option combinations (biaxial through-wall single edge, double edge, bore surface crack, one-crack
corner crack with crack-face pressure, wide-plate corner crack) reproduce the calculator to the last digit in K at every crack-front point, in
the residual K and in Lr; the FAD agrees; a secondary polynomial enters through its membrane equivalent; an SI run derives and a tampered factor
fails the check; the model refusals, the Rh/t and single-component refusals; relevance, the guide, route selection, applicability and
templates; saved runs, both reports and the flaw figure. `tests/browser/hole-route.spec.cjs`: the component in the form, a KPHSC2 run, the
saved record, the engineering report and the KPHTC1 form. Engine 0.48.0: the current study fixtures regenerated in a disposable database.
Inventory 2.0.6 texts, coverage-map evidence, gap analysis, matrix (**42 routes / 8 tool-only / 18 sampled**) and validation records regenerated.

Manifest `docs/evidence/holeroute-0998.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite. Register row EDR-H47.

## Next

0.99.9: the eight arbitrary-stress (weight-function) solutions in the assessment workflow.
