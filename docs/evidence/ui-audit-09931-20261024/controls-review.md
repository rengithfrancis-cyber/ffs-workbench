# Controls and workflow audit — frozen 0.99.31

Baseline `e374af9154a0f992927b7959a21456dc32836af6`. Files/line numbers below are relative to the frozen snapshot, not Claude's evolving 0.99.32 working tree. No implementation files were changed. Review executed isolated JavaScript function/event-handler probes and pure Python numerical/engine probes; **these are not browser tests**. Parent is performing browser confirmation.

## Executed evidence

- `node .../controls-workflows/probe.mjs` — exit 0. Imports frozen `property-options.mjs`, extracts and executes actual frozen UI functions/handlers in a minimal VM context; saves `probe.json`.
- `/usr/local/bin/python3 -B .../controls-workflows/probe.py` — exit 0. Imports frozen `backend.ffs` only; no `backend.app`, server, database, or external service. Saves `numeric.json`.
- The JS harness initially required URL decoding and an additional `altCrack` stub; final recorded runs above succeeded. No failed harness attempt is counted as application behavior.
- Reviewed seven toughness modes, the main unit-change handler, residual-mode/joint/shell/direction/fit selectors, route switching, FAD controls, optional Component/Annex 9I/load-case/remaining-life flows, read-only disabling, and materials-library application. Ten explicit rejected residual-option combinations were probed. Broad tool form/state code was inspected, but not every calculator option or complete browser flow was executed.

## CW-01 — P1: changing display units changes physical engineering inputs

**Confirmed UI-handler and numerical defect.** `web/property-options.mjs:4–41` converts supplied/indexed/Master Curve legacy fields only. `web/app.js:1213–1270` delegates to it and converts several geometry blocks, but leaves multiple newer dimensional blocks unchanged. After US→SI the labels and `inputs.unit_system` change while these numbers retain US magnitudes:

- `upper_shelf_charpy`: Charpy energy and elastic modulus;
- `austenitic_table`: elastic modulus;
- `test_data`: J, CTOD, E, test yield and tensile strengths;
- `asme_viii`: specified yield;
- indexed-curve `charpy_exemption`: specified yield and Charpy energy;
- FAD `tensile_strength` used by flow-stress cutoff;
- all dimensional `loadCases` overrides;
- Annex 9D `mean_radius`, `heat_input_rate`, `travel_speed`;
- other blocks should be inventoried before claiming conversion complete (e.g. LBB E/area and nested T0/growth-law fields are not handled by the shown conversion paths).

**Quantified, accepted by backend models:** J=1000 in·lbf/in² and E=29,000,000 psi, nu=0.3, gives physical K=196.161667 MPa√m. After the actual UI handler switches SI, J remains1000 and E remains29,000,000; solver returns5645.186611 MPa√m, **28.778× larger**. Expected SI J=175.126835 kJ/m² and E=199947.961502 MPa. Upper-shelf 30 ft·lbf example K changes96.885→958.789 MPa√m; wrought austenitic example213.248→2572.039 MPa√m. These are wrong physical changes, not normal printed SI/US rounding differences.

Flow-stress cutoff: yield40,000 psi and tensile70,000 psi imply Lr,max1.375. After UI conversion yield becomes275.790292 MPa but tensile remains70,000, so cutoff becomes**127.408021**. Load-case pressure100 psi remains100 MPa instead of0.689475729 MPa; case temperature100°F remains100°C instead of37.777778°C. Both can change governing/acceptable numerical outcomes.

Selectors: `#units`; `#material-mode=test_data`, `#property-test_j`, `#property-modulus`; `#lr-max-basis=flow_stress`, `#tensile-strength`; `[data-case-field="pressure"]`.

Fix: central typed dimensional schema/conversion for the complete request and editable UI state; convert all physical quantities atomically, preserve nulls and provenance, avoid parsing stale strings into wrong units. Audit every unit-bearing nested block. Require round trips and independently equivalent US/SI result checks through each UI route, including loads, profile heat input, optional analyses and saved records. One root cause/finding; do not split each field into a duplicate severity item.

## CW-02 — P1: load-case primary controls can be accepted but ignored

**Confirmed full-engine reproduction.** `web/app.js:2813–2829` exposes Pressure and Primary sigma0…sigma4 for every route and promises each case is assessed. `backend/ffs/engine.py:227–240` applies overrides only to top-level `inputs`. Alternate routes use nested `plate.stress`, `bar.membrane_stress`, etc.; no adaptation or refusal checks whether the override controls the selected route.

Probe: plate semi-elliptical polynomial route KPSCE2, t1in/a0.3in/c1.2in, width8in, sigma0=20,000psi, yield40,000psi, Kmat80ksi√in, zero residual. Enter load case Primary sigma0=100,000psi in the UI's load-case column. Base and 5× case both return Lr=0.7261269286, Kr=0.2815388870, within_envelope, identical utilization. Case records retain the 100,000 override, no warning/block. A pressure1000 case is likewise shown as evaluated despite pressure being unused by the plate route. The saved input hashes differ, which may falsely reassure a reader that the fivefold load was evaluated.

Expected: only actual route-specific loads are editable; an unsupported override cannot yield an apparently complete load-case result. Bind the UI's primary load to the selected route's real primary payload, or refuse and explain why unsupported. Apply the same rule to residual overrides when Annex9D is selected. Add a matrix where perturbing every displayed case load changes the relevant solver load/result, or produces an explicit unsupported response.

## CW-03 — P1: cylinder component calculations run on plate/sphere/bar routes using hidden neutral inputs

**Confirmed full-engine defect; applicability agent independently confirmed the missing guard.** `web/app.js:1149` appends `componentView()` to Material & stress without geometry gating; `3160–3180` offers Component and brittle fracture / Annex2C–Part3. `backend/ffs/engine.py:356–360` invokes `component_block` for any route. `backend/ffs/component_engine.py:22–24` unconditionally calls `cylinder(...)`, whose stated source is Annex2C.3.3.1 (PDF99–100). There is no component geometry discriminator in this optional block.

The problem is stronger than an irrelevant checkbox. `backend/ffs/relevance.py:36–48,83–106` classifies plate radius/pressure unused even with the component block and fills blank values with neutral stand-ins. Probe KPSCE2 plate with blank Ri/pressure and `component={allowable_stress:20000,thickness_nominal:1}` succeeds, attaches cylinder Eqs2C.9–11/15–17 and MAWP330.033psi using invented Ri60in/P0. The existing alternate-neutral test value changes MAWP to531.915psi and stress to92721.6psi, while the actual plate inputs are identical. Default neutral values are legitimate only where unused; here they drive reported engineering outputs.

Expected: a cylinder-only add-on is available only for an explicitly applicable cylinder component (with necessary inputs marked required), or it must have a separately declared cylinder geometry. Reject unsupported API combinations; do not rely only on hiding the checkbox. Keep Part3 scope tied to a validated component basis. Acceptance: all route×optional-feature pairs; no output may depend on a neutral stand-in for a field declared unused.

## CW-04 — P2: residual profile menus routinely offer combinations the backend forbids

**Confirmed control/backend contract mismatch; not a claim that backend incorrectly permits these calculations.** `web/app.js:2534–2537` offers Annex9D on every route except bounded outside reproductions. `2490–2529` renders all six weld classes and both shell/direction/fit choices. Guidance text often says what to use, but invalid choices remain active. `backend/ffs/properties.py:14–90` already holds the applicable restrictions.

The ten direct backend guard probes in `numeric.json` cover: any Annex9D joint on bar/bolt; seam on fillet; crack-face fit on fillet; girth on ring; seam on nozzle; corner on plate; cylinder-shell girth on sphere; tee on ordinary cylinder; repair on circumferential cylinder; seam/perpendicular stress on circumferential flaw. All UI choices are offered, all are later rejected. The new-assessment ring joint menu also omits tee_fillet although 9D.11 is required for the ring toe (coordinate with applicability-agent finding rather than duplicating it).

Selectors: `#residual-mode`, `#property-residual-weld`, `#property-residual-shell`, `#property-residual-direction`, `#property-residual-profile_fit`.

Fix: expose the same supported residual-provider matrix to UI and backend, filtering by active route, component, flaw orientation, shape and numerical fit capability. Distinguish a source prohibition from an implementation limitation. Preserve historically saved unsupported choices in a visible unresolved state, never silently reinterpret them. Validate every visible option and transition; avoid requiring users to discover the restrictions through a failed run.

## CW-05 — P2: re-enabling FAD on a generic assessment shows one interaction mode but submits another

**Confirmed state-handler plus full-engine reproduction.** `web/app.js:3617` restores `defaultFad()` when the user re-enables FAD. `2976–2978` always defaults `interaction_mode='published_example'`. For a generic assessment, the selector in `3328` omits that option entirely. A native select therefore displays its first option (Automatic Table9.3), while state/request still contains published_example.

Probe generic `new-pressure` with nonzero residual: the restored published_example mode yields `complete=false`, status incomplete; the advertised table_9_3 mode on identical inputs yields complete=true and within_envelope. The user must change to another mode then back to Automatic to reconcile the hidden state.

Repro: generic cylinder assessment → Method & coefficients → toggle `#fad-enabled` off/on → inspect `#interaction-mode`, run with nonzero KSR. Fix route-aware defaults and synchronize selected option with state; assert every select has its serialized value among enabled options after every toggle/load/route change.

## CW-06 — P2: hidden Annex9I configuration survives switching to an unsupported route

**Confirmed actual component-change handler and engine refusal.** `web/app.js:3359–3456` switches geometry but does not clear/revalidate `state.annex9i`; requestPayload `69` serializes it unconditionally. `annex9iCard` at2797–2799 hides the entire editor for alternate components, through-wall and infinite cracks. `backend/ffs/engine.py:372–376` and `annex_9i.py:18–23` correctly reject unsupported routes.

Repro: longitudinal semi-elliptical cylinder → enable Annex9I and enter its notes/loads → change Component to Plate → Annex9I control disappears, state remains; Run fails with the longitudinal-only message. The user cannot turn off the hidden feature without returning to the old route. The same unvalidated state can follow orientation/shape switches.

Fix: a route change must preview/reset unsupported dependent options or retain them visibly with a clear repair action; no hidden incompatible request blocks. Test every optional feature across method/shape/component changes. This is a UI trap, distinct from whether expanding Annex9I implementation is warranted.

## CW-07 — P2: generic assessments expose a property-preset action that cannot work

**Confirmed source and direct helper execution.** Material & stress always renders “Load this example’s property methods” (`web/app.js:2879`), including generic new assessments/templates. The click handler at2924–2928 calls `examplePropertyOptions(state.example.id,...)` without error handling. `web/property-options.mjs:44–57` only recognizes the nine legacy example IDs and throws for generic routes. The action is not a valid option for the current context.

Fix: remove this production action from generic/template assessments; preserve only an explicitly named reference-example reproduction workflow if needed. Never surface an action with no matching provider. Test page errors and state preservation after every context-sensitive action. Coordinate with examples/templates reviewer to avoid duplicate reporting.

## CW-08 — P2: mutually incompatible FAD options remain simultaneously selectable

**Confirmed UI/backend mismatch, backend rejects safely.** `web/app.js:3328` always offers Eq9.23 with every Lr cutoff basis and optional material-specific MethodB curve. Handlers at3621–3622 change them independently. `backend/ffs/fad.py:167–172` rejects Eq9.23 with MethodB or any cutoff other than1.0.

Probe selecting Eq9.23 and C-Mn cutoff1.25 yields “Eq.9.23 applies only when Lr,max=1.0 … cut-off1.25.” The label warns about the limit, but the UI still lets a user create a known-invalid combination and only fails when running. Similar independence exists between hydrogen yes/unknown and KIC (models reject KIC but curve remains selectable), and modified Paris and “None” threshold (models reject none).

Fix: disable incompatible alternatives with a visible reason or require a deliberate, transparent switch of dependent settings; don't silently change engineering assumptions. Cover current value, transition and restored-record cases. Valid but unreviewed engineering choices must remain distinct from combinations this implementation cannot execute.

## CW-09 — P2: remaining-life Walker selection omits the Walker exponent

**Confirmed serialization defect.** Remaining-life view offers Walker (`web/app.js:4224`) but does not render a Walker m field (the standalone fatigue-growth tool does at422). `rlPayload`4194–4206 omits `walker_m` even if present in state. `GrowthSettings` (`backend/ffs/models.py:1161`) silently supplies0.0. VM probe sets walker_m0.5 then serializes, and backend resolves0.0.

Thus a user cannot specify the material law parameter required to reproduce their intended Walker model via this workflow; copied/imported options can lose it. Fix by rendering/retaining/serializing the parameter when law=walker and showing the actual parameter in the saved growth record. Test roundtrip from saved request through rlFromPayload → UI → rlPayload and compare calculated rates for nonzero load ratio against the standalone tool.

## CW-10 — P2: global busy-state updates erase view-specific disabled states

**Confirmed function execution; parent should confirm selected visible instances.** `web/app.js:176` sets every button/input/select/textarea disabled to `state.busy`; when false it enables all, then only restores a short special list. This overrides `disabled` attributes emitted for surface-flaw ligament controls (`341`), archived datasheet choices (`1592`), and other buttons. `render()` calls it after building/binding a view (`1180`). VM probe starts a disabled control, runs actual syncControls with busy=false, and observes disabled=false.

This does not prove an immutable record is rewritten: some handlers are absent in read-only modes and storage retains separate guards. It does prove that disabled UI semantics are not reliably preserved. Fix busy state as an additional lock over each control's intrinsic availability; use a single availability predicate. Browser tests should assert actual disabled states after render, async requests and busy transitions, not just initial HTML.

## CW-11 — P2: applying a library material claims to fill E but leaves the calculation's E unchanged

**Confirmed actual async handler probe.** `web/app.js:2547` says the action fills yield, tensile strength and E. `2553–2562` saves r.modulus only in `state.materialReference`; it updates yield and FAD tensile but never the material provider's modulus or MethodB modulus. Probe: test-data material E29,000,000psi; apply a library record E25,000,000psi. UI reference becomes APPLIED with E25,000,000, but `state.material.modulus` stays29,000,000 and controls the J→K calculation. The “inputs match library values” message checks yield only (`2547`).

Fix: explicitly show which library properties will populate which active providers, apply each selected quantity or state that it is reference-only, and compare every claimed applied quantity. Do not automatically overwrite test-temperature E with assessment-temperature E without a stated mapping. Test yield, tensile and modulus independently across supplied, J/CTOD, upper-shelf, austenitic and MethodB routes.

## Optional-feature applicability matrix for consolidation

| Feature | Current UI availability | Backend reality | Required disposition |
|---|---|---|---|
| Component/Annex2C–Part3 | Every geometry | Always computes a cylinder, even on alternate routes | Geometry guard or separately declared applicable component; P1 CW-03 |
| Load cases | Every geometry, common generic fields | Several fields do not reach alternate route primary loads | Route-aware fields/refusal; P1 CW-02 |
| Annex9D | Every non-bounded-reproduction route, six joints | Strong route-specific guards already exist | Consume provider capabilities in selectors; CW-04 |
| Annex9I | Shown only longitudinal semi-elliptical cylinder | Correctly rejects other shapes/routes, hidden config survives | Reset/reveal on transition; CW-06 |
| Remaining life | Global workflow/finder capability | Ring/nozzle/bar/fillet and through-wall restrictions; parent/applicability findings | Capability guard; preserve valid routes and distinguish implementation limit |
| Eq9.23 | Alongside all cutoff and MethodB choices | Requires cutoff1 and no MethodB | Compatible-choice model; CW-08 |
| Walker remaining life | Listed | Numeric engine supports m, workflow drops it | Complete parameter contract; CW-09 |
| Published property preset | Generic and legacy assessments | Only nine legacy IDs exist | Remove invalid generic action; CW-07 |

## Action plan contribution

1. Treat CW-01/02/03 as numerical correctness fixes before cosmetic cleanup. Preserve old runs; version new calculations and identify potentially affected saved workflows without rewriting evidence.
2. Create a backend-owned capability/parameter description keyed by active route + shape + surface + loading + material/profile + optional feature. UI, finder, input checker and API validation must consume the same applicability predicates. Describe source-supported, implementation-limited, evidence-required and incompatible states separately.
3. Normalize route transitions atomically: retain valid input, visibly disclose removals, expose conflicts and ensure every selected value exists in enabled options. Preserve archived records in a distinct read-only representation.
4. Make all dimensional conversions schema-driven with provider-specific contracts; include nested profiles, load cases and imported/library state. Require physical result equivalence, not just roundtrip numeric recovery.
5. Add meaningful cross-product tests: every visible option should serialize and reach its intended solver branch; every displayed mutable load must affect a result or explicitly be context-only; every disabled control must stay disabled; old archives must remain unchanged. Add live browser checks at the owner-supported widths and targeted keyboard/error recovery paths.

No broad engineering acceptance is asserted. Some findings demonstrate disagreement with existing implementation guards, not a newly adjudicated ASME interpretation. The implementation plan should preserve unresolved source decisions rather than encoding a guessed universal prohibition.
