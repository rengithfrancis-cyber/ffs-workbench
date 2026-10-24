# U4/U5/U6 independent closure review

Frozen baseline: `d65bd9e` (application 0.99.40). Read root and frozen `AGENTS.md`, `docs/UI_REMEDIATION_STATUS.md`, original 0.99.31 UI report/evidence, U4/U5 and U6 increment notes and authored tests. The review request `docs/CODEX_REVIEW_REQUEST_09933_09940.md` was read from the live root documentation-only commit `ed798b2`; no live implementation was reviewed.

This is independent software review of Claude's implementation, not engineering/source qualification. No implementation edits or production database access. Pure probes and notes reside here. Parent owns browser/server execution; the prepared `browser-cases.spec.cjs` was **not run by this subagent**. Its tests deliberately assert observed defects, so a pass corroborates a finding rather than a fixed behavior.

## Closure ledger

| ID | Verdict | Evidence and limits |
|---|---|---|
| UI-007 | **Partially resolved** | Changed description/route now calls `detachStartSource` (`web/app.js:2096–2101,2138,2146`), preventing normal template overwrite. Complete contradictory templates are refused. An incomplete contradictory template bypasses validation and still overwrites the chosen route: finding TR-1. |
| UI-008 | **Original missing-block reset fixed; follow-up needed** | Exact reset probe clears hole, arbitrary, tee, Method B, growth, relevance and input checks (`app.js:258–264`). Newly route-aware FAD default is selected before the old route is cleared, making published reproduction settings depend on prior navigation: TR-2. |
| UI-009 | **Closed for reported path** | `openStartDialog` now invokes `mayLeave` for dirty saved drafts (`app.js:2063–2069`). Exact-function probe: confirmation invoked once, denial leaves no new start state/dialog. Parent handles end-to-end Cancel/edit preservation. |
| UI-015 | **Closed for reported generic-FAD mismatch** | `defaultFad` returns Table 9.3 for generic assessments (`app.js:3171–3175`); `methodView` normalizes a hidden unavailable published mode (`:3525–3528`). Exact generic disable/re-enable default corroborated. TR-2 is a distinct default-order regression during example loading. |
| UI-016 | **Closed for reported hidden Annex 9I block** | Unsupported route with stored Annex 9I renders conflict and removal (`app.js:2961–2976`). Exact-function probe confirms visible conflict and removal clears state. |
| UI-017 | **Closed by source inspection** | Preset action is conditional on the actual nine `PROPERTY_PRESET_IDS` (`app.js:3064`; `web/property-options.mjs:64–65`) and its binding is conditional (`app.js:3109`). Generic IDs absent from list. Parent owns browser no-button evidence. |
| UI-018 | **Partially resolved** | `eq923Block` correctly catches non-unit entered cutoff, non-unit named cutoff, redundancy and Method B at render (`app.js:3162–3168`). Numeric cutoff editing does not update the option/conflict; TR-3. |
| UI-019 | **Closed for reported entry/serialization/restore** | Field shown for Walker (`app.js:4433`), sent (`:4408`), numeric edit bound (`:4471`), restored (`:4485`). Exact functions roundtrip m=.5 as .5. Author browser test checks different lives; root owns its execution. |
| UI-022 | **Closed by source inspection for all four IDs** | `basisView` uses `outsideReproduction` to replace Save template with reason (`app.js:1682`); predicate `:73` covers non-generic outside sources. Existing backend restriction unchanged. Bare published examples still first require Copy into assessment. |
| UI-023 | **Closed for reported empty/failure/stale behavior** | `loadTemplates` retains known list on failure and tracks error separately (`app.js:2434–2437`); card distinguishes loading, saved, not loaded, known/not refreshed and retry (`:2473–2484`). Exact failure injection with one known SI template retains it and renders `1 known · not refreshed`; no `0 saved`. |
| UI-024 | **Original start-dialog path fixed; broader transition acceptance incomplete** | Source detachment covers description, route and start-from controls (`app.js:2138,2145–2146`), unit change also detaches (`:1242`). Changing the active route after Start still retains the original sample guide/autofill: TR-4. |
| IA-01 | **Source review supports closure of requested navigation change** | Home no longer renders samples/examples; dedicated Learn/Reference/Tools destinations, filtering, hashes and Home back paths (`app.js:174–179,1400–1442,2333–2371,4269,4388`). Stable IDs remain. Parent owns visual and actual-history checks; no numerical correctness claim follows from relocation. |
| IA-02 | **Closed within allowed alternative** | Prominent Home template card (`app.js:1423`), route/units/revision/author metadata (`:2478–2479`) and launch chooser satisfy the plan's prominent chooser alternative. Private-template finder search remains explicitly deferred and was not claimed implemented. |

## TR-1 — P1 — incomplete templates bypass declaration/route consistency and overwrite the shown route

**Confirmed by pure backend and exact-function transition execution.** `backend/templates.py:92–112` uses full `CalculationRequest` validation before extracting the route. Any missing numeric input causes `matching_route` to return empty; `build` only rejects a mismatch if `calculation_routable` succeeds (`:62–68`). Structural route facts are therefore unchecked exactly when templates are saved with incomplete inputs.

Concrete request: cylinder/longitudinal/finite/inside/pressure declaration, `new-pressure` family, an actual `plate` semi-elliptical membrane/bending block, and `inputs.thickness=null`. `templates.build` accepts it with `route=''`. Setting only thickness to 1 makes the same contradiction fail with “The declared flaw does not describe the route this calculation follows.” Exact request is `incomplete-template-request.json`.

On Start, the dialog derives and displays the cylinder candidate from its declaration. `startNewAssessment` applies that candidate, then unconditionally calls `applyTemplate` (`web/app.js:2201–2210`); `applyTemplate` restores the plate block and clears selection through `loadOptions`, while retaining a cylinder route title (`:2464–2472,3176–3183`). Exact-function probe finishes with `actualPlate != null`, `routeTitle='Longitudinal cylinder, semi-elliptical surface crack'`, and `solutionSelection=null`. The template can thus replace the chosen geometry without the new selection validator protecting the eventual run.

User path producing this class of template: start/save a cylinder assessment, change its geometry to plate, leave/clear a required numeric input, then Save as template. `openTemplateDialog` still obtains the declaration from the old `solutionSelection` even when `routeUnchanged()` is false (`app.js:2455–2457`). The prepared browser case seeds the exact accepted API request into an isolated template library and checks that cylinder selection opens plate; it does not assert that the full UI creation path was browser-run.

Fix: validate normalized structural route facts independently of numerical completeness; reject contradictory declarations and explicitly repair stale selection at template-save time. When an old template has no validated route, reconcile it before Start rather than applying an unchecked calculation after the chosen route.

Acceptance: complete and numerically incomplete contradictory requests both refuse; incomplete matching templates still work; UI route edit → clear required field → save template cannot preserve the old declaration; chosen route, active geometry, header and serialized selection agree after Start. Preserve immutable template revisions.

## TR-2 — P2 — reference reproduction FAD default depends on the previous route

**Confirmed by exact-function execution and pure numerical comparison.** `selectExample` sets the new example then invokes `clearRouteState` (`web/app.js:250–253`). The reset calls `defaultFad` at `:259` before clearing old plate/circumferential/etc state on that line and old hole/arbitrary state at `:263`. Since `publishedXiAvailable` checks those blocks (`:3171`), a previously active alternative route makes the new source reproduction use `table_9_3`. Opening the same example again from the now-cleared context uses `published_example`.

Repro: open Example 9.5, change component to hole, go Reference, reopen Example 9.5. The hole object is correctly gone, but submitted FAD uses automatic table interpolation instead of the source's rounded lookup. With all Example 9.5 inputs unchanged, base Kr changes from .8893887087279022 to .8893886035488391. `reference-fad-all.json` records all nine source reproductions: seven differ at rounding scale, two zero-residual AB cases agree; no FAD status flips in these cases. The defect is nondeterministic reference reproduction/basis, not a demonstrated materially unsafe engineering decision. It conflicts with the new Reference promise of fixed source coefficients and rounded interaction values (`:2350`).

Fix: clear every route discriminator before deriving the new context's defaults, or construct defaults solely from the destination example. Acceptance: entering every source reproduction from hole, arbitrary, plate, sphere, ring, circumferential and same-example states yields identical request settings and numerical results.

## TR-3 — P2 — editing the numeric cutoff leaves invalid Eq. 9.23 available until another render

**Confirmed static/event-handler defect; prepared browser case checks actual selection and 422.** Eq. 9.23's disabled flag and conflict text are evaluated only in `methodView` (`web/app.js:3532`). `#lr-max`'s input handler updates the cutoff and calls only `invalidate` (`:3824`), which does not render this selector (`:1208–1221`). Selecting the now-invalid option also only invalidates (`:3825`).

Repro: open Example 9.5 → Method & coefficients → leave cut-off basis Entered → type .9 in Entered Lr cut-off → select Eq. 9.23 without changing tabs. It remains enabled; no repair message is inserted. The request is invalid under the existing server rule. The authored test changes the *basis selector*, which calls render (`:3827`), and therefore misses the numeric-edit path.

Fix: update the dependent option/repair state in place on cutoff edits (preserving focus), and enforce the dependency in the curve change handler. Acceptance: edit entered cutoff 1→.9→1 and verify options/conflict immediately; also cover selecting 9.23 then lowering cutoff, redundancy changes, flow-stress cutoff inputs and Method B.

## TR-4 — P2 — an active sample keeps its old instructions after a route change

**Confirmed by exact component-change event handler; browser visual case prepared.** Detachment only runs in the start dialog and unit selector. The active component selector (`web/app.js:3564–3659`) changes the route but never clears `state.sample`; `samplePanel` only checks sample existence and workspace mode (`:2383–2385`), and `fillSampleStep` checks units but not route (`:2404–2425`).

Repro: Learn → sample-01 (Example 9.5 cylinder) → Start → Method & coefficients → Component=Flat plate → Assessment. Exact-handler probe leaves `sample='sample-01'` alongside the active plate block; the original cylinder guide/autofill remains eligible and the result-comparison code can compare it to the unrelated cylinder target. The original start-dialog repro is fixed; this is the same incomplete transition invariant at the active editor boundary.

Fix: detach source guidance on defining route changes throughout the editor, or use a source-route fingerprint before displaying/filling/comparing the sample. Acceptance: change active component, crack shape/orientation/loading or selected guide candidate after Start and verify the old guide cannot fill values or compare results; keep non-defining edits available for learning.

## Verification and limits

- `probe.py` and `probe.cjs` executed successfully; artifacts `probe-python.json` and `probe-node.json` record exact values/state. Node uses extracted frozen functions with DOM/API stubs, not browser emulation. The Eq. 9.23 option remains a static DOM model pending the parent's actual browser case.
- All nine source-mode numerical comparisons executed in pure engine imports; results in `reference-fad-all.json`.
- Authored `tests/test_transitions_09939.py`: **4/4 passed**, using `/usr/local/bin/python3 -B -m unittest discover -s tests -p test_transitions_09939.py -v` with `FFS_DB_PATH` set to this evidence folder before imports. The incomplete contradiction is outside those four assertions.
- Browser cases are prepared, not executed by this agent. Parent should incorporate its own run outcomes rather than attributing author evidence or prepared cases to independent browser execution.
- No new source-equation correctness or issued-edition applicability assertion was made. Reviewed defects concern route identity, UI/state consistency and source reproduction determinism.
