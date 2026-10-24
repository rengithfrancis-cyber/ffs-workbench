# Templates, examples and navigation review

Read-only review of frozen application 0.99.31, revision `e374af9154a0f992927b7959a21456dc32836af6`. Claude's concurrent 0.99.32 edits were not inspected as a completed build. No normal database, private-template records, application server or browser was used by this reviewer. Parent reviewer is independently reproducing selected flows in the browser.

Artifacts beside this note: `probe.cjs` / `probe-results.json` (exact extracted frontend functions, DOM/API effects stubbed), `inventory.py` / `inventory.json` (pure catalog/template inspection). Four transition assertions passed with Node. The Python inventory probe confirmed four backend refusals and one accepted contradictory template payload. Application files were not changed.

## Confirmed defects

### TN-01 — P1: opening a published example retains incompatible route and numerical-option state

Evidence: `web/app.js:236–248`, `:69`, `:93`. `selectExample` resets input/example identity, then calls `clearRouteState`; that function omits `hole`, `arbitrary`, `teeJunction` and `fadCurve`. `requestPayload` continues to submit each of these when present. `activeMethod` prioritizes retained hole/arbitrary routes over the selected example's method.

Reproduction: open a plate-with-hole or arbitrary-stress assessment, then click Example 9.5 (sidebar, Home card, Home “Open an example”, or finder). The example is selected and automatically attempts a run, but the old hole/arbitrary block remains. A previous Method B curve or tee-junction option can likewise leak into a source reproduction. The extracted-function probe confirms all four blocks survive and enter the serialized request; it is not a claim that every contaminated request returns a successful calculation. Parent's browser reproduction confirmed the Example 9.5 title with a KPHSC2 subtitle, then applicability blocked the attempt before `/api/calculate`. The demonstrated browser impact is inconsistent route identity and a blocked example, not a successful wrong numerical result.

Expected: loading an example should produce the same complete request as loading it in a fresh session. Fix the canonical reset path and audit every option in request serialization against reset/load functions. Add transition tests from hole, arbitrary, tee and Method B states to every example family, comparing complete requests and relevant results to fresh sessions. Avoid fixing only the currently reported example.

### TN-02 — P1: a template silently overrides the route edited in the start dialog

Evidence: `web/app.js:2030–2062` renders editable description and solution controls while a template is selected; `:2099–2124` starts the user-selected candidate, then `:2341–2349` replaces the entire calculation and original template route. The success status still names the candidate initially chosen in the dialog. The extracted-function probe selects `plt_surface`, applies it, then ends with `plate=null` and `solutionSelection.chosen=cyl_long_surface` from the saved template.

Reproduction: save a cylinder template (sample-01 provides a convenient full request), start from it, change component to Flat plate, choose the offered plate route, name and start the assessment. Actual calculation returns to the template's cylinder route. Similar mismatches can affect surface, loading and weld choices.

Related persistence weakness: `openTemplateDialog` at `web/app.js:2333–2335` takes the old `solutionSelection.declaration` even when `routeUnchanged()` is false. It clears the route string but not that declaration. `backend/templates.py:53–69,85–96` accepts a template with a plate calculation and cylinder declaration, returning an empty matched route. The Python probe demonstrates this without a database. On future start, the guide can therefore describe one component while the loaded template calculates another.

Expected: the final request, displayed description, selected route and persisted selection basis must agree. Choose a clear contract: either keep a template's route fixed and offer an explicit “change route / detach template” action, or rebase only compatible settings onto the newly selected route. Validate declaration/route/calculation consistency on template save and start, including incomplete templates. Acceptance cases: unchanged reuse, changing component/surface/loading, edited existing assessment saved as template, and an unmatched/obsolete route.

### TN-03 — P1: sample autofill copies US values into SI fields without conversion

Evidence: `web/app.js:2254–2258` initializes units from the sample, but `:2058–2059` permits a sample's units to be changed (only user templates lock this selector). `:2286–2304` reads raw values from the stored sample request and writes them directly into state; there is no unit conversion.

Reproduction: Home → sample-01 → change Units to SI → Start → Geometry → “Fill these values for me”. Probe output: selected units SI, inside radius 60 and depth 0.2. The same physical sample requires 1,524 mm and 5.08 mm. The routine also copies raw load, toughness and residual values. The source-value panel continues to label values with the sample's source units, while assessment fields use the selected units.

Expected: sample reuse must preserve physical quantities. Either lock the teaching sample to its stored units (as templates currently do), or convert the whole sample request, displayed guidance and expected comparison together. Also test switching units after starting a sample and then autofilling another step. Add both US→SI and SI→US tests across geometry, stress, temperature, toughness and route-specific quantities.

### TN-04 — P1: New assessment bypasses the unsaved-draft guard

Evidence: `web/app.js:227–229` supplies the shared `mayLeave` guard, but `:1987–1992` calls it only when `state.pending` is true. A dirty saved draft has `state.draft` and `state.dirty`, not `state.pending`. Sidebar New assessment calls this directly at `:4113`; `startNewAssessment` then clears the old inputs and dirty flag at `:2106–2109`.

Reproduction: open a saved draft, change an input without saving, click sidebar “+ New assessment”, fill/start another assessment. No discard/save prompt is requested; the original unsaved edit disappears. The probe verifies the guard is never invoked even when stubbed to refuse leaving. Existing saved revisions remain intact; this is loss of unsaved edits.

Expected: every transition away from editable work should use the same save/discard/cancel policy. Test new blank start, template and worked-sample starts from a dirty saved draft, with Cancel preserving all edits and Save completing before transition. Avoid double prompts for pending work.

### TN-05 — P2: drafts copied from four outside examples offer a template action guaranteed to fail

Evidence: `web/app.js:1613,1755,2318–2340` offers “Save as template…” for an assessment draft or saved run with context. `basisView` at `:1611` first returns a “Copy these inputs into an assessment” action for a bare published example, so the template action is not present immediately on initial example open. `backend/templates.py:57–58` rejects every outside report reproduction; the API translates that to 422 at `backend/app.py:486–490`. `tests/test_own_workflow.py:62–63` explicitly expects this rejection, so it is an established product restriction missing from the copied-draft UI.

Affected examples: `demethanizer-cd1-2`, `demethanizer-cd2-2`, `demethanizer-ab1-2`, `demethanizer-ab2-2`. Reproduction must first copy one into an assessment draft in a disposable project; then Basis offers the template action. The inventory probe ran `build` for all four and observed the same refusal. The user supplies template name/description/keep choices, only to learn that the action is unsupported. Parent's initial bare-example browser attempt corrected this reviewer's overbroad path assumption; absence of the button on that initial page is not an application failure.

Expected: hide or disable this action before the form opens and explain that this is a bounded source-report reproduction. If conversion to a general outside route is desired, make it a separate explicit workflow with geometry/stress-coordinate review and source-value clearing. Do not silently convert unresolved report stresses into a production template.

### TN-06 — P2: template-loading failures are presented as an empty template library

Evidence: `web/app.js:2313–2315` catches every `/api/templates` failure and assigns `state.templates=[]`; `:2351–2353` then renders “0 saved” plus instructions to create a template. There is no retained list, failure message or retry state. The start dialog also loses its template selector when the array is empty (`:2042`).

Reproduction: load Home when `/api/templates` fails (network, expired session or server error). The product reports no templates, even if saved templates exist. This can encourage users to choose an example or recreate an existing template, matching the reported confusion. This finding is established by direct control-flow inspection, not an executed browser failure injection by this reviewer.

Expected: distinguish loading, genuinely empty, stale/cached and failed states; preserve the last known list where appropriate and provide retry/sign-in guidance. Do not replace a successfully loaded template list with empty on a later failed refresh. Test initial failure and failure after existing templates have been displayed.

## Information architecture and additional action items

### TN-07 — P2 recommendation: consolidate duplicated example/sample entry points

The frozen public catalog has **9 source reproductions**, **55 guided samples in 11 groups**, **4 generic family identifiers**, and a separate user-template library. The review did not inspect private-template records, so it cannot assert which exact firm templates already exist.

The 9 source reproductions are visible in both the sidebar and a Home card, with a separate Home “Open an example” button hard-coded to Example 9.5 (`web/app.js:172–173,1348,1357,1367`). The 55 samples occupy a second Home gallery (`:2247–2258`). Finder results add both categories (`backend/finder.py:305–319`). PTB 9.6/9.7 also have calculator load-example buttons (`web/app.js:616,648`).

Overlapping problems include Example 9.5 ↔ sample-01 (and LBB/life variants sample-02/03), CD1-1 ↔ sample-20 (and depth/through-wall variants sample-21/22), AB1-1 ↔ sample-23, and tool examples 9.6/9.7 ↔ sample-04/05. These are **not byte-identical templates**: source reproductions preserve source coefficients/lookups, while samples use generic families/automatic tables and may change settings. For example, Example 9.5's source expected edge Kr is approximately 0.2963, while sample-01's stored expected value is approximately 0.295902. Simply deleting the example records would break old requests and lose reproducibility.

Recommended product layout: everyday Home shows projects, recent work and one New assessment action with “Blank” / “Your templates”. Put guided samples in one optional Learn area; put exact published/source reproductions under Reference/verification. Remove the duplicate Home/sidebar example listings and one-click automatic example calculation from the production workspace. Preserve stable example/sample IDs, old saved runs, benchmark fixtures and deep links; offer a deliberate “Use as a new assessment” conversion where valid. Label each case as source reproduction, teaching example or reusable template, and show why its assumptions differ.

Acceptance: production Home has one route to each reusable template; a learning/reference area can still find all 9 reproductions and 55 samples; all old saved requests render/re-run under their original semantics; no sample is represented as engineering-qualified merely because its calculation matches a fixture.

### TN-08 — P2 recommendation: finder should expose reusable templates separately from teaching cases

`backend/finder.py:357` declares `private_templates='deferred'`; the frontend says so only in the small finder footer (`web/app.js:1898`). Search returns published examples and worked samples while excluding the user's actual templates. This is intentional incomplete functionality, not a proven search-index defect. It makes the normal “find the right assessment” path less useful for repeat work and increases the chance that users select a benchmark instead of their established template.

Add an explicit Templates result/tab or direct template search scoped to the user's firm/access rights, with revision and reuse conditions visible. Keep engineering route results distinct from template records and reference examples. If template indexing stays deferred, the finder should prominently offer “Search your templates” / “Open your templates” rather than leaving them out without an obvious route.

### TN-09 — P2: sample context can remain after changing its route

Code-confirmed state path, not browser-executed here: `startSample` sets `state.start.sample`; the description/route and start-from-template handlers (`web/app.js:2051,2060`) never clear that sample when changing to an unrelated route. `startNewAssessment` preserves it at `:2114`. The old sample panel and fill buttons therefore remain attached to the new route and compare it with the old sample's expected results. Treat this with TN-02/TN-03: detach a sample when its defining context changes, or make the sample setup immutable and offer an explicit editable copy.

## Delivery sequence

1. Fix context integrity first: canonical reset/load contract, template route consistency, sample-unit handling and unsaved-draft protection. These need focused transition tests, not just form snapshots.
2. Remove guaranteed-invalid actions, preserve template-fetch errors, and detach stale sample guidance.
3. Consolidate navigation into production, reuse, learning and reference destinations; keep backwards-compatible internal identifiers and stored records.
4. Add cross-entry parity tests: the same declared flaw and template must result in the same method, units, applicability basis and complete request whether started from Home, sidebar, finder, a sample or a template. Include edits and failed asynchronous loads, not just happy paths.

No code applicability judgment is inferred merely from a UI label. The dedicated applicability reviewer should adjudicate source/domain mappings; these findings concern concrete state/choice inconsistencies and navigation that exposes unsupported actions.
