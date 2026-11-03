# Product levers plan — from "not evaluated" prototype to a reviewable engineering tool

**19 October 2026 annex coverage update:** the owner asked to cover Annexes 9A–9F first; [ANNEX_COVERAGE_PLAN.md](ANNEX_COVERAGE_PLAN.md) sequences 0.98.3–0.98.17 and the platform items below resume at 0.99.0.

**18 October 2026 enterprise update:** the owner expanded the product objective to SaaS for engineering consultancies, supported by two PEs. The [enterprise charter and E0–E6 delivery gates](ENTERPRISE_SAAS_OBJECTIVES.md) govern the next priorities. The sequence below is retained as delivery history and feature backlog; its next-version targets do not establish enterprise readiness or override the new access/isolation, report-integrity, engineering-qualification and operations gates. See [the 0.96.0 review](CODEX_ENTERPRISE_REVIEW_0960.md).

Owner decision 2026-10-17: "let's make sure we have a plan to address all. Let's start building." This plan covers every lever
identified in the levers assessment (engineering and product), in bounded increments, in the order that removes the most risk
first. Each increment keeps the standing rules: immutable records, disposition `not_evaluated`, every choice in the decisions
register, full verification and a frozen manifest. Versions are targets; an increment may split if it grows.

## Phase A — gates that would have caught the PE's findings

| Version | Increment | Delivers | Acceptance |
|---|---|---|---|
| **0.81.0** | **Review flags, demo exemplar rule, clause-completeness matrix** | A single `review_flags(record)` function (residual basis, toughness evidence, inspection evidence, load evidence, cut-off basis, tee-junction stiffness, applicability not satisfied) exposed on every saved run, drafts and study cases through the API and shown as a chip in the app and a row in the report summary; a uniform residual stress may carry its source; every demo seed completed so that no demo record carries a flag, enforced by a test; `docs/CLAUSE_COMPLETENESS.md` generated from the demo workspace: for every shipped solution, where each of STEPs 1–12 takes its value from and which Annex route served it. | Test suite fails if any demo report carries a flag; matrix regenerable by script. |
| 0.81.x | Register triage | Every register entry tagged *interpretation* or *omission*; omissions carry a report flag, a roadmap version and an owner-decision line. | Register page shows the tag; `DEMO_READINESS_TODO.md` decision list is the only decision list. |

## Phase B — review workflow and identity

| Version | Increment | Delivers |
|---|---|---|
| 0.82.0 | Review states and sign-off | Schema 6: `reviews` on runs, tool runs and studies with states *submitted → reviewed → returned → accepted*, reviewer name and role, notes, and a disposition per flag (*accepted as is*, *justified*, *needs change*) with text. Reports print the review state, the reviewer and the dispositions; an unaccepted report carries an UNREVIEWED mark on every page. Records stay immutable; reviews are append-only. |
| 0.83.0 | Comments on records | **Delivered** ([REVIEW_COMMENTS_0830_INCREMENT.md](REVIEW_COMMENTS_0830_INCREMENT.md)). Threaded comments anchored to a record and optionally to a report step or section; replies and a resolving comment close a thread; printed as a report appendix; `GET /api/comments/{type}/{id}` returns the JSON. The PE's PDF mark-up moves into the product. |
| 0.84.0 | Local identity and audit log | **Delivered** ([IDENTITY_0840_INCREMENT.md](IDENTITY_0840_INCREMENT.md)). Local accounts with roles (author, reviewer, approver), password sign-in with a session cookie; an open workspace until the first account, then every create, save, review and comment needs a signed-in user and is stamped with the account; role rules for review outcomes; an append-only audit log table and page. SSO comes with the platform phase. |

## Phase C — policy layer

| Version | Increment | Delivers |
|---|---|---|
| 0.85.0 | Organisation policy | **Delivered** ([POLICY_0850_INCREMENT.md](POLICY_0850_INCREMENT.md)); the default cut-off basis and constraints stay user inputs (the policy restricts the cut-off to Figure 9.19 classes instead of setting a default). A policy document (per workspace, editable by an approver): required evidence fields, residual stress at welds must be Annex 9D or a sourced value, toughness must be an Annex 9F route or sourced data, default cut-off basis and constraints, and whether a record with open flags may be saved or printed as accepted. Policy results appear as a `policy` kind in applicability. The demo exemplar rule becomes the default policy of the demo workspace. |

## Phase D — engineering completeness

| Version | Increment | Delivers |
|---|---|---|
| 0.86.0 | Materials library | **Delivered** ([MATERIALS_0860_INCREMENT.md](MATERIALS_0860_INCREMENT.md)): Table 2E.7 / 2E.7M curves (WRC Bulletin 541) plus specification minimums and a constant modulus with provenance; the heat-input class comes from the weld procedure's process (Table 9D.1) or its current, voltage and travel speed. Specifications with yield, tensile and modulus by temperature (Annex 2E tables and the specification minimums), weld-procedure records (process, heat input, PWHT) with provenance; feeds yield, tensile, E, the residual yield and the heat-input class; every value stays editable and recorded. |
| 0.87.0 | Multiple load cases | **Delivered** ([LOAD_CASES_0870_INCREMENT.md](LOAD_CASES_0870_INCREMENT.md)); studies keep their own case lists (a study varies one record, load cases vary the loads of one record). A list of load cases per assessment (pressure, temperature, primary and secondary stresses, residual condition); each case runs; the governing case is reported with a table of all cases; studies and the report follow. |
| 0.88.0 | Guided solution selection | **Delivered** ([SOLUTION_GUIDE_0880_INCREMENT.md](SOLUTION_GUIDE_0880_INCREMENT.md)); the declaration is its own small form on the Method tab rather than the applicability declarations, and a mismatch between the chosen route and the run is refused. From the declarations (component, joint, surface, shape, orientation, loading) to the list of applicable Annex 9B/9C solutions and Annex 9D clauses, with the 9B.12.2 and KFWSCE1 routes side by side; the user still chooses, the record states the alternatives. |
| 0.89.0 | Remaining Annex 9F/9D levers | **Delivered** ([LEVERS_0890_INCREMENT.md](LEVERS_0890_INCREMENT.md)); the 9F.4.6/9F.4.7 adjustments are the printed hydrogen and temper-embrittlement correlations rather than free factors, and 9F.4.8 (electroslag welds) remains. 9F.4.5 dynamic and crack-arrest toughness from the Master Curve shift; 9F.4.6/9F.4.7 degradation adjustments as explicit inputs; 9D.4.2 pressure-test reduction as a quantified user factor; Figure 9.19 note 3 as a justified factor. |
| 0.90.0 | Level 3 | **Delivered in two parts:** 0.90.0 Method D and the Level 3 record ([LEVEL3_0900_INCREMENT.md](LEVEL3_0900_INCREMENT.md)); 0.90.1 the Annex 9H constraint adjustment. The 9.4.4.2 requirement is met by recording the approach and linking a saved study; no probabilistic engine is built. 9.4.4.2 sensitivity study over the existing studies; Annex 9H constraint adjustment; Method D ductile tearing with Table 9F.3 J-R curves scoped; Methods C and E recorded as out of scope with reasons. |

## Phase E — platform

| Version | Increment | Delivers |
|---|---|---|
| 0.91.0 | Server-side PDF and record re-run | **Delivered** ([PDF_RERUN_0910_INCREMENT.md](PDF_RERUN_0910_INCREMENT.md)); the PDF needs a Chromium-based browser on the server (found automatically or set by FFS_PDF_BROWSER). PDF generation on the server for every report (same renderer as print); re-run any record on the current engine with a difference table (nothing overwritten). |
| 0.92.0 | Owner workbook options | **Delivered** ([WORKBOOK_OPTIONS_0920_INCREMENT.md](WORKBOOK_OPTIONS_0920_INCREMENT.md)): inserted at the owner's request; every option of the three workbooks maps to a product route ([WORKBOOK_OPTION_COVERAGE.md](WORKBOOK_OPTION_COVERAGE.md)). |
| 0.93.0 | Data and deployment | **Delivered** ([DATA_DEPLOYMENT_0930_INCREMENT.md](DATA_DEPLOYMENT_0930_INCREMENT.md), [DEPLOYMENT.md](DEPLOYMENT.md)): PostgreSQL workspace with a verified SQLite copy, production container and Compose stack with HTTPS, backup and restore, GitHub Actions CI. Queued studies and SSO moved to 0.94.0. **0.93.1:** AWS (owner decision) — Terraform in deploy/aws and deployment from CI ([AWS_0931_INCREMENT.md](AWS_0931_INCREMENT.md)). |
| 0.94.0 | First-time user journey | **Delivered** ([FIRST_USER_JOURNEY_0940_INCREMENT.md](FIRST_USER_JOURNEY_0940_INCREMENT.md)), inserted at the owner's request before the AWS deployment: assessments from scratch, the step guide, the 23 sample projects. |
| 0.95.0 | Your own workflow | **Delivered** ([OWN_WORKFLOW_0950_INCREMENT.md](OWN_WORKFLOW_0950_INCREMENT.md)), owner request: own assessment templates and the company checklist. |
| 0.98.14 | Annex 9D II: spheres and heads, storage tanks, corner joints, tee joints, repair welds, simulation, figures | **Delivered** ([ANNEX9D2_09814_INCREMENT.md](ANNEX9D2_09814_INCREMENT.md)): twelfth increment of the annex coverage plan; Annex 9D complete. |
| 0.98.15 | Annex 9F I: Charpy and fracture toughness (9F.2, 9F.3) | **Delivered** ([ANNEX9F1_09815_INCREMENT.md](ANNEX9F1_09815_INCREMENT.md)): thirteenth increment of the annex coverage plan; 9F.1–9F.3, Eqs. 9F.1–9F.43, Tables 9F.1/9F.3 and Figure 9F.1 covered (EDR-C126). |
| 0.98.16 | Annex 9F II: toughness estimation (9F.4) | **Delivered** ([ANNEX9F2_09816_INCREMENT.md](ANNEX9F2_09816_INCREMENT.md)): fourteenth increment of the annex coverage plan; 9F.4, Eqs. 9F.44–9F.133, Tables 9F.2/9F.2M and Figures 9F.2–9F.6 covered (EDR-C127). |
| 0.98.17 | Annex 9F III: crack growth laws and data (9F.5) | **Delivered** ([ANNEX9F3_09817_INCREMENT.md](ANNEX9F3_09817_INCREMENT.md)): fifteenth increment of the annex coverage plan; 9F.5, Eqs. 9F.134–9F.178, Tables 9F.4–9F.10 and Figures 9F.7–9F.9 covered (EDR-C128); Annex 9F complete. |
| 0.98.18 | Annex 9A validation records; closure of the annex coverage plan | **Delivered** ([ANNEX9A_09818_INCREMENT.md](ANNEX9A_09818_INCREMENT.md)): generated per-package validation records, annex index headings as reference entries, inventory 2.0.0 with no open item in 9A–9F (EDR-C129). Platform increments resume at 0.99.0. |
| 0.99.0 | Issuance of reviewed records (E-04, second increment; design §6) | **Delivered** ([ISSUANCE_0990_INCREMENT.md](ISSUANCE_0990_INCREMENT.md)): schema 11 issuances with stored package bytes and hashes, bound to record, engine, source, template, review, policy, comments, basis, issuer and conclusion; ISSUED / RENDITION / SUPERSEDED marks; review-card issuance; project report count (EDR-H39). |
| 0.99.1 | Administrator role separate from engineering approval (E-02 design §4) | **Delivered** ([ADMIN_ROLE_0991_INCREMENT.md](ADMIN_ROLE_0991_INCREMENT.md)): administrator manages accounts and policy with no review authority; approver accepts and issues; both may be held; legacy approvers keep both (schema 12); access matrix regenerated (EDR-H40). |
| 0.99.2 | Codex review fixes R-09–R-18 | **Delivered** ([REVIEW_FIXES_0992_INCREMENT.md](REVIEW_FIXES_0992_INCREMENT.md)): R-09 reference-stress endpoint (EDR-C130), R-10/R-11 growth-law and yield-default corrections (EDR-C131), R-12–R-18 issuance integrity (EDR-H41). |
| 0.99.3 | Coverage integration matrix and plan | **Delivered** ([INTEGRATION_MATRIX_0993_INCREMENT.md](INTEGRATION_MATRIX_0993_INCREMENT.md)): generated matrix (36 routes / 14 tool-only / 18 sampled), reconciled texts, [COVERAGE_INTEGRATION_PLAN.md](COVERAGE_INTEGRATION_PLAN.md) 0.99.5–0.99.11 (EDR-H42). |
| 0.99.4 | Codex closure finding R-19 (writer lock shared by every record writer) | **Delivered** ([REVIEW_FIXES_0994_INCREMENT.md](REVIEW_FIXES_0994_INCREMENT.md)): review, comment, policy and library writers take the issuance writer lock (EDR-H43); closure requested in [CODEX_REVIEW_REQUEST_0994.md](CODEX_REVIEW_REQUEST_0994.md). |
| 0.99.5 | Outside-surface longitudinal cylinder families | **Delivered** ([OUTSIDE_FAMILY_0995_INCREMENT.md](OUTSIDE_FAMILY_0995_INCREMENT.md)): second increment of the coverage integration plan; new-pressure-outside / new-stress-outside through start dialog, assessments, reports, studies and templates (EDR-C132/H44); inventory 2.0.3. |
| 0.99.6 | Assessment options the tools already have | **Delivered** ([PLATE_OPTIONS_0996_INCREMENT.md](PLATE_OPTIONS_0996_INCREMENT.md)): third increment of the coverage integration plan; plate Table 9B.3 / Eq. 9B.41 / shell options in saved assessments, stress-analysis net-section and area inputs (EDR-H45); inventory 2.0.4. |
| 0.99.7 | Circumferential through-wall cracks in the assessment workflow | **Delivered** ([CIRC_THROUGH_WALL_0997_INCREMENT.md](CIRC_THROUGH_WALL_0997_INCREMENT.md)): fourth increment of the coverage integration plan; KCTCC1/KCTCC2 as a circumferential shape with saved runs, reports, templates and the guide route (EDR-H46); matrix 38 / 12 / 18; inventory 2.0.5. |
| 0.99.8 | Plates with holes in the assessment workflow | **Delivered** ([HOLE_ROUTE_0998_INCREMENT.md](HOLE_ROUTE_0998_INCREMENT.md)): fifth increment of the coverage integration plan; the `hole` block with KPHTC1/KPHTC2/KPHSC1/KPHSC2, saved runs, reports, templates and guide routes (EDR-H47); matrix 42 / 8 / 18; inventory 2.0.6. |
| 0.99.9 | Arbitrary-stress (weight-function) solutions in the assessment workflow | **Delivered** ([ARBITRARY_ROUTE_0999_INCREMENT.md](ARBITRARY_ROUTE_0999_INCREMENT.md)): sixth increment of the coverage integration plan; the `arbitrary` block with the eight 9B.14 solutions (EDR-H48); matrix 50 routes / 0 tool-only / 18 sampled; inventory 2.0.7. |
| 0.99.10 | Starter cases | **Delivered** ([STARTER_CASES_09910_INCREMENT.md](STARTER_CASES_09910_INCREMENT.md)): seventh increment of the coverage integration plan; 32 illustrative starter cases, every route sampled (EDR-H49); for PE review. |
| 0.99.11 | Growth laws in the integrated forms | **Delivered** ([GROWTH_LAWS_09911_INCREMENT.md](GROWTH_LAWS_09911_INCREMENT.md)): last increment of the coverage integration plan; any printed 9F.5 cyclic law in the growth and remaining-life forms (EDR-H50); inventory 2.0.8. |
| 0.99.12 | Codex review fixes R-20–R-27 | **Delivered** ([REVIEW_FIXES_09912_INCREMENT.md](REVIEW_FIXES_09912_INCREMENT.md)): Annex 9H primary-stress basis and component dispatch, through-wall growth and tearing, one component block, nested template loads, Collipriest domain, through-wall engineering reports (EDR-H51). |
| 0.99.13 | Codex review fix R-28 | **Delivered** ([REVIEW_FIXES_09913_INCREMENT.md](REVIEW_FIXES_09913_INCREMENT.md)): the Level 3 Method B curve and Method D J-R material data follow the material step in templates (EDR-H52). |
| 0.99.14 | Part 9 reconciliation | **Delivered** ([PART9_RECONCILIATION_09914_INCREMENT.md](PART9_RECONCILIATION_09914_INCREMENT.md)): first increment of the Part 9 completion plan; Eqs. 9.11–9.23 mapped, Eq. 9.23 option, Figure 9.20 locus (EDR-H53). |
| 0.99.15 | Part 9 scope and applicability | **Delivered** ([PART9_SCOPE_09915_INCREMENT.md](PART9_SCOPE_09915_INCREMENT.md)): 9.1/9.2 declarations and exclusions, Level 3 for a growing flaw, basis statements (EDR-H54). |
| 0.99.16 | Data requirements and the Table 9.1 datasheet | **Delivered** ([PART9_DATASHEET_09916_INCREMENT.md](PART9_DATASHEET_09916_INCREMENT.md)): datasheet and 9.3 data requirements with completeness by level (EDR-H55). |
| 0.99.17 | Characterization and inspection | **Delivered** ([PART9_CHARACTERIZATION_09917_INCREMENT.md](PART9_CHARACTERIZATION_09917_INCREMENT.md)): embedded and branched flaws, Eqs. 9.8/9.9, 9.3.7 notes (EDR-H56). |
| 0.99.18 | Assessment levels and the limiting flaw size | **Delivered** ([PART9_LEVELS_09918_INCREMENT.md](PART9_LEVELS_09918_INCREMENT.md)): level outcome, actions, Level 1 by Level 2, 9.4.3.5 limiting size (EDR-H57). |
| 0.99.19 | Annex 9I averaged K | **Delivered** ([PART9_ANNEX9I_09919_INCREMENT.md](PART9_ANNEX9I_09919_INCREMENT.md)): 9.4.3.4 for the longitudinal surface routes (EDR-H58). |
| 0.99.20 | Remaining life and leak-before-break | **Delivered** ([PART9_LBB_LIFE_09920_INCREMENT.md](PART9_LBB_LIFE_09920_INCREMENT.md)): circumferential LBB, limitations, leak rate, STEP 6 declarations (EDR-H59). |
| 0.99.21 | Remediation, monitoring and documentation | **Delivered** ([PART9_REMEDIATION_09921_INCREMENT.md](PART9_REMEDIATION_09921_INCREMENT.md)): 9.6–9.8 records and the 9.8.2 checklist (EDR-H60). |
| 0.99.22 | Level 3 Methods C and E | **Delivered** ([PART9_LEVEL3_CE_09922_INCREMENT.md](PART9_LEVEL3_CE_09922_INCREMENT.md)): Annex 9G.4.2 J-based FAD from FE results; Method E documentation (EDR-H61). |
| 0.99.23 | STEPs 8/9 and the solution families | **Delivered** ([PART9_PARTIAL_SOLUTIONS_09923_INCREMENT.md](PART9_PARTIAL_SOLUTIONS_09923_INCREMENT.md)): negative K set to zero per 9.4.3.2; families reconciled; Part 9 completion plan delivered (EDR-H62). |
| 0.99.24 | Codex review fixes R-29–R-36 | **Delivered** ([REVIEW_FIXES_09924_INCREMENT.md](REVIEW_FIXES_09924_INCREMENT.md)) (EDR-H63). |
| 0.99.25 | Codex closure follow-ups R-37–R-39 | **Delivered** ([REVIEW_FIXES_09925_INCREMENT.md](REVIEW_FIXES_09925_INCREMENT.md)) (EDR-H64). |
| 0.99.26 | Staged deployment pipeline (beta → gamma → prod; beta only stood up) | **Delivered** ([STAGED_DEPLOYMENT_09926_INCREMENT.md](STAGED_DEPLOYMENT_09926_INCREMENT.md)) (EDR-H65). |
| 0.99.27 | Assessment finder, step 1: catalog and search (no model call) | **Delivered** ([ASSESSMENT_FINDER_09927_INCREMENT.md](ASSESSMENT_FINDER_09927_INCREMENT.md)) (EDR-H66). |
| 0.99.28 | Pipeline review fixes R-40–R-44 | **Delivered** ([PIPELINE_FIXES_09928_INCREMENT.md](PIPELINE_FIXES_09928_INCREMENT.md)) (EDR-H67). |
| 0.99.29 | Assessment finder, step 2: guided interpretation (Bedrock adapter off by default) | **Delivered** ([ASSESSMENT_FINDER_09929_INCREMENT.md](ASSESSMENT_FINDER_09929_INCREMENT.md)) (EDR-H68); no model called yet. |
| 0.99.30 | Review fixes R-42, R-45–R-49 | **Delivered** ([REVIEW_FIXES_09930_INCREMENT.md](REVIEW_FIXES_09930_INCREMENT.md)) (EDR-H69). |
| 0.99.31 | PE comments of 24 Oct 2026 (C-1–C-6) | **Delivered** ([PE_COMMENTS_09931_INCREMENT.md](PE_COMMENTS_09931_INCREMENT.md)) (EDR-H70). |
| 0.99.32 | Project membership and visibility (firm access design §3) | **Delivered** ([PROJECT_MEMBERSHIP_09932_INCREMENT.md](PROJECT_MEMBERSHIP_09932_INCREMENT.md)) (EDR-H71). |
| 0.99.33 | Official 2023 errata (record 23-879), plan P0 | **Delivered** ([ERRATA_09933_INCREMENT.md](ERRATA_09933_INCREMENT.md)) (EDR-H72). |
| 0.99.34 | Literal Level 2 eligibility (9.4.3.1), plan P1 | **Delivered** ([LEVEL2_POLICY_09934_INCREMENT.md](LEVEL2_POLICY_09934_INCREMENT.md)) (EDR-H73). |
| 0.99.35 | Interior crack-front kernel (9B.14.4), plan P2 | **Delivered** ([CRACK_FRONT_KERNEL_09935_INCREMENT.md](CRACK_FRONT_KERNEL_09935_INCREMENT.md)) (EDR-H74). |
| 0.99.36 | Whole crack-front FAD (longitudinal cylinder), plan P3–P5 | **Delivered** ([CRACK_FRONT_FAD_09936_INCREMENT.md](CRACK_FRONT_FAD_09936_INCREMENT.md)) (EDR-H75). |
| 0.99.37 | UI remediation U1/U2: units, library, load cases, component check | **Delivered** ([UI_U1_U2_09937_INCREMENT.md](UI_U1_U2_09937_INCREMENT.md)) (EDR-H76/H77). |
| 0.99.38 | UI remediation U3: capability contract | **Delivered** ([UI_U3_09938_INCREMENT.md](UI_U3_09938_INCREMENT.md)) (EDR-H78). |
| 0.99.39 | UI remediation U4/U5: transitions and controls | **Delivered** ([UI_U4_U5_09939_INCREMENT.md](UI_U4_U5_09939_INCREMENT.md)) (EDR-H79/H80). |
| 0.99.40 | UI remediation U6: production navigation | **Delivered** ([UI_U6_09940_INCREMENT.md](UI_U6_09940_INCREMENT.md)) (EDR-H81). |
| 0.99.41 | Review repair: crack-front search and consumers, eligibility flaw type, growth-law units, load-case parsing, residual geometry, honest ledger | **Delivered** ([REVIEW_REPAIR_09941_INCREMENT.md](REVIEW_REPAIR_09941_INCREMENT.md)) (EDR-H82). |
| 0.99.42 | Review repair: component check by shell, template route facts, guide extent, load-case semantics, tee directions, transitions | **Delivered** ([REVIEW_REPAIR_09942_INCREMENT.md](REVIEW_REPAIR_09942_INCREMENT.md)) (EDR-H83). |
| 0.99.43 | Repairs from Codex's interrupted review: tie rule, near-π/2 integration, whole-wall residual fit, ledger, templates, transitions, growth-law warnings | **Delivered** ([REVIEW_REPAIR_09943_INCREMENT.md](REVIEW_REPAIR_09943_INCREMENT.md)) (EDR-H84). |
| 0.99.44 | Repairs from a multi-agent code review of 0.99.43: repair-profile guard, derived declarations, malformed templates, growth-warning scope, focus | **Delivered** ([REVIEW_REPAIR_09944_INCREMENT.md](REVIEW_REPAIR_09944_INCREMENT.md)) (EDR-H85). |
| 0.99.45 | Repairs from Codex's closure review of 0.99.41–0.99.44: template defaults, partial-calculation structure, validation-record ordering | **Delivered** ([REVIEW_REPAIR_09945_INCREMENT.md](REVIEW_REPAIR_09945_INCREMENT.md)) (EDR-H86). |
| 0.99.46 | Repair from Codex's closure review of 0.99.45: null and missing template structures (R-70) | **Delivered** ([REVIEW_REPAIR_09946_INCREMENT.md](REVIEW_REPAIR_09946_INCREMENT.md)) (EDR-H87). |
| 0.99.47 | Repair from Codex's closure review of 0.99.46: template list lengths (R-71) | **Delivered** ([REVIEW_REPAIR_09947_INCREMENT.md](REVIEW_REPAIR_09947_INCREMENT.md)) (EDR-H88). |
| 0.99.48 | Finder: generic words alone ("crack") from Codex's finder finding | **Delivered** ([FINDER_GENERIC_09948_INCREMENT.md](FINDER_GENERIC_09948_INCREMENT.md)) (EDR-H89). |
| 0.99.49 | Owner feedback of 28 October: one place for each input, σmsys unit guard, toughness preview, offered loadings, Annex 9D from the declared weld | **Delivered** ([OWNER_FEEDBACK_09949_INCREMENT.md](OWNER_FEEDBACK_09949_INCREMENT.md)) (EDR-H90–H92). |
| 0.99.50 | Repair from Codex's review of 0.99.49: R-72–R-76 | **Delivered** ([REVIEW_REPAIR_09950_INCREMENT.md](REVIEW_REPAIR_09950_INCREMENT.md)) (EDR-H93). |
| 0.99.51 | Repair from Codex's closure review of 0.99.50: R-77, R-78 | **Delivered** ([REVIEW_REPAIR_09951_INCREMENT.md](REVIEW_REPAIR_09951_INCREMENT.md)) (EDR-H94). |
| 0.99.52 | Repair from Codex's closure review of 0.99.51: R-79, R-80 | **Delivered** ([REVIEW_REPAIR_09952_INCREMENT.md](REVIEW_REPAIR_09952_INCREMENT.md)) (EDR-H95). |
| 0.99.53 | Repair from Codex's closure review of 0.99.52: R-81 | **Delivered** ([REVIEW_REPAIR_09953_INCREMENT.md](REVIEW_REPAIR_09953_INCREMENT.md)). |
| 0.99.54 | Repair from Codex's closure review of 0.99.53: R-82 | **Delivered** ([REVIEW_REPAIR_09954_INCREMENT.md](REVIEW_REPAIR_09954_INCREMENT.md)). |
| 0.99.55 | Repair from Codex's closure review of 0.99.54: R-83 | **Delivered** ([REVIEW_REPAIR_09955_INCREMENT.md](REVIEW_REPAIR_09955_INCREMENT.md)). |
| 0.99.56 | Test maintenance from Codex's closure review of 0.99.55: R-84 | **Delivered** ([REVIEW_REPAIR_09956_INCREMENT.md](REVIEW_REPAIR_09956_INCREMENT.md)). |
| 0.99.57 | Test diagnostic from Codex's closure review of 0.99.56 (caught-click history) | **Delivered** ([REVIEW_REPAIR_09957_INCREMENT.md](REVIEW_REPAIR_09957_INCREMENT.md)). |
| 0.99.58 | Shared bounded walk for the step-guide tests (code-review follow-ups to 0.99.57) | **Delivered** ([REVIEW_REPAIR_09958_INCREMENT.md](REVIEW_REPAIR_09958_INCREMENT.md)). |
| 0.99.59 | A page left open across a deployment (Codex UI audit gap 1) | **Delivered** ([STALE_FRONTEND_09959_INCREMENT.md](STALE_FRONTEND_09959_INCREMENT.md)) (EDR-H96). |
| 0.99.60 | Plan P3: the printed a/c domain of the longitudinal route in the saved assessment | **Delivered** ([P3_CYLINDER_DOMAIN_09960_INCREMENT.md](P3_CYLINDER_DOMAIN_09960_INCREMENT.md)) (EDR-H97). |
| 0.99.61 | Repair from Codex's review of 0.99.59: R-85, R-86 | **Delivered** ([REVIEW_REPAIR_09961_INCREMENT.md](REVIEW_REPAIR_09961_INCREMENT.md)). |
| 0.99.62 | Second repair of R-86 (button-driven changes, leave-and-return) | **Delivered** ([REVIEW_REPAIR_09962_INCREMENT.md](REVIEW_REPAIR_09962_INCREMENT.md)). |
| 0.99.63 | Second repair of R-85 (calculator forms inventoried by baseline) | **Delivered** ([REVIEW_REPAIR_09963_INCREMENT.md](REVIEW_REPAIR_09963_INCREMENT.md)). |
| 0.99.64 | Third repair of R-85 (staged helper work inventoried by state) | **Delivered** ([REVIEW_REPAIR_09964_INCREMENT.md](REVIEW_REPAIR_09964_INCREMENT.md)). |
| 0.99.65 | Fourth repair of R-85 (every edited control classified by what its edit changed, never by its tab) | **Delivered** ([REVIEW_REPAIR_09965_INCREMENT.md](REVIEW_REPAIR_09965_INCREMENT.md)). |
| 0.99.66 | Fifth repair of R-85 (in-place drafts compared with their baselines; staged suppresses nothing by itself) | **Delivered** ([REVIEW_REPAIR_09966_INCREMENT.md](REVIEW_REPAIR_09966_INCREMENT.md)). |
| 0.99.67 | Sixth repair of R-85 (baselines at creation; Reply/Resolve/cancel refresh the notice) | **Delivered** ([REVIEW_REPAIR_09967_INCREMENT.md](REVIEW_REPAIR_09967_INCREMENT.md)). |
| 0.99.68 | Seventh repair of R-85 (post-submit comment baseline from the submitted values, bound to the submitting draft) | **Delivered** ([REVIEW_REPAIR_09968_INCREMENT.md](REVIEW_REPAIR_09968_INCREMENT.md)). |
| 0.99.69 | Owner feedback round 2: one owner for each material value (derived σmsys, 9D yield and upper-shelf cap with explicit override) | **Delivered** ([FEEDBACK2_09969_INCREMENT.md](FEEDBACK2_09969_INCREMENT.md)); plan [USER_FEEDBACK_2_ACTION_PLAN.md](USER_FEEDBACK_2_ACTION_PLAN.md). |
| 0.99.70 | R-87/R-88 repairs (one transition for the Assessment yield; SI cap from the engine's conversion) and the Reference-example live preview (F2-3d) | **Delivered** ([REVIEW_REPAIR_09970_INCREMENT.md](REVIEW_REPAIR_09970_INCREMENT.md)); R-88 and F2-3d closed by Codex. |
| 0.99.71 | Second repair of R-87 (the Learn sample fill as one ordered transition) | **Delivered** ([REVIEW_REPAIR_09971_INCREMENT.md](REVIEW_REPAIR_09971_INCREMENT.md)); R-87 closed by Codex. |
| 0.99.72 | The single material editor (owner decision of 2 November 2026) | **Delivered** ([MATERIAL_EDITOR_09972_INCREMENT.md](MATERIAL_EDITOR_09972_INCREMENT.md)). |
| 0.99.73 | Reference temperature from Part 9 Table 9.2 (owner decision 2; EDR-H98) | **Delivered** ([TABLE_9_2_TREF_09973_INCREMENT.md](TABLE_9_2_TREF_09973_INCREMENT.md)). |
| 0.99.74 | Membrane and bending on the longitudinal cylinder routes as the first-order profile (owner decision 3; EDR-H99) | **Delivered** ([MEMBRANE_BENDING_09974_INCREMENT.md](MEMBRANE_BENDING_09974_INCREMENT.md)); held by Codex for R-89. |
| 0.99.75 | Repair of R-89 (the unit switch and the membrane-and-bending profile) | **Delivered** ([REVIEW_REPAIR_09975_INCREMENT.md](REVIEW_REPAIR_09975_INCREMENT.md)); R-89 closed by Codex; R-90 (a notice regression of this repair) repaired in 0.99.76. |
| 0.99.76 | Repair of R-90 (the update notice across a unit switch) | **Delivered** ([REVIEW_REPAIR_09976_INCREMENT.md](REVIEW_REPAIR_09976_INCREMENT.md)); R-90 closed by Codex, no open software finding. |
| 0.99.77 | Feedback round 2, F2-5b and F2-5c: the 9D distribution before the run; the route and the coefficient switch at the refusal (EDR-H100) | **Delivered** ([FEEDBACK2_09977_INCREMENT.md](FEEDBACK2_09977_INCREMENT.md)). |
| 0.98.13 | Annex 9D I: applicability, data, heat input, modifying factors, girth and seam welds | **Delivered** ([ANNEX9D1_09813_INCREMENT.md](ANNEX9D1_09813_INCREMENT.md)): eleventh increment of the annex coverage plan. |
| 0.98.12 | Weight functions (9B.14) | **Delivered** ([WEIGHTFN_09812_INCREMENT.md](WEIGHTFN_09812_INCREMENT.md)): tenth increment of the annex coverage plan; 9B.14.4 partial pending source review (EDR-C123). |
| 0.98.11 | Nozzles, rings, bars and bolts, fillet welds, elbows, sleeves, clad (9B.7–9B.13, 9C.7–9C.13) | **Delivered** ([ATTACHMENTS_09811_INCREMENT.md](ATTACHMENTS_09811_INCREMENT.md)): ninth increment of the annex coverage plan. |
| 0.98.10 | Spheres (9B.6, 9C.6) | **Delivered** ([SPHERES_09810_INCREMENT.md](SPHERES_09810_INCREMENT.md)): eighth increment of the annex coverage plan. |
| 0.98.9 | Cylinders II-b: the longitudinal semi-elliptical tool, embedded cylinders, 9C.14 complete | **Delivered** ([CYLINDERS2B_0989_INCREMENT.md](CYLINDERS2B_0989_INCREMENT.md)): seventh increment of the annex coverage plan. |
| 0.98.8 | Cylinders II-a: circumferential cracks, Tables 9C.3/9C.4 | **Delivered** ([CYLINDERS2A_0988_INCREMENT.md](CYLINDERS2A_0988_INCREMENT.md)): sixth increment of the annex coverage plan. |
| 0.98.7 | Cylinders I: through-wall and infinite-length (9B.5.1–9B.5.6, 9C.5.1–9C.5.6) | **Delivered** ([CYLINDERS1_0987_INCREMENT.md](CYLINDERS1_0987_INCREMENT.md)): fifth increment of the annex coverage plan. |
| 0.98.6 | Plates with holes (9B.4, 9C.4) | **Delivered** ([HOLES_0986_INCREMENT.md](HOLES_0986_INCREMENT.md)): fourth increment of the annex coverage plan. |
| 0.98.5 | Plates (9B.3, 9C.3) | **Delivered** ([PLATES_0985_INCREMENT.md](PLATES_0985_INCREMENT.md)): third increment of the annex coverage plan. |
| 0.98.4 | Stress analysis and surface correction (9B.1–9B.2, 9C.1–9C.2) | **Delivered** ([STRESS_ANALYSIS_0984_INCREMENT.md](STRESS_ANALYSIS_0984_INCREMENT.md)): second increment of the annex coverage plan. |
| 0.98.3 | Annex 9E complete coverage; coverage framework | **Delivered** ([ANNEX9E_COVERAGE_0983_INCREMENT.md](ANNEX9E_COVERAGE_0983_INCREMENT.md)): first increment of the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md) (owner decision 2026-10-19); the platform increments resume at 0.99.0 after the plan. |
| 0.98.2 | Home templates card refresh | **Delivered** ([TEMPLATES_REFRESH_0982_INCREMENT.md](TEMPLATES_REFRESH_0982_INCREMENT.md)): CI-found 0.95.0 race; the card refreshes when the list arrives. |
| 0.98.1 | Review fixes R-06/R-07 | **Delivered** ([REVIEW_FIXES_0981_INCREMENT.md](REVIEW_FIXES_0981_INCREMENT.md)): save and audit entry in one transaction; unattributed records fail closed; single sign-in design corrected. |
| 0.98.0 | Review independence and evidence flags (E-04, first increment) | **Delivered** ([REVIEW_INDEPENDENCE_0980_INCREMENT.md](REVIEW_INDEPENDENCE_0980_INCREMENT.md)): policy independence rule enforced and recorded on every review event; evidence flags not acceptable as is; E-04 and E-02 designs ([REVIEW_ISSUANCE_DESIGN.md](REVIEW_ISSUANCE_DESIGN.md), [FIRM_ACCESS_DESIGN.md](FIRM_ACCESS_DESIGN.md)) for the PE/platform review. |
| 0.97.3 | Sign-in limit race | **Delivered** ([SIGNIN_RACE_0973_INCREMENT.md](SIGNIN_RACE_0973_INCREMENT.md)): simultaneous guesses on one name stay within the limit per worker. |
| 0.97.2 | Access review fixes (R-01–R-05) | **Delivered** ([ACCESS_REVIEW_FIXES_0972_INCREMENT.md](ACCESS_REVIEW_FIXES_0972_INCREMENT.md)): loopback-only local mode, sign-in limits, secret-referenced AWS bootstrap; Codex to confirm. |
| 0.97.1 | Deployment checks | **Delivered** ([DEPLOYMENT_CHECKS_0971_INCREMENT.md](DEPLOYMENT_CHECKS_0971_INCREMENT.md)): CI follows the access rules; the image ships the administrator command. |
| 0.97.0 | Access control (E-01) | **Delivered** ([ACCESS_CONTROL_0970_INCREMENT.md](ACCESS_CONTROL_0970_INCREMENT.md)): sign-in for every customer-data route in deployments; server-side first administrator; firm isolation (E-02) open. |
| 0.96.1 | Report integrity (E-03) | **Delivered** ([REPORT_INTEGRITY_0961_INCREMENT.md](REPORT_INTEGRITY_0961_INCREMENT.md)): recorded text verbatim, qualification block in every report; 0.96.0 display rules removed. |
| 0.96.0 | Enterprise language | **Delivered** ([ENTERPRISE_LANGUAGE_0960_INCREMENT.md](ENTERPRISE_LANGUAGE_0960_INCREMENT.md)); its display rules were removed in 0.96.1 (E-03), owner request: screens and reports worded for engineering-firm users. |
| 0.97.0 | Queued studies and SSO | Background execution of large studies; single sign-on on top of the local identity (provider to be chosen by the owner). |

## Decisions the owner keeps


**Open since 2026-10-18:** the AWS account, region, domain and cost approval for the first apply (EDR-H29); the SSO provider (on AWS, e.g. Microsoft Entra ID or Okta via OIDC). The sub-size Charpy convention (EDR-D14) — printed Eqs. 9F.1–9F.4, the Kmat workbook's convention, or printed energy with a positive shift.
Product name; the datum of the outside-surface templates; Figure 9.19 note 3 factors; review cadence (one PE read per
geometry before any demo); the Codex review of 0.74.0 onward.

## Tracking

The roadmap gains a phase "Product levers" with these items; each increment adds its register entries and its evidence
manifest; this document is updated when an increment ships or splits.
