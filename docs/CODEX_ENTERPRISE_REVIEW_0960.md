# Enterprise readiness review of Claude's work through 0.96.0

18 October 2026. Requested by the owner to reassess the project for a commercial SaaS product serving engineering consultancies, with support from two Professional Engineers.

**Conclusion:** retain the existing engineering workbench and make enterprise readiness the next delivery program. It has substantial calculation and workflow capability, but does not yet establish safe confidential hosting, qualified engineering methods, controlled deliverable issuance or an operated commercial service. The next milestone should be a gated consultancy pilot.

The revised objectives and action sequence are in [ENTERPRISE_SAAS_OBJECTIVES.md](ENTERPRISE_SAAS_OBJECTIVES.md).

## Scope and baseline

- Reviewed delivery records spanning the 0.15.0 handoff through 0.96.0, the current plans, coverage inventory, engineering-decision triage, earlier independent reviews, PE postmortem, deployment configuration and selected implementation paths. The evidence index inventories **93 historical delivery/review records**; this is not 93 independently qualified releases.
- Current stable baseline: Git commit `fb02b2c`, application **0.96.0**, engine **0.44.0**, schema **10**, engineering report **2.23.0**. All **583** files matched the latest frozen manifest in both the working tree and the frozen snapshot before the planning edits. The source PDF hash also matched.
- Current evidence record: [codex-enterprise-0960.json](evidence/codex-enterprise-0960.json). Probes and logs: `.work/verification/codex-enterprise-0960/`.
- The targeted probes and tests ran against the frozen source with disposable databases set before importing the application. No normal workspace data, live service, infrastructure or remote repository was changed.
- This is a product, architecture and evidence review with focused implementation checks. It is not a line-by-line audit of every method, a complete security audit, a fresh visual usability study, or independent engineering qualification. All 224 engineering decisions were not independently re-derived.

## What Claude delivered

| Delivery period | Substantial work now present | Enterprise implication |
|---|---|---|
| 0.15.1–0.36 | Eligibility, characterization, heavy-wall/infinite/through-wall methods, 9D residuals, 9E opening area, 9F toughness/growth, LBB and engine integration | Broad reusable numerical foundation with recorded source choices; needs domain-specific qualification |
| 0.37–0.58 | Project shell, report equations/figures, stress profiles, Level 1, circumferential/sphere/plate/embedded/nozzle/bar/ring/fillet paths and saved workflows | Many practical cases are executable; breadth of examples is not complete Part 9 coverage |
| 0.59–0.73.1 | Weight functions, holes, vacuum-ring/residual branches, UI improvements, tool-run archives, Method B and review fixes | Preserves numerical records and supports specialist work; earlier independent review found meaningful defects despite passing tests |
| 0.74–0.80 | Method B and nested-tool report fixes, redesigned reports, residual/toughness improvements, STEP sequence, PE fillet feedback | Important corrections; the PE postmortem demonstrates why source requirements and complete case reports need independent engineering review |
| 0.81–0.85 | Review flags, review events, comments, local identity/audit and workspace policy | Useful collaboration foundations; authorization, independence and acceptance semantics need substantial SaaS work |
| 0.86–0.90.1 | Materials/weld library, load cases, guided method selection, toughness adjustments, Level 3/tearing and 9H constraints | Adds valuable capability and new qualification work; a recorded uncertainty reference is not proof that a required analysis was completed |
| 0.91–0.93.1 | Server PDF/re-run, workbook option mapping, PostgreSQL adapter/migration, container/CI and AWS Terraform | Deployment preparation exists; actual release deployment, security boundaries and recovery still need demonstrated evidence |
| 0.94–0.96 | From-scratch assessment journey, samples, personal templates/company checklists and enterprise wording | Better entry workflow; generic text cleanup introduces a report-integrity problem that should be corrected before release |

Preserve source/dataset fingerprints, immutable results, recorded assumptions, source-example compatibility and the pure calculation modules. The recommendation is to strengthen the existing architecture, not replace it wholesale.

## Confirmed findings and readiness blockers

### E-01 — Release blocker: unauthenticated customer-data reads

**Observed:** `backend/app.py:111` protects only requests classified by `backend/identity.py:is_mutation`. After accounts exist, reading remains deliberately open. The frozen build returned **HTTP 200** to an anonymous client for projects, user lists, audit events, a complete saved assessment and its engineering report. An anonymous project write correctly returned 401.

**Consequence:** deploying this application behind HTTPS does not establish customer confidentiality. A company policy requiring sign-in currently controls changes; it does not close these read paths.

**Required:** authentication and object-level authorization for all customer data and computation/report routes, a small explicit public-endpoint allowlist, controlled first-admin provisioning and project permissions. Verify HTML, JSON, PDFs, exports, comparisons, jobs and logs. Until fixed, use local/anonymized evaluation or a separately established access boundary, not public confidential-data hosting.

Evidence: [identity middleware](../backend/app.py#L111), [identity predicate](../backend/identity.py), [project list](../backend/app.py#L975); synthetic results in `probes.json`.

### E-02 — Release blocker for multiple firms: no organization isolation

**Observed:** one store is constructed per app; schema 10 has workspace-global accounts, policy and library, and projects have no organization/project-membership model. The deployment configuration connects the application to one database. The deployment guide explicitly lists organization-level access as absent.

**Consequence:** adding accounts for another firm would put it in the same workspace. Even within one consultancy, different client projects have no dedicated access membership boundary.

**Required:** choose and verify tenancy before onboarding independent firms. Recommend separate deployment/database credentials for initial pilots, with common automation and one codebase; add project access rules and a trusted organization registry. Shared storage later requires independently verified tenant enforcement across every data path.

Evidence: `backend/app.py:96`, `backend/storage.py:38`, `deploy/aws/app.tf`, [deployment guide](DEPLOYMENT.md).

### E-03 — High: report cleanup alters engineer-authored notes and removes qualifications

**Observed:** `ReportHTML.render` applies global regular expressions to the entire report HTML (`backend/app.py:62`, `backend/display.py`, `backend/ffs/data/display_rules.json`). A synthetic review note was stored verbatim as:

> Probe note: source publication status unverified; pending independent review; PDF 123.

The same text is cleaned to `Probe note:; (see Verification);.` and is not present verbatim in the engineering report. The rules also intentionally remove the source-publication caveat and committee-use notice. Stored JSON remains intact.

**Consequence:** an exported document can misrepresent the author's evidence or qualification and lose context needed by a recipient outside the application. Preserving the underlying JSON does not make the printed representation faithful.

**Required:** restrict presentation changes to application-owned labels. Keep user notes, evidence text and references verbatim; render material source/qualification status explicitly and succinctly in each standalone report. Review old reports through the new renderer and distinguish a new rendition from an issued original.

Evidence: synthetic API review/report probe in `probes.py`; [0.96.0 implementation record](ENTERPRISE_LANGUAGE_0960_INCREMENT.md).

### E-04 — High: “accepted” does not establish independent engineering review

**Observed:** in the frozen build the same approver who saved a record could immediately record `accepted` with no preceding review. All five open evidence flags could be dispositioned `accepted_as_is` with no per-flag justification. `flags_for_record` returns an empty list for tool runs and studies. Role checks exist, but there is no author/checker separation or enforced transition history.

**Consequence:** the recorded state is an application event, not proof of independent checking. The account approver role also administers accounts/policies, which should not automatically confer every engineering approval authority. The engine continues to say `not_evaluated`; there is no evidence of automatic equipment acceptance.

**Required:** PE-approved review/issuance semantics; configurable but explicit independence; no override of mandatory engineering blockers; case-level flags for studies/tools; release bound to specific inputs, engine/datasets, report bytes, evidence and policy. Preserve authenticated identity and append-only decisions.

Evidence: `backend/app.py:586`, `backend/app.py:603`, `backend/reviews.py:14`; successful self-acceptance probe (HTTP 201).

### E-05 — Engineering release gate: qualification and source reconciliation remain open

**Observed:** the current inventory records **49 implemented pending review, 550 partial, 531 mapping pending, 498 not implemented and 24 reference-only items**. Every entry has `not_qualified`; those are inventory labels, not evidence that all implemented calculations are wrong. The source registry still records publication and errata status as unverified. There are **224** engineering-decision rows, while the latest triage describes an earlier 195-entry screen.

**Consequence:** a large test suite or an option-to-route map cannot support a claim of complete or independently qualified A–F coverage. Counts mix clauses, equations, tables and references, so they must not be converted into a product-completion percentage. Some descriptions are stale: the gap table still says through-wall solutions remain under characterization despite delivered through-wall methods.

**Required:** the two PEs prioritize and qualify the intended pilot domains against a controlled issued source; reconcile stale entries and trace mandatory omissions. Escalate source ambiguities to appropriate engineering/rights-holder channels. Preserve the full A–F backlog and distinguish intentionally limited pilots from the complete product target.

Evidence: [gap analysis](PART9_GAP_ANALYSIS.md), [source registry](../backend/ffs/source_registry.py), [triage](EDR_TRIAGE.md), [PE postmortem](POSTMORTEM_PE_REVIEW_2026-10-17.md).

### E-06 — Operational release gate: deployment files are ahead of operating evidence

**Observed:** CI/container/Terraform and PostgreSQL migration work are present. The latest 0.96.0 manifest lists PostgreSQL, image and Terraform checks as not run locally, deferred to CI; it also records the owner's push hold. The AWS increment says no resources were created at that point. This review did not query AWS or remote CI, so current hosted state is unverified.

Further design concerns visible in source: runtime uses the RDS master credential; schema creation/migration runs with application startup; PostgreSQL writes serialize under one advisory lock; PDF generation launches Chromium in the request path without a job queue. These warrant least-privilege, migration, concurrency and workload reviews, not unsupported claims of a measured capacity failure.

**Required:** verify the actual release image and database in staging, separate migration and runtime roles, test secret rotation, resource limits, deployment/rollback and tenant restoration, then record operational ownership and costs. A private data plane, backups and a Terraform plan alone do not demonstrate recovery.

Evidence: [deployment guide](DEPLOYMENT.md), `deploy/aws/database.tf`, `deploy/aws/app.tf`, `backend/db.py`, `backend/pdf.py`, latest manifest.

### E-07 — Commercial product work is not yet defined end to end

The reviewed implementation does not provide firm subscription/entitlement management, customer lifecycle, client-specific project permissions, a complete evidence-file service or immutable issued-report storage. SSO and queued studies are planned. Contracts, rights clearance, support coverage, procurement evidence and a repeatable onboarding service need named owners and acceptance criteria.

These are planning gaps, not criticisms of a local workbench for lacking unrequested features. The expanded enterprise objective makes them part of the product definition. Obtain buyer feedback before building billing automation or promising certification/SLA levels.

## Verification actually performed

| Evidence | Result and limits |
|---|---|
| Frozen 0.96.0 baseline | 583/583 file hashes match in snapshot and pre-edit working tree; governing PDF hash matches |
| Archived Python log | **726 run, 721 passed, 5 skipped**; the manifest labels 726 as “passed”, which overstates passes. No fresh full Python run in this review |
| Archived JavaScript / contracts | 62 JavaScript passes and nine contract checks recorded; logs inspected |
| Archived browser run | 141 expected/passed, zero skipped/unexpected/flaky; all 141 embedded browser-error attachments decode to empty arrays. This is inspection of Claude's run, not a new run |
| Fresh focused report tests | **9/9 passed** against frozen source; cover Method B archived plotting/attribution, US/SI, general/legacy behavior, study envelopes and complete nested tool reports |
| Fresh independent probes | Anonymous reads, refused anonymous write, same-user acceptance and report-note transformation reproduced in process with synthetic data |

The two report findings from [0.68–0.73 review](CODEX_REVIEW_0680_0730.md) were addressed in 0.74.0 and their focused regressions pass on 0.96.0. The broader presentation issue E-03 is a distinct later change. No new printed-PDF visual inspection was performed.

The latest manifest also records all 1,652 inventory statuses as `null`, although the actual dataset has the valid status counts above. Fix the future evidence generator and keep the old manifest immutable. The README's opening engine version was also stale at 0.43.0; it is corrected to 0.44.0 with this planning update.

Initial verification setup issues are retained in the evidence: the workspace `.venv` lacked FastAPI, so existing installed `python3` was used; an initial test selector used the wrong class name and produced three loader errors, then the corrected nine-test run passed. These were review-run setup errors, not application findings.

## Recommended immediate assignment

1. **Claude:** reproduce E-01/E-03/E-04, implement the agreed access/report safeguards and review semantics in bounded increments; propose tenancy and privileged-access design before cloud rollout. Keep qualification status explicit.
2. **Owner and PEs:** hold a kickoff around two real anonymized cases and the actual report. Select the first consultant workflow, method domains, data permissions, reviewer responsibilities and acceptance evidence.
3. **Platform/security owner:** review the isolation/authentication design and verify a staging deployment, backup/restore and release artifact. Engage this expertise separately from the PEs' engineering role.
4. **Codex:** independently review completed fixes and baseline the pilot capability/evidence matrix when requested. Implementation ownership remains with Claude.

The requested planning updates do not change application code, prior manifests, datasets or engineering records. They do not lift the push hold or authorize deployment. The enterprise charter defines the recommended priorities before the previously queued AWS rollout, SSO and studies work.
