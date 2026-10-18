# Enterprise start: implementation handoff and PE kickoff

18 October 2026. The owner accepted the [enterprise direction](ENTERPRISE_SAAS_OBJECTIVES.md). This package starts E0/E1 and prepares E2. Claude remains the sole implementation owner. Codex prepared this review/planning handoff; it has not been sent through an external messaging service.

## Starting evidence

- Read [the enterprise review](CODEX_ENTERPRISE_REVIEW_0960.md), particularly E-01 through E-04.
- Reviewed source: application 0.96.0 / engine 0.44.0, commit `fb02b2c`, manifest `docs/evidence/enterprise-0960.json`.
- Reproductions: `.work/verification/codex-enterprise-0960/probes.py` and `probes.json`. The script targets the frozen snapshot, so use a new review artifact when checking a changed implementation.
- The nine focused report checks passed. Full regression and browser results in the review are explicitly historical.
- Inspect the current tree before starting. Subsequent planning changes are expected; preserve earlier manifests and records. Choose the next release number from the actual current state.

## First implementation tasks — Claude

Treat these as separate, reviewable changes with relevant verification and a stable manifest for each. Neither change alone establishes hosted-pilot readiness.

### 1. Close anonymous access and first-admin exposure (E-01; E2 foundation)

Define the public-route allowlist and require authentication for customer records, reports, exports, audit/account information and calculation workloads. Include every HTTP method and alternative representation. Provide a usable signed-out flow. Production must fail closed when identity is not provisioned; establish a controlled administrator bootstrap rather than public first-account registration. Any retained open local/demo behavior must be an explicit mode that production cannot select inadvertently.

Acceptance evidence:

- Anonymous clients cannot list or retrieve projects, assessments, studies, tool runs, reports, PDFs, evidence, accounts or audit information, including indirect access through comparison/re-run routes.
- Sessions, sign-in, sign-out, account disablement and authorized workflows behave correctly; failure messages reveal no customer content.
- First-account provisioning is controlled, including concurrent requests; no production deployment becomes publicly writable while empty.
- A route-by-route access matrix and focused API/browser checks cover the behavior. Document remaining project/firm authorization work explicitly.

Use the existing in-process anonymous-read probe as a regression scenario with the new expected refusal. Full firm/project isolation is the next design milestone, not something achieved by adding a login screen.

### 2. Preserve report evidence and qualifications (E-03; E0)

Replace whole-report text substitutions with explicit application-owned labels. Preserve user notes, evidence references, review text, source names and other recorded free text verbatim, with normal HTML escaping. Show the source/method qualifications relevant to a report in the standalone report itself. Keep the improved engineering language where it accurately describes the capability.

Acceptance evidence:

- The exact synthetic reviewer note from the enterprise probe survives an HTML/PDF report and remains identical to the stored note; check user fields containing terms and references that the old rules removed.
- Engineering, project, study and tool reports retain material limitations, source qualification and method attribution.
- The prior Method B plotted-curve and complete nested-tool-data regressions continue to pass.
- Inspect printed layout for the affected reports, including long evidence text. Record which renderer/template version produced the output.

### 3. Bring two designs to the PE/platform review

- **Review and issuance:** separate author/checker/approver actions, distinguish numerical outcome from engineering conclusion, bind issuance to exact evidence and report versions, and classify mandatory blockers versus justifiable review flags. Include study/tool flags. E-04 is open until implemented and verified.
- **Firm access:** dedicated pilot deployments/database credentials, project membership within each firm, identity/MFA, support access and onboarding/offboarding. Include the comparison with a future pooled design, operating costs and migration implications. E-02 is open until the boundary is implemented and independently checked.

Continue with defects that are already unambiguous while the PEs refine engineering workflow requirements. A checkbox must not qualify an unresolved mandatory source requirement.

## First PE working session — proposed 60 minutes

| Time | Activity | Output |
|---|---|---|
| 0–10 min | Confirm each PE's specialization, available review time and prospective firm contacts | Named workflow and validation leads; realistic cadence |
| 10–25 min | PE 1 walks one typical consultancy case from received data to issued report | Actual workflow, required evidence, handoffs and report expectations |
| 25–40 min | PE 2 walks the method, applicability and independent calculation basis | Candidate pilot domain, reference results, tolerances and unresolved source questions |
| 40–50 min | Review one current application report together | Prioritized engineering and usability findings |
| 50–60 min | Choose the first two cases and next review deliverables | Owners, permitted data, due dates and acceptance criteria |

Before the session, request two anonymized completed assessment packages with permission to use them, including input evidence, calculations and the final report. Record any restrictions on retaining or sharing them. The remaining benchmark corpus grows from these cases; ten cases is an initial collection target, not a validation threshold.

For each case record: component/flaw, operating conditions, selected method/domain, units, inspection/material/load/residual evidence, independent expected results, uncertainty treatment, required reviewer actions and deliverable format. Use the current local evaluation environment until confidential-hosting gates are met.

## First-week outcome

One ordered issue list, two usable reference cases, assigned PE roles, a pilot method shortlist, concrete access/report fixes with evidence, and an isolation/review design ready for assessment. Record unresolved questions with an owner and next action.

The owner still needs to establish the platform/security operator, staffing budget and pilot firm arrangements. No external invitations, GitHub pushes, infrastructure purchases or production deployments are implied by this handoff. The full Annex 9A–9F completion target remains in force.
