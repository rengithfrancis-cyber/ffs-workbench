# Initial build validation

**Current 0.15.0 / engine 0.9.0 validation:** 234 Python tests, 56 JavaScript tests and nine frontend/API contract checks pass. Syntax checks cover 58 files; 69 browser scenarios collect but have not run. The new full-pressure expression agrees with an independent 50-digit endpoint weight-function integral across four geometries. A separate high-precision calculation confirms the paired reference-stress benchmark. All nine original-mode numerical records match frozen engine 0.8.0 exactly; old archives remain unchanged. [The increment](PRESSURE_SOLUTION_INCREMENT.md) and [frozen evidence](evidence/pressure-0150.json) distinguish these local checks from pending independent source review and the live browser/eight-PDF run. Prior results below apply only to their recorded builds.

Baseline: 14 October 2026. Engine version: 0.1.0. Assessment standard: API 579-1 / ASME FFS-1:2021.

## Numerical comparisons

| Example | Quantity | Computed | Published | Units |
|---|---|---:|---:|---|
| 9.5 | Primary SIF base | 15.613141173 | 15.613141 | ksi√in |
| 9.5 | Primary SIF edge | 5.426083092 | 5.426083 | ksi√in |
| 9.5 | Load ratio | 0.445452276 | 0.4455 | dimensionless |
| CD1-1 | Primary SIF base | 17.032891353 | 17.03289 | ksi√in |
| CD1-1 | Primary SIF edge | 7.909539465 | 7.90954 | ksi√in |
| CD1-1 | Load ratio | 0.737361275 | 0.7374 | dimensionless |
| AB1-1 | Primary SIF base | 21.615728126 | 21.61571 | ksi√in |
| AB1-1 | Primary SIF edge | 10.259689394 | 10.25969 | ksi√in |
| AB1-1 | Load ratio | 0.789924156 | 0.7899 | dimensionless |

AB1-1 uses the source’s rounded displayed thickness of 2.2188 in. The difference from the printed SIF is approximately 0.000018 ksi√in. The tolerance is documented in the benchmark test rather than changing the expected source value.

## Checks performed

- Numerical comparisons at both crack-front positions and selected residual-stress quantities.
- US/SI equivalence for all three example cases.
- Pressure scaling, zero pressure and zero residual stress.
- Rejection of changed geometry, invalid surface cracks, nonfinite inputs and unsupported stress branches.
- Deterministic, input-sensitive calculation fingerprints.
- Explicit `partial` and `not_evaluated` results for every example.
- Trilinear interpolation against an analytic multilinear function, every node, corner weights, and rejection of missing data/extrapolation.
- API input errors, catalogue, static frontend delivery and missing records.
- Saved snapshot persistence across application instances, distinct run IDs and unchanged prior snapshots.
- Source PDF/database isolation from the public static directory and local host restrictions.
- JavaScript module syntax check.

Commands: `python3 -m unittest discover -s tests -v` and `node --input-type=module --check < web/app.js`.

## Verification limits

The final initial-build check passed 24 tests, including API handling of nonfinite input and numerical overflow. The JavaScript syntax check passed.

The sandbox denied opening `127.0.0.1:8787` with “operation not permitted.” API checks use FastAPI TestClient in process, so they verify route and persistence behavior without claiming a live HTTP browser test. The owner can start the app with `bash scripts/dev.sh` from a desktop terminal.

An offline layout fixture was prepared from calculated results in ignored `.work/layout-preview.html`. The browser security policy rejected its `file://` URL, so no browser screenshot or visual-layout verification was completed. The fixture is for development inspection only, not a working application deliverable. No browser-policy workaround was attempted.

The Docker image has not been built. Cloud deployment, production access controls, full coefficient tables, complete FFS acceptance, and independent engineering validation are outside this initial implementation. General method applicability has not been established by the three benchmark reproductions.

## Application 0.2.0 workflow increment

Validated 14 October 2026. Numerical engine remains 0.1.0; no equations or coefficient values changed. The current suite passes **36 tests**. JavaScript module syntax, Python compilation and launcher shell syntax also pass.

New coverage exercises:

- Project creation, input validation, draft creation, revision history and persistence across application instances.
- Immutable run inputs, results and evidence notes after later draft edits.
- Rejection of stale saves/runs from a second application instance, including an edit that occurs during calculation and before saving its result.
- Saving supported-shape geometry in a draft while refusing calculations outside the example coefficient set.
- Printable report content from saved data without recalculation, HTML escaping and response policy headers.
- US/SI normalization for both inputs and outputs in comparisons; pressure-change differences; rejection of duplicates, missing runs, different examples and numerical overflow.
- Migration of a legacy snapshot database to schema version 2 with byte-for-byte preservation of stored JSON payloads.

Commands used for this increment:

```bash
python3 -m unittest discover -s tests -v
node --input-type=module --check < web/app.js
python3 -m compileall -q backend
bash -n scripts/dev.sh
```

Frontend behavior and printed page layout have **not** been verified in a live browser. The previously documented local-port and browser security restrictions remain. The owner can start `bash scripts/dev.sh`, create a project and draft, save two pressure cases, inspect a report and compare the runs. No browser-policy workaround was attempted. Docker and cloud validation remain pending.

## Application 0.3.0 / engine 0.2.0 — manual coefficients and FAD

Final suite: **63 tests passed** on 14 October 2026. JavaScript module syntax, Python compilation and launcher shell syntax passed. No live browser or print-layout test was performed; the previously documented environment restrictions remain.

The new numerical chain reproduces:

| Case | Base Kr calculated | Edge Kr calculated | Published base / edge |
|---|---:|---:|---|
| Example 9.5 | 0.889388709 | 0.296318083 | 0.8894 / 0.2963 |
| CD1-1 | 0.841405256 | 0.388375971 | 0.8414 / 0.3884 |
| AB1-1 | 0.782414567 | 0.371365257 | 0.7824 / 0.3714 |

Example 9.5 uses its published rounded ξ values and plane strain / plane stress conditions at base / edge. CD1-1 uses its published rounded ξ values and plane stress at both positions. AB1-1 has zero residual stress and needs no lookup. These checks reproduce the selected numerical chains, not the entirety of a code assessment.

New coverage verifies manual A0/A1 equivalence with the example provider, changed-geometry calculation using a simple independent coefficient fixture, dimensional scaling, unit-invariant geometry binding, vector size/finiteness/evidence validation, method mismatch, stale geometry rejection and input/provenance fingerprints. FAD checks include effective dimensions, Φ0, KJ, X, Φ, Kr, manual ξ binding, SI/US equivalence, changed loading/constraints, missing lookup evidence, zero residual stress, the unsupported zero-primary/nonzero-residual branch, curve and cut-off failures, and toughness sensitivity.

API tests exercise manual configurations through standalone snapshots, draft revisions, reports and comparisons. Invalid geometry bindings create no run; incomplete FAD results retain the missing-input reasons. Pressure-loading tests verify inclusion of P/2 bending for new geometry, explicit reference-stress changes and rejection of small-bending neglect when Pb/Pm is not below 1%.

The frontend now clears the current FAD and interaction trace when an input changes. Browser-level interaction verification remains pending. Source-derived published ξ lookups are limited to their original conditions; no general Table 9.3 or Table 9B.12 dataset has been installed. Overall results remain `disposition: not_evaluated`.

## Application 0.4.0 / engine 0.3.0 — material and stress providers

Validated 14 October 2026: **85 Python tests and 5 JavaScript unit tests pass**. JavaScript module syntax, Python compilation and launcher shell syntax also pass. The existing 63 Python tests continue to pass; the increment adds 22 tests covering the new providers and their persistence/API integration.

New numerical benchmarks use supplied-source results:

| Calculation | Calculated | Printed | Units / tolerance |
|---|---:|---:|---|
| Example 9.5 KIC, T = 50°F, Tref = 51°F | 53523.136816 | 53523.1 | psi√in / 0.05 |
| PTB-14 p. 9-85 KIC, T = 40°F, Tref = 51.1°F | 49805.932013 | 49805.9 | psi√in / 0.05 |
| CD1-1 KIR, T = −200°F, Tref = −13.3°F | 27632.623980 | 27632.62 | psi√in / 0.01 |
| Demethanizer p. 39 KIR, T = −150°F, Tref = −13.3°F | 28510.570356 | 28510.57 | psi√in / 0.01 |
| AB1-1 KIR, T = −200°F, Tref = −12.82°F | 27626.888727 | 27626.95 | psi√in / 0.1 |
| Example 9.5 residual yield basis | 48000 | 48000 | psi / exact |
| Example 9.5 maximum weld stress | 59040 | 59040 | psi / exact |
| Example 9.5 attenuated residual stress | 29520 | 29520 | psi / exact |

The AB1-1 printed Tref/Kmat discrepancy is retained and documented in [MATERIAL_STRESS_METHODS.md](MATERIAL_STRESS_METHODS.md). No input was fitted to a target output. The test allowing 0.1 psi√in applies specifically to that discrepancy. Source-example derived toughness and weld stress reproduce the FAD points within the prior printed Kr tolerance.

Additional coverage includes:

- Optional supplied cap behavior and its effect on Kr; inactive scalar values cannot override active providers.
- Temperature changes affect indexed toughness/Kr without changing primary stress, Lr or the interaction lookup coordinates.
- Weld attenuation at both interval endpoints and an interior point, plus rejection outside the implemented interval.
- Independent linear-profile SIF check against source G0/G1, fourth-order stress superposition, and independence of residual/secondary SIF from primary crack-face pressure.
- Secondary-only driving force, combined KSR, rejection of unsupported negative SIF, stale manual ξ after profile changes, and KCSCLE1 rejection of nonuniform profiles.
- US/SI invariance for derived values, profiles, caps and FAD; browser-side unit-conversion round trips, blank-field preservation and source preset choices.
- Required evidence, coefficient lengths, finite numbers, absolute-zero and overflow handling, including HTTP 422 without creating a run.
- Saved method/property provenance, report escaping, archived reports without recalculation, restart persistence, revision immutability, comparisons across units and legacy fallback values.
- Static delivery of the new JavaScript module with JavaScript content type.

Commands:

```bash
python3 -m unittest discover -s tests -v
node --test tests/test_property_options.mjs
node --input-type=module --check < web/app.js
node --check web/property-options.mjs
python3 -m compileall -q backend
bash -n scripts/dev.sh
```

These checks do not constitute independent engineering validation. Live browser interactions, visual layout, printing and Docker/cloud operation remain unverified under the previously documented environment restrictions. No browser or port-policy workaround was attempted. General method applicability, all Annex 9A–9F procedures and final FFS acceptance remain incomplete.

## Application 0.5.0 / engine 0.4.0 — applicability and browser-test preparation

Validated 14 October 2026: **105 Python tests and 5 JavaScript unit tests pass**. The increment adds 20 Python checks. Application JavaScript, Playwright configuration/fixtures/specs, Python compilation and shell script syntax also pass.

Applicability coverage verifies unknown/default behavior; explicit unsupported declarations; method-specific material, weld and coordinate checks; actionable coefficient/property prerequisites; required reviewer/evidence/binding; staleness after input/method/declaration/unit changes; engine/register-version invalidation; independent review entries; fail-closed recorded failures; missing/outside FAD results; rejection of client-injected source approval; registry/model consistency; read-only screening; blocked runs with no stored result; saving unsupported conditions as a draft; revision/restart persistence; archived report rendering/escaping; comparison metadata; and the isolated browser-server database naming contract.

**Browser execution status: not run.** Nine Chromium scenarios were authored and syntax-checked. `npm install --ignore-scripts --no-audit --no-fund --fetch-retries=0 --fetch-timeout=15000 --cache /private/tmp/ffs-npm-cache` failed with `ENOTFOUND registry.npmjs.org`. No Playwright dependency, browser binary or generated package lock was installed. Test collection, browser interactions, screenshots, print PDF generation and layout assertions have therefore not been executed. No browser-policy or networking workaround was attempted.

The desktop command sequence and evidence review are in [BROWSER_VERIFICATION.md](BROWSER_VERIFICATION.md). The suite owns separate temporary servers/databases and includes an actual process restart; it does not reuse the owner's live workspace. Screenshot/PDF artifacts still require visual inspection after a successful run. Chromium is the only configured browser.

The initial applicability register is documented in [APPLICABILITY_REGISTER.md](APPLICABILITY_REGISTER.md). Even if all available declarations and evidence reviews are satisfied, the governing-source gate remains open and the overall assessment remains incomplete. No authenticated engineering approval or equipment acceptance is claimed.

### Browser-runner compatibility follow-up

Validated 14 October 2026 after the desktop dependency installation: `bash scripts/verify-browser.sh --list` exits successfully and discovers **9 tests in 1 file** with Node **20.0.0** and Playwright **1.56.1**. The configuration, fixtures and browser specs use `.cjs` CommonJS modules because this early Node 20 runtime lacks `node:module.register`, which Playwright requires for its ESM loader. The desktop-generated package lock is preserved. Application code and engineering calculations are unchanged.

This closes the reported module-loading failure and verifies test collection only. No server or browser was launched; live interactions, screenshots, report printing and layout assertions remain unexecuted under the previously recorded environment restrictions.

### Successful desktop browser execution

The owner subsequently ran the suite. Its saved JSON report records a start of 2026-10-15 05:45:47.746 UTC (14 October in Los Angeles), duration 20.510 seconds, **nine expected passes, zero unexpected, skipped or flaky tests, and no global errors**, using Playwright 1.56.1. All nine browser-error attachments contain empty arrays. This supersedes the earlier execution-pending status for the application 0.5.0 baseline.

The source report and attachments are archived locally at `.work/verification/browser-20261015T054547Z/`; their hashes and test titles are recorded in [evidence/browser-20261015.json](evidence/browser-20261015.json). Codex inspected the desktop Example 9.5 and narrow Calculation trace screenshots and rendered/inspected all ten report pages using PDFKit. The baseline PDF exposed crowded applicability columns and numerical values wrapping across lines in the FAD table. Revised report HTML reduces column counts and protects numerical cells from wrapping. Archived payloads and all user-text escaping remain unchanged. A new Chromium PDF must be inspected before closing the print-layout follow-up; remaining screenshot review and study browser coverage also remain open.

### Study API increment and report layout follow-up

Validated 14 October 2026: **121 Python tests and five JavaScript unit tests pass**. The study service adds 16 tests covering standalone result equivalence for all three examples, independent blocked/incomplete cases, stale manual coefficients and ξ, omitted/partially resolved FAD results, known outside-envelope failures, retained applicability reviews, derived-temperature behavior, US/SI equivalence, deterministic fingerprints, input bounds, schema errors, read-only database behavior across restart, and the executable handoff fixture.

`POST /api/studies/preview` calls the existing engine and writes no records. Study contract version is 0.1.0; numerical engine remains 0.4.0. No engineering equations or missing table data were added. The full suite was rerun after the report-format changes, including existing saved-content, legacy-record and escaped-evidence checks. The previously successful desktop browser run predates these changes. The Studies UI is assigned to Claude and is not yet integrated; its browser verification and the updated print review are required at integration. The scope and ownership are in [NEXT_INCREMENT.md](NEXT_INCREMENT.md).

## Application 0.6.0 study interface integration

Claude's desktop run started 2026-10-15 06:06:02.970 UTC and completed in 25.498 seconds: **16 expected passes, zero unexpected/skipped/flaky results, and no global errors**. Codex verified the report and all 16 empty browser-error attachments. This run includes the original nine workflows plus seven study scenarios and used the revised report tables. The evidence is archived at `.work/verification/browser-20261015T060602Z/` and hashed in [evidence/browser-studies-20261015.json](evidence/browser-studies-20261015.json).

Claude reported inspecting all ten PDF pages with numerical wrapping resolved and identified one missing inline temperature unit. Codex inspected the desktop and narrow Studies screenshots, then added inline units to both reference and assessment temperature in report output. US and SI values are checked by the existing report/API test. Codex also aligned client validation with required stored scalar inputs: selecting a derived provider does not make the inactive scalar fields optional in the request schema.

After these changes, **121 Python tests and 17 JavaScript tests pass**, JavaScript syntax checks pass, and Playwright discovers all 16 tests. `npm run test:unit` now runs both JavaScript suites. Application/package/UI versions are 0.6.0; engine 0.4.0 and study contract 0.1.0 are unchanged. Dependency versions were not changed. The final small integration edits postdate the successful full browser run; affected browser/print checks remain pending in [INTEGRATION_REVIEW.md](INTEGRATION_REVIEW.md). No new live browser session was launched by Codex under the existing restrictions.

### Final targeted desktop verification

The owner ran `bash scripts/verify-browser.sh --grep 'blank values|project revisions'` after the integration edits. The saved report records 2026-10-15 06:20:23.930 UTC, duration 5.896 seconds, **two expected passes, zero skipped/unexpected/flaky tests, no global errors and empty browser-error attachments**. This reruns the two affected scenarios; it is not a second full 16-test execution.

Codex archived the results and attachments in `.work/verification/browser-20261015T062023Z/`, with SHA-256 hashes and source hashes in [evidence/browser-integration-20261015.json](evidence/browser-integration-20261015.json). PDFKit rendered the updated ten-page report. Visual inspection of pages 5, 6 and 9 confirmed inline reference temperature 51 °F, assessment temperature 60 °F, and unbroken interaction/trace numerical values. SI values are covered by the prior API/report test. No application code changed during this evidence review.

The application 0.6.0 integration follow-up is complete for the implemented study-preview scope. Full governing-source applicability, independent engineering acceptance and production qualification remain separate open gates.

## Saved-study backend, archive contract 1.0.0 / schema 3

The backend package passes **137 Python tests and the existing 17 JavaScript tests**. The 16 new Python tests cover exact verified archives; complete, incomplete and blocked cases; preview hash rejection; unknown/client-result fields and nested validation; project/source linkage and immutable copies; missing references; retry persistence and conflicts; simultaneous duplicate saves; pagination and stable ordering; SQL/API update/delete prevention; populated schema 2 migration with byte-for-byte legacy payload preservation; migration rollback after an injected DDL failure; and refusal of a newer schema. Existing tests cover legacy assessment-only migration and confirm the preview endpoint still writes nothing.

Opening/listing archived records and retrying a completed save succeed with calculation calls patched to fail. The API-generated fixtures preserve the prior preview JSON and hash exactly. Application 0.6.0, engine 0.4.0 and preview contract 0.1.0 remain unchanged pending interface integration.

Verification uses `FFS_DB_PATH=/private/tmp/ffs-saved-studies-bootstrap.sqlite python3 -m unittest discover -s tests -v` plus test-specific temporary databases, and `npm run test:unit`. No owner workspace records were opened or migrated by these checks. No live server/browser was launched for this backend increment; the earlier 16-test and two-test browser records are historical evidence for 0.6.0. Claude's new saved-study interface and browser coverage remain pending under [CLAUDE_SAVED_STUDIES_HANDOFF.md](CLAUDE_SAVED_STUDIES_HANDOFF.md).

## Application 0.7.0 saved-study integration

Codex reviewed Claude's delivered frontend and independently verified its **24-test** saved Chromium report: no skipped/unexpected/flaky tests, no global/per-test errors and 24 empty browser-error logs. The desktop run began 2026-10-15 06:45:43.726 UTC and took 40.199 seconds. Results and attachments are preserved and hashed in [evidence/browser-saved-studies-20261015.json](evidence/browser-saved-studies-20261015.json). Desktop and 390-pixel saved-record screenshots were visually reviewed. This is artifact review, not a new Codex browser execution.

Integration fixes cover saved status after destination changes, uncertain outcomes after lost/malformed save responses, stale archive opens, busy-state cancellation and actual list reload after a missing-project fallback. Seven application-handler checks failed before fixes; the eight handler checks now pass. The shared console fixture accepts additional expected errors only in explicit failure scenarios and for exact endpoint paths. A separate unit check covers the error-filter boundary.

Post-fix verification: **137 Python tests, 31 JavaScript tests**, application/module/fixture/spec syntax checks and **27 browser tests collected**. Python tests use `FFS_DB_PATH=/private/tmp/ffs-saved-studies-integration-bootstrap.sqlite` and isolated per-test databases. No engineering record in the owner's normal workspace was used. Application/package/UI version is 0.7.0 development preview; engine 0.4.0, study-preview 0.1.0, archive 1.0.0 and schema 3 are unchanged.

The full browser run after these changes is **pending**. The new lost-acknowledgement, destination-change and delayed-open scenarios have been collected but not executed here. Run `bash scripts/verify-browser.sh` in the normal permitted desktop environment and review the new evidence before closing this follow-up. [SAVED_STUDIES_INTEGRATION_REVIEW.md](SAVED_STUDIES_INTEGRATION_REVIEW.md) records accepted work, findings, fixes and the exact verification boundary. No alternate browser route or permission workaround was attempted.

### Official 0.7.0 run and fixture correction

The desktop run at 2026-10-15 07:06:35.395 UTC completed in 49.712 seconds: **25 pass, 2 fail**, zero skipped/flaky tests. Codex verified the saved report, both `allowed.some is not a function` failures and all 25 passing scenarios' empty browser-error logs. Evidence is archived in [evidence/browser-070-20261015.json](evidence/browser-070-20261015.json). Claude's [review](CLAUDE_REVIEW_070_BROWSER.md) identifies the test-only tuple parsing defect and reports a successful corrected scratch-copy run.

Codex applied the one-line explicit `[rules, {}]` fixture override. A new regression loads the actual saved-study spec and resolves its options using Playwright's pinned loader/fixture pools, without running any fixtures, test bodies, browser or server. It fails against the old override and passes after correction. **32 JavaScript tests pass; 27 browser tests collect.** Application/backend code and dependencies were not changed; the prior 137-test Python result remains applicable. The latest official project result is still 25/2 until a fresh `bash scripts/verify-browser.sh` run supplies the corrected 27-test record. No browser-policy workaround was used.

### Final official 0.7.0 browser rerun — check closed

The corrected project run began **2026-10-15 07:15:58.302 UTC** and took **44.131 seconds**: **27 passed, zero skipped/unexpected/flaky tests**, no global/per-test errors, and **27 empty browser-error logs**. Codex independently checked the saved JSON and attachments and confirmed that the two intentional-save-failure scenarios now pass. Claude's [updated browser review](CLAUDE_REVIEW_070_BROWSER.md) resolves the fixture finding.

The report and attachments are preserved in `.work/verification/browser-070-final-20261015T071558Z/`, with hashes and source comparisons in [evidence/browser-070-final-20261015.json](evidence/browser-070-final-20261015.json). Codex inspected the two formerly failing scenarios' final screenshots: newer working inputs remain unsaved, and retry after a lost acknowledgement shows the original saved record with one list entry. The application sources match prior 0.7.0 evidence; the saved-study spec differs only by the explicit fixture tuple fix. Source hashes were recorded during artifact review, not independently at execution time.

**The 0.7.0 release browser check is closed.** No application/test code, dependencies, versions or workspace records changed during this closure. Prior results of 137 Python and 32 JavaScript tests remain applicable. Browser execution occurred in the permitted desktop environment; Codex reviewed artifacts without launching an alternate browser route. This evidence does not establish a separate independent code review, engineering acceptance, full Part 9 applicability or production qualification.


## Application 0.8.0 / engine 0.5.0 — Demethanizer CD2-1 and AB2-1

Added two source-geometry KCSCLE2 cases, CD2-1's published interaction values, correct KIR property presets and an eight-case coverage inventory. No engineering equation, dependency, storage schema or study contract changed. Four Demethanizer inside-surface cases now calculate; four outside-surface cases remain unavailable.

Verification: **147 Python tests and 33 JavaScript tests pass**; changed JavaScript syntax checks pass; **32 browser tests collect**. The ten new Python tests check independent printed intermediate targets, source-rounding intervals, US/SI and property choices, coefficient/interaction binding, manual entry, pending-case rejection, save/report/study reopening and preservation of an engine 0.4.0 archive. Existing tests also exercise the enlarged example registry. The previous study fixture's numerical values are unchanged; version-dependent scope/input/study fingerprints change.

The source PDF checksum matches the manifest. Physical pages 38, 40–46 and 83–89 were visually checked. CD2-1 edge Kr is 0.371349592 (UI 0.3713), versus the report's 0.3714; the printed ξ rounding interval explains the difference without changing an input. Other precision issues and comparison tolerances are recorded in [DEMETHANIZER_INCREMENT.md](DEMETHANIZER_INCREMENT.md).

All Python verification used temporary SQLite databases, with `FFS_DB_PATH` assigned before app imports. The **0.8.0 full browser run and independent review remain pending**. The 0.7.0 27/27 evidence remains archived and closed for that version. The new full run should discover and execute 32 tests; use [CLAUDE_REVIEW_080_HANDOFF.md](CLAUDE_REVIEW_080_HANDOFF.md). Overall FFS disposition remains `not_evaluated`; engineering acceptance and governing-standard applicability are not established.


### Official 0.8.0 browser run and independent review — check closed

The official run at **2026-10-15T07:36:23.200Z** passed **32/32** in **50.936 seconds**, with zero skipped/flaky/unexpected results, no global/per-test errors and 32 empty browser-error logs. Codex decoded and archived all attachments and the JSON/HTML reports under `.work/verification/browser-080-20261015T073623Z/`. The [evidence index](evidence/browser-080-20261015.json) records hashes and source comparisons. All files from the pre-run implementation manifest matched before review fixes. These are review-time comparisons, not independently captured execution-time source attestations.

[Claude’s independent review](CLAUDE_REVIEW_080.md) found no numerical or integration defects, checked the source data and rounding intervals independently, reviewed the ten-page printed report and reran 147 Python and 33 JavaScript tests successfully. Codex inspected the new-case and coverage screenshots and confirmed the source plus sign for R1. The erroneous sign-discrepancy note was removed; the conservative paired published-ξ eligibility rule was documented without changing it. The only application edit after the run removes the forced line break from the sidebar pending-case note. JavaScript syntax passes; final text wrapping has not been visually rerun and may be checked at the next normal desktop run.

**The 0.8.0 browser check is closed for the tested implementation.** No engine, dataset, API, storage, test, dependency or version change was made in this follow-up. The prior Python/JavaScript evidence remains applicable to unchanged logic; no redundant suite or live browser/server was launched here. Claude’s original review note and prior archived evidence are preserved. Engineering acceptance, governing-source applicability and the four outside-surface branches remain open. See [the finding resolution](DEMETHANIZER_INCREMENT.md#review-findings-resolved).


## Outside report increment — application 0.9.0 / engine 0.6.0

All eight Demethanizer original cases now have numerical reproductions. The four outside cases use separate Table 9B.13 rows, zero crack-face pressure and source-specific ξ; the nozzle outside cases include 9500 psi uniform residual stress. Their physical stress-coordinate origin remains unverified, so geometry and primary polynomial stay fixed even with manual coefficients, and arbitrary secondary/residual profiles are blocked. The new source gate cannot be closed by declarations or review notes. This bounded contract is documented in [OUTSIDE_SURFACE_INCREMENT.md](OUTSIDE_SURFACE_INCREMENT.md); it does not complete DEM-01 or general Part 9 applicability.

Application 0.9.0, engine 0.6.0 and applicability register 0.2.0 identify the new dataset, loading basis and source gate. Manual rows explicitly bind their surface; old unspecified rows default to inside. Study/archive contracts and SQLite schema 3 are unchanged. Current fixtures were regenerated in an isolated database, and 0.4.0/0.5.0 archives remain unchanged on reopening.

The reviewed build passed **162 Python tests, 33 JavaScript tests and 42/42 desktop browser scenarios**. Claude completed source/code review and all-page inspection of both printed reports without finding confirmed numerical, integration or scope-limit defects. Codex verified and archived the full run, with 42 empty browser-error logs; the browser check is closed for the tested implementation. After the presentation fixes, six report/archive checks and JavaScript syntax passed, followed by a **3/3 focused browser run** with clean error logs and verified print/390px layouts. Only the outside diagram at 1440px remains visually unchecked; inspect it during the next normal full run. The focused result is not a full post-fix 42-test run. Its [separate evidence index](evidence/browser-090-focused-20261015.json) preserves that distinction. See [the review resolution](OUTSIDE_SURFACE_INCREMENT.md#review-findings-resolved) and [browser evidence](evidence/browser-090-20261015.json). All original 72 source hashes and the PDF matched before follow-up edits. Earlier browser archives are preserved. Codex owns implementation and Claude reviews; Codex used isolated in-process checks without launching a browser/server or accessing the normal engineering database.

Next: resolve outside physical coordinate/bending conventions and governing solution domains, then support changed outside geometry/profiles and depth studies with valid coefficients/ξ at every point. General tables, engineering applicability, remaining 9A–9F methods and cloud production work remain open.


## Saved-study report increment — application 0.10.0

Saved studies now have a read-only printable report with archived provenance, summary, per-case inputs/results and manual-data evidence. Blocked and incomplete cases remain explicit. The report endpoint matches cases by ID, preserves original units and older engine archives, and never recalculates or writes records. Existing assessment-report HTML remains byte-for-byte identical across all nine current templates after shared rendering code was extracted. Outside study-help wording now correctly describes context-only pressure and fixed geometry; the engine restrictions were already enforced and are unchanged.

Engine 0.6.0, applicability register 0.2.0, study/archive contracts, SQLite schema 3 and existing fixtures are unchanged. **174 Python and 34 JavaScript tests pass**, syntax checks pass, and **45 browser scenarios collect**. Live 0.10.0 execution and new-report print review remain pending; earlier 0.9.0 browser records are preserved. The new outside scenario captures the still-unreviewed desktop diagram using the normal test route.

See [STUDY_REPORTS_INCREMENT.md](STUDY_REPORTS_INCREMENT.md), [the evidence manifest](evidence/study-reports-0100.json) and [Claude's review handoff](CLAUDE_REVIEW_0100_HANDOFF.md). This is a REP-01 reporting increment, not new engineering-method coverage. Outside FEA coordinates, reference-temperature basis, discontinuity applicability, governing tables/domains, DEM-01/02 completion and broader Annexes 9A–9F remain open. Codex implements end to end; Claude reviews completed work.

## Automatic coefficients and A–F inventory — 0.14.0

219 Python, 55 JavaScript and seven frontend/API contract checks pass. All 840 exact table nodes and 11,760 registered values match source reconstruction; independent source qualification remains pending. Original-mode numerical fields for all nine templates match frozen engine 0.7.0 exactly. Automatic-provider differences from printed Demethanizer coefficients are recorded, not used as fitted passing tolerances.

65 browser scenarios collect; live 0.14.0 execution and all-page inspection of seven PDFs remain pending through the normal desktop route. The prior 0.13.0 60/60 run is preserved. See [the increment](CYLINDER_TABLES_INCREMENT.md), [inventory](COVERAGE_INVENTORY.md), [manifest](evidence/coefficients-0140.json) and [review handoff](CLAUDE_REVIEW_0140_HANDOFF.md).


### Application 0.14.0 review closure and print-heading follow-up

The full post-fix desktop run at 2026-10-16T02:36:16.773Z passed **65/65** in 101.776 seconds with 65 empty browser-error logs and no errors, skipped, flaky or unexpected tests or retries. Claude reran **222 Python and 55 JavaScript tests**, verified all 117 source hashes before/after and closed F1–F3 plus lookup spacing. Codex verified and archived the run in [the final evidence index](evidence/browser-0140-final-20261016.json); source PDF, coefficient data, fixtures and normal database remain unchanged. Both full 0.14.0 runs are preserved.

A later cosmetic change extends the existing print heading rule to h3. **18 report/archive checks pass**; comparison of seven study reports and 16 assessment renderings with the frozen renderer confirms identical HTML apart from the print selector, unchanged records and no recalculation. No live browser/server was launched or new PDF produced for that change. Inspect placement during the next normal report run; see [the follow-up manifest](evidence/coefficients-0140-print-heading.json). Passing software checks do not establish engineering acceptance or full Part 9 applicability.
