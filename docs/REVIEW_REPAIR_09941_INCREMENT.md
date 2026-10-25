# 0.99.41 — Review repair: wrong-result paths and the honest ledger (EDR-H82)

Repairs nine findings of [Codex's closure review of 0.99.33–0.99.40](CODEX_REVIEW_09933_09940.md): R-50–R-56, R-58 and R-59. Status per
finding: [CODEX_REVIEW_09933_09940_REPAIR_STATUS.md](CODEX_REVIEW_09933_09940_REPAIR_STATUS.md). The remaining eight (R-57, R-60–R-66) are
planned for 0.99.42. Engine 0.66.0; inventory 2.0.37. Verification is the implementing author's own; independent closure review is still
required.

**Disclosure.** Codex's review of 0.99.33–0.99.36 (R36-01–06) was swept unread into the 0.99.37 commit, and its findings stayed open
until this release. They are R-50–R-55 below.

## Crack front (R-50, R-51, R-52, R-55)

- **Search (R-50).** The interior kernel can rise steeply toward an endpoint, and its limit there differs from the 9B.14.3 endpoint
  value. In Codex's fixture the 5° grid reported the surface endpoint (Kr 0.98234, inside the envelope) while the front near φ = 0.1° was
  outside (Kr ≈ 1.008). The search now scans 1° steps on 1°–89° plus 10⁻⁴°…0.5° from each endpoint, and refines every local maximum
  (`backend/ffs/crack_front.py`). The fixture is now outside the envelope at φ = 10⁻⁴° with Kr 1.01017. A dense independent scan with
  Codex's exact-power reference agrees to 2e-5. When an interior maximum within 0.5° of an endpoint matches that endpoint to 10⁻⁶ relative,
  the endpoint governs: there the front is continuous, as on the shallow Example 9.5 crack.
- **Manual coefficients (R-51).** Entered A0/A1 rows are the same β-polynomials as the table rows, so they now take the whole front. A
  G0-only row (KCSCLE1 without A1) uses [G0, 0, 0, 0, 0], as at the endpoints. Consequence: manual ξ is endpoint-bound (EDR-H75), so a
  manual-coefficient run with a residual or secondary K is now incomplete. Four manual-ξ tests were updated to assert this, keeping
  their endpoint checks. The published-example reproductions (mode `example`) stay endpoint-only.
- **Consumers (R-52).** `backend/ffs/fad_points.py` gives the assessed points: `fad.points` plus the interior maximum, which is recorded
  in `fad.crack_front.interior_maximum`; results stored by 0.99.36–0.99.40 fall back to their governing point. Load cases (governing case
  and the new `kr_position`), studies (max Kr), reruns ("Kr (governing point)"), comparisons (new governing row), limiting flaw, tearing,
  growth (`kr_governing`), the Annex 9I peak Kr, the run report (interior table), the engineering report (FAD figure series and row),
  the study report (new column, with "Endpoints only" for routes without a front) and the FAD chart (red point and legend) all use it.
  Codex's load-case pair now ranks case 2 as governing.
- **Near-endpoint integration (R-55).** The second piece of Eq. 9B.300 is integrated in w = v/η² ∈ [0, 1]. There it is
  √(a/π)∫w^−½[(1 − s) − n w^½ + (n − (1 − s))w]σ dw, with n = M3·η·(z − 1), so a narrow piece near φ = π/2 keeps its contribution and
  no absolute-width skip remains. Codex's diagnosed case is 0.9999997 of the exact reference (was 0.9729); the 64-case sweep holds the
  uniform and linear identities to 1e-6. Weight-function calculator 1.6.0.

## Level 2 eligibility (R-53)

The literal policy (EDR-H73) now checks two more conditions of 9.2.2(e)(1). Item (i) is the component: "a flat plate, cylinder, or
sphere". Item (iv) is the flaw type: "the crack-like flaw geometry can be of the surface or through-thickness type". Both are read from
PDF 457 and taken from the route actually run (`route_component_and_flaw`), never from a declaration. An embedded flaw does not meet (iv)
and is not eligible; nothing in the assessment re-characterises it to a surface flaw (9.3.6). A corner crack (nozzle corner, hole corner)
is left for review, because (iv) does not say whether it is of the surface type. Codex's embedded plate fixture is now not eligible. Every
worked sample gets the row its flaw form requires.

## Units and load cases (R-56, R-58)

- **9F.5 law constants (R-56).** `convertGrowthLaw` (web/property-options.mjs) converts each C_i of a printed law with its own exponent
  (length/cycle·K^−n_i) and converts threshold, transitions and K_IC as K. In every offered law the other factors are dimensionless. It is
  applied to the nested law of the remaining-life form and of the growth tool. The sphere σ0/σ1 alias is converted too. The backend rate
  equations give equal physical rates in both systems for every law and stage (`tests/test_growth_units_09941.py`). Codex's
  paris_temperature case gives the same life in US and SI (ratio 1.000000; was 19.14), and the browser test checks the form values and
  the life. Results saved before 0.99.41 are not recalculated; a run made after a unit switch in 0.99.11–0.99.40 with a custom 9F.5.3 law
  carries the unconverted constants.
- **Malformed load-case polynomial (R-58).** `parseCasePolynomial`: blank means the base case; anything else must be five finite
  comma-separated numbers. Otherwise the field shows why (too few or too many terms, an empty σi, a non-finite token), keeps the text and
  stops Run and Save before any request. The payload sends the text as typed, which the server refuses, never null.

## Residual clause by physical geometry (R-59)

`annex_9d_geometry` maps every route to plate, sphere, circumferential or longitudinal cylinder, including the eight 9B.14 families
(plate_*, sphere_*, cyl_circ_*, cyl_long_*) and the hole in a plate. Before this release the arbitrary families and the hole fell through
to the longitudinal-cylinder rules. The guard and the residual menu share it, and /api/input-relevance passes every route block. For
sample 53 (KCSCCL3) the seam-parallel 9D.6.2 profile is now accepted and the perpendicular 9D.6.1 longitudinal-flaw profile refused. The
run gives Kr 1.5753037, outside, matching Codex's Eq. 9D.25 comparison.

## Ledger (R-54)

KCSCLE1/2 and RCSCLE1/2 return to **partial**. Plan package P3 is open: the saved assessment takes 0.03125 ≤ a/c ≤ 1.0, while the a/c > 1
branch and the long-crack blend are calculator-only. The 32 other semi-elliptical and elliptical solution rows now state that their
front is evaluated at the endpoints only (P4 open). [CRACK_FRONT_ROUTE_MATRIX.md](CRACK_FRONT_ROUTE_MATRIX.md) is the route matrix.
Inventory 2.0.37: 4 partial, 1,598 implemented pending review, 50 reference-only, none qualified. The 21 kernel entries and 9.4.3.1 keep
their status, as Codex's finding allows. HANDOFF.md and the UI status ledger no longer claim closure.

## Versions

Application 0.99.41; engine 0.66.0; weight-function calculator 1.6.0; engineering report 2.43.0; run report 1.5.0; study report 1.4.0;
rerun 1.2.0; growth 1.3.0; inventory 2.0.37. No schema change.

## Tests

`tests/test_front_repair_09941.py` (R-50–R-53, R-55, with Codex's fixtures and an independent reference),
`tests/test_growth_units_09941.py` (R-56 backend), `tests/test_route_repair_09941.py` (R-59), JS `tests/test_property_options.mjs`
(R-56, R-58) and browser `tests/browser/repair-09941.spec.cjs` (R-56, R-58, and the FAD chart for R-52).
