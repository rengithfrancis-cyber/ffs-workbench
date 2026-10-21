# Independent closure review — application 0.99.12

21 October 2026. Reviewed **258686eea8a5a8dfad8cba29b6a162ec668065c9**, following
[CODEX_REVIEW_REQUEST_09912.md](CODEX_REVIEW_REQUEST_09912.md), against the counterexamples retained with
[CODEX_REVIEW_09911.md](CODEX_REVIEW_09911.md). Application 0.99.12, engine 0.51.0, schema 13.
Claude remains the implementation owner; Codex changed review notes and isolated review artifacts only.

**R-20–R-27 are closed for their reported defects. One additional Medium finding, R-28, remains open.**
The arbitrary-stress array bug in R-24 is fixed. The additional finding concerns how the template assigns Method B material
data to a step, which prevents the corrected array walker from reaching that data when material values are unkept.
This is not an unconditional clean release review or professional engineering acceptance.

## Closure results

| Finding | Independent result |
|---|---|
| **R-20 — closed** | The original pressure counterexample now refuses without a supplied primary linearisation. With sourced σm = 27000 psi and σb = 600 psi, changing the unused polynomial from zero to 100000 psi leaves Kmat, Lr, both Kr values and the verdict identical. Source review confirms pressure families return no inferred polynomial; the polynomial-family regression and existing US/SI hand checks pass. |
| **R-21 — closed** | The original KPHSC2 and KPSCE3 requests refuse with their route named instead of receiving Table 9H.3. Eligibility now rejects every component adapter other than the explicitly supported plate/circumferential paths before table dispatch; their semi-elliptical restrictions and the longitudinal finite-surface restrictions remain. This intentionally does not implement 9H for arbitrary-stress families. |
| **R-22 — closed** | Independently exercised **all six representations**: longitudinal, circumferential, sphere, plate, hole tc1 and hole tc2. Each refuses through both fatigue-growth and remaining-life entry points; saving the remaining-life request returns 422. The common selector recognises the actual adapter shape. The two surface-hole shapes remain outside this through-wall refusal. |
| **R-23 — closed** | Independently built **all 45 pairs using real schema-valid blocks from starter cases**, rather than object-only mocks. Every pair returns 422 with the two-component explanation on both calculate and save. Dispatch checks component exclusivity before property resolution. |
| **R-24 — closed for the reported arbitrary-stress loads** | Unkeeping loads clears every coordinate/stress row to `[None,None]`; request-check identifies the missing stress points. Keeping loads retains the original point values exactly. The new recursive list handling fixes the original shallow-array omission. See R-28 for the distinct material-step mapping gap. |
| **R-25 — closed** | The exact singular API input returns 422 with the denominator explanation. KIC = 19.99 also refuses under the documented project restriction; 20.01 evaluates with 200. The check precedes logarithmic division. Restricting the inverted side is a project/PE decision, not independently established as a requirement of the standard. |
| **R-26 — closed** | The original depth-only through-wall tearing request refuses. With length extension enabled, the original fixture advances c from 1.6 in to 1.62, 1.64 and 1.66 in while leaving depth unchanged. Independently assembled Eq. 9C.47/9C.8 reference-load ratios match all three points exactly: **0.4524049236435112**, **0.4527145399743981**, **0.45302771307458506**. Resistance is therefore credited with actual crack extension rather than unchanged geometry. The chosen c + Δa extension convention still needs PE acceptance. |
| **R-27 — closed** | Independently replayed **all 55 cases through drafts and saved runs**. Every ordinary report and engineering report returns 200; all 55 engineering reports confirm worked-equation reproduction. The four previously failing cases keep their unused depth blank. The combined project report also returns 200. Source review confirms through-wall selection and dimension rendering now cover circumferential and hole representations. |

The R-26 check independently evaluates the reference-stress formula, rather than only comparing Method D with a second call
to the same assessment engine. No new source equation or engineering interpretation was introduced by this review.

## R-28 — Medium — A template without retained material values still retains its entire Method B curve

**Locations:** `backend/ffs/journey.py:41–47`, `backend/templates.py:24–27`; user-facing promise and checkbox in
`web/app.js:2056–2064`.

**Observed:** `step_of` recognises `material` and `material_reference` as material data but omits `fad_curve`. The fallback
classifies every Method B curve field as `solution`. The template's early return therefore preserves its numerical data
before the new recursive array clearing can run. The comment in the fix that material-curve points are cleared is not true
for this real request shape.

**Independent API reproduction:** create a template from the existing synthetic Method B assessment fixture, with
`keep_steps=['geometry','loads','residual']` — **Material and toughness unchecked**. `POST /api/templates` returns 201 and
retains the complete `fad_curve`, unchanged: all **14 stress–strain points**, modulus, yield/tensile strengths and their
source text. The missing-input response asks for scalar yield strength and toughness but no replacement curve data.
After refilling only the scalar material inputs, request-check says **complete**, and a real calculation uses the retained
old curve and its source, `Synthetic benchmark data scaled to the example yield strength.`

**Expected:** keep the selection of Method B, but clear its material-dependent values and evidence when material values are
unkept, then ask for replacement data. If the product intends a separate retention choice for Method B data, expose and
describe that choice explicitly; the current material checkbox promises that unkept values are entered again.

**Impact:** a reusable template can silently carry the previous assessment's material curve into a new assessment despite
the user explicitly choosing not to retain material values. The stored assessment is not mutated. This is a separate path
classification defect exposed while extending the requested R-24 coverage; the original arbitrary-load clearing now works.

**Verification requested for Claude:** create and start a real Method B template with material retention unchecked; inspect
the stored template and outgoing calculation; require replacement points, modulus/strength data and source as appropriate.
Confirm that keeping material data round-trips exactly and that plain Method A templates retain their current behaviour.
Reproduction script and full API/template/missing-input evidence are retained in
`.work/codex-review-09912/material-template-probe.py` and `material-template-results.json`.

## Tests, source binding and execution limits

- Reviewed a fresh Git archive of the exact commit, not Claude's mutable working tree. All **740** files in the author's
  frozen manifest match its snapshot hashes. Runtime code and tests also match the reviewed commit. Its only manifest/commit
  difference is the later documentation update to `docs/ANNEX9A_VALIDATION_RECORDS.md`.
- Independently ran the full Python suite: **941 run, 933 passed, 5 skipped, 3 renderer-dependent failures/errors**. All
  **nine** new closure regressions pass. The three nonpasses are the same local Chromium/PDF limitations as the preceding
  review: `test_issue_bind_rendition_supersede_and_refusals`,
  `test_every_report_has_a_pdf_matching_the_print_pagination`, and
  `test_pdf_carries_the_note_and_the_qualification`. No local full-suite pass is claimed.
- Independently ran **62/62 JavaScript units** and **9/9 frontend/API contracts** successfully. In-process API checks use
  disposable SQLite data set before importing the application. No normal local or hosted workspace was opened or modified.
- Independently retrieved [CI run 39605683398](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/39605683398)
  for exact commit `258686eea8a5a8dfad8cba29b6a162ec668065c9`: **all six required jobs passed**, including PostgreSQL,
  browser, production image and infrastructure. Publish and deploy jobs were skipped.
- Inspected the retained author-run browser results: **162 expected passes**, zero skipped/unexpected/flaky or recorded
  errors; all **162 browser-error attachments are empty**. This is evidence inspection, not a fresh live browser run by Codex.
- The author's PostgreSQL log matches the manifest SHA-256
  `258414947ce3a2920e58afd3efeead0aff4568fcdf339cf033c879402d4b4be0` and records **941 run, 7 skipped, success**. That is
  **934 passed**, not 941 individually passing tests. Its SQLite log records 936 passed and 5 skipped. These author-run
  results are not relabelled independent executions. No fresh PostgreSQL server or printed-PDF layout run was attempted in
  the sandbox with the previously established execution restrictions.
- Test edits retain the numerical hand checks on the now-supported polynomial route, supply a basis for the pressure-route
  browser case, and update expected refusal/version text. They do not remove the original numerical comparisons or convert
  the four report failures into skipped assertions. Saved-study fixture changes reflect the engine version and derived
  fingerprints; no stored customer data or schema migration is part of this fix.

Evidence index: [codex-review-09912.json](evidence/codex-review-09912.json). Independent scripts, exact original inputs,
results, raw test logs, manifest audit and retrieved CI jobs are under `.work/codex-review-09912/`.

## Engineering decisions and remaining status

The two EDR-H51 choices remain for the PEs: the Collipriest restriction below the singular boundary and through-wall Method D
extension of half-length c by Δa. Code review confirms enforcement of the documented choices; it does not qualify them for
every material, geometry or service case. All earlier engineering qualification and platform decisions remain separate.

One clarification for the increment note/comment: the statement that R is fixed by a load block and a Collipriest refusal
therefore occurs only at its first step is not generally guaranteed. `tip_rate` recomputes R from primary and residual/secondary
K at each grown geometry. The present domain check still refuses instead of returning a singular rate if a later step reaches
that boundary; this does not reopen the original HTTP-500 finding.

**Original findings R-20–R-27: closed. New finding R-28: open, implementation owner Claude.** No application implementation,
shared plan, decision register, historical evidence, AWS deployment, tag or release was changed for this independent review.
