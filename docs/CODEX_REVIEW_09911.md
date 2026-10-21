# Independent review backlog sweep through application 0.99.11

21 October 2026. Codex reviewed the frozen implementation at **ec507f8ad65038a3208495db92439e613b533dfe** (application 0.99.11,
engine 0.50.0, schema 13). Claude remains the implementation owner. The later `8f71828` records the preceding R-19 closure;
it does not change this reviewed implementation.

**Eight confirmed findings, R-20–R-27, remain open: four High, three Medium and one Low. This is not a clean release review.**
The new routes calculate all 55 starter cases, covering 50 named solution codes, but four engineering reports fail and several
optional combinations can give incorrect engineering results. Fix and independently verify the High findings before treating
this build as the next approved engineering evaluation version.

The sweep includes the overdue current-code follow-up to 0.73.1–0.96.0, formal disposition of older report/UI findings, the
existing R-01–R-19 closure chain, and the previously unreviewed 0.99.5–0.99.11 route/form/template increments. Historical
snapshots are not retrospectively certified by testing today's code. Professional engineering qualification, every source-table
cell and every EDR interpretation are not established by this review.

## R-20 — High — Pressure assessments take their constraint correction from an unused stress polynomial

**Location:** `backend/ffs/constraint_9h.py:91–103`, especially the unconditional fallback at line 103.

`primary_coefficients` returns `inputs.primary_stress` for longitudinal pressure families. The pressure calculation instead
derives primary K from pressure; that polynomial is unused there. Annex 9H nevertheless linearises it, changing T-stress and
raising toughness as if it were the actual primary stress. This predates 0.99.5 (the adjustment was introduced in 0.90.1).

**Independent counterexample:** full-pressure inside cylinder, Ri = 20 in, t = 1 in, a = 0.4 in, c = 0.8 in, p = 1350 psi,
temperature −100 °F, zero residual, Master Curve T0 = 0 °F with the fixture's 9H declarations. Changing only the unused
polynomial from `[0,0,0,0,0]` to `[100000,0,0,0,0]` gives:

| Quantity | Zero unused polynomial | 100000 psi unused polynomial |
|---|---:|---:|
| Lr | 0.7361392929789818 | 0.7361392929789818 |
| Kmat, psi√in | 32456.387511967536 | 43274.59006302102 |
| Governing Kr | 0.9456010543330505 | 0.7092105137556101 |
| Numerical verdict | outside_envelope | within_envelope |

Primary K and the actual pressure load are unchanged. At 600 psi and 0 °F the same probe also reproduces unchanged primary K
with primary T-stress changing from 0 to −54660 psi. The records label the latter as linearised from the primary stress profile.

**Required:** derive the actual pressure stress profile with its correct cracked-surface coordinate, or require an explicit,
sourced primary linearisation for this loading. Refuse an unavailable basis. Perturbing an unused polynomial must not change
9H toughness or the assessment verdict. Test inside/outside pressure families and a properly supported polynomial family.

## R-21 — High — New hole and arbitrary-stress routes can receive a cylinder constraint table

**Location:** `backend/ffs/constraint_9h.py:66–86`.

The eligibility exclusions and table dispatch do not handle `hole` or `arbitrary`. Both fall through to the example's axial
cylinder table. An independently executed **KPHSC2 hole** assessment receives **Table 9H.3 — axial internal, cylinder**.
A **KPSCE3 arbitrary-stress flat plate** also receives that cylinder table instead of the plate table. Their separate stress
inputs likewise fall through to the unused cylinder polynomial in R-20. An explicit primary override does not repair the
wrong geometry/table choice.

**Required:** reject unsupported constraint geometries, and explicitly dispatch any supported arbitrary family by its real
component, orientation, surface and shape with the actual stress distribution. Exercise every route with 9H enabled,
including full-circumference/infinite cases that must not acquire a semi-elliptical correction by fallback.

## R-22 — High — Through-wall hole growth advances an unused depth and reports a remaining-life bound

**Location:** `backend/ffs/remaining_life.py:25–33`, `:109–121`; `backend/ffs/crack_growth.py:203–205` has the analogous
top-level-only through-wall guard.

The new through-wall shapes are represented inside `hole`/`circumferential`, while these guards check older representations.
An independently executed KPHTC2 case (Rh = 1 in, c = 0.5 in, t = 1 in, membrane = 1000 psi, zero residual) accepts the
remaining-life block. Paris C = 1e-8, n = 3, target = 1000 cycles produces:

- Initial `(a,c) = (0.3,0.5)`; final `(a,c) = (0.30011913125357764,0.5)`.
- The actual through-wall crack length **does not grow**. The advanced depth is not used by KPHTC2.
- Primary K, Lr and Kr remain unchanged. STEP 6 reports `not_reached_within_target`, life 1000 cycles, with the stated
  lower-bound interpretation.

**Required:** determine growth eligibility from the actual selected shape throughout both growth entry points. Refuse
through-wall growth until an appropriate model is implemented. Test hole tc1/tc2, circumferential through-wall, plate,
sphere and longitudinal through-wall representations through both the API and the remaining-life form.

## R-23 — Medium — A hole selection can be silently ignored when another component block is present

**Location:** `backend/ffs/hole_engine.py:15–19`; dispatch in `backend/ffs/engine.py:281–301`.

The hole validator excludes only circumferential, sphere and plate blocks. The older embedded/nozzle/bar/ring/fillet
validators do not exclude holes either. A request containing a valid hole sc2 block and a valid embedded plate block
calculates **KPECE1**, silently ignoring the hole. Raising the hole's membrane stress to **100000000 psi** leaves governing
Kr exactly **0.06285237902762708**. `POST /api/assessments` saves this conflicting request with **201**.

**Required:** enforce a single active assessment component/geometry before resolving properties or calculating; reject every
conflicting pair with 422. Preserve the intentional base-family plus one component adapter pattern. Test the complete pair
matrix rather than only hole-plus-plate.

## R-24 — Medium — Templates retain nested arbitrary-stress loads when “keep loads” is unchecked

**Location:** `backend/templates.py:19–35`, particularly the shallow list handling at line 33.

`clear_unkept` clears numeric elements of a list but does not descend into nested lists. Building an arbitrary-stress plate
template with `keep_steps=['geometry','material','residual']` keeps
`[[0,12000],[0.25,9000],[0.5,7000],[1,4000]]` unchanged while clearing its source text. The UI calls this a template without
retained loads, but the prior assessment's stress magnitudes are still installed when it is reused.

**Required:** handle nested arrays by field meaning: preserve any intentionally retained coordinate definition and clear
unkept stress magnitudes, or clear the complete point rows and require replacement. Test API creation, template start and
missing-input checks for arbitrary stress, plus other nested numeric data such as material-curve points. A template that
keeps loads must still round-trip unchanged.

## R-25 — Low — A singular Collipriest input produces HTTP 500 instead of a domain refusal

**Location:** `backend/ffs/growth_laws_9f5.py:150–155`.

`POST /api/growth-laws` with the schema-valid cyclic block
`{law:'collipriest',c:1e-10,n:3,threshold:10,k_ic:20,r:0.5,delta_k:12}` returns **500 Internal Server Error**. The logarithmic
denominator is zero because `(1−R)KIC/threshold = 1`. The new integrated-law route calls this same function; the existing
checks do not refuse the singularity with an engineering explanation.

**Required:** validate the equation's evaluable domain before division, return a normal 422 refusal for the tool, and handle
an integration step that reaches the domain boundary explicitly. Test equality and either side without silently substituting
a rate. This finding concerns error handling; it does not dispute the printed tanh expression.

## R-26 — High — Method D can credit tearing resistance without extending a through-wall crack

**Location:** `backend/ffs/tearing.py:68–79`.

The generic option `apply_to_length=False` is accepted for a through-wall KCTCL assessment. The loop then changes only
`depth`, which that solution does not use, but increases JR and Kmat with the claimed extension. Independent full-pressure
fixture adapted to through-wall (`pressure_sif='example_g0'`), Generic CS-1, increments `[0.02,0.02,0.02]` gives c = **1.6 in
at every point**, Lr = **0.45209887234761376** throughout, and Kmat increasing from **134726.50800456127** to
**156867.9955396226 psi√in**. The result changes from outside to inside and reports **stable_tearing at 0.04 in** despite
the actual crack dimension staying fixed. This is an overdue 0.90.0 current-code finding, not a new 0.99.11 change.

**Required:** bind the extension to the actual crack dimension for each supported geometry; reject unsupported options and
geometries. In particular, through-wall tearing cannot use a depth-only extension. Verify a through-wall case by independently
checking the changed crack length, primary K and reference stress, in addition to the JR conversion and outcome string.

## R-27 — Medium — Four valid starter cases cannot open an engineering report

**Location:** `backend/engineering_report.py:299–303`, `:2797–2816`; the common dimension block is called before the
route-specific derivation at line 2294 and again in the fallback at line 3105.

The independent sample replay saves all 55 supplied requests through the real in-process API. All ordinary record reports
return 200, but these engineering reports return **500**:

| Sample | Method |
|---|---|
| sample-28 | KCTCC1 |
| sample-29 | KCTCC2 |
| sample-30 | KPHTC1 |
| sample-31 | KPHTC2 |

These valid requests leave the unused depth blank. The circumferential report selection omits its through-wall crack type;
hole selections use tc1/tc2 while `flaw_dimension_blocks` recognises only the literal `through_wall`. It attempts `fv(None)`.
The worked derivation catches that error and returns None; the fallback repeats the same call outside the catch and crashes.
Existing route-report tests supply a dummy depth, so they do not cover the blank-start payload. This also prevents rendering
an issued engineering report for these records; no issuance mutation was attempted by the probe.

**Required:** normalise through-wall shapes consistently in selection and dimension/report generation, and retain blank
unused inputs in the archived request. Require both reports, project inclusion and issuance rendering to succeed for every
starter payload; do not insert arbitrary saved depths merely to make reports pass.

## Review ledger and older closures

| Scope | Disposition |
|---|---|
| 0.55.1 N1, fixed in 0.73.1 | **Closed independently now.** Executed the actual current `bindGrowth` function with an isolated DOM fixture: ordinary block-source text remains text, numeric input remains numeric, stale invalidation occurs, no typing rerender. Earlier R1 was already closed. |
| 0.68–0.73 report F1, fixed in 0.74.0 | **Closed independently now.** Current FAD reporting passes the 139 archived material ordinates to the chart; labels, cut-off and provenance use the material basis. The original Method B calculation evidence remains valid. |
| 0.68–0.73 report F2, fixed in 0.74.0 | **Closed independently now.** Reviewed recursive rendering and independently reran the stored-value checks for all 16 tool types in the full suite. Nested requests/results, growth history and exact float text are retained. |
| Overdue 0.74–0.96 current-code follow-up | Reviewed increment specifications and the affected report, residual/cut-off, review/policy, materials, load-case, guide, Level 3/9H, rerun/relevance and template paths with current regression execution. R-20/R-26 arise here; R-24 exposes the older template walker with newly integrated nested loads. This is a present-code review, not a new qualification of each historical release. |
| R-01–R-08 | Existing independent closures stand; provenance is the earlier reviews/messages retained in `REVIEW_FIXES_0981_INCREMENT.md`. They are not newly claimed executions in this sweep. E-02 single sign-in remains a design, not implemented functionality. |
| R-09–R-18 | Existing closure in `CODEX_REVIEW_0992.md` stands, with the R-12 commit-time issue closed under R-19. |
| R-19 / residual R-12 | Formally closed in `CODEX_REVIEW_0994.md`; PostgreSQL execution limits and reviewed author evidence remain exactly as recorded there. |
| 0.99.5 outside families | Source/form/table dispatch and independent Eq. 9B.188 anchors checked; existing integration tests pass. R-20/R-21 matter when optional 9H is used. Original bounded outside report reproductions remain bounded. |
| 0.99.6 plate/stress-analysis form options | Adapter, serializer, form and report paths reviewed; focused regressions pass within the full suite. No additional finding in the options themselves. |
| 0.99.7–0.99.9 circumferential through-wall, hole, arbitrary routes | Review complete with R-21–R-24 and R-27 open; all named routes calculate, which does not establish safe optional combinations or complete reporting. |
| 0.99.10 starter cases | All 55 calculate and match their expected stored values; full-retention templates preserve those values; four engineering reports fail (R-27). The samples remain illustrative and need PE qualification. |
| 0.99.11 growth forms and CI follow-up | Rate integration, form payload/restoration and equation branches reviewed. Eighteen independent numerical anchors pass. R-22/R-25 remain relevant. The replay test's wait preserves its final numerical-match assertion. |
| Manifest/test changes | Eight new manifest snapshots match all declared source hashes. The PostgreSQL parity change masks only the printed generated minute and still compares remaining bytes; it does not weaken stored-record or issuance-byte identity. Latest CI has six successful required jobs. |

## Verification and evidence limits

- **Frozen export and disposable data only.** No live engineering database, AWS service, accounts, implementation files,
  shared plans, historical manifests or source evidence were changed. No implementation subagents were used.
- Independent full Python run: **932 run; 924 passed, 5 skipped, 3 renderer-dependent failures/errors**. The three are
  `test_issue_bind_rendition_supersede_and_refusals`, `test_every_report_has_a_pdf_matching_the_print_pagination`, and
  `test_pdf_carries_the_note_and_the_qualification`. The local Chromium renderer produces no PDF. They are not represented
  as local passes or new product findings. An initial run with inherited `FFS_ACCESS=local` also caused three startup-test
  errors; rerunning with that variable unset removed all three. Both raw logs are retained.
- Independent **62/62 JavaScript units** and **9/9 API contracts** passed. Independent starter/template/API replay:
  **55 calculations, 55 retained-template numerical matches, 55 ordinary reports, 51 engineering reports successful**.
- Independent source-equation anchors: **18 passed** across outside pressure and Paris/temperature/modified/Walker,
  bilinear/trilinear, Forman, NASGRO and nonsingular Collipriest evaluations. This is independent arithmetic against rendered
  equations, not merely one product adapter compared with another.
- Visually checked supplied standard PDF pages **473, 530, 531, 550, 593, 594, 785, 790, 900–903, 918, 958, 959**.
  SHA-256 remains `1935bc585d0e1987a73e60b54d98e26b9c1a53c28dd43de99ff5ce16f8545a66`. The source publication status remains
  unverified. No engineering constants or interpretation choices were silently changed.
- Eight manifests, 709–734 source files each: **no missing or mismatched snapshot files**. Retained PostgreSQL log hashes
  match where declared. The latest manifest's only difference from the pinned commit is
  `docs/ANNEX9A_VALIDATION_RECORDS.md` (the follow-up's documentation update). Runtime code and tests match.
- Independently inspected the latest archived browser JSON: **162 expected passes, zero skipped/unexpected/flaky/global or
  result errors, 162 empty browser-error attachments**. This is inspection of author-run evidence, **not a fresh live browser
  walkthrough**. The older growth-law browser log was overwritten; the explicitly superseding `growthlaws-09911-cifix.json`
  run is used instead. The original frozen manifest was not rewritten.
- Independently retrieved [exact-commit CI run 39558339584](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/39558339584):
  **all six required jobs successful**, including PostgreSQL, production image, browser, JS/contracts and infrastructure.
  Publishing/deployment jobs were skipped. CI passing does not invalidate the counterexamples above.
- No fresh PostgreSQL server/concurrency run, Chromium browser run or printed-PDF layout validation was possible in this
  local sandbox. Earlier shared-memory/server/browser restrictions were respected; no alternate runtime was used to bypass
  them. PostgreSQL/browser evidence is explicitly attributed to its actual executor.

Evidence index: [codex-review-09911.json](evidence/codex-review-09911.json). Reproducible probes, complete input/result
counterexamples, 55-case replay results, source-page renders, manifest audit and raw logs are retained under
`.work/codex-independent-review-09911/`.

## Work still requiring another owner

The Codex review pass and historical-finding disposition above are complete; **the eight fixes and their independent closure
are outstanding**, with Claude as implementation owner. Re-run affected saved assessments after numerical fixes; this sweep
did not inventory customer workspaces or alter immutable records.

The PEs still need to qualify the engineering methods, real-case evidence and illustrative starter cases, and decide D-1–D-8
and M-1/M-2. The platform/security owner still needs to decide P-1–P-4. The known Table 9F.2 source-unit inconsistency and
other interpretation choices remain engineering decisions. The coverage inventory still marks all **1652 entries not
qualified**, with **88 not implemented, 159 partial and 14 mapping pending**. Fifty named K routes with samples does not mean
every Annex A–F requirement is implemented or accepted. Enterprise findings E-02 and the remaining issuance/operational gates
must not be marked closed solely because code review ran. The owner deferred adding the hosted second approver; that choice
has not been changed by this review.
