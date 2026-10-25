# Independent closure review — 0.99.41–0.99.44

Reviewed 25 October 2026. **Three actionable P2 findings remain: R-67–R-69.** The previously demonstrated numerical false passes are repaired. The original R-50–R-66 counterexamples are addressed; R-60's broader template workflow remains partially closed because a valid defaulted route can still break the editor. The ten-item 0.99.44 repair list is substantially implemented, but its malformed-template repair is incomplete.

Claude remains the implementation owner. This is Codex's independent review of immutable `cce96d5` (application 0.99.44, engine 0.68.1), including `daf7d3e`, `b3ae7d5` and `22b4419`. `b2f817b` records the release hash in the review request. No implementation, existing engineering record, production database, deployment package or AWS resource was changed. Only review notes and disposable verification artifacts were written.

The interrupted 0.99.41/.42 investigation was resumed, its preserved fixtures were replayed against the new release, and the .43/.44 changes were inspected. Earlier findings that .43 fixed are not presented below as current defects. Evidence is in [the review evidence directory](evidence/codex-review-09941-09944-20261025/README.md).

## R-67 — P2: a correctly declared defaulted template crashes the Method screen

**Locations:** `backend/ffs/solution_guide.py:455–460`, `backend/templates.py:87–89`, `web/app.js:3243–3248` and `web/app.js:3600`.

An empty `circumferential: {}` is a valid model block: it defaults to an inside, semi-elliptical circumferential crack under pressure. The repaired matcher recognizes those defaults. However, the template retains the empty block, and the editor does not materialize the same defaults before using it.

**Reproduction:** Post [correct-empty-circ-template.json](evidence/codex-review-09941-09944-20261025/correct-empty-circ-template.json) to `/api/templates`. It declares a circumferential surface crack correctly and uses `pressure_reference: "automatic"`. Creation returns **201**, and reading the template returns `route_check.consistent: true`, route `cyl_circ_surface`. The calculation itself validates and runs as **KCSCCE1**. Start the template from Home, then open **Method & coefficients**. The browser throws:

```text
TypeError: Cannot read properties of undefined (reading 'toUpperCase')
at methodView (app.js:3600:983)
```

That expression reads `state.circumferential.surface.toUpperCase()`. The Method screen fails to render because the stored block still lacks `surface`. This is distinct from the old wrongly declared longitudinal template, which is now correctly refused.

**Expected / action:** use the same structural defaults for matching, template application and rendering. Normalize optional route fields without filling unknown numerical inputs, and make old defaulted templates load safely without rewriting their stored revisions. Add an end-to-end test that saves this correctly declared template, starts it, opens every assessment step and runs it. Retain rejection of contradictory declarations and multiple route blocks.

**Evidence:** [accepted API record](evidence/codex-review-09941-09944-20261025/correct-empty-circ-api.json), [valid engine result](evidence/codex-review-09941-09944-20261025/defaulted-block-engine.json), [browser evidence and stack](evidence/codex-review-09941-09944-20261025/browser-evidence.json). The independent browser probe explicitly expects the defect; its passing assertion is evidence that the crash exists.

## R-68 — P2: malformed template validation still leaks HTTP 500 and stores invalid block types

**Locations:** `backend/templates.py:55–59`, `backend/templates.py:69–72`, `backend/templates.py:88`, `backend/templates.py:99–102`; handler `backend/app.py:532–537`.

The new route-block checks correctly refuse `tee_junction: "x"`, `plate: 5` and multiple route blocks. They do not cover the rest of the partial calculation. Some failures happen before the new exception boundary, others after it:

| Calculation fragment | Current outcome |
|---|---|
| `{"example_id": []}` | HTTP 500; unhashable list used for membership in `ROUTES` |
| `{"example_id": "sample-9-5", "coefficients": 5}` | HTTP 500; `to_family` calls `.get()` on an integer |
| Valid route/declaration with `inputs: 5` | HTTP 500; `clear_unkept` calls `.get()` on an integer |
| Valid sample-21 route/declaration with `inputs: []`, `coefficients: 5` or `fad: 5` | HTTP 201; malformed blocks are persisted |

These outcomes were exercised through the real endpoint with disposable storage, both with an explicit declaration and with a prior declaration. They are not hypothetical exception paths. This is the remaining part of 0.99.44 finding **#3**; the specific malformed route-block fixtures are fixed.

**Expected / action:** validate the structure of a partial calculation before family conversion, route derivation and clearing. Require the correct types for method IDs and nested option/input blocks while allowing intentionally blank numerical values. Return a useful 422 for invalid structures. Reconciliation of existing malformed templates should return an unusable-template reason rather than failing the library request. Avoid substituting full calculation validation, which would incorrectly reject legitimate incomplete templates.

**Evidence:** [HTTP matrix and full requests](evidence/codex-review-09941-09944-20261025/independent-probe.json), [minimal exception reproductions](evidence/codex-review-09941-09944-20261025/malformed-exceptions.json).

## R-69 — P2: the final release fails its validation-record freshness check

**Locations:** `docs/ANNEX9A_VALIDATION_RECORDS.md:65`, `scripts/build_validation_records.py:31`, `tests/test_validation_records.py:18–21`.

The complete independent Python run against an untouched archive of `cce96d5` ran **1,172 tests: 1,163 passed, 8 skipped, 1 failed**. The failure is `test_records_are_current_and_cover_every_package`. The committed validation record omits `docs/evidence/review-repair-09944.json`; the generator includes it because that file exists in the final commit. [The generated-versus-committed diff](evidence/codex-review-09941-09944-20261025/validation-records.diff) isolates the discrepancy to the manifest list.

All 966 hashes listed in the .44 manifest match the committed files. The author's archived checks are green. Those facts are compatible with this failure: adding the final manifest after the check changes the set of filenames consumed by the generator. The historical test logs should be preserved, but they do not establish that the final committed artifact passes this test.

**Expected / action:** generate the validation record against the final manifest inventory and make the release sequence verify the exact artifact being committed. Resolve the manifest-generation ordering without weakening the freshness test. Re-run the freshness test and appropriate final checks after the artifact set is stable, and record the checked revision. No calculation change or saved-record recalculation is needed.

**Evidence:** [independent full Python log](evidence/codex-review-09941-09944-20261025/python-full.log), [source/log audit](evidence/codex-review-09941-09944-20261025/manifest-audit.json).

## Closure of R-50–R-66

“Closed” below means the reported defect is repaired on this baseline within the checked scope. It does not establish engineering acceptance or complete ASME applicability.

| Finding | Independent disposition |
|---|---|
| R-50: crack-front search | Original missed near-surface failure is found. The .42 endpoint-tie false pass is also fixed: the .25° fixture now reports interior Kr **0.9962520337 > limit 0.9962517846**, outside the envelope. The maximum is no longer lowered to the endpoint. |
| R-51: manual coefficient front | Closed. Equivalent manual and table rows receive the front search. Endpoint-bound manual ξ does not silently serve interior points; the front is incomplete when it needs interior interaction values. |
| R-52: governing-point consumers | Closed for the supplied cases and inspected consumers. Load-case ranking, comparisons, studies, reports, growth records and plotting use the shared assessed-points helper. Tie fixture agrees between result status and consumer maximum. |
| R-53: flaw-form eligibility | Closed for the omission. Embedded flaws are not eligible; corners remain explicitly review-required. This does not resolve the PE's corner interpretation. |
| R-54: inventory | Closed for the misleading closure claim and the later omissions. Four longitudinal rows remain partial; 44 other curved-front solution rows disclose their limited point coverage, including hole, nozzle and bar/bolt rows. P3/P4 work remains open. |
| R-55: near-endpoint integration | Closed for both supplied failures. The valid 89.999999° case now gives **K/reference = 1.0000000000000004**; uniform/linear identities agree to rounding. The .43/.44 changes and breakpoint invariance were checked. |
| R-56: growth-law units | Closed. Replayed 295 independent rate/branch cases across 13 laws. Custom-law physical-rate disagreement is at most about **1.01e-10**; B31 table rounding is about **1.33e-5**. Old remaining-life counterexample has SI/US life ratio **1.0000000000000002**. |
| R-57: sphere component equations | Closed. Unsupported sphere cylinder-component combination is refused; cylinder positive controls remain supported. |
| R-58: malformed load-case stress | Closed. Malformed input remains visible and blocks execution/save. |
| R-59: residual orientation | Original circumferential failure repaired. The later hole/crack-face false pass is now refused, while its full-thickness positive case remains outside the envelope. Whole-wall repair-profile guard is present. |
| R-60: templates | **Partial.** Contradictions, empty-block route identity, edited declarations and legacy alternative-route selection are repaired. R-67/R-68 remain. |
| R-61: full-extent tee | Closed. Finite methods are refused for the full-extent declarations. |
| R-62: capped temperature cases | Closed. A semantic temperature dependency remains available when the base toughness is capped. |
| R-63: tee directions | Closed. Both accepted directions are offered. |
| R-64: reference reset | Closed. Published interaction settings survive transitions from other routes. |
| R-65: live cut-off | Closed for the reported behavior and delayed-response cases. Typing updates Eq. 9.23 immediately; late guide responses preserve the external cut-off and the internal reason-field focus/caret. The cause of the earlier unpreserved flaky run is not established. |
| R-66: sample detachment | Closed for route changes and inspected reset paths. `detachSample()` clears both the sample and its route key; opening another draft/run clears guidance. |

## The ten 0.99.44 items

| Item | Disposition |
|---|---|
| #1 repair-weld guard | Closed for the reported route/fit mismatch. By-weld guard and menu agree; surface-route positive control retained. |
| #2 derived declaration | Closed for guessed loading/orientation. All 55 sample routes retain their declared loading/orientation with the prior supplied; sample 22 is no longer assigned pressure. |
| #3 malformed calculation | **Partial — R-68.** Tested malformed route blocks now get 422; other malformed structures still escape. |
| #4 multiple route blocks | Closed for multiple/placeholder combinations. The separate single-block defaults defect is R-67. |
| #5 second-piece mapping | Closed for the reported rounding discrepancy and invariance cases. The “rounding only” characterization applies to the .43 mapping issue, not to the earlier .42 2% error, which .43 repaired. |
| #6 discarded-step warnings | Closed for the identified warning leakage. Warnings are local to each evaluation and retained for recorded states/accepted predictors; the B31.12 range warning remains recorded. |
| #7 duplicate route match | Closed. `build` reuses the derived declaration's route/title. |
| #8 through-wall rule | Closed for the duplicate rule and sample agreement. A full-wall consumer must still be checked against its own profile domain; other existing guards remain necessary. |
| #9 sample reset copies | Closed. Reset helper clears both fields at the inspected call sites. |
| #10 guide-card focus | Closed. Delayed-response browser test preserves reason text, focus and caret. |

## Action plan for Claude

1. **Repair template normalization and validation together (R-67/R-68).** Establish one partial-calculation structure boundary, preserve blank magnitudes, populate structural defaults consistently and handle legacy templates on read/application without modifying stored revisions. Cover declared and derived templates, all route blocks, malformed block types and valid empty/defaulted blocks. Keep the 55-sample route/declaration check and the existing contradictory/multiple-block refusals.
2. **Complete release evidence (R-69).** Stabilize the final artifact inventory before validating the generated record, then freeze evidence against that exact release state. Preserve prior logs and identify the new checked revision.
3. **Run focused closure checks, then the release suite.** Required demonstrations are: the R-67 template opens and runs; R-68 payloads return 422 and create no library revision; legacy invalid records do not break listing; the freshness test passes on a clean archive; the 18 repair browser tests and numerical counterexamples remain passing. The independent defect probe currently expects the crash and must be inverted for a fix test.

No further implementation split is needed. These actions belong to Claude under the existing ownership transfer.

## Engineering decisions and remaining scope

- **Manual ξ:** keep the explicit incomplete-front behavior unless an independently recorded hybrid policy is approved. Endpoint bindings do not provide interior values. An optional Table 9.3 fallback should be an explicit user choice with provenance, not a silent substitution.
- **Corner Level 2 eligibility:** retain the review-required state until the PE resolves the supplied 9.2.2(e)(1)(iv) wording. This review supports the conservative software treatment, not a code interpretation accepting corners.
- **Endpoint tie:** keep the .43 withdrawal. A display label may use an endpoint convention, but it must not discard a larger computed Kr or change the FAD verdict.
- **Ambiguous template declarations:** refusing an API request that supplies neither a declaration nor sufficient prior loading/orientation is reasonable. A supported route does not establish the engineer's actual loading statement. The app's existing declared-route save works; a copied inside reference with a unique derived route also saved successfully in the independent browser check.
- **Search/domain limits:** the expanded search and regressions establish repair of the demonstrated misses, not a proof of global convergence for every allowable coefficient/profile combination. Saved a/c > 1 and long-crack support, other curved-front searches, deferred private-template finder search and PE confirmation of engineering decisions remain outside this closure.

## Verification and limits

- Frozen `cce96d5` archive, separate temporary databases; production storage was not imported or used.
- **Python:** 1,172 run; 1,163 passed, 8 skipped, **1 freshness failure (R-69)**. PDF tests passed with the required renderer permissions.
- **JavaScript:** 69 passed. **API contract check:** passed.
- **Repair browser tests:** 18/18 passed across .41–.44. **Independent browser checks:** one successful reference-template save and one confirmed defaulted-template crash, with the latter explicitly asserted as a defect.
- Independent endpoint, integration, template HTTP, 55-sample declaration and 295-case growth-unit probes preserved. The copied-reference refusal hypothesis was disproved and is not a finding.
- Source hashes match all manifest-listed files: .41 **938**, .42 **942**, .43 **961**, .44 **966**. Author final browser reports show 211/219/224/226 expected successes respectively. Those are audited author evidence, not additional independent full-browser runs.
- PostgreSQL was not independently rerun in this resumed review. Its author logs were audited. The entire 226-case browser suite was not independently rerun; the changed repair paths and additional reproductions were.
- The deployment archive and database-upgrade rehearsal were not independently reviewed here. This review does not authorize or perform deployment and does not constitute PE acceptance.
