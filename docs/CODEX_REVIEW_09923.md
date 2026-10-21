# Independent review: 0.99.14–0.99.23

21 October 2026. Requested by `docs/CODEX_REVIEW_REQUEST_09923.md`.

Reviewed revision: **4e177e6e34b69b9ed7821d593bd2458a08bbea28**, application 0.99.23, engine 0.59.0, schema 13. Range: the ten increments after 0.99.13 (`21d3248`). Claude remains the implementation owner. This review changes no implementation, historical evidence, register entries, acceptance records or deployment.

**Eight confirmed findings: R-29–R-36 (three High, five Medium). Recommend fixing these before promoting this revision to the PE evaluation.** Previous closures R-01–R-28 are not reopened. Independent software review does not establish engineering acceptance or full standard applicability.

## Findings

### R-29 — High — Method C mixes metres and millimetres in the SI plastic-zone correction

Location: [backend/ffs/method_c.py:50](../backend/ffs/method_c.py#L50), especially line 52. Introduced in 0.99.22.

For SI, `K_SR / yield_strength` has units √m, while `inputs.depth` is mm. The function adds the squared ratio directly to that depth. The plastic-zone increment therefore needs conversion to mm (factor 1000), or the entire expression needs a consistent length unit. Annex 9G STEP 12 calls the Part 9 Φ procedure; Eqs. 9.12–9.14 on supplied PDF page 471 require dimensionally consistent effective flaw sizes.

Independent reproduction `method_c_US_SI` converts the complete physical case, including FE stress/J, E, operating stress, K_SR and Kmat. US gives Φ0 = **1.20799093649**, Kr = **0.951116755529**, outside the J-based envelope (limit **0.908319989089**). SI gives Φ0 = **1.00022959469**, Kr = **0.830832525281**, inside. Lr and the envelope ordinate agree. This is a false passing numerical result caused by changing units.

Closure: make Φ0, Φ, Kr and the Method C verdict invariant under complete US/SI conversion with nonzero K_SR; test both constraints and a case near the envelope.

### R-30 — High — A failed Method C run is reported as meeting the Level 3 criterion

Locations: [backend/ffs/engine.py:160](../backend/ffs/engine.py#L160), lines 168–181; Method C attachment at lines 286–290; engineering report outcome at [backend/engineering_report.py:3199](../backend/engineering_report.py#L3199). Introduced by the interaction of 0.99.18 and 0.99.22.

`level_outcome` always uses the original analytic `result.fad`, even when the selected Level 3 method has its own J-based curve and operating point. It changes the level label to 3 and declares the numerical criterion met without consulting `result.method_c`.

Independent reproduction `method_c_criterion_conflict`, operating stress **26,000 psi**, K_SR = 0: Method C gives Lr = **0.957207721189**, Kr = **0.924220258838**, envelope limit **0.653858994078**, status **outside_envelope**. The ordinary FAD remains inside and `level_outcome.criterion` is **met**, with text saying the Level 3 numerical criterion is met. Saving this case through `/api/assessments` returns **201**; its engineering report returns **200** and retains the contradictory results. The HTML is kept as review evidence.

Closure: derive the selected method's level outcome from that method's criterion, or explicitly report it as not evaluated. Retaining a clearly labelled comparative analytic FAD is fine. Check API, saved results, UI, report, and the method-specific documentation/margin summaries; an ordinary FAD pass must not certify a failed Method C result. Also check the same distinction for Methods D and E; this finding's executed counterexample is Method C.

### R-31 — High — Through-wall Method C uses the unused depth instead of crack half-length

Location: [backend/ffs/method_c.py:50](../backend/ffs/method_c.py#L50). Introduced in 0.99.22.

The expression `depth or half_length` chooses any positive depth, including the neutral stand-in filled for unused inputs. A through-wall crack needs the **c** effective-length correction, rather than the surface-flaw **a** correction (Part 9 STEP 10, supplied PDF page 471). The project already recognizes through-wall forms centrally in `through_wall_selected`.

In `method_c_unused_through_wall_depth`, the same through-wall case, c = **1.6 in**, with identical loads, FE data and main-solution Lr, changes verdict when only the unused depth changes: a = **0.1 in** gives Φ0 = **1.38509357275**, Kr = **1.05588552836**, outside; a = **0.9 in** gives Φ0 = **1.04978750259**, Kr = **0.859206904042**, inside. Both requests calculate successfully. Neither number is the governing through-wall length.

Closure: select the effective dimension by crack form, including the nested plate/sphere/circumferential/hole through-wall forms. Verify invariance to blank or arbitrary unused depth, and agreement with a hand calculation using c. This is separate from R-29: it reproduces entirely in US units.

### R-32 — Medium — Trimming the Method C curve loses valid points just below the cut-off

Location: [backend/ffs/method_c.py:46](../backend/ffs/method_c.py#L46), interpolation at line 67; report labels at lines 2722–2724. Introduced in 0.99.22.

The curve drops every FE point above Lr,max before interpolating the operating ordinate. Unless an FE point lands exactly on the cut-off, the last segment below it disappears. A point in that gap receives `kr_limit = None` and is classified outside; the report calls it beyond the cut-off even though Lr is smaller than it.

`method_c_curve_truncated` uses FE data extending beyond Lr = 1 and Kmat = **1,000,000 psi√in** to isolate the boundary defect. Last retained Lr = **0.999282785857**, operating Lr = **0.999641392928**, cut-off = **1**. Kr = **0.0516600451264** is classified outside with no ordinate. Interpolation on the original bracketing FE points gives **0.606279544922**, so the point is inside. Annex 9G STEP 8 calls for the curve to the material cut-off (supplied PDF page 945).

Closure: retain bracketing data for evaluation and interpolate a boundary point when clipping the displayed curve. Distinguish genuinely insufficient FE data from exceeding the cut-off. Test both a point just below and a point exactly at Lr,max.

### R-33 — Medium — New optional blocks bypass template clearing

Locations: [backend/ffs/journey.py:38](../backend/ffs/journey.py#L38), default return at line 53; [backend/templates.py:clear_unkept](../backend/templates.py). Introduced in 0.99.19/0.99.22.

Neither `method_c` nor `annex_9i` has a journey-step mapping, so all its fields fall into the always-kept `solution` step. An API-created template with **only geometry and residual kept** stores the complete old Method C modulus, Poisson ratio, FE stress/J steps, operating stress, K_SR and source; it also retains supplied Annex 9I primary membrane/bending stresses and their basis. In the probe these are **27,000 psi**, **600 psi**, and `Old linearisation`. Both template POSTs return **201**, and the stored blocks equal the originals exactly. Ordinary material and load inputs are cleared.

This is the same class of accidental reuse that R-28 fixed for Method B/D data, newly introduced for these blocks; the old R-28 closure remains valid for its reviewed revision.

Closure: assign these values to the appropriate material/load/residual steps, with a deliberate policy for configuration-specific FE data. Verify the stored template, missing-input list, and a run after refilling only ordinary scalar inputs: excluded FE/loading values must require replacement. Keeping the relevant values should reproduce them exactly.

### R-34 — Medium — Through-wall monitoring limit is derived from an unused depth

Locations: [backend/remediation.py:43](../backend/remediation.py#L43), lines 46–47; [backend/ffs/limiting_flaw.py:105](../backend/ffs/limiting_flaw.py#L105); engineering report at [backend/engineering_report.py:3175](../backend/engineering_report.py#L3175). Introduced in 0.99.21.

The limiting-flaw search correctly grows c only for a through-wall flaw, but the monitoring calculation always subtracts the sizing allowance from its `depth` output. For that mode the output depth is the unused original input or stand-in, not the critical size.

`through_wall_monitoring` with Kmat = **50,000 psi√in** finds a limiting c of **2.124755859375 in**, while depth remains **0.2 in**. With an NDE allowance of **0.01 in**, the monitoring record reports **maximum depth 0.19 in** and attributes it to the limiting-flaw search. The wall is 1 in thick and the crack is already through-wall. Raising Kmat changes critical c to **3.95631790161** or **5.06013631821 in**, but the purported maximum size stays 0.19 in. Supplied PDF page 480, 9.7.2, relates the operational flaw limit to NDE sensitivity/sizing uncertainty; an unused placeholder is not such a limit.

Closure: carry the governing size/dimension from the search and present an appropriately labelled allowance/limit, or explicitly withhold this derived monitoring value for unsupported shapes. Test through-wall reports with blank unused depth as well as surface flaws.

### R-35 — Medium — Changing UI units leaves new dimensional inputs unchanged

Location: [web/app.js:1177](../web/app.js#L1177), the assessment-unit change handler through line 1223. New affected inputs introduced in 0.99.19/0.99.21/0.99.22.

The handler converts ordinary inputs and several existing optional blocks but omits `state.methodC`, `state.annex9i` and `basis.monitoring_plan.sizing_allowance`. The next request gives their unchanged values the new unit interpretation.

Independent Node execution of the exact checked-in handler, with minimal DOM stubs and the real `convertAssessmentUnits`, changes ordinary pressure from **275 psi to 1.89605825562 MPa**. Method C E stays **29,000,000** (now labelled MPa), its operating stress/K_SR and stress/J rows remain unchanged; Annex 9I membrane stress stays **27,000** (now MPa); the sizing allowance stays **0.01** (now mm). Expected E is **199,947.961502 MPa**, membrane stress **186.158446916 MPa**, and allowance **0.254 mm**. This probe executes handlers, not a browser session.

Closure: convert every dimensional value in both directions, including FE J units and K units, or clearly clear/re-request unsupported values. Add a round-trip UI test with these blocks populated and compare the outgoing physical quantities. This is distinct from the backend SI arithmetic in R-29.

### R-36 — Medium — Removing a load case deletes unrelated assessment inputs

Location: [web/app.js:2611](../web/app.js#L2611), also line 2614. Introduced in this range's UI state changes.

Both load-case removal handlers set `limitingFlaw`, `annex9i` and `methodC` to null, in addition to changing load cases. Removing even one case discards independently entered settings. The Level 3 record is retained, so a Method C assessment loses its FE inputs while still selecting Method C.

The independent handler probe executes “Remove all”: all three blocks become null and `level3.method` remains **C**. The per-row handler has the same unconditional assignments, even when other cases remain. The next calculation must refuse missing Method C data, or the user must rebuild it; Annex 9I and the limiting-flaw option silently disappear from subsequent requests.

Closure: mutate the load-case list and invalidate derived results without clearing unrelated user inputs. Verify removal of one of multiple cases and removal of the last/all cases, preserving all three optional blocks and the selected Level 3 method.

## Scope and source review

| Increment | Independent review performed | Outcome |
|---|---|---|
| 0.99.14 | Eq. 9.23 formula/cut-off refusal, Eq. 9.11–9.18 mappings, chart/report choice, changed equation tests | No additional finding; selected Eq. 9.23 agrees with rendered Figure 9.19 note 4 |
| 0.99.15 | Declared exclusions and calculation gate, growth/Level 3 record changes, default-key serialization, scope tests | No additional finding in the changed paths; declarations are not verified engineering evidence |
| 0.99.16 | Datasheet schema, completeness conditions, API/report fields, nonblocking behavior, supplied 9.3.1.3 | The Table 9.2-to-9.1 reading remains an explicit project interpretation; no additional blocker found |
| 0.99.17 | Surface/embedded combination, half-height convention, recategorization, Eqs. 9.8/9.9, rendered Figure 9.8(b)/(c) | No additional finding; combined-flaw exception checked as described below |
| 0.99.18 | Limiting-flaw expansion/bisection/domain labels and level-outcome derivation, Level 1 declaration | R-30 when combined with Method C; R-34 in downstream monitoring |
| 0.99.19 | Averaged coefficients, Eq. 9I.10, primary stress basis, Φ path and peak/average distinction, UI/templates | R-33/R-35; the rendered Eq. 9I.10 is Ḡb = Ḡ0 − 2(a/t)Ḡ1, as implemented |
| 0.99.20 | Circumferential LBB adapter/loading restrictions, limitation/leak-rate declarations, remaining-life STEP 6 records and reports | No additional confirmed finding; leak-rate model and field conditions remain supplied evidence |
| 0.99.21 | Monitoring-size derivation, remediation/documentation state logic, report/basis integration | R-34/R-35; documentation presence checks do not validate the content of engineering notes |
| 0.99.22 | Method C equations, FE slope/σ* construction, units/dimension/envelope probes, selected-method integration, Method E documentation | R-29–R-33/R-35/R-36; Method E is documentation, not an implemented alternative solver |
| 0.99.23 | Negative primary/combined secondary-residual K change, corresponding test replacements, solution-family inventory reconciliation | No additional finding; STEP 8/9 change is supported by the supplied rendered text |

Source: the supplied `API 579-ASME-FFS-1_2021.pdf`, SHA-256 `1935bc585d0e1987a73e60b54d98e26b9c1a53c28dd43de99ff5ce16f8545a66`. Visually inspected rendered pages relevant to this review include 458–459, 465, 471, 480–481, 496–497, 515, 944–946 and 970–971. These readings refer to the supplied copy; they do not establish its publication authority or resolve the existing PE decisions.

Two explicit candidate dispositions:

- **Combined embedded-flaw recategorization: not a finding.** The probe creates individually acceptable embedded flaws whose combined rectangle would meet the near-surface recategorization condition. However, 9.3.6.5(b)(3), rendered page 465, explicitly permits the combined flaw not to be recategorized using its combined dimensions. Do not “fix” this based only on that probe.
- **Replacement of the old negative-K refusal: supported.** Rendered page 471 directs a negative primary K or negative combined secondary/residual K to zero for the FAD. Keeping signed source values while clamping the applicable total matches this reading. The changed negative-K assertions are intentional behavior changes supported by the source, not evidence of arbitrary weakening. This does not independently qualify every unchanged route.

The inventory is internally consistent with its stated categories: **1,576 implemented pending review, 26 partial, 50 reference only; all 1,652 not qualified**. “Zero not implemented” is a mapping/status statement, not full calculation/UI qualification. The declared partial crack-front/weight-function coverage and unresolved 9.4.3.1 interpretation remain visible. This review does not replace the PEs' starter-case and decision-register acceptance.

## Verification and evidence

Independent execution used a fresh git archive of the pinned revision and disposable SQLite paths, with deployment/database environment overrides removed. The user's `data/workbench.sqlite` was not opened. Existing `docs/PE_EVALUATION_LAUNCH_PLAN.md` edits were preserved.

- Python: **988 run, 980 passed, 5 skipped, 2 failed and 1 errored**. The three nonpasses depend on PDF rendering: two PDF endpoints returned 503/no PDF, and an issuance test received `pdf_sha256 = None`. This local run is **not an all-pass result**; no other test failed. Headless PDF production remains unverified independently in this environment.
- JavaScript: **62 passed**. API contracts: **all 9 listed checks passed**.
- New independent probes reproduced all eight findings, including API template creation and saved engineering HTML. UI event handlers were executed with DOM stubs; the full browser suite was not independently rerun here.
- PostgreSQL was not independently rerun here because of the established local shared-memory restriction. Real-server/browser binding restrictions were not bypassed.
- Independently fetched GitHub status for exact commit `4e177e6`: [CI run 39644373230](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/39644373230), six successful jobs (SQLite, PostgreSQL, JS/contracts, browser, production image, Terraform). Publish/deploy jobs were skipped. CI success is corroborating execution evidence, not proof these findings are absent.
- Audited all **nine** authoritative manifests covering the ten increments. Every recorded source hash matches its frozen source snapshot; latest runtime/script/test/web hashes also match the reviewed archive. Logs support the recorded suite totals, browser JSON totals and retained PostgreSQL-log hashes. Latest author evidence: 988 Python/SQLite (983 passed, 5 skipped), 988 PostgreSQL (981 passed, 7 skipped), 62 JS, contracts passed, 171 browser passes. These remain author-generated results. The invalidated separate 0.99.22 verification is not used.

Evidence index: [docs/evidence/codex-review-09923.json](evidence/codex-review-09923.json). Own probes, complete outputs, saved HTML, independent test logs, CI status and the manifest audit are under `.work/codex-review-09923/`. The index hashes these artifacts. Probe scripts intentionally use the immutable temporary source path recorded in `workspace.json`; recreate an archive and adjust that path if the temporary directory has been removed. Run probes only with a disposable database and the environment isolation described above.

Claude should implement fixes and return a closure request against an immutable commit. No tag, release, push or AWS deployment was performed by this review.
