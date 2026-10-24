# Claude action plan — UI and applicability remediation

24 October 2026. Requested by the owner alongside a comprehensive UI review. **Claude remains the single implementation owner.** This is a concrete implementation handoff, not a change to the active ownership agreement. Routine corrections below are within the existing authorized scope.

Read the [review](CODEX_UI_APPLICABILITY_REVIEW_09931.md) and its [evidence index](evidence/ui-audit-09931-20261024/index.json) first. The baseline is application 0.99.31, engine 0.61.0, commit `e374af9154a0f992927b7959a21456dc32836af6`. Review probes run against an archived snapshot, excluding the concurrent 0.99.32 errata package. Reproduce against the next stable revision before treating a finding as still open; do not overwrite in-flight work or combine unrelated release claims.

The goal is that every offered action has an applicable, implemented path, every entered quantity reaches the intended calculation in the right units, and the visible assessment identity agrees with its stored request. Source reproduction, teaching sample and reusable project template must have distinct roles.

## Delivery order

Use bounded increments in this order. Stabilize and record the current errata work first. The labels below are work packages, not promises of release numbers or estimates of engineering effort. A capability clean-up must not become a prerequisite that delays straightforward corrections to numerical hazards.

| Order | Package | Findings owned | Completion outcome |
|---|---|---|---|
| 1 | U1: physical quantities and unit changes | UI-001, UI-002, UI-021 | Unit selection preserves physical inputs/results; samples and material application have explicit unit/provider contracts. |
| 2 | U2: loads and component add-ons | UI-003, UI-004 | Every offered override drives the active solver; unrelated checks cannot consume placeholder geometry. |
| 3 | U3: source-backed capability mapping | UI-005, UI-006, UI-010–014, UI-025, UI-026 | Guide, finder, declarations and backend agree about geometry, loading and objective support. |
| 4 | U4: atomic assessment transitions | UI-007–009, UI-016, UI-024 | New/template/example/route transitions produce one coherent state and protect unsaved work. |
| 5 | U5: controls and request fidelity | UI-015, UI-017–020, UI-022, UI-023 | Visible choices match serialized requests, invalid actions explain themselves, and errors do not masquerade as empty data. |
| 6 | U6: production navigation and template reuse | IA-01, IA-02; regression coverage for UI-002, UI-007–009, UI-022–024 | A short production workflow replaces duplicated entry points; learning and verification remain accessible. |

Before a broad UI release, correct all nine P1 findings or contain each affected path at both UI and server boundaries. Containment means a specific unavailable action with a reason, not a generic warning over a still-usable invalid path. For example, temporarily constrain sample units, refuse an unsupported route/load-case combination, or disable the cylinder add-on on a true flat plate. Do not advertise a newly supported engineering method merely to eliminate a disabled control.

## U1 — preserve quantities across units and material providers

Start with `web/app.js` unit handler, `web/property-options.mjs`, nested request models and the controls review's field inventory. The handler converts legacy inputs but misses newer material methods, FAD tensile strength, nested load cases and some residual-profile fields. Sample autofill also inserts source-unit numbers into another unit system. Material-library application can claim that modulus was applied when the active material provider retained its previous value.

1. Inventory all dimensional request fields, including nested optional objects. Define conversion by physical dimension: length, stress/modulus, stress intensity, energy release rate, impact energy, temperature and temperature interval, force, moment, heat input and travel speed as applicable. Record units and temperature semantics per field; do not infer them from a label or a JavaScript number.
2. Make the display-unit transition convert every supported active value once. Include load cases, newer toughness modes, residual profiles, FAD settings and any retained editable draft data. Decide explicitly how inactive provider values are stored and converted; switching providers later must not resurrect values with stale units. Keep already validated backend limits.
3. Make guided sample autofill either convert from its declared source units or lock the sample's unit system with an explicit editable-copy path. Apply one policy to geometry, loads and materials. Preserve the source request and provenance.
4. Define material-library application per active provider. Distinguish yield/modulus at assessment temperature from test-temperature properties. Apply only a justified mapping, show what was applied, and compare all values claimed to match. Do not silently overwrite user-supplied test data.
5. Version changed numerical/request interpretation appropriately. Preserve historical stored requests and results; opening an archive must not recalculate it under corrected units without an explicit new run.

Acceptance evidence: US→SI→US roundtrips and same-physical-input full-engine comparisons for every supported dimensional provider, including the seven exercised toughness modes. Check J/CTOD, Charpy/E, yield/tensile cutoff, load cases and residual inputs separately. Reproduce the review's J-test and flow-cutoff cases and show invariant results after correction. Browser tests must inspect both displayed fields and captured requests. Test sample-01 geometry under SI and the other autofill stages. For E application, use distinct library, assessment and test values so an assertion cannot pass accidentally.

## U2 — bind loads and optional checks to the selected method

`backend/ffs/engine.py` currently applies generic case overrides to top-level fields, while alternate solvers can read nested route-specific fields. `component_engine.py` always invokes cylinder formulas, although the checkbox is available on other geometry. Relevance placeholders must remain numerically irrelevant.

1. Define a route-specific load-case adapter with named supported quantities and their actual destination. For plate stress cases, update the plate load consumed by the solver; do not invent a pressure-to-stress mapping. Inventory other alternate solvers for the same pattern rather than fixing only one displayed label.
2. Derive load-case controls from that adapter. Reject unsupported overrides through the API as well. Record effective loads alongside the case identity so a reviewer can trace the reported case to the physical inputs used.
3. Restrict the current cylinder component check to its supported declared geometry and required inputs. If a separate cylinder assessment is a product need, model it as an explicit calculation context with its own geometry and provenance. A true plate must not inherit a neutral cylinder radius.
4. Audit optional numerical add-ons for dependence on fields classified as unused. Keep a meaningful invariance check: changing irrelevant placeholders must not change any reported engineering quantity.

Acceptance evidence: the review's 20,000→100,000 psi plate case must alter the actual load and result, with direct-case and load-case results agreeing. Test pressure-only and mixed override rejection where unsupported. A flat plate with blank radius must not produce a cylinder MAWP. Verify valid cylinder behavior and saved-report identification remain intact. Capture the old behavior and new expected response without replacing old evidence.

## U3 — reconcile code applicability and implemented capabilities

Use a backend-owned capability description consumed by guide, finder and UI, with server validation enforcing the same rules. Prefer a bounded extension of existing route/relevance models over a wholesale framework rewrite. Keep four distinct facts: the source permits a method, the solver implements it, the application integrates it, and an assessment has supplied the required evidence. None establishes engineering acceptance by itself.

Minimum capability fields: solution ID and source clause/page; component/configuration; surface and orientation; crack form and extent; loading representation and required parameters; numerical domain; supported objectives and add-ons; residual-profile/weld compatibility; adapter identity; implementation status; required analysis/evidence; and explicit approximation rules. Include units through the U1 contract. Distinguish source restrictions, project restrictions and unresolved interpretation in user-facing explanations.

Apply the following corrections with source-backed boundaries:

- **Rings:** require the supported 360° circumferential toe-crack geometry and configuration. Remove generic membrane/bending compatibility from the pressure-only SIF route. Do not infer saved-assessment support from a standalone external-ring/vacuum calculator. Revalidate API requests and `solution_consistent`, not just card visibility.
- **Hole cracks:** map bore-surface KPHSC1 and hole-corner KPHSC2 to their actual declarations. Correct the generic corner label. Preserve stable method IDs and explain old contradictory saved declarations when viewed; do not rewrite historical records silently.
- **Nozzle/tee:** remove obsolete tool-only labels where integration actually exists, but retain required uncracked-connection stress analysis and stiffness conditions. Constrain orientation/extent or explicitly record a supported approximation. Verify the location adapter; a generic solver's existence is insufficient.
- **Circumferential through-wall:** expose implemented axial force/moment loading with its actual parameter model, including zero-pressure cases. Preserve the exclusion for the distinct unsupported longitudinal branch.
- **Residual providers:** derive weld, shell, direction and fit controls from route-compatible providers. Include the tee/fillet joint where required for ring-toe residual stress. Retain all ten existing server refusals reproduced by the controls audit.
- **Objectives:** declare remaining-life and fatigue-growth support per route/shape. Do not infer support from “available” plus “not through-wall”. Check ring, nozzle, bar and fillet engines explicitly.
- **Search:** reserve exclusive exact-match filtering for supported solution/clause IDs or an explicit internal-ID syntax. An ordinary word such as `ring` must not suppress all route results merely because a tool tab has that ID. Test this independently of corrected objective filtering.

Acceptance evidence: turn the 3,712 declaration probe cases into contract assertions with reviewed expected outcomes, including valid cases and precise refusal reasons. Do not merely assert that the endpoint responds. For every offered route, either produce a valid example satisfying its evidence requirements or identify the missing dependency. For every offered objective, demonstrate an integrated request. Backend consistency must reject the incompatible ring and nozzle declarations from the review. Maintain independent source checks of relevant rendered pages and keep EDR-A02/issued-source uncertainty explicit.

The [partial-completion plan](CLAUDE_PARTIAL_COMPLETION_PLAN.md) remains the roadmap for missing numerical scope. UI reconciliation must not mark interior-front equations, wider domains or unresolved eligibility complete without that work and evidence.

## U4 — make context transitions atomic

Centralize construction of a new calculation context rather than extending ad hoc reset lists. The identity, units, geometry, route-specific objects, material providers, FAD, add-ons, load cases, source basis, declaration and guidance must be initialized together. Keep persistent project/library selection separate from calculation state where appropriate.

1. Make template start a single ordered transaction. Either preserve the template's fixed setup or apply explicitly supported edits to a fresh copy. Do not accept a new route and subsequently restore the original template over it.
2. Recompute or invalidate `solutionSelection` whenever the underlying route changes. Template creation must validate the declaration against the calculation, including server-side creation paths.
3. Replace incomplete example reset behavior; include hole, arbitrary, tee and FAD state. Published-example identity and effective route must agree before preview or run.
4. Route every destructive context switch through one save/discard/cancel guard for dirty saved drafts as well as pending new assessments. Cancelling must leave state unchanged.
5. On route changes, inspect dependent add-ons and options. Keep a visible conflict with an explicit repair action or remove a setting through an explained transition. Never leave an incompatible Annex 9I block hidden in the request.
6. Detach sample instructions/autofill/verdict when the user changes its defining setup, or keep a fixed teaching mode with an explicit editable-copy action.

Acceptance evidence: a transition matrix covering source→new, hole→example, template→different route, dirty saved draft→new, sample→different route, optional-analysis→unsupported route, and reload of saved requests. Check UI, serialized payload, stored declaration and result identity together. Exercise save, discard, cancel and request failure. Old immutable records remain readable and recognizably historical.

## U5 — ensure controls describe real actions

- Use route-aware FAD defaults. A select's displayed option must equal its state and request value after disable/re-enable and reload. Eliminate generic `published_example` defaults.
- Hide the example-property preset action unless the current source example actually supplies that preset.
- Enforce known incompatible selections before calculation, including Eq. 9.23 with a non-unit cutoff or Method B. Show the dependency and offer an explicit supported change; keep backend validation.
- Complete Walker exponent entry and serialization for remaining life. Verify a non-default exponent survives edit/save/load and changes the intended growth calculation consistently with the standalone tool.
- Treat request-busy state as an additional disable condition. Removing it must preserve intrinsic read-only/unavailable states. Test saved-context selects as well as buttons.
- Disable Save as template for copied outside reproduction contexts that the API forbids. A conversion to a general assessment must explicitly establish supported inputs and basis.
- Represent template loading, empty, failure and stale states separately. A failed fetch must not claim there are zero saved templates; provide retry and preserve known results where appropriate.

Acceptance evidence: browser assertions for visible selection versus request, a non-default Walker roundtrip, disabled-state preservation after async completion, outside-draft action availability, and a failing template fetch with an existing isolated template. Expected user errors should be shown inline; there should be no uncaught page errors.

## U6 — simplify production navigation without deleting evidence

Use this concrete organization:

| Destination | Primary content |
|---|---|
| Home | Projects, recent assessments, one New assessment action, reusable templates |
| New assessment | Choose a template or describe a new problem; show only compatible next choices |
| Learn | The 55 guided samples, grouped and searchable |
| Reference / verification | The nine exact source reproductions, clearly identified with their fixed basis |
| Tools | Searchable standalone calculators with explicit integration/applicability status |

Remove the duplicate Home example launches, hard-coded Example 9.5 button and permanent source-example sidebar entries from the production path. Keep accessible links to Learn and Reference. Reduce the assessment's 31-tab exposure to applicable assessment steps plus a deliberate Tools destination. Verify that this change preserves direct links and keyboard navigation.

Promote template reuse through an access-scoped search destination or a prominent separate template chooser. The finder currently defers private templates; do not claim unified search until implemented and tested. The audit did not inspect users' private templates. Inventory actual duplicates through authorized template metadata during implementation, then merge or hide duplicate entry points without deleting user records. Show template ownership, purpose, units and revision/basis so users can choose correctly.

Do not merge source reproductions into superficially similar samples: Example 9.5 and sample-01 have distinct calculation provenance. Preserve legacy IDs, benchmark fixtures, source evidence, deep links, saved calculations and archives. Where labels change, provide a compatibility path instead of rewriting old results.

Acceptance evidence: from desktop and 390px width, reach template reuse or a valid new assessment without navigating the full teaching gallery; find every retained sample/reference/tool through its intended destination; preserve back navigation, dirty-state guards and accessibility labels. Use task completion checks rather than screenshot resemblance alone. Confirm no unauthorized template records enter search results using isolated accounts/fixtures.

## Verification and closure handoff

Use disposable `FFS_DB_PATH` before importing `backend.app`; never run audit fixtures against `data/workbench.sqlite`. Preserve original audit artifacts. The copied audit probes include assertions of current defective behavior; change expected outcomes only in new implementation tests and retain the original reproductions. The evidence README describes original harness paths and recorded execution limitations.

For each package, record: stable revision/manifest and versions, finding IDs, actual changed behavior, source/implementation basis, affected stored-request semantics, commands and results, failures/skips/unrun checks, and any residual limitation. Run focused behavior tests plus repository-required relevant checks; after integration, run the established regression/browser verification workflow with isolated storage and preserve output. The audit's three existing tests passed despite these gaps, so repeating only those tests does not establish closure.

Release criteria:

1. Each P1 has a reproduced correction or explicit enforced containment. Each P2 has a tested fix or a recorded, visible limitation with its affected workflow; no silent “closed by refactor” status.
2. Physical-unit invariance, effective-load binding, route/declaration consistency, atomic transition and visible-value/request equality checks pass for the changed paths.
3. Guide, finder, controls and server share the corrected capability contract; unsupported objective/geometry/load combinations do not remain startable.
4. Historical records, source IDs and benchmarks are preserved. Numerical-version changes and source qualification limits remain explicit.
5. Claude's verification is labelled implementation verification. Supply an immutable revision and package evidence for later independent review; neither review nor passing tests alone establishes engineering acceptance.

Begin with U1 and U2 after the current errata increment is stable. Keep a finding-by-finding closure table linked to this plan so the owner can see which user complaints are resolved without reconstructing the audit history.
