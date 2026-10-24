# U3 independent closure review — d65bd9e / 0.99.40

Read-only review of the frozen snapshot. Claude remains implementation owner. No application files, existing engineering records, or normal database were edited/opened. `probe.py` imports pure engine/guide modules. `api_probe.py` sets a disposable `FFS_DB_PATH`, removes an inherited database URL, and uses TestClient without a listening server. Root owns browser execution; two browser reproduction tests are supplied in `independent-u3.spec.cjs`.

## Closure verdicts

| Finding | Verdict | Evidence and limits |
|---|---|---|
| UI-005 | Closed for original defect | Both ring methods refuse contradictory orientation, extent and surface through selection validation. Correct sample16/17 declarations calculate. Twenty single-axis ring checks cover both methods, including loading. |
| UI-006 | Closed for original defect | Ring candidates are pressure-only. Membrane/bending, polynomial and force/moment declarations are not available and cannot be recorded as an available selected route. |
| UI-010 | Closed | Hole surface maps KPHSC1; corner maps KPHSC2. Samples32/33 calculate with consistent selected methods. |
| UI-011 | Closed for obsolete availability labels | 2,432 nozzle/tee declarations produce no tool_only candidates. Fourteen distinct newly listed arbitrary-stress/circumferential-through route variants calculate with consistent selections, including inside/outside and pressure/polynomial through-wall variants. This does not establish engineering acceptance of a particular nozzle stress analysis. |
| UI-012 | Closed | Circumferential through-wall force_moment is available. Sample29 modified to pressure0, axial force100000lbf and moment5000000lbf·in calculates KCTCC2 and records consistent selection. |
| UI-013 | Partial | Original nozzle finite/longitudinal versus infinite/circumferential mismatch is refused. Finite elliptical replacement calculates. Surface tee general routes still ignore full extent and record finite methods as consistent: finding A below. |
| UI-014 | Partial, new regression | Original ten forbidden combinations pass author closure tests. New choice generation disables both valid tee directions: finding B. It also inherits the independently confirmed arbitrary-family residual target defect: finding C. |
| UI-025 | Closed for workflow availability | Author test exercises remaining life on all55 worked samples against objective declarations; independent checks additionally calculate remaining life on10 new nozzle arbitrary route variants. Ring plus remaining_life returns no finder results, both with ordinary text and exact KRCSCCL1. This is availability verification, not validation of every growth law. |
| UI-026 | Closed for original ring/tool collision | Ordinary `ring` returns ring routes and tool; explicit `tool:ring` returns tool only. Remaining-life filters hold for `ring` and KRCSCCL1. Bare route IDs remain exact matches (e.g. `bolt`); general lexical redesign was not claimed or exhaustively checked. |

## A — P1: full-extent tee declarations still calculate finite surface cracks as consistent

**Baseline locations:** `backend/ffs/solution_guide.py:269–289`, especially274–277; `selection_record` at403–430 accepts the incorrectly derived route.

**Reproduction:** POST `/api/solution-guide` with component=fillet_tee_joint, crack=surface, orientation=longitudinal, extent=full, surface=inside, loading=polynomial, attachment=flat_plate, joint=none. Candidate `fillet_general` is available with `shape=semi_elliptical`, solution KPSCE2. Take sample34 request, add `tee_junction` with junction flat_plate and sourced weld/stress/stiffness notes, and record this declaration/chosen=fillet_general. `/api/calculate` returns200, method KPSCE2, declaration extent full, `solution_consistent=true`. Full requests and response are in `api-probe.json`, record `full extent tee flat_plate`.

The same counterexample calculates for longitudinal cylinder (sample23→KCSCLE2), circumferential cylinder (sample05→KCSCCE2) and sphere (sample43→KSSCCE2). All four are recorded consistent. None of these requests substitutes a small a/c approximation or records that the geometry was approximated; each retains the sample's finite crack dimensions.

**Expected:** derive an applicable infinite/360° route when supported, or withhold the finite route for a full-extent declaration. If a deliberate approximation is supported, require and record its engineering basis instead of asserting literal consistency. Apply extent constraints to every branch, including the special surface-tee branch; do not only filter `listed_candidates`.

**Source boundary:** supplied 2021 PDF532, printed9B-8, §9B.3.5 identifies KPSCE2 as semi-elliptical and §9B.3.5.2(c) specifies finite a/c range0.2–1.0. Rendered and visually verified `applicability/.work/page-532.png`. Other three method shapes are explicit in the route definitions/catalog; no claim that a general approximation is universally prohibited is needed for this confirmed declaration/actual-geometry contradiction.

## B — P2: valid tee residual directions are all disabled by the new menu contract

**Baseline locations:** `backend/ffs/properties.py:110–126`; `web/app.js:2638` and2913–2923.

**Reproduction:** on sample16 ring, sample18 fillet toe, or sample34 plate, request `/api/input-relevance`. `annex_9d_choices.tee_joint.directions` is `[]`. The generator uses `[None]` for every non-butt weld, then removes None while serializing. The tee editor does present perpendicular/parallel `direction` options, and `applyResidualChoices` disables every option not in that empty array and flags the selected default as refused.

Direct calculation with Annex9D tee_joint and each of direction=perpendicular and direction=parallel succeeds on all three samples (six positive calculations). Ring input-relevance and calculate return200 in isolated TestClient. The result clauses are9D.11.1.1 and9D.11.1.2, respectively. This is a confirmed menu/backend contract contradiction and a new0.99.38 regression; it does not rely on interpreting an unsupported source option. Root has a browser test reproducing disabled options and warning from the ordinary plate UI.

**Expected:** include valid tee direction choices in the capability contract and verify actual editor fields against the full request schema, rather than only testing list membership for forbidden weld families. No requirement to change the source formulas follows from this issue.

## C — P1: arbitrary circumferential routes apply the longitudinal residual distribution and refuse the correct direction

**Baseline locations:** `backend/ffs/properties.py:70–89` (only the explicit `circumferential` block dispatches before longitudinal fallback); `backend/app.py:1560` omits arbitrary/hole from route capability input; `backend/ffs/arbitrary_engine.py:28–47` does not normalize Annex9D target by family.

**Reproduction:** take sample53 (arbitrary family=cyl_circ_360, methodKCSCCL3) or sample52 (cyl_circ_semi, methodKCSCCE3). Replace `stress_profiles.residual` with `{mode:'annex_9d',weld:'longitudinal_seam',direction:'perpendicular',yield_strength:38000,source:'Independent closure WPS',applicability_note:'Independent as-welded basis'}`. `/api/input-relevance` offers perpendicular and withholds parallel. `/api/calculate` returns200 and its residual record explicitly says `flaw_orientation='longitudinal'`, `clause='9D.6.1'`, equation9D.22 despite the actual circumferential crack family. The returned polynomial is `[59040,-444912,846768,-415680,0]`psi. Changing only direction to parallel returns422: the fallback says the request is a longitudinal cylinder crack.

**Source-supported expected behavior:** for this cylindrical circumferential flaw at a longitudinal seam, use the seam-parallel §9D.6.2 profile/Eq9D.25, subject to the source's usual applicability and attenuation requirements; refuse the perpendicular longitudinal-flaw profile. Supplied 2021 PDF825–826, printed9D-7/8, expressly distinguish these flaw orientations. Both rendered pages were visually verified; PNGs are in `applicability/.work/`.

**Numerical consequence:** sample53 with the accepted wrong profile has Kres22.0478837ksi√in, Kr0.7136917, numerical status within_envelope. At the same effective residual yield48ksi and no attenuation, the source Eq9D.25 uniform residual profile (entered as a sourced polynomial comparison) gives Kres50.1823439ksi√in, Kr1.5753037, outside_envelope. Primary K and Lr are identical. This demonstrates a material, potentially unconservative result; neither status establishes engineering acceptance.

**Expected fix scope:** normalize physical geometry/orientation for arbitrary families before both Annex9D validation and choice generation. Check plate/sphere/arbitrary families in the same pass; the confirmed defect here is the two cylindrical circumferential families. This guard gap predates0.99.38, while the new UI contract now endorses the wrong direction and disables the correct one. Keep it separate from B, whose root cause is empty non-butt directions.

## Verification and coverage

- Ran10 author tests in `tests/test_capability_09938.py`: all passed (`author-tests.log`). Its sample loop exercises all55 samples.
- Independent `probe.py`:2,432 nozzle/tee declarations (5nozzle positions×3shell declarations;4tee attachments;4crack forms×2orientations×2extents×2surfaces×4loadings). They yield1760 candidate rows:568available,712loading_not_supported,480not_implemented;48distinct available route definitions. Zero tool_only rows. Counts include geometry combinations that properly produce no candidates.
- Independent engine probes:66 calculation attempts, including20ring checks,14new listed route variants,10remaining-life variants,3original/fixed nozzle variants,2hole,1force/moment,4full-extent tee,6tee residual,4wrong/right circumferential residual,2Eq9D.25 comparisons. Expected refusals are retained as evidence, not failed probe execution.
- Five isolated HTTP contract cases in `api-probe.json`; each includes input-relevance and calculate responses. API calls do not save assessments.
- Re-run: `/usr/local/bin/python3 -B <audit>/applicability/probe.py`; then `.../api_probe.py`. The latter opens only its explicitly named disposable SQLite file.
- Scope limits: representative numerical dimensions, not a full numeric-domain grid; no new browser/server launched by this agent; no deployment/engineering acceptance; no independent revalidation of all9B/9C formulas or growth laws. Source evidence is the supplied fixed2021 copy, whose publication footer remains the project's known limitation.

Suggested completion order for Claude: C (wrong physical residual direction), A (contradictory crack extent), B (unusable valid tee direction menu), then rerun the9closure rows and preserve the supplied negative/positive paired probes as regression checks.
