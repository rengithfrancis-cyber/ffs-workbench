# Enterprise SaaS objectives and delivery plan

Updated 18 October 2026 at the owner's request. First customer segment confirmed in this conversation: **engineering consultancies performing fitness-for-service assessments**. The owner confirmed the two supporting Professional Engineers can help with review, anonymized cases and pilot introductions. Their specialties, available hours and delegated authority still need to be recorded; no specific availability is assumed here.

**Direction accepted — 18 October 2026:** the owner responded “sounds like a good plan” to the readiness review and phased consultancy-pilot recommendation. Proceed with the planning and preparation described here. The [first work package and PE kickoff](ENTERPRISE_START.md) make the next steps concrete. Proposed budgets, service targets, PE availability and customer-specific requirements still need to be established; this acceptance does not change the recorded implementation ownership or deployment/push restrictions.

This is the current product direction. It supplements the original [full Annex 9A–9F commitment](IMPLEMENTATION_PLAN.md#definition-of-complete-af-coverage) and replaces the old deployment-first next-step recommendation. It does not declare the present software enterprise-ready. The underlying assessment is in [the 0.96.0 enterprise review](CODEX_ENTERPRISE_REVIEW_0960.md).

## 1. Product objective

**Build a commercially supported engineering SaaS platform that lets consulting firms prepare, independently review, approve and deliver traceable fitness-for-service assessment packages, while protecting each firm's and each client's confidential engineering information.**

The value to the firm is less time assembling and checking an assessment, fewer omissions, reproducible calculations, and a defensible record of the engineer's work. Our initial technical focus remains API 579-1 / ASME FFS-1:2021 Part 9 and Annexes 9A–9F with their required dependencies. Other standards, editions and customer segments are later product decisions.

“All interested engineering firms” is the market ambition. The first repeatable sales motion should serve consultancies with similar crack-like-flaw workflows, review practices and report requirements. A firm may manage several clients with different access restrictions inside its own organization.

The complete A–F capability remains the committed product target. A restricted pilot can validate selected methods before that target is reached, with an explicit capability list and limitations. A broader commercial scope claim requires the original completion criteria; a narrower general-release scope would require a separate owner decision. Existing partial implementations, out-of-domain refusals and deferred procedures remain visible work, even when the UI describes a route as unavailable.

## 2. Objectives and evidence of success

The targets below are proposed planning targets, to be calibrated with the PEs and first firms. They are not current performance claims or contractual promises.

| Objective | What the customer gets | Evidence required |
|---|---|---|
| Engineering confidence | A defined set of qualified methods, valid domains and clear exclusions | For each released method: controlled source/errata, reviewed interpretation, independent numerical cases and tolerances, domain boundaries, units, complete report, named engineering review and unresolved issues |
| Effective workflow | A case can move from inspection/load/material evidence to a client deliverable | Both PEs complete representative cases from a blank project without developer intervention; capture preparation time, review time, errors and help requests |
| Confidential collaboration | Firm isolation and permissions for each client/project | Anonymous, cross-firm and unauthorized cross-project access tests pass for records, reports, exports, files, jobs, logs and support access |
| Accountable review | Authenticated authors, checkers and approvers with controlled release | Independent review rules enforced where required; sign-off binds the exact run, report, policy and evidence versions; superseded decisions remain traceable |
| Reliable service | Predictable access, recovery and support | Deployed staging evidence, restoration and rollback exercises, monitoring and incident response; load tests against the agreed pilot workload |
| Commercial viability | A service worth paying for and straightforward to procure | Initial target: two design-partner firms and one paid pilot; measure willingness to renew, review-time savings, onboarding effort and support cost |
| Sustainable expansion | New methods and editions without invalidating previous work | Reproducible old runs and issued reports, version compatibility rules, controlled migrations, and method-specific release evidence |

A useful initial value hypothesis is a **30% reduction in combined preparation and review time** on repeated representative tasks, with no loss of engineering information. Measure against each firm's existing process; do not advertise the number until observed. A nominal benchmark count alone cannot establish method coverage.

## 3. What to retain and what to change

Retain the deterministic Python engine, source/dataset fingerprints, immutable run and study records, reusable method calculators, guided assessment flow, company templates, review comments, PostgreSQL work and AWS infrastructure configuration. These are valuable foundations. Keep one codebase and a modular monolith; a rewrite or microservices conversion is not the next milestone.

Change the unit of delivery from “another feature/version” to **a customer workflow with engineering, access-control, operational and usability evidence**. The current software can calculate far more than is independently qualified for customer use. Record these as distinct states: implemented, independently checked, qualified for a defined domain, and released in a named product capability set.

Use one prioritized delivery backlog referencing the enterprise work packages below. Preserve existing manifests, historical reviews and the engineering decisions register. Refresh stale coverage descriptions and release summaries as part of baseline reconciliation; do not infer completion from a workbook-option mapping or a demo with no flags.

## 4. The two-PE design partnership

The roles below are proposals based on the offered support, subject to each person's competence and availability. A PE title alone does not establish specialization in every fracture-mechanics method, jurisdiction or code dependency.

| Participant | Main responsibility | Concrete outputs |
|---|---|---|
| Owner / product lead | Customer choice, commercial scope, priorities, funding, release decision | Customer interviews, pilot terms, budget, named release scope and business acceptance |
| PE 1 — workflow and deliverables lead | Observe how a consultancy prepares, checks and issues an assessment | Workflow map, required inputs/evidence, report acceptance checklist, usability sessions and pilot-case selection |
| PE 2 — methods and validation lead | Review source interpretation, applicability and independent calculation evidence | Method qualification matrix, benchmark results/tolerances, material/residual/uncertainty decisions and engineering findings |
| Both PEs | Cross-review representative release cases and resolve disagreements | Signed, version-specific review records; explicit unresolved questions and escalation to a specialist when needed |
| Implementation owner (currently Claude) | Implement the agreed requirements, fixes, tests and release artifacts | One integrated revision per bounded increment, with test evidence and traceability to findings |
| Codex, for requested independent reviews | Examine completed changes and reproduce findings | Evidence-backed code/report/architecture reviews; does not substitute for PE method qualification |
| SaaS/platform specialist | Identity, isolation, deployment, reliability and security review | Deployment and recovery evidence, access-control review, operational ownership; the PEs do not cover this role by default |

Suggested working agreement: a weekly 60–90 minute joint review and 2–4 hours of asynchronous work per PE, if they can commit to it. Establish this before assigning dates. Each meeting uses a stable build, one completed customer task and an issue list. Do not send an unbounded register of 224 entries and expect a useful sign-off.

Start with roughly ten anonymized case packages across common, boundary and failure scenarios, chosen by the PEs for relevance. Include a weld/residual-stress case, temperature-dependent material selection, US/SI equivalents, a rejected method-domain case, missing evidence, a changed load case and a report reviewed outside the app. Add cases until the chosen domains are covered. The PEs should supply independent calculations or accepted reference results, not expected values generated by this implementation.

For every finding capture: build/run ID, method, input/evidence package, expected versus observed behavior, source clause, severity, consequence, owner and closure evidence. Separate usability findings, confirmed software defects, source interpretations and missing required procedures. Obtain permission to use the anonymized cases and retain confidentiality; assistance is not permission to distribute a firm's data or workbooks.

## 5. Engineering qualification and report trust

Before any workflow is released for engineering reliance:

1. Establish the issued source edition, applicable errata and source provenance. Resolve the current committee-use/publication-status uncertainty, and assess affected datasets and equations against that baseline.
2. For each candidate method, map the entire procedure: input evidence, applicability, characterization, stresses, paired 9B/9C solution, 9D residual stresses, 9F properties, interaction, FAD, uncertainty and required dependent procedures. Document work performed by the engineer as well as work performed by the software.
3. Check independent numerical benchmarks, interpolation/domain boundaries, invalid inputs, unit conversions, source anomalies, and end-to-end persistence/reporting. Review higher-risk branches such as residual-stress reductions, toughness increases, Level 3 and remaining life separately.
4. Classify unresolved mandatory requirements as release blockers for the affected method. A company checklist or an “accepted as is” flag cannot waive a missing mandatory procedure or qualify an unverified source.
5. Keep calculation outcome, technical review status, issued engineering conclusion and equipment/operating authorization separate. “Inside the FAD” and an application “accepted” event are not automatic equipment acceptance or a professional seal.
6. Preserve user-authored evidence, notes and qualifications verbatim in reports. Replace internal wording through explicit UI labels, not global substitutions over a completed report. A report must carry the qualifications relevant to its results when detached from the app.
7. Archive an issued report as immutable bytes with a content hash, renderer/template version, review events, evidence references and policy version. A later print using current policy is a new rendition; distinguish it from the original issued package.

The existing `not_evaluated` calculation disposition remains the current behavior. Defining a future engineer-authored conclusion and issuance workflow requires PE-approved semantics; this planning change does not alter it.

## 6. SaaS architecture and enterprise controls

**Recommended pilot architecture:** one managed application deployment and separate database/storage credentials for each consultancy, using the same versioned image and automated provisioning. This fits the existing one-workspace design and limits the initial migration risk. It costs more per firm and requires disciplined fleet upgrades and restore procedures. It still needs firm membership, secure routing, project permissions, subscriptions and centralized operations.

Record the tenancy decision before deployment. Compare a dedicated database/service per firm with pooled storage as firm count, cost and procurement requirements become known. Do not put two independent firms into the current shared workspace. If pooled storage is introduced later, require trusted tenant context on every request/job, database enforcement such as appropriately configured row-level security, and independent cross-tenant verification. AWS describes silo, bridge and pool models and their tradeoffs; the dedicated pilot recommendation is our inference from this codebase, not an AWS mandate. [AWS isolation guidance](https://docs.aws.amazon.com/whitepapers/latest/saas-tenant-isolation-strategies/saas-tenant-isolation-strategies.html).

| Area | Required before confidential hosted pilots | Additional needs before broad commercial operation |
|---|---|---|
| Identity | Deny anonymous customer-data reads, calculations and writes; controlled first-admin provisioning; managed authentication with MFA; login abuse controls and revocation | SSO federation with pilot firms' providers, onboarding/offboarding, organization membership and delegated administration; SCIM if buyers need it |
| Authorization | Firm and client/project boundaries; server-side permission checks on every route; author/reviewer/approver rules | Separate firm admin, engineering approver, billing and support roles; audited, time-limited support access; independent review enforcement |
| Evidence and reports | Private storage for inspection, material and load evidence; authorization on upload/download; protected exports | Retention, legal hold, deletion/offboarding rules, malware checks, immutable issued packages and customer export inventory |
| Jobs | Authenticated, bounded calculation and PDF workloads, time/memory/concurrency limits | Durable queued studies/PDF jobs, cancellation, retries, idempotency, tenant quotas and usage/cost accounting |
| Data | Separate tenant credentials; encryption, backups, restoration evidence; least-privilege runtime DB user | Schema migrations under a separate role, secret rotation, tenant export/deletion, region selection and retention by contract |
| Operations | Separate development/staging/pilot environments, HTTPS, monitoring, rollback and a named incident owner | Load-tested capacity, SLO reporting, escalation coverage, status communications and repeatable disaster recovery |
| Supply chain | Tested deployment artifact, dependency/image checks and restricted CI credentials | Protected release workflow, SBOM, vulnerability handling, independent penetration test and documented remediation |
| Commercial control | Named organization, plan entitlement, seat allocation, pilot contract and manual invoice | Subscription renewal/suspension lifecycle, billing integration, procurement/security questionnaire and support agreements |

Use OWASP ASVS 5.0.0 to turn security expectations into testable requirements; choose an applicable verification level with the security reviewer (Level 2 is a reasonable planning baseline, with stronger controls where risk warrants). This is a verification framework, not a certification claim. [OWASP ASVS](https://owasp.org/projects/asvs).

Keep the AWS direction already chosen. Re-estimate cloud and operating cost from the agreed isolation model, regions, backups, identity, storage, logs, jobs and staffing. The earlier single-stack estimate is not a validated SaaS business budget. Use the [AWS SaaS Lens](https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/saas-lens.html) for the architecture/operations review.

## 7. Commercial release and sales preparation

Interview the two PEs and 5–8 people across prospective consultancies: practitioners, technical approvers and a buyer/IT representative. Establish their common case types, current tools, deliverables, handling of client confidentiality, purchase authority, annual spend, SSO expectations and willingness to pay for the proposed workflow.

Proposed packaging to test: an annual firm subscription including an active-engineer allowance, reviewer/read-only access and support; charge separately for additional active seats, unusually heavy computation or a dedicated environment where justified. Start with a defined paid design-partner pilot and manual invoicing. Avoid coding a pricing system before learning how firms buy. Do not promise unlimited custom engineering work within the subscription.

Before paid engineering reliance, assemble a qualified-method capability statement, validation summary, sample report, onboarding/training material, security/architecture summary, data ownership/export/retention policy, service/support terms and an incident contact. Have appropriate counsel and rights holders resolve standards/data permissions and contract, privacy and liability terms for the chosen launch jurisdictions. Identify whether professional/cyber insurance is needed. Customer purchase of a standard alone does not settle the product's use of reproduced material; ASME provides a permissions process. [ASME publication and permissions information](https://www.asme.org/codes-standards/publications-information).

Do not claim ASME certification, SOC 2, ISO certification or a legal electronic-signature equivalence without the corresponding evidence. Decide which assurance work customers actually require and budget it. Record ownership/licensing of PE contributions, source workbooks, reference datasets, third-party assets and software dependencies.

## 8. Delivery sequence and release gates

These are dependent work packages, not a promise that the next numbered version finishes enterprise readiness. Engineering qualification and platform work can be scheduled alongside each other; implementation remains with one owner under AGENTS.md.

| Priority / package | Work | Exit evidence |
|---|---|---|
| **E0 — baseline and trust** | Triage the enterprise review, preserve source/user-note qualifications, define review/issuance states, reconcile inventory and accurate verification summaries | Stable manifest; reproduced defects addressed; no misleading report; capability list and release-blocker list |
| **E1 — design-partner specification** | Two-PE kickoff, anonymized cases, consultancy workflow/roles, initial method list, interview buyers | Named owners, benchmark corpus, workflow/report acceptance criteria and an explicit pilot capability contract |
| **E2 — private firm access** | Protect reads and first-admin creation, managed identity/MFA, separate firm environments, project permissions and privileged access | Unauthorized-access matrix passes; independent access review; no customer data exposed through reports, jobs or audit endpoints |
| **E3 — qualified assessment workflow** | Source reconciliation, method qualification, evidence storage, independent review gates and immutable issued reports | PEs accept the scoped case packages; mandatory omissions resolved or the affected route blocked; source/benchmark/report evidence linked |
| **E4 — operated pilot service** | CI on the actual release, PostgreSQL/image/infrastructure checks, staging deployment, resource limits, backup/restore, monitoring and support | Successful deployed smoke/load checks and recovery exercise; named operator; costs and support capacity understood |
| **E5 — controlled paid pilot** | Two consultancy tenants, bounded cases and users, training, support, parallel comparison with existing engineering practice | At least one paid engagement; adoption/time-saving data; no unresolved critical result, confidentiality or lost-record defects |
| **E6 — repeatable commercial release** | Resolve pilot findings, qualify the marketed scope, procurement package, release/change management and repeatable onboarding | Product, engineering, platform and commercial approvals recorded against a release artifact; support and subscription process operating |

Before E2/E4 are complete, the PEs can review anonymized packages in the local environment or an appropriately protected evaluation setting. External production use must satisfy both the platform and engineering gates. Payment for evaluation does not make an unqualified method production-ready.

Suggested service planning targets: 99.9% monthly availability, RPO of one hour and RTO of four hours, subject to architecture, staffing and a successful recovery exercise. These are candidates to negotiate, not an SLA currently offered. Keep them separate from engineering-correctness acceptance criteria, which cannot be expressed as an uptime percentage.

## 9. The next 30 days

| Window | Owner / implementation work | PE and commercial work | Observable result |
|---|---|---|---|
| Days 1–5 | Reconcile this review with Claude; scope E0/E2; choose the pilot isolation and identity design | Joint kickoff; record specialties/hours; choose common workflows and collect initial cases | One ordered backlog, a pilot requirements sheet and a benchmark list |
| Days 6–10 | Address report trust and access blockers; define permission matrix and released-record model | Walk two cases from blank input to delivered report; review source/errata issues and method domains | Reviewed report structure, first independent expected results, implementable access design |
| Days 11–20 | Build and independently check access/isolation; establish deployment pipeline and evidence storage as scoped | Expand benchmark/boundary cases; interview firms and IT; select pilot capability list | Evidence for access boundary and method qualification, buyer feedback and a measured baseline |
| Days 21–30 | Complete a staging deployment and recovery exercise if dependencies are ready; triage remaining gates | Rehearse onboarding and independent review; agree pilot terms and staffing | A documented go/no-go for a hosted pilot and a costed next phase |

The 30-day outcome is a credible pilot decision, not a guarantee of public release. Re-estimate dates after the first week's staffing and source findings. Completing all A–F domains may take materially longer than a restricted pilot.

## 10. Decisions and working boundaries

Confirmed: enterprise SaaS direction; consultancies as the first segment; two PEs offering the described support; AWS as the previously selected cloud. Recommended but not yet customer-validated: dedicated deployments for the first firms, role assignments/cadence, the initial method shortlist, pricing model and service targets.

Record next: PE names/specialties/hours; pilot firm and data permissions; first method/domain list; launch region/jurisdiction; platform/security owner and budget; identity provider based on buyer needs; commercial terms and source rights. These refine implementation and sales planning; they do not prevent the immediate E0/E1 work.

Claude remains the implementation owner. This requested review and planning update does not transfer ownership, authorize parallel implementation, lift the owner's GitHub-push hold, or authorize paid infrastructure deployment. Historical build manifests and engineering records remain immutable. Future changes should link the enterprise package ID, specific findings, PE acceptance evidence and actual verification results.
