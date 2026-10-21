# Independent review: application 0.98.2–0.99.1

20 October 2026. Codex review requested by `CODEX_REVIEW_REQUEST_0982_0991.md` at `53e39c8`.
Implementation range: **`56a0c0b..3f6678e`**. The later checkout commit adds the review request and pointer, not application changes.
Claude remains the implementation owner. This note reports defects and proposed verification; it changes no implementation.

**Result: changes requested. Ten confirmed findings, R-09–R-18: one High, five Medium, four Low.**
R-09 changes a saved assessment's numerical envelope classification and should block promotion of this revision to the PE evaluation.
R-10/R-11 affect new numerical tools. R-12–R-18 concern issuance integrity, provenance and report claims.
The application's `not_evaluated` disposition does not prevent the incorrect numerical classification in R-09.

## Findings

### R-09 — High: interpolate the full reference-stress endpoint at Ri/t = 2

**Location:** [backend/ffs/circumferential.py:314–335](../backend/ffs/circumferential.py#L314), especially lines 328–333.
Introduced in the 0.98.8 pressure interpolation associated with EDR-C117.

For a 360-degree circumferential crack with `1 < Ri/t < 2`, the code evaluates the supposed upper endpoint with `U` clamped to
`Ri/t = 2` but retains the entered geometry in the stresses and section terms. It then labels that value `sigma_ref_ri_t_2` and
interpolates against it. The supplied source's 9C.5.7.1 bullet (PDF page 788, printed page 9C-16) calls for interpolation between
the reference stresses at the two radius ratios. Clamping only U does not calculate the second reference stress.

**Reproduction:** pressure-only, inside surface, `t = 1`, `a = 0.4`, `p = 100`. Independently evaluating the complete endpoints gives
`sigma_ref(1) = 120.2` and `sigma_ref(2) = 215.542864786`; the midpoint must be `167.871432393`. At `Ri/t = 1.5`, the application returns
`140.445242797`, **16.34% low**. The outside-surface case is also wrong: `158.741483932` instead of `186.980822622` (15.10% low).
The inside upper endpoint was additionally evaluated directly from Eqs. 9C.67–9C.70/9C.74/9C.75, not just by comparing calls.

This reaches the saved-assessment route through `circumferential_engine.py` and `engine.py`, despite those callers being unchanged.
A disposable `POST /api/assessments` returned 201 and a subsequent read returned 200 for an inside 360-degree pressure case with
`Ri=1.5`, `t=1`, `a=0.4`, `p=10000`, yield strength `15000`, toughness `80000` in US units. It persisted reference stress
`14044.5242797`, `Lr=0.936301619` and **`within_envelope`**. Full-endpoint interpolation gives reference stress `16787.1432393`,
`Lr=1.119142883`, exceeding this run's `Lr(max)=1`: **`outside_envelope`**. The complete request is in `artifacts/c117-probe.json`.

**Expected fix and verification:** evaluate the whole upper endpoint at `Ri/t=2`, retaining the prescribed dimensionless geometry,
before interpolation. Add independent numeric endpoint/interior anchors for both surfaces and a saved-assessment cutoff-crossing
case. `tests/test_cylinders2_coverage.py` currently checks a blend of the implementation's own endpoint fields; it cannot detect
that the field named `sigma_ref_ri_t_2` is wrong. Revise EDR-C117 and its evidence with the implementation owner and PE.

### R-10 — Medium: temperature factor is outside the exponent in two growth laws

**Location:** [backend/ffs/growth_laws_9f5.py:104–111](../backend/ffs/growth_laws_9f5.py#L104).

The rendered source has Eq. 9F.137 as `C*(R_E*delta_K)^n` (PDF page 900) and Eq. 9F.142 as
`C*((R_E*delta_K)^n - delta_K_threshold^n)` (page 901). The implementation instead calculates `C*R_E*delta_K^n` and
`C*R_E*(delta_K^n - delta_K_threshold^n)`. The latter also multiplies the threshold term by R_E.

**Reproduction:** `C=3.6e-10`, `n=3`, `delta_K=20`, threshold `1.8`, modulus ratio `1.2`.
`paris_temperature` returns `3.456e-6` instead of `4.97664e-6` (30.56% low);
`modified_paris_temperature` returns `3.453480576e-6` instead of `4.97454048e-6` (30.58% low).
These values feed the tool, its plotted rates and saved tool runs; the pre-existing assessment growth engine is not this function.

**Expected fix and verification:** implement the printed placement of R_E and threshold, with independent numeric anchors using
`n != 1` and `R_E != 1`. Change the assertions in `tests/test_annex9f3_coverage.py:33,39`, which currently repeat the faulty formulas.
Those passing assertions do not establish source fidelity.

### R-11 — Medium: omitted SI yield strength silently becomes 36000 MPa

**Location:** [backend/ffs/models.py:912–915](../backend/ffs/models.py#L912), used by
[backend/ffs/toughness_9f4.py:160](../backend/ffs/toughness_9f4.py#L160) and the existing SI-aware T0 shift calculation.

`ToughnessEstimationRequest` accepts SI requests while defaulting `yield_strength` to `36000.0` regardless of units.
The dynamic T0 adjustment correctly treats SI yield input as MPa. A valid omitted field therefore becomes an enormous SI yield
strength, changing both the temperature shift and calculated toughness without a validation error.

**Reproduction:** `POST /api/toughness-estimation` with `unit_system=SI`, temperature `20`, supplied T0 `-20`, and a dynamic loading-rate
adjustment `k_rate_dynamic=1000`. With yield omitted, status 200, effective yield `36000 MPa`, shift `0.00122036 C`,
`KJc=206.909817 MPa sqrt(m)`. Supplying `248.211262 MPa` (the equivalent of 36000 psi) gives shift `31.7030033 C` and
`KJc=127.635553 MPa sqrt(m)`. The probe includes the required source/applicability text.

**Expected fix and verification:** require assessment-temperature yield strength when an adjustment needs it, or use an explicit
unit-aware default consistent with the product's declared basis. Test omitted and explicit US/SI inputs through the API.
The current browser supplies yield explicitly, so this confirmed defect concerns the API/default path rather than its usual form.

### R-12 — Medium: issuance eligibility and stored report can use different review snapshots

**Location:** [backend/app.py:852–855](../backend/app.py#L852),
[782–790](../backend/app.py#L782), and [877–888](../backend/app.py#L877).

The issuance route reads acceptance/history/comments/policy for eligibility and payload binding, then `render_package` reads
review, history, comments and policy again. No snapshot or revision check spans those reads and the final insert. An append-only
package can therefore bind one review state while printing another, including a return that happened before it was rendered.

**Reproduction:** pause a real issuance request after eligibility reads but before payload construction; another reviewer appends
`returned` with an unresolved-problem note (201); resume issuance. Issuance returns 201, binding accepted event 1/history length 1,
while its stored HTML prints **RETURNED** and the new problem note. This is an internally inconsistent deliverable, not merely a
record that was returned after a coherent issuance completed. A policy/comment race uses the same repeated-read structure.

**Expected fix and verification:** render from one captured snapshot, and atomically verify its relevant review/comment/policy
revisions are still eligible when committing. Retry or refuse when changed. Add deterministic interleaving tests on both supported
databases. Keeping a database transaction open through slow PDF rendering is not the only possible implementation.

### R-13 — Medium: supersession can branch and concurrent first issuances duplicate sequence 1

**Location:** [backend/app.py:859–866](../backend/app.py#L859),
[backend/storage.py:502–515](../backend/storage.py#L502), and `backend/issuance.py:with_supersession`.

The API accepts any earlier issuance of the record as `supersedes`, including one already superseded. Its check occurs before
rendering and outside the insertion transaction. The store calculates `MAX(sequence)+1` without a serialized allocation or unique
record/sequence constraint. These are two manifestations of an unenforced current-issuance/sequence invariant.

**Reproduction:** issue A; issue B superseding A; issue C also superseding A. All return 201. B is `current=false` but has no
`superseded_by`, and its later report lacks a SUPERSEDED mark. Separately, synchronize two first-issuance requests at PDF rendering:
both return 201 with **sequence 1**, neither names a predecessor. Sequential API checks do not protect this interleaving.

**Expected fix and verification:** enforce one current predecessor and a unique monotonically allocated sequence within the atomic
commit. A stale predecessor or concurrent first issuance must conflict or retry against the newly current package. Preserve all
existing immutable bytes; do not repair the problem by editing issued packages. Test stale sequential and concurrent requests on
SQLite and PostgreSQL.

### R-14 — Medium: historical calculations are issued with the current engine provenance

**Location:** [backend/app.py:870–871](../backend/app.py#L870) and
[backend/issuance.py:74–82](../backend/issuance.py#L74).

Issuance passes `development_versions()` into the binding, so `engine_version`, dataset versions and governing source describe
the current installation rather than necessarily the immutable calculation being issued. This contradicts the purpose of binding
the exact record and engine; it can also contradict the archived result printed in the same package.

**Reproduction:** an accepted disposable historical assessment with archived result `engine_version=0.43.0` issues successfully,
but the issuance says engine **0.44.0**. The record was not recalculated. The different historical version was seeded deliberately;
this probe does not establish that the owner's records contain that exact version pair.

**Expected fix and verification:** distinguish archived calculation/source/dataset provenance from current application/report
renderer provenance. Bind each from its own authoritative snapshot. If an older record lacks required provenance, disclose the
absence or require an explicit supported path rather than substituting today's value. Test issuance across a simulated engine/data
upgrade for each record type.

### R-15 — Low: the supported no-PDF path immediately reports an unchanged package as different

**Location:** [backend/app.py:877–884](../backend/app.py#L877) and
[backend/issuance.py:104](../backend/issuance.py#L104).

HTML is rendered before `pdf_note` and `pdf_sha256` are finalized. When PDF generation is unavailable, that stored HTML lacks the
missing-PDF sentence. Re-rendering from the stored issuance payload adds it, so a package differs immediately even when no template,
policy, review or data changed. The UI attributes the difference to changes that did not occur.

**Reproduction:** force `PdfUnavailable('Review forced unavailable')`; issue an accepted assessment (201); immediately list its
issuances. `rendition.identical=false`. Stored HTML hash correctly matches its bytes, but that HTML does not contain the missing-PDF
note. This also explains one failure in the independent full-suite run on a host without usable PDF output.

**Expected fix and verification:** make printable package metadata stable before the canonical bytes are finalized, or keep PDF
availability out of the byte-identity input. Cover available and unavailable renderers explicitly, asserting that an unchanged
package re-renders identically in both supported modes.

### R-16 — Low: tool/study qualification timestamps are not frozen to issuance time

**Location:** [backend/tool_report.py:141](../backend/tool_report.py#L141) and
[backend/study_reports.py:142](../backend/study_reports.py#L142).

Both reports call `qualification_table` without a frozen generation time. Engineering reports already pass the issuance timestamp
(`engineering_report.py:3060–3061`). Tool/study canonical HTML instead changes when the wall clock reaches another minute, causing
the rendition check to report a template/policy/data difference despite no such change.

**Reproduction:** with successful PDF conversion stubbed and all record state unchanged, control only the qualification clock:
same minute yields `identical=true`; next minute yields `identical=false`. Reproduced separately for a tool run and saved study.

**Expected fix and verification:** use the same issuance-time normalization for all canonical package renderers. Assert identity
across minute/day boundaries while retaining a current generation time for ordinary nonissued prints where appropriate.

### R-17 — Low: a different report format claims byte identity with the issued package

**Location:** [backend/app.py:803–807](../backend/app.py#L803),
[906–911](../backend/app.py#L906), and `backend/issuance.py:mark`.

`issuance_for` compares the canonical engineering package for an assessment, then passes that result to the separate saved-run
`/api/assessments/{id}/report` renderer. The latter prints **RENDITION, bytes identical to the issued package** although its layout
and served bytes differ. The canonical engineering comparison may be correct; the claim attached to this other artifact is not.

**Reproduction:** issue an accepted assessment with PDF success stubbed. Its canonical comparison reports identical; fetch the
saved-run report. It carries the identical-bytes claim while the stored package is the distinct engineering-report format.

**Expected fix and verification:** scope the message explicitly to the canonical-package comparison, or compute identity for the
actual claimed format. Do not describe a marked rendition's entire served bytes as equal just because an unmarked canonical
reconstruction matches. Cover both assessment report endpoints and clarify the UI's corresponding print claim.

### R-18 — Low: issuance omits the post-account missing-author backstop

**Location:** [backend/issuance.py:42–43](../backend/issuance.py#L42), called from
[backend/app.py:855](../backend/app.py#L855). Compare the existing review guard at `app.py:709–710`.

The R-06 review backstop correctly refuses an unattributed record saved after accounts existed. New issuance only checks author
separation when `author_user_id` is truthy; it never applies `saved_with_accounts`. A previously accepted post-account orphan can
therefore be issued by its original saver even under a policy requiring separation. The statement then incorrectly treats the
missing author as a record saved without an account.

**Reproduction:** construct the historical R-06 state on disposable SQLite: an unattributed record created after the first account,
with an existing accepted review. As the original saver, another review is refused with 403 and the save-again instruction; issuance
returns 201 with `verified=false` and the saved-without-an-account statement.

**Expected fix and verification:** reuse the author-required guard for issuance, preserving the explicitly unverified treatment
of genuine pre-account legacy records. Cover all three record types. Current transactional saves remain protective; this does not
reopen the fixed atomic-save defect. Severity is Low because an authenticated approver and an already accepted historical orphan
are required; no such orphan was established in the owner's workspace. The authorization bypass is independently reproduced.

## Source readings and coverage conclusions

The source checks used independently rendered pages of the registered `API 579-ASME-FFS-1_2021.pdf`, not the author's page images.
PDF page numbers below are one-based. They establish fidelity to this supplied copy, not its publication/errata status or engineering
qualification. Its committee-use status remains relevant as already printed by the product.

| Requested reading | Independent result |
|---|---|
| EDR-C123, 9B.14.4 | The printed forms on PDF 568–569 match the implemented crack-front diagnostic. The stated consistency problem is reproducible. The diagnostic remains outside the FAD; endpoint FAD results are not replaced with it. Keeping 9B.14.4 partial is appropriate pending source/PE resolution. |
| EDR-C126 | PDF 877–878 really cites the shelves recorded in the decision. Curve A at 36 ksi produces about 85.770382 F by that clause path; the alternate lower shelf and 73.8 ft-lb upper shelf give 89.404976 F, matching the 89.4 F table entry. Printing the two paths separately is honest; neither path should silently become a qualified correction to the source. |
| EDR-C127 | The 12/120 wording on PDF 882 and 15/150 on PDF 889 really differ. The printed Weibull/median paths on 883/888 support the recorded rounding discrepancy. Table 9F.2 dJ/da cells on 917 were transcribed faithfully. **Additional source question:** its 508.8 ksi versus 292 MPa values are not equivalent (508.8 ksi is about 3508 MPa). This is a supplied-source inconsistency, not a demonstrated transcription defect. Record and resolve which basis is admissible before engineering reliance; do not silently repair either column. |
| EDR-C128 | PDF 903 prints the undefined Collipriest factor as recorded; there is insufficient source support to silently replace it with a familiar alternative formula. The Table 9F.6 US/SI equation-reference comments differ on 921–922. Reading Table 9F.9's `1.51-11` as 1.51E-11 is supported by the SI conversion (2.63E-10 gives about 1.511035E-11 US). Numeric cells in Tables 9F.6–9F.10 were visually compared. The separate implementation defect R-10 is not excused by these recorded ambiguities. |
| C116–C121 and other samples | R-09 refutes the C117 upper-endpoint choice. The sampled heavy-wall discontinuity in C119 is source-supported and already disclosed, not a newly demonstrated coding defect. Plate Eqs. 9B.187/188, long-crack sphere blending, residual-stress forms and selected table nodes matched the inspected source. Unspecified interpolation choices still need PE agreement. |

The request's opening assertion that every annex inventory item is `implemented_pending_review` or `reference_only` is too broad:
**123 annex items remain `partial`** (100 solutions, 22 equations, one clause). This is visible in the inventory and compatible with
the plan's allowance for documented partial implementations; it must not be described as every solution being fully implemented.
No annex item remains `not_implemented` or `mapping_pending` in the checked inventory. Coverage modes and generated validation records
keep engineering qualification separate. The new metadata does not close the pending Part 9 work.

All changed source hunks were reviewed; source validation was selective, not an independent calculation of every equation or every
table cell. In particular Table 9B.1 was sampled, Table 9C.3's 20-node structure and selected values were checked, and Table 9C.4's
140-node structure and selected values were checked; this is not independent verification of all 280 values in that last table.

## Roles, migration, immutability and test assertions

- The inspected account/review/policy/issuance routes enforce the administrator/approver split on the server. The existing tests
  cover administrator-only refusal of engineering actions, approver-only refusal of account/policy actions and the combined role.
  They passed in the independent Python run. No additional direct role bypass was confirmed.
- The owner's `data/workbench.sqlite` was opened only through SQLite `mode=ro` for a backup. Only the disposable backup was passed
  to the new store. Schema 11 upgraded to 12; full-row comparison preserved all 16 pre-existing nonuser tables. That workspace has
  **no accounts**, so it supplies no real-data evidence about existing approver conversion. Synthetic migration tests cover that
  conversion and confirm newly created approvers remain approvers only. The original database was not migrated or edited.
- Dual-role bootstrap is a reasonable explicit pilot convenience when one person must administer the workspace and act as an
  approver. For a firm rollout, prefer named administrator and engineering principals with deliberate role assignment. An
  administrator can create/reset approver accounts by design, so this split limits direct API actions; it does not isolate the
  system from a malicious account administrator. The bootstrap choice remains the owner's decision, not a new defect.
- Stored HTML was returned byte-for-byte with a matching recorded hash in the disposable issuance probes. The SQLite append-only
  protections were covered by the existing test suite. PostgreSQL trigger/TRUNCATE behavior was source-reviewed and has green CI,
  but was not independently executed against PostgreSQL here. SQLite has no TRUNCATE operation. R-12/R-13 concern what is committed,
  not an ability to edit already stored package bytes.
- No weakened role gate, blanket expected-error exception or removed Part 9 pending pin was found in the inspected test edits.
  The binary migration comparison and issuance-file SHA column change are appropriate for the new schema. Browser tab-count and
  Charpy-difference changes follow the new UI. However, the R-09/R-10 formula assertions mirror implementation choices and need
  independent anchors. Passing them does not validate those choices.
- Historical saved fixtures and source-template checks passed in the Python suite, but they do not establish that all new inputs
  retain old results. R-09 explicitly demonstrates that a shared calculation helper affects saved assessments.
- Eighteen frozen manifests and ninety referenced log paths were checked for existence and supplied log hashes; those hashes
  matched. The latest source snapshot differs from the checkout in the subsequently regenerated validation page and updated
  NEXT_INCREMENT pointer, not application source. No evidence was fabricated or rewritten to make the review pass.

## Independent execution and limits

| Check | Observed result |
|---|---|
| Full Python suite, isolated SQLite, system `python3 -B -m unittest discover -s tests` | 895 run in 34.176 s: 886 passed, 5 skipped, 3 failures and 1 error. Three unsuccessful checks require usable PDF output; one is the supported no-PDF identity defect R-15. This is **not** a fully passing local run. |
| JavaScript unit suite | 62 passed. |
| API/frontend contracts | Passed with the system Python bridge. |
| Focused numerical suites | 93 tests in the broad annex review and 32 Annex 9F tests passed; the independent probes still reproduced R-09–R-11. |
| Issuance suite with explicit PDF byte stub | Five existing tests passed; the additional deterministic API probes reproduced R-12–R-18. The stub validates binding/control flow, not Chromium output or PDF layout. |
| Real workspace read-only backup | Schema 11 to 12 on the copy only; all pre-existing nonuser rows preserved, no source accounts available for role-conversion evidence. |
| GitHub CI for `3f6678e` | Independently observed [run 39452876019](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/39452876019) succeeded: all six check jobs green. Image publication and AWS deployment were skipped. |

No independent local PostgreSQL or Playwright run was completed. The local PDF helper produced no PDF in this sandbox; ordinary
PDF endpoint checks returned 503. The source PDF itself was rendered with native PDFKit for visual inspection. CI success is useful
evidence from the author's pipeline, separate from the independent probes and their explicit limitations.

## Evidence handoff and next work

The Codex Security workflow sealed its security subset separately: one Low authorization finding, corresponding to R-18.
R-12/R-13 were reproduced but classified as general issuance correctness rather than separate security privilege-boundary defects.
The remaining numerical/report findings are in this requested review note.

Security report and persistent probe directory on this computer:

```text
/Users/Jackie/.codex/state/plugins/codex-security/scans/ASME-software/3f6678e2982ecfde05e972aeaffbdf0185fdfc5a_20261020T161304Z_ppm1_zi7/
  report.md
  artifacts/c117-probe.py
  artifacts/c117-probe.json
  artifacts/annex9f-probes.py
  artifacts/annex9f-probes.log
  artifacts/issuance-review-probes.py
  artifacts/issuance-review-probes.log
  artifacts/python-full.log
  artifacts/javascript.log
  artifacts/contracts.log
  artifacts/migration_probe.py
  artifacts/migration.log
```

Run probes from the repository root with `PYTHONPATH=.` and system `python3 -B`; copy scripts into a new review scratch directory
first. The three defect-probe scripts create disposable databases and set `FFS_DB_PATH` before backend import. Their headers state
the PDF stub where used. The migration script is evidence of the one-time read-only-copy check, not a request to rerun against live
data. Do not use the original workspace for fixes or reproduction.

Claude should fix R-09 first, then R-10/R-11 and the issuance snapshot/supersession/provenance defects, retaining each finding's
independent regression case. Follow with the identity/report fixes and R-18's shared author-attribution guard. Rerun both database
suites and browser/PDF checks, then request independent closure against the exact resulting commit. PE source decisions remain
separate from code-defect closure and engineering acceptance.

No implementation files, existing evidence, source PDF, launch-plan edits, tags, releases or hosted resources were changed by this
review. This note is left for the implementation owner to commit with the project record.

Workbench-reported scan usage across four contributing threads: total 37,928,013 tokens; input 37,856,994, including 37,079,168
cached input tokens. These are the tool's measured thread totals, not an estimate of incremental review cost.
