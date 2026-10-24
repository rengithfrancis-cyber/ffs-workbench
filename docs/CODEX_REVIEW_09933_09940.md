# Independent closure review: 0.99.33–0.99.40

**Changes required.** The releases make substantial UI improvements, but the claim that all findings are closed is not supported. Of the original 26 UI findings, **17 close within the reviewed scope and nine require follow-up**. Both navigation recommendations close. Separately, **all six calculation/inventory findings from the 0.99.36 review still reproduce** in 0.99.40.

This handoff records **17 open findings: nine P1 and eight P2**. Six are carried forward, and eleven concern the incomplete UI remediation or regressions exposed by its closure checks. Finding numbers begin at R-50 as requested; aliases preserve the earlier R36 and UI identifiers. These counts describe specific reviewed defects, not engineering qualification.

## Baseline and review boundary

Reviewed application **0.99.40**, engine **0.65.0**, release commit **`d65bd9e`**, using a frozen Git archive. The request and HANDOFF were read at documentation-only commit `ed798b2`. Earlier commits are `08229c5`, `17aa9ed`, `7f4c433`, `fbc9008`, `e20bc66`, `d80ba95`, and `e9e050e`. The checkout was clean at the start. Remote push status was not independently queried.

The previous [0.99.33–0.99.36 review](CODEX_REVIEW_09933_09936.md), its source checks and exact reproduction fixtures are incorporated by reference. This review re-executed its six counterexamples against 0.99.40 and checked the newer changes. Three original review agents independently examined units/load cases, capability mapping, and transitions/navigation; the parent ran the browser checks and reconciled the evidence.

Claude remains the sole implementation owner. No implementation, existing plan, engineering record or production database was changed. All execution used frozen source and disposable databases, with `FFS_DB_PATH` set before application imports. New review notes and evidence are the only delivered changes.

## Carried-forward calculation findings

These are **existing unaddressed findings**, not eleven additional UI defects hidden inside the original 26. All six reproduce with the portable counterexample script pointed at the new snapshot. The principal kernel, applicability, provider, study and rerun files remain byte-for-byte unchanged from `fbc9008`; the relevant engine conditions also remain present.

| New ID / previous ID | Priority | Current location | Confirmed 0.99.40 behavior |
| --- | --- | --- | --- |
| **R-50 / R36-01** | P1 | `backend/ffs/crack_front.py:39–79` | Single-bracket search misses the failing near-surface region. Complete/within-envelope result reports Kr 0.98234; independent 0.1° point has Kr 1.00817 above boundary 0.99526. |
| **R-51 / R36-02** | P1 | `backend/ffs/engine.py:719–727` | Identical full manual A0/A1 rows bypass front evaluation. The 458 psi case changes from outside to within the envelope with `complete=true`. |
| **R-52 / R36-03** | P1 | `backend/ffs/engine.py:330–336`; `backend/studies.py:66–69`; `backend/rerun.py:61–64` | Consumers still use endpoint-only points. The two-case fixture selects the wrong governing case and reports utilization below 1 for outside-envelope cases. |
| **R-53 / R36-04** | P2 | `backend/ffs/applicability.py:348,772–881` | Literal Level 2 eligibility still declares an actual embedded plate flaw eligible without testing the surface/through-wall flaw-form restriction. |
| **R-54 / R36-05** | P2 | `scripts/build_coverage_inventory.py:435`; `backend/ffs/coefficients.py:31–40`; P3/P4/P5 closure notes | Zero partial inventory entries is an accurate count, but domains, dependent fronts and consumers expressly included in the original plan remain unfinished. |
| **R-55 / R36-06** | P2 | `backend/ffs/weight_function.py:100–101,133–159` | Accepted near-endpoint segmented integration omits a finite contribution: uniform-load identity remains 2.71% low and linear identity 4.40% low. |

The earlier review contains the full requests, independent reference calculations and required acceptance checks. Preserve those findings and add these aliases rather than creating duplicate work items. Evidence: [engineering recheck](evidence/codex-review-09933-09940-20261024/engineering-recheck.log), [source comparison](evidence/codex-review-09933-09940-20261024/carried-findings-source-comparison.json).

## Remaining UI defects and regressions

### R-56 · P1 · Unit conversion inflates remaining life approximately 19 times

**Related:** UI-001. **Locations:** `web/app.js:1246–1281,4407–4421`; `web/property-options.mjs:135–153`.

The corrected material/FAD conversion misses `remainingLife.annex` and `growthForm.annex`. Example 9.5 with custom `paris_temperature`, C = 1e-10, n = 3, threshold = 5 ksi√in and target 1e8 cycles predicts **59,646.6767 cycles** in US units. Switching to SI leaves the nested C and threshold numerically unchanged and predicts **1,141,858.9072 cycles**, a **19.1437× increase**. Both calculations stop at the FAD boundary at the same physical crack size. Browser execution saved both contradictory results and captured their requests.

For this law the SI values should be C = 1.914371380335531e-9 and threshold = 5.494217470543774 MPa√m. A separate source/handler probe also finds the sphere `linear_stress` alias unconverted; that variant is rejected as inconsistent instead of silently changing the result.

**Fix/acceptance:** make every offered growth law part of the dimensional contract, accounting for each law's exponents, thresholds and K/rate dimensions. Check independent US/SI rate and complete-life equivalence in both directions, saved requests, and branch boundaries; do not blindly apply a Paris conversion to every constant. Preserve historical runs. [Detailed proof C1](evidence/codex-review-09933-09940-20261024/controls/FINDINGS.md).

### R-57 · P1 · A sphere still receives cylinder component equations

**Related:** UI-004. **Locations:** `backend/ffs/engine.py:439–446`; `backend/ffs/component_engine.py:22–24`; `web/app.js:3359–3363`.

The new guard treats use of radius and pressure as proof of a cylindrical shell. A pressure-loaded sphere also uses both. The ordinary UI enables the component check; a KSSCCE1 sphere with Ri = 100 in, t = 2 in, pressure = 300 psi and allowable stress = 20,000 psi returns cylinder Eqs. 2C.9–11/15–17, MAWP **395.2569 psi** and membrane stress **15,180 psi**.

The supplied source distinguishes cylindrical §2C.3.3.1 from spherical §2C.3.3.2. Its sphere formulas at E = 1 give **796.8127 psi** and **7,530 psi**, confirming that the application used the wrong geometry. Source pages 99–100 / printed 2C-9–10 were visually inspected. These comparison values establish the mismatch; the current feature should refuse unsupported geometry rather than silently add another component method.

**Fix/acceptance:** use an explicit physical-geometry capability shared by UI and backend. Test sphere variants and legitimate cylindrical alternate routes, not only a flat plate. [Detailed proof C2](evidence/codex-review-09933-09940-20261024/controls/FINDINGS.md).

### R-58 · P1 · Malformed load-case stresses disappear and the case is reported assessed

**Related:** UI-003. **Locations:** `web/app.js:2948–2951`; `backend/ffs/engine.py:348–356`.

The form serializes any nonblank polynomial that is not five finite numbers as `null`. On the reviewed plate fixture, entering `100000,0,0,0,typo` sends no primary override. The server returns that named case complete/within-envelope with empty `overrides` and `applied_to`, at base Lr **0.7261269**. The correctly entered 100 ksi case instead has Lr **3.6306346**, outside the envelope. The new backend consumption check cannot inspect input erased before it reaches the API. This was reproduced through the actual browser form and request.

**Fix/acceptance:** distinguish empty/inherited from malformed/nonempty. Keep the text, show a field error, and block run/save until repaired. Test primary and secondary polynomials, wrong lengths, missing middle values, nonnumeric and nonfinite tokens. Valid loads must still reach the solver's real route fields. [Detailed proof C3](evidence/codex-review-09933-09940-20261024/controls/FINDINGS.md).

### R-59 · P1 · Circumferential arbitrary-stress routes apply the longitudinal residual profile

**Related:** UI-014. **Locations:** `backend/ffs/properties.py:70–89`; `backend/app.py:1560`; `backend/ffs/arbitrary_engine.py:28–47`.

The Annex 9D target guard recognizes the explicit circumferential route block but not arbitrary families `cyl_circ_semi` / `cyl_circ_360`. The new menu therefore offers a longitudinal seam's perpendicular profile and refuses the correct parallel direction. The accepted result explicitly records a **longitudinal flaw**, §9D.6.1 / Eq. 9D.22, for a circumferential crack.

For sample 53 (KCSCCL3), the wrong profile produces residual K **22.0479 ksi√in**, Kr **0.713692**, within-envelope. At the same resolved residual yield of 48 ksi with no attenuation, the orientation-matched §9D.6.2 / Eq. 9D.25 uniform profile gives residual K **50.1823 ksi√in**, Kr **1.575304**, outside-envelope; primary K and Lr are identical. The correct Annex 9D parallel input returns 422, while the incorrect input returns 200. The supplied PDF pages 825–826 / printed 9D-7–8 were visually checked. This is a numerical FAD reversal; the fixture's separate Level 2/engineering-acceptance restrictions still apply.

**Fix/acceptance:** normalize physical geometry and crack orientation before both profile validation and menu generation. Exercise equivalent direct and arbitrary circumferential routes with positive and negative direction cases, and review the other arbitrary families for the same dispatch omission. The guard gap predates U3, but U3's new menu now endorses it. [Detailed proof C and HTTP fixtures](evidence/codex-review-09933-09940-20261024/applicability/FINDINGS.md).

### R-60 · P1 · Incomplete templates still overwrite the route selected by the user

**Related:** UI-007. **Locations:** `backend/templates.py:62–68,92–112`; `web/app.js:2201–2210,2455–2472`.

Route matching relies on full numerical model validation. A cylinder declaration with an actual plate calculation and `thickness=null` is accepted as a template with an empty route; supplying thickness = 1 makes that same contradiction reject. In the browser, the accepted incomplete template displays and selects the longitudinal-cylinder route, but Start applies its plate block afterward. The active geometry becomes plate while its title remains cylinder and its validated selection is cleared.

**Fix/acceptance:** validate structural route facts independently of numerical completeness. Reconcile old templates before applying them and avoid taking a stale selection as the declaration when saving after a route edit. Both complete and incomplete contradictions must refuse; matching incomplete templates must remain usable. Verify selected route, actual geometry, header and serialized selection agree. [Exact fixture and proof TR-1](evidence/codex-review-09933-09940-20261024/transitions/closure.md).

### R-61 · P1 · Full-extent tee declarations still calculate finite semi-elliptical cracks

**Related:** UI-013. **Locations:** `backend/ffs/solution_guide.py:269–289,403–430`.

The special surface-tee branch bypasses the new extent filter. Declare a flat-plate tee, surface crack, **full extent**, polynomial loading: the UI offers `fillet_general` / finite KPSCE2. The API calculates it using the sample's finite dimensions and records `solution_consistent=true`. The same problem was reproduced for longitudinal-cylinder, circumferential-cylinder and sphere tee variants.

The supplied §9B.3.5 / PDF 532 identifies KPSCE2 as semi-elliptical with its finite a/c range. No approximation or conversion to an infinite/full-circumference flaw is recorded.

**Fix/acceptance:** apply extent checks to every candidate branch and selection validator. Offer a supported infinite/360° route or refuse the declaration; any engineered approximation needs its own explicit basis. Test all four attachments against finite/full extents through guide, UI and calculation. [Detailed proof A](evidence/codex-review-09933-09940-20261024/applicability/FINDINGS.md).

### R-62 · P2 · Toughness saturation disables a legitimate temperature load-case field

**Related:** UI-003. **Locations:** `backend/ffs/engine.py:287–316,351–354`; `web/app.js:3001–3015`.

The +15° perturbation check equates unchanged output with an unused input. For an indexed KIC curve capped at 100 ksi√in and base temperature 300°F, it disables Temperature. A 350°F case is refused as unused, while a −100°F case on the same route is valid and changes Kr **0.2252311 → 0.6255377**. The disabled UI prevents entering that meaningful case. Browser and engine reproductions confirm the distinction between a cap and a missing dependency.

**Fix/acceptance:** availability must follow route/provider semantics; perturbation can be a diagnostic. Supported parameters remain available at caps, constant table segments, zero loads and symmetry points. Verify both capped and uncapped temperatures, including an unchanged but valid hot case. [Proof C4](evidence/codex-review-09933-09940-20261024/controls/FINDINGS.md).

### R-63 · P2 · Both valid tee residual directions are disabled

**Related:** UI-014. **Locations:** `backend/ffs/properties.py:110–126`; `web/app.js:2638,2913–2923`.

For non-butt welds the choice generator probes `direction=None`, then serializes no directions. The tee form nevertheless has perpendicular/parallel choices, so both become disabled and the default is flagged invalid. Both directions calculate successfully on ring, fillet-toe and plate examples. The ordinary plate UI reproduces the false warning and unusable choices.

**Fix/acceptance:** enumerate the actual schema's tee direction dimension and verify valid options as well as forbidden combinations. This menu-contract regression is distinct from R-59's wrong physical profile. [Proof B](evidence/codex-review-09933-09940-20261024/applicability/FINDINGS.md).

### R-64 · P2 · A reference example's FAD basis depends on the previously active route

**Related:** UI-008 follow-up. **Locations:** `web/app.js:250–264,3171–3175`.

`clearRouteState` derives the newly route-aware FAD default before clearing the old route discriminators. Opening Example 9.5 from a hole route correctly removes the hole, but submits Table 9.3 instead of the published interaction values. Opening it from a fresh context uses `published_example`. Seven of nine reference examples differ numerically at rounding scale; no status flips were found. For Example 9.5, base Kr changes from **0.8893887087** to **0.8893886035**. This violates the fixed reproduction basis promised in Reference, rather than demonstrating a large numerical error.

**Fix/acceptance:** derive defaults after clearing old state or solely from the destination example. Each reference example must produce identical settings/results from every supported prior route. [Proof TR-2](evidence/codex-review-09933-09940-20261024/transitions/closure.md).

### R-65 · P2 · Typing a non-unit cutoff leaves Eq. 9.23 selectable

**Related:** UI-018. **Locations:** `web/app.js:3162–3168,3532,3824–3827`.

The dependency is correct when rendered, but editing the numeric entered cutoff only invalidates results. Enter 0.9 and select Eq. 9.23 without changing tabs: the option remains enabled, no repair message appears, and Run returns 422. The added author test changes the cutoff basis selector, which rerenders, so it misses this path.

**Fix/acceptance:** update dependent options and conflicts immediately on numeric edits, retaining focus. Test 1→0.9→1, lowering the cutoff after selecting Eq. 9.23, redundancy changes and Method B. [Proof TR-3](evidence/codex-review-09933-09940-20261024/transitions/closure.md).

### R-66 · P2 · Changing an active sample's route retains its old guidance

**Related:** UI-024. **Locations:** `web/app.js:2383–2425,3564–3659`.

Start sample 01, then change Component to Flat plate in the active editor. The sample panel and cylinder autofill remain. Detachment works in the start dialog and on a unit switch, but not at this editor boundary; `fillSampleStep` checks units rather than route identity. Browser execution confirms the stale guide after the route change.

**Fix/acceptance:** detach guidance on defining editor changes or validate a source-route fingerprint before displaying, filling or comparing the sample. Test component, shape, orientation, loading and candidate changes after Start; preserve normal non-defining learning edits. [Proof TR-4](evidence/codex-review-09933-09940-20261024/transitions/closure.md).

## Original UI closure ledger

“Closed” below means the reported defect is resolved in the examined paths. It is not acceptance of every source formula reachable from that UI.

| Original IDs | Independent disposition |
| --- | --- |
| UI-001 | Partial: original material/FAD conversion fixed; R-56 remains. |
| UI-002 | Closed: sample units locked and later unit changes detach guidance. |
| UI-003 | Partial: valid plate override now reaches its real load; R-58 and R-62 remain. |
| UI-004 | Partial: plate refused; sphere still admitted, R-57. |
| UI-005, UI-006 | Closed: ring geometry and pressure-only loading constrained. |
| UI-007 | Partial: normal start-dialog detachment works; incomplete-template bypass R-60. |
| UI-008 | Missing-block reset fixed; destination-default ordering still needs R-64. |
| UI-009 | Closed: dirty saved draft gets the discard/cancel guard. |
| UI-010, UI-011, UI-012 | Closed: hole mapping, integrated nozzle/tee route availability, and circumferential force/moment path. |
| UI-013 | Partial: original nozzle mismatch refused; full-extent tee exception R-61. |
| UI-014 | Partial: original forbidden combinations withheld; R-59 and R-63 remain. |
| UI-015, UI-016, UI-017 | Closed: generic FAD default, visible Annex 9I conflict/removal, example-only property preset. |
| UI-018 | Partial: rendered constraints correct; live numeric edits need R-65. |
| UI-019, UI-020, UI-021 | Closed in reviewed paths: Walker exponent, preservation of initially disabled controls, explicit library E destinations. |
| UI-022, UI-023 | Closed: outside reproduction template action withheld; fetch failures distinct from empty with retry. |
| UI-024 | Start-dialog behavior fixed; active-editor sample detachment needs R-66. |
| UI-025, UI-026 | Closed for workflow availability and the ordinary “ring” search collision. |
| IA-01, IA-02 | Closed for requested navigation/template presentation. Home, Learn, Reference and Tools were inspected at 1440 px and 390 px; links/history and assessment Tools toggle passed. Private-template finder search remains explicitly deferred. |

The unconfirmed UI-020 asynchronous lock race noted in the controls subreview is **not** included as an actionable finding. It needs a reachable browser ordering before being counted.

## Verification and source evidence

Independent execution against the frozen release:

- Python full discovery: **1,116 run**, **1,105 passed**, **8 skipped**, with **three PDF-dependent failures/errors inside the sandbox**. Those exact three passed outside the sandbox with the same frozen code in **4.677 seconds**. This is a full run plus targeted environment-corrected reruns, not a claimed single clean full run.
- **66 JavaScript tests passed** and the real helper-to-API contract check passed.
- **18 release browser regression tests passed** independently. Ten additional browser counterexamples reproduced the UI defects above; one additional visual test captured eight desktop/mobile views. One counterexample initially timed out on a mistaken review selector; its corrected targeted rerun passed. That harness error is not an application finding.
- The six earlier engineering counterexamples all reproduced against 0.99.40.
- Capability review examined **2,432 declarations**, **1,760 candidate rows**, **66 targeted calculation attempts** and isolated HTTP cases, including newly offered nozzle routes and remaining-life availability. Expected refusals were retained. This is not exhaustive numerical-domain validation.

Saved author logs were separately checked against the four UI-release commits and their manifests:

| Release | Python run / SQLite skipped / PostgreSQL skipped | JS passed | Browser passed |
| --- | --- | --- | --- |
| 0.99.37 | 1102 / 8 / 10 | 66 | 194 |
| 0.99.38 | 1112 / 8 / 10 | 66 | 195 |
| 0.99.39 | 1116 / 8 / 10 | 66 | 204 |
| 0.99.40 | 1116 / 8 / 10 | 66 | 208 |

The raw logs support these counts; recorded PostgreSQL log hashes match. Application/test source hashes match the commits. Each manifest again has a single documentation-only difference: its evidence-index document acquired the link to that manifest after capture. The full PostgreSQL and 208-test browser suites were **not independently rerun**. They remain author verification, now audited. The earlier errata/kernel source review remains as recorded; no new errata-implementation defect was found in this closure pass.

Source checks for new mapping findings used the supplied 2021 PDF, SHA-256 `1935bc585d0e1987a73e60b54d98e26b9c1a53c28dd43de99ff5ce16f8545a66`, with rendered pages 99, 100, 532, 825 and 826. Hashes and local render paths are indexed; copyrighted source-page images are not copied into the review evidence package. The project's publication-status limitation and pending PE confirmation of recorded decisions remain unchanged. Independent software review does not grant engineering acceptance.

## Implementation handoff to Claude

1. **Address wrong-result paths first:** R-50–52, R-56, R-58 and R-59. Preserve the supplied fail/pass, unit-invariance and governing-case counterexamples as independently grounded regression cases. Version changed numerical behavior and preserve immutable old results.
2. **Make route identity authoritative:** R-57, R-60 and R-61. Resolve component geometry, flaw form, extent, orientation and loading once; validate incomplete templates structurally; share those facts with selection validation, add-on eligibility and residual-profile dispatch. Numeric input relevance must not substitute for applicability.
3. **Repair capability and transition behavior:** R-62–66. Use provider/route dependency declarations rather than local sensitivity as the availability rule. Validate both allowed and refused options and update dependent controls on every relevant input event. Construct destination state before deriving defaults.
4. **Complete remaining engineering scope and honest tracking:** R-53–55. Reopen unfinished P3/P4/P5 work or split accurately bounded capabilities from unsupported branches. Keep the UI ledger distinct from the engineering inventory. Update HANDOFF so it no longer describes both plans as fully delivered while these findings remain open.
5. **Deliver a frozen repair revision:** include a per-ID disposition, exact requests and independent expected values, affected historical-result notes, source/decision provenance, full relevant regression evidence, and targeted browser/report/archive checks. Request independent closure review against that revision. PE confirmation is a separate engineering workstream and does not resolve these software defects.

Evidence and rerun instructions: [review package README](evidence/codex-review-09933-09940-20261024/README.md). No implementation changes are included.
