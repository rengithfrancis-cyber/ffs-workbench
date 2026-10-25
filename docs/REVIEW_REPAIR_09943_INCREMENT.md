# 0.99.43 — Repairs from Codex's incomplete review of 0.99.41–0.99.42 (EDR-H84)

Codex began the closure review of 0.99.41/0.99.42 and stopped at its usage limit before writing a review or numbering findings. Its
working notes and fixtures are copied unchanged into `docs/evidence/codex-review-09941-09942-partial-20261024/` (README there). This
increment repairs every issue those notes name, using Codex's labels where it gave them. It is implementation verification by the author;
the closure review still has to be completed by Codex ([CODEX_REVIEW_REQUEST_09941_09943.md](CODEX_REVIEW_REQUEST_09941_09943.md)).
Engine 0.68.0; inventory 2.0.39.

## Calculation

- **Endpoint tie rule withdrawn (front notes; "the endpoint tie rule can report a pass while retaining a higher, failing interior
  point").** The 0.99.41 rule relabelled an interior maximum within 0.5° and 10⁻⁶ relative of an endpoint as that endpoint and reported the
  endpoint's Kr. Codex's manual-row fixture puts the maximum at 0.25°: interior Kr 0.99625203 > limit 0.99625178 > edge 0.99625154, so the
  rule turned a fail into a pass. The governing point is now always the highest Kr found. The Example 9.5 shallow crack now lists its
  front maximum at φ ≈ 90°, equal to the deepest point to 6e-9, as a third level-outcome point.
- **Near-π/2 integration (front notes; "at a still-valid angle closer to 90° the revised integration again departs from the
  uniform/linear reference").** At φ = 89.999999° on Codex's 0.6 in plate crack, a − a·sin φ divided by a(1 − sin φ) lost all
  precision. The upper bound of the second piece came out at w = 1.667, so K was 2 % high. 1 − sin φ is now 2 sin²((π/2 − φ)/2), with
  no cancellation, in M3, M4, ω, η and the second piece, and w is pinned to [0, 1]. Codex's 256-case sweep holds the uniform and linear
  identities to 1e-15, and its case matches the reference to 1e-9. Weight-function calculator 1.7.0.
- **Crack-face residual fit on a whole-wall consumer (Codex H1, P1).** R-59's hole → plate normalisation let a 9D.11 tee-joint profile
  fitted over the crack face (valid only for x ≤ a) reach the hole solutions, which take the profile's whole-wall membrane equivalent.
  The first segment was extrapolated to x = t and turned the sample-32 result from outside (Kr 1.1764) to within (0.5368).
  `whole_wall_consumer` names every route that takes such an equivalent: every crack at a hole and every through-wall crack (cylinder
  longitudinal and circumferential, plate, sphere). A crack-face fit is refused there; that includes the 9D.12 repair profile, which is
  always fitted over the crack face. The residual menu, which now probes the repair profile only as a crack-face fit, agrees with the
  guard. Surface-crack routes keep the crack-face fit.
- **Rate-law range warnings (controls notes, B31.12).** Eq. 9F.170 is stated for R < 0.5 (9F.5.4.1). The laws tool showed that warning,
  but a growth integration that met R ≥ 0.5 recorded nothing. Any warning a rate block raises during the integration is now kept
  (`law_warnings`) and stated in the notes, in both remaining life and the growth tool. Growth 1.4.0; remaining-life workflow 1.2.0.

## Ledger (Codex L1, P2)

The 0.99.41 crack-front statement was attached by a code pattern that missed KPHSC1/2, RPHSC1/2, the nozzle corner rows (KNCC1/2,
RNCC1/2) and the bar and bolt rows (KBSCC, KBSC, RBSCC, RBSC). It is now attached to every solution row whose source title names a curved
front (semi-elliptical, elliptical, quarter-circular or semi-circular): 44 rows, plus the four KCSCLE/RCSCLE rows, which are partial
with their own text. A test checks every such row. The route matrix gains the hole, nozzle and bar/bolt rows.

## Templates and transitions

- **Empty block (T42-1).** `entered_route_of` treated an empty block (`circumferential: {}`) as absent. The model reads it as a block
  with all defaults, i.e. a circumferential crack. An empty dict is now a block. `entered_route_of` equals the validated `route_of` for
  every worked sample and for the empty-block fixture, and that template is refused.
- **Declaration after a route edit (T42-2).** The save dialog's fallback guessed a pressure declaration for an edited plate route, which
  the server then refused. The dialog now sends no declaration after a route edit, and the server derives the one the calculation's
  structural route answers (`declaration_for`: component, crack form, extent and surface from the block, then the loading and orientation
  for which the guide offers that route). The derived declaration answers the route of all 55 worked samples. Templates 1.0.6; the
  declaration is optional in TemplateCreate.
- **Legacy alternative routes (T42-3).** A consistent legacy template stored without a route now starts on its reconciled route, with
  its title and selection; the stored revision is unchanged. Before, it opened on the first candidate and was then refused, or detached
  when corrected.
- **Late guide response (T42-4).** The solution-guide response replaces only its own card, so the cut-off being typed keeps its focus
  and text. This concerns the async path; Codex did not establish it as the cause of the earlier unexplained R-65 failure.
- **Sample guidance across drafts (C1).** Opening another draft or a saved run clears the sample guidance, even on the same route.

## Tests

`tests/test_review_repair_09943.py` (integration sweep, hole pair, every whole-wall route, ledger rule, route facts for all samples and
the empty block, derived declarations, legacy reconciliation, the B31.12 warning); `tests/test_front_repair_09941.py` (tie fixture);
browser `tests/browser/repair-09943.spec.cjs` (H1, T42-1–T42-4). Two tests were updated for the withdrawn tie rule
(`test_crack_front_09936`, `test_part9_levels`).

## Versions

Application 0.99.43; engine 0.68.0; weight-function calculator 1.7.0; growth 1.4.0; remaining-life workflow 1.2.0; templates 1.0.6;
inventory 2.0.39 (4 partial, 1,598 implemented pending review, 50 reference only). No schema change.
