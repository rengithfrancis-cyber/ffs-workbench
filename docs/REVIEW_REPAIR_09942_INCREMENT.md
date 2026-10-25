# 0.99.42 — Review repair: route identity, capability and transitions (EDR-H83)

Repairs the last eight findings of [Codex's closure review of 0.99.33–0.99.40](CODEX_REVIEW_09933_09940.md): R-57 and R-60–R-66.
With [0.99.41](REVIEW_REPAIR_09941_INCREMENT.md) every finding R-50–R-66 now has an implemented repair
([status](CODEX_REVIEW_09933_09940_REPAIR_STATUS.md)). That is the implementing author's verification; independent closure review is
requested in [CODEX_REVIEW_REQUEST_09941_09942.md](CODEX_REVIEW_REQUEST_09941_09942.md). Engine 0.67.0; guide 1.5.0; templates 1.0.5;
inventory 2.0.38.

## Route identity (R-57, R-60, R-61)

- **Component check by physical shell (R-57).** The engine and the form shared a test of "inside radius and pressure in use", which a
  pressure-loaded sphere also passes. `component_geometry` (backend/ffs/component_engine.py) now names each route's physical shell from
  its block: cylinder, sphere, plate or bar, including nozzle shells, embedded components and the 9B.14 families.
  `component_check_capability` refuses anything but a cylinder whose radius and pressure the route uses, and says why. The spherical-shell
  equations of 2C.3.3.2 are not implemented, so nothing new is substituted. /api/input-relevance returns the same capability, so the
  form's checkbox and the engine agree. Codex's KSSCCE1 sphere (Ri 100 in, t 2 in, 300 psi), which 0.99.40 gave the cylinder MAWP of
  395.26 psi, is now refused.
- **Template route facts (R-60).** A template's route was matched only after full model validation, so a template with a blank input
  was never checked. `entered_route_of` (solution_guide.py) reads the structural route facts from the calculation as entered: the block
  present and its discriminators, with model defaults. Both the complete and the incomplete contradiction are refused; a matching
  incomplete template keeps its route. Stored templates are reconciled when read (`route_check` on the list and item responses; stored
  revisions are never rewritten). The form disables a template that fails, with the reason, and Start refuses a template whose route is
  not the chosen one. After a route edit, the save dialog takes the declaration of the current route, not the stale selection.
- **Extent on every guide branch (R-61).** The fillet-weld tee surface branch ignored the extent: a full-extent declaration was offered
  KFWSCE1 and the 9B.12.2 KPSCE2/KCSCLE2/KCSCCE2/KSSCCE2 forms, all semi-elliptical (9B.3.5, PDF 532). It now lists them as not
  implemented for a full extent, for all four attachments. No approximation of a full-extent crack is made. The hole bore-surface and
  corner cracks and the nozzle corner crack likewise need a finite extent. The start dialog sets a corner crack's extent to finite, as it sets the ring's to 360°.
  Guide 1.5.0. The finder keeps one entry per route and
  now takes the text of an available declaration for it (backend/finder.py).

## Capability and transitions (R-62–R-66)

- **Load-case fields by semantics (R-62).** `case_field_dependency`: the temperature is a load-case field where the toughness method
  depends on temperature (indexed curve, Master Curve, ASME VIII, austenitic table) or the component check is present. The pressure and
  the uniform residual stress follow input_relevance. Perturbation remains the test for the stress polynomials and the fallback
  elsewhere, never a veto on a field the route takes. Codex's capped KIC plate (300 °F) keeps the temperature field: the 350 °F case
  runs, unchanged at the cap, and the −100 °F case gives Kr 0.6255377.
- **Tee residual directions (R-63).** The tee joint reads 9D.11.1.1 or 9D.11.1.2 from its direction, so `annex_9d_choices` offers both.
  Both calculate on the ring, fillet-toe and plate samples.
- **Reference FAD default (R-64).** `clearRouteState` derives the FAD default after clearing every route discriminator. A reference
  example opened after a hole route now uses its published interaction, as it does from a fresh start.
- **Live Eq. 9.23 availability (R-65).** `syncEq923` updates the option and the conflict note as the cut-off is typed, keeping focus.
- **Sample detachment in the editor (R-66).** A started sample records its route key. A defining change (component, crack shape,
  orientation, loading, chosen route) detaches it with a status message, so its guide can neither fill nor compare. The sample's own
  fill step re-baselines the key. The full browser run caught, before release, a stale key carried from the previous sample that detached
  every later sample at Start; the key is now cleared when a sample is assigned.

## Tests

`tests/test_route_repair_09941.py` (R-57, R-60–R-63 added beside R-59) and browser `tests/browser/repair-09942.spec.cjs` (R-57,
R-60–R-66: the positive forms of Codex's prepared cases). `tests/test_transitions_09939.py`: a matching incomplete template now keeps
its route.

## Versions

Application 0.99.42; engine 0.67.0; solution guide 1.5.0; templates 1.0.5; inventory 2.0.38 (statuses unchanged: 4 partial). No
schema change.
