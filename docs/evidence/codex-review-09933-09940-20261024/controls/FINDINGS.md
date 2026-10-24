# U1/U2 independent closure review — 0.99.40

Frozen baseline `d65bd9e` at `../snapshot`. Read `AGENTS.md`, `docs/UI_REMEDIATION_STATUS.md`, `docs/UI_U1_U2_09937_INCREMENT.md`, and the documentation-only current review request `docs/CODEX_REVIEW_REQUEST_09933_09940.md`. Claude remains implementation owner. Only review artifacts were written. All code references below are relative to the frozen snapshot.

## Closure decisions

| Old ID | Independent status | Evidence and remaining scope |
|---|---|---|
| UI-001 | **Partially fixed; remains open (P1)** | Original J-test now yields identical physical K 196.1616672118 MPa√m across US/SI; FAD tensile, load-case values and newer material fields convert. Nested Annex growth-law parameters still do not convert, producing 19.14× remaining life; sphere `linear_stress` alias also remains unconverted. See C1. |
| UI-002 | **Closed within reviewed scope** | `app.js:2144` locks sample units; `1242` detaches guidance on later switch; `2404–2407` refuses cross-unit fill. Actual VM handler changes sample to null; actual fill function leaves an existing SI depth7 unchanged when the sample is US. Parent has independent author browser-suite evidence. |
| UI-003 | **Original valid plate case fixed; remediation remains incomplete** | Valid 100ksi case now equals direct100ksi result (Lr3.630634643, outside); ignored plate pressure is refused. However malformed nonblank UI inputs still disappear before validation (C3), and perturbation conflates local zero sensitivity with an unused parameter (C4). |
| UI-004 | **Partially fixed; remains open (P1)** | Plate with blank radius is now refused. Sphere pressure route still runs cylinder equations because radius and pressure usage is not a geometry discriminator. Source-confirmed C2. |
| UI-020 | **Original defect closed; async-lock edge case needs browser confirmation** | Actual syncControls now preserves initially disabled controls across idle/busy/idle. A VM also shows that a new `data-locked=unused` lock set while the busy lock owns the control is erased on release; see limited follow-up below. Do not call this edge case browser-confirmed. |
| UI-021 | **Closed within reviewed scope** | Actual library handler applies E25e6 to active upper-shelf E29e6, while retaining test-data E29e6 and reporting it as test-temperature/reference-only. `assessmentModulusTargets` and `materialAppliedNote` explicitly distinguish the destinations. |

## C1 — P1 — US/SI conversion still changes Annex-law remaining life

**UI-001 residual, confirmed actual UI handler + pure full engine.** `web/app.js:1246–1248` sends only the enumerated blocks to the new extras contract. `web/property-options.mjs:135–153` contains no growth-law blocks. `app.js:4416–4421` converts outer Paris/time-law values but does not visit `remainingLife.annex`. The standalone growth conversion at `1277–1281` likewise never visits `growthForm.annex`. The law form and serializer expose and submit those nested values (`app.js:409–427,4407–4410`). The backend explicitly gives these constants the request's K/rate units (`models.py:1120–1123`, `crack_growth.py:45–52`).

Reproduce: open Example9.5 → Remaining life → enable → custom → `paris_temperature`; enter C1e-10, n3, ΔKth5, E ratio1, target1e8, source/environment. Run/save; change Assessment units US→SI; rerun/save. Actual handler leaves C1e-10 and threshold5 rather than C1.914371380335531e-9 and threshold5.494217470543774. At physical ΔK10ksi√in, backend rate changes from1e-7in/cycle (=2.54e-6mm/cycle) to1.32680629584e-7mm/cycle, only5.223646834% of the physical rate.

Full engine on identical Example9.5 dimensions/loads: life59,646.676655998cycles US versus1,141,858.907223702cycles after SI switch (**19.1437138×**); both stop at `fad_outside_envelope` at the same physical limiting crack size. This is an unconservative numerical life increase from a display-unit change. `life.json` retains complete requests/results; `probe.mjs` executes the actual unit handler and proves nested state stays unchanged.

Same incomplete dimensional inventory also omits `sphere.linear_stress`: through-wall membrane/bending sphere with [σ0,σ1]=[20000,-2000]psi converts membrane/bending to131.00038857/6.89475729MPa but keeps the alias [20000,-2000]. Actual `sphPayload()` submits both, and the model rejects their disagreement. This variant is blocked rather than silently incorrect; keep it under the same conversion finding.

Expected: all active law constants and aliases preserve the same physical problem; integrate nested laws into one explicit dimensional contract. C has law-dependent dimensions: account for each exponent/term, transition thresholds, KIC and the Forman/NASGRO forms rather than blindly converting all constants by the Paris factor. Test each offered law in both directions with independent rate/life equivalence, source record round trips and branch thresholds. Preserve existing saved results and identify affected versions instead of recalculating records in place.

Root independently executed `browser-probes.spec.cjs`, first test: **confirmed**, including two saved records and their different numerical lives (`../browser-independent/results.json`). The child did not launch a browser.

## C2 — P1 — the new component guard still accepts spheres as cylinders

**UI-004 residual, source-confirmed and pure full-engine reproduced.** `backend/ffs/engine.py:439–446` allows the cylinder add-on when `input_relevance` marks inside radius and pressure used. `relevance.py:36–48` leaves both used for pressure-loaded spheres. UI uses the same insufficient predicate (`web/app.js:3359–3363`). `component_engine.py:22–24` then calls `cylinder()` unconditionally.

Repro request: example_id sample-9-5; US Ri100in,t2in,a0.5in,c2in,P300psi, primary[0,0,0,0,0], residual0, yield40000psi,Kmat100000psi√in; sphere={shape:semi_elliptical,surface:inside,loading:pressure}; FAD Table9.3; component={allowable_stress:20000,thickness_nominal:2}. Result explicitly reports `method=KSSCCE1`, `component_geometry=sphere`, but attaches cylinder equations2C.9–11/15–17, MAWP395.256916996psi and maximum membrane stress15180psi.

Source checked visually: supplied **API579-1/ASME FFS-1 2021**, PDF99/100, printed2C-9/2C-10. Clause2C.3.3.1 is Cylindrical Shells (2C.9 onward); the separate2C.3.3.2 spherical-shell/hemispherical-head equations2C.24–26 apply here. With E1, the spherical formulas yield MAWP2SEt/(R+0.2t)=796.812749004psi and stress P/(2E)(R/t+0.2)=7530psi. Renders retained under `controls/.work/page-99.png` and `page-100.png`. These numbers substantiate the mismatch; the expected current-product response is to refuse an unsupported component geometry, not silently adopt unimplemented formulas.

Expected: explicit physical component geometry/capability guard shared by UI/backend. A field being used is not proof of geometric applicability. Test sphere pressure/inside polynomial/through-wall, cylindrical alternate routes, plate shell corrections and saved unsupported options. Require input relevance to account for the optional calculation's own required inputs.

Root independently executed `browser-probes.spec.cjs`, second test: **confirmed** the enabled control and spherical request returning cylinder equations (`../browser-independent/results.json`).

## C3 — P1 — malformed nonblank load-case polynomial is silently discarded

**Residual UI-003 family, distinct parser root cause; actual serializer + full engine reproduced.** `web/app.js:2948–2951` returns null for any nonblank polynomial that is not exactly five finite comma-separated numbers. It does not mark the field invalid or throw. `backend/ffs/engine.py:348–356` can only check overrides that survive serialization, so the new consumption guard is bypassed without any API error.

Repro original plate case t1,a0.3,c1.2,W8,σ0=20000psi,yield40000psi,Kmat80000psi√in. In its load-case primary field enter `100000,0,0,0,typo` (or four coefficients). Run. Actual serializer sends `primary_stress:null`, backend returns the named case with `overrides:{}`, `applied_to:{}`, `blocked:null`, `status:within_envelope`, Lr0.7261269286 — identical to base. The valid intended fivefold stress yields Lr3.6306346431 and `outside_envelope`. The UI therefore positively reports assessment of a case whose nonblank load was discarded.

Expected: distinguish an empty field (inherit base) from malformed nonempty input; show a row/field error and prevent run/save until repaired. Preserve the entered text while correcting it. Apply strict validation to secondary coefficients too. Acceptance: invalid length, nonnumeric/NaN/infinite tokens and empty middle coefficients cannot serialize to null; valid five coefficients still map to the real solver load. Consider refusing override-free additional cases unless deliberately documented as duplicates.

Root independently executed separate `browser-invalid-case.spec.cjs`: **confirmed** malformed text reaches the API as null and the unchanged case is reported within the envelope; a corrected polynomial is outside (`../browser-extra.log`, `../browser-extra/results.json`).

## C4 — P2 — perturbation hides and refuses legitimate temperature load cases at a toughness cap

**UI-003 regression, pure full-engine confirmed.** `engine.py:287–303` perturbs temperature only +15° and equates identical selected numerical outputs with non-consumption; `306–316` exposes that as UI availability. `web/app.js:3001–3015` disables the control. `engine.py:351–354` also refuses the case. Local saturation is not a dependency test.

Repro above plate with temperature300°F and indexed KIC, Tref0°F, upper shelf100000psi√in. This legitimately reaches the cap (`properties.py:323–338`). The +15°F probe cannot change capped toughness, so `load_case_fields` returns temperature.used=false. A hot350°F case is refused as “route does not use the load-case temperature.” But cold−100°F on the exact same route is valid and changes Kr0.2252311096→0.6255377148; the UI disabled the very field needed to enter it. Hot350°F is also a legitimate evaluated case even when the cap leaves FAD coordinates unchanged.

Expected: availability follows route/provider dependencies and declared input semantics; use perturbation as a verification diagnostic, not the sole authorization rule. A supported parameter must stay editable/evaluable at caps, zero loads, symmetry points and constant table segments. Test capped and uncapped indexed/Master Curve values plus zero-load and symmetric force cases. Root independently executed `browser-probes.spec.cjs`, third test: **confirmed** the disabled field and the contradictory hot/cold API outcomes (`../browser-extra.log`, `../browser-extra/results.json`).

## Limited UI-020 follow-up, not a separately asserted browser finding

Actual VM confirms initially disabled controls stay disabled. It also demonstrates a race if `applyCaseFieldSupport` sets disabled/`data-locked=unused` while syncControls owns a busy lock: `app.js:185–186` later enables it because `busyLock` is present; unlike `data-not-used`, the new `data-locked` marker is not restored. This requires an actual same-DOM async ordering to establish user-visible reachability, so it is not counted among C1–C4. A future availability predicate should combine independent reasons rather than treating one lock's release as permission to enable.

## Executed verification and limits

- `node controls/probe.mjs` final exit0: actual frozen functions/handlers in a VM, with minimal DOM stubs. `probe.json` retains states; this is **not browser evidence**.
- `/usr/local/bin/python3 -B controls/probe.py` final exit0: pure backend numerical/model/engine checks; no app or DB import. `numeric.json` retains complete reproduction inputs and results.
- `life.json`: independent full-engine US/SI remaining-life run; no app or DB import.
- `node --test tests/test_property_options.mjs`: all13 author tests passed independently.
- `python -B -m unittest discover -s tests -p test_load_cases_09937.py -v`: all7 author tests passed independently, with `FFS_DB_PATH` set **before** imports to `controls/test.sqlite`; log `author-load-cases.log`. No production database accessed.
- Browser spec files pass `node --check`; root owns browser execution and evidence. The first root run confirmed C1/C2; the C4 test initially timed out because this review's selector was `#property-material-curve` rather than actual `#material-curve`. The review artifact was corrected; this harness error is not application behavior. Root's targeted rerun confirmed C3/C4 (2 passed in4.2s). Source render helper initially failed because its output subdirectory was absent; after creating only `controls/.work`, both renders succeeded and were visually read.

No app code, existing documentation, manifests or saved engineering records changed. These findings establish specific defects and closure limits; they do not establish full engineering acceptance.
