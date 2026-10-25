# Independent closure review: R-60, R-64, R-65, R-66

Frozen implementation `b3ae7d5` (0.99.42), at `../snapshot`. Read frozen AGENTS, the repair status/increment and original review evidence; read the current-root documentation-only review request (`ca9ee00`). No implementation changes, production DB access or browser/server launch by this agent. The six authored Python template tests ran with `FFS_DB_PATH` set to this artifact directory before imports. Parent owns browser execution and final R-67+ numbering.

## Closure verdicts

| Finding | Independent verdict | Evidence |
|---|---|---|
| R-60 | **Partial** | Original contradictory plate request is refused whether thickness is null or 1. All **55/55** sample-derived templates build and reconcile consistently; the check does not mutate their documents. But structural extraction disagrees with model defaults for empty blocks, valid legacy alternative routes are not used by the start dialog, and edited-route template saves derive an invalid loading. See T42-1–3. |
| R-64 | **Closed for reported behavior** | `clearRouteState` now derives the FAD after clearing every route discriminator (`web/app.js:258–265`). Exact-function sweep from hole, arbitrary, plate, sphere, ring, circumferential, bar, fillet, nozzle and embedded contexts always gives `published_example` for Example 9.5. No retained-block/default regression found. |
| R-65 | **Original option-state defect fixed; async focus concern separately reproduced by proposed browser case** | `syncEq923` (`app.js:3199–3208`) changes the disabled option and conflict in place; numeric/curve handlers invoke it (`:3873–3874`). Author test covers .9→1→Eq9.23→.95 and repair, but waits for network idle first. The independent case holds the guide response to test the full-render race described in T42-4; parent must supply the browser outcome. |
| R-66 | **Closed for original active geometry-change repro** | Started samples record a route key (`app.js:2214,2219`), panel/render and fill paths reject a changed key (`:2400–2405,2428`), sample fills rebaseline it (`:2447`). Exact functions detach cylinder guidance after changing to plate. A separate same-route cross-draft context leak remains an exact-function concern, C1 below. |

## T42-1 — P2 — empty circumferential block bypasses the structural route check

**Confirmed pure-model/template evidence; browser case prepared.** `entered_route_of` uses `if block` and `if circ` (`backend/ffs/solution_guide.py:437–445`), whereas the validated route checks whether an optional block is **not None** (`:397–410`). An empty dict is a supplied block. `CircumferentialOptions` supplies defaults for all its fields (`backend/ffs/models.py:1597–1617`), so `circumferential:{}` is valid and means a circumferential semi-elliptical pressure crack.

Repro request is `empty-circ-template.json`: a longitudinal finite inside-cylinder declaration and a complete calculation with `circumferential:{}`. `templates.build` accepts it as `cyl_long_surface`; `route_check` returns `consistent=true`. Running full model validation and `route_of` on that same calculation gives orientation **circumferential**. The frontend also treats `{}` as present in `loadOptions` (`web/app.js:3229–3233`), so a start dialog displaying longitudinal opens with circumferential state. The prepared browser test checks the actual form orientation.

This is a route-identity/validation failure. Do not claim the current new-template calculation silently passes: its recorded longitudinal selection can be refused later by `selection_record`, and the fixture's sample-derived pressure-reference setting also has a downstream incompatibility. The template is nevertheless accepted and labelled consistent under a contradictory route; earlier blank-route records need the same reconciliation.

Fix/acceptance: distinguish missing/null blocks from present empty dictionaries, and use the model's structural defaults consistently without requiring numerical completeness. Assert `entered_route_of(calc) == route_of(validated_calc)` for every model-valid request, including all default-empty optional blocks. Reject contradictory declarations at template creation and flag equivalent legacy records on read; keep matching incomplete templates usable.

## T42-2 — P2 — saving an edited plate re-derives unsupported pressure loading

**Confirmed exact save-handler serialization and pure backend refusal.** The new save fallback invokes `defaultDeclaration()` after the active route changes (`web/app.js:2480–2482`). That helper does not derive ordinary route-specific loading: its last line returns pressure unless arbitrary-stress or the plain KCSCLE2 family (`:2739–2745`).

Repro: start and save a longitudinal cylinder draft; in Method & coefficients change Component to Flat plate; save it as a template. The active plate uses `membrane_bending`, while the submitted declaration is `component=plate, loading=pressure`. The strict template matcher refuses it (“The declared flaw does not describe the route…”). `edited-plate-template.json` is captured from the exact save handler; `probe-python.json.edited_plate_save` shows that changing **only** declaration loading to membrane/bending succeeds as `plt_surface`.

This fallback also has static omissions for ring orientation/extent, circumferential through-wall crack type and hole sc2 corner crack. Those are additional cases to test, not independently browser-proven examples in this review.

Fix/acceptance: derive a declaration compatible with the actual structural route, including loading, crack form, extent, attachment and orientation, or ask for explicit reconciliation before Save. Test a saved cylinder edited to plate, hole, ring and circumferential through-wall; a valid edited calculation must be saveable with a truthful declaration. Do not loosen the backend guard to accept an invented pressure declaration.

## T42-3 — P2 — a valid legacy template's reconciled alternative route is ignored by Start

**Confirmed guide/catalog and exact start-dialog state tests; browser case prepared with an injected historical response.** Legacy templates created incomplete before .42 may have stored `route=''` while their structural calculation is valid. `route_check` now identifies the correct route, but `openStartDialog` initializes `chosen` from `t.route` alone (`web/app.js:2072–2073`), as does the Start-from selector (`:2152`). `fetchStartGuide` falls back to the first candidate (`:2097`). `templateConflict` then refuses the mismatch (`:2192–2201`). Manually choosing the reconciled route calls `detachStartSource`, losing template methods/kept values (`:2153`).

Concrete case: a stored two-toe ring template with `route=''` has `route_check.route='ring_both', consistent=true`. The enabled Home card opens with `ring_one`; Start refuses “not the chosen route.” Selecting `ring_both` detaches the template. The 55-sample sweep finds the same condition for sample-31 (hole_kphtc2), sample-46 (bar_semi_circular), and sample-48 (plt_surface_arbitrary). `legacy-alternative-template.json` is the historical shape used by the browser test; it is served through an intercepted isolated GET, not written to user storage.

Fix/acceptance: use the consistent reconciled route as the effective route for selection, title and selection record, while retaining the original immutable stored revision unchanged. Valid legacy blank-route templates for first and alternative candidates must start with their kept values; genuine contradictions stay disabled. Merely disabling all blank-route templates would discard supported legacy reuse.

## T42-4 — P2 candidate pending parent browser result — late guide response replaces the active input

**Source-confirmed full rerender, deterministic browser case prepared.** Opening Method starts `fetchSolutionGuide` asynchronously (`web/app.js:2755–2757`). When it completes it unconditionally calls `render()` while that tab is active (`:2747–2753`), and render replaces all of `#view` (`:1179`). A user can already type into the cutoff while the guide request is in flight; replacement removes the focused input. The focused-field promise of R-65 is therefore broader than `syncEq923` alone can guarantee.

Browser case: hold only the `/api/solution-guide` response; open Method; type .9 and verify the cutoff is focused and Eq9.23 disabled; release the response; inspect focus and retained value. The prepared test expects focus loss with .9 retained. It does **not** assert that a completed value is lost or that a calculation returns a wrong value. If browser-confirmed, fix by updating the guide region in place or preserving focus/selection and in-progress input across the asynchronous refresh. Test without a network-idle prerequisite.

This async behavior predates the new syncEq923 helper. It must not be described as a newly introduced equation error or as the proven cause of the user's earlier unexplained author test failure.

## C1 — additional exact-function concern: sample guide crosses into another draft with the same route

`applyDraft` resets many context fields but not `sample` or `sampleRouteKey` (`web/app.js:1624–1629`). The new guard checks route equivalence, not assessment identity (`:2400–2405`). Exact-function probe starts with sample-01 guidance, applies an unrelated draft using the same route, and still renders the sample panel. This is distinct from R-66's now-fixed component-change path. A proposed user path is Learn sample-01 → Home/discard confirmation → open an existing same-route draft. No browser case was added to the priority set; retain this as an explicitly limited concern unless parent confirms the full navigation path. Acceptance would clear sample teaching context when a different draft/run is loaded, even if its method matches.

## Evidence and author-failure audit

- `probe.py` / `probe-python.json`: original contradiction pair; 55/55 matched sample templates; read reconciliation does not mutate them; four valid alternative-route legacy examples; empty-object/model divergence; edited-plate refusal vs corrected declaration.
- `probe.cjs` / `probe-node.json`: ten route→reference default checks; exact edited-template save payload; legacy candidate conflict and detachment; original R66 detachment and same-route cross-draft concern. DOM/API dependencies are stubbed; this is not browser emulation.
- Six authored tests independently passed: `test_route_repair_09941.TemplateRouteFactTests` plus `test_transitions_09939` under isolated FFS_DB_PATH.
- `browser-cases.spec.cjs` passed `node --check`; only parent may run it. It contains explicit defect assertions, so passing tests corroborate issues rather than proving closure.
- Bounded inspection of `.work/verification/review-repair-09942/` found only the final `browser-run.log` and `browser-results.json`, not an initial failed-run artifact. Final result is 219 expected, 0 unexpected, 0 flaky; R65 has one passing 1852ms result, 2026-10-25 00:38:40Z, empty errors. Its current source includes `waitForLoadState('networkidle')` before editing. The unpreserved failure's cause remains unknown; the independent held-response test is separate evidence.

This review makes no engineering acceptance or source-equation qualification claim.
