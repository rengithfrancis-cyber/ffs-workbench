# Firm access design (enterprise review E-02) — for the platform/security and PE review

19 October 2026. Prepared by Claude as implementation owner, per [ENTERPRISE_START.md](ENTERPRISE_START.md) task 3, for the
platform/security owner (still to be named) and the owner, with the PEs for the project-membership rules. It answers finding
**E-02** of [the enterprise review](CODEX_ENTERPRISE_REVIEW_0960.md): the application has one workspace per deployment, accounts
are workspace-wide and there is no firm or project boundary. Nothing below is implemented; E-02 stays open until the boundary is
built and independently checked. The hosted PE evaluation described in [PE_EVALUATION_LAUNCH_PLAN.md](PE_EVALUATION_LAUNCH_PLAN.md)
is the starting point and already follows the pattern proposed here for one firm.

## 1. Boundaries to protect

| Boundary | Threat | Where it is enforced |
|---|---|---|
| **Between firms** | Firm B reads or changes firm A's records, reports, evidence, accounts, audit or policy | Separate deployment and database per firm (§2); nothing in the application has to tell firms apart |
| **Between projects in a firm** | An engineer sees a client project they are not assigned to | Project membership checked server-side on every record route (§3) |
| **Between duties in a firm** | Account administration confers engineering acceptance; an author accepts their own work | Separate administrator and approver roles (§4); the independence rule of 0.98.0 ([REVIEW_ISSUANCE_DESIGN.md](REVIEW_ISSUANCE_DESIGN.md) §3) |
| **Operator and support** | The operator reads customer data without a trace, or a support login outlives the incident | No standing support accounts; time-limited, audited break-glass (§6) |

## 2. Tenancy for the pilots: one deployment per firm (silo)

**Recommendation.** Each pilot firm gets its own stack from the same Terraform and the same image digest: ECS service, RDS
PostgreSQL instance (or at minimum its own database with its own credentials), Secrets Manager secrets, CloudWatch log groups, ALB
listener rule and hostname (`<firm>.<domain>`), and its own Cognito user pool. This is what the PE evaluation runs today for one
"firm" (ECS Express service `ffs-pe-eval`, RDS `ffs-pe-eval`, pool `us-east-2_8Em30ehx9`, Cognito before the ALB forwards).

Why: the application is a one-workspace design (schema 10, one `Store` per process). A silo needs **no change to any data path** to
separate firms, which is the only isolation claim that can be made today without an independent cross-tenant test of every route,
job and report. It also matches how consultancies buy: a firm's data is in a database that only its stack can reach, which answers
the first procurement question directly.

| | Silo (one stack per firm) — recommended for pilots | Pool (one stack, shared database) — later option |
|---|---|---|
| Isolation | Network and credential separation; a bug in the application cannot cross firms | Every table carries `firm_id`; row-level security in PostgreSQL plus a trusted firm context on every request and job; needs independent cross-tenant verification of every route, report, PDF job, export and audit path |
| Cost per firm (Ohio list prices, from the launch plan's observations) | RDS `db.t4g.micro` ≈ US$12/month (or `db.t4g.small` ≈ US$23) + 20 GiB gp3 ≈ US$2; Fargate 1 vCPU/2 GiB ≈ US$36; ALB ≈ US$18 + data; Secrets, logs, backups ≈ US$5: **≈ US$75–90 per firm per month** at pilot load, before taxes and support | ≈ US$60–120 total for several firms, plus the engineering and verification cost of the pooled design |
| Upgrades | Same digest rolled firm by firm; a firm can be held on a version | One rollout for everyone; no per-firm hold |
| Noisy neighbour | None | Calculation and PDF jobs need per-firm quotas |
| Backup and restore | Per firm, already exercised once (restore check in the launch plan) | Per-firm restore means a filtered export |
| Offboarding | Snapshot, export, delete the stack | Filtered export and deletion inside a shared database |
| Procurement | Simple story: dedicated database | Needs the isolation evidence package |
| Operations | N stacks to watch; needs fleet automation (Terraform workspace per firm, one alarm set per stack routed to one topic) | One stack |

The pooled design is kept as a documented later option. Moving from silo to pool is a one-way migration of each firm's database into
a shared one with a `firm_id` added to every table; moving from pool to silo is a filtered export. Neither is needed for the pilots.

**Decision for the platform owner (P-1).** Confirm silo per firm for the first two or three firms and the cost envelope above.
**(P-2)** One Cognito user pool per firm (clean offboarding, per-firm MFA and federation settings) or one pool with a group per firm
(fewer resources, shared sign-in domain)? The recommendation is one pool per firm.

## 3. Project membership inside a firm — implemented in 0.99.31 ([PROJECT_MEMBERSHIP_09931_INCREMENT.md](PROJECT_MEMBERSHIP_09931_INCREMENT.md), EDR-H70; schema 14, additive)

As built: the rules below, with one deviation (standalone records behave as a firm-visible project until the PEs decide M-1; EDR-H70) and membership and visibility kept as append-only histories rather than an `ended_at` marker.

Today a signed-in account sees every project in the workspace. Consultancies serve several clients with different access
restrictions, so a project needs members.

```
project_members (project_id, user_id, project_role, added_at, added_by)   -- append-only with an ended_at marker
projects.visibility: 'firm' (default: every account of the firm) | 'restricted' (members only)
```

| Project role | May |
|---|---|
| **lead** | Everything below, plus add and remove members and change visibility |
| **engineer** | Create and edit drafts, save runs, tool runs and studies, comment, submit |
| **reviewer** | Read, comment, review, return (subject to the account role and the independence rule) |
| **reader** | Read records and reports only |

Rules:

- The account role (author, reviewer, approver) says what a person may do anywhere; the project role says where. Acceptance still
  needs the approver account role **and** at least reviewer membership of the project.
- Enforcement is **server-side in the route layer**, not in the middleware (which only knows the path): every route that names a
  record resolves its project and calls `store.may_access(user, project_id, need)`. Standalone snapshots (saved without a project)
  belong to an implicit "Unfiled" project visible to firm administrators and approvers only. Lists (`/api/projects`, `/api/assessments`,
  studies, tool runs, audit) are filtered by membership.
- Reports and PDFs, comparisons, re-runs, exports and the audit log follow the record's project. The access matrix
  ([ACCESS_MATRIX.md](ACCESS_MATRIX.md)) gains a column "project check" and a test asserts that every record route has one.
- Membership changes are audited and listed in the project report.
- Default for existing data: every existing project is `firm`-visible, so nothing disappears on upgrade; a lead restricts a project
  deliberately.

**Decision for the PEs (M-1).** Do consultancies need per-project restriction from the first pilot, or is firm-wide visibility
acceptable for the two design-partner firms with restriction following before paid pilots? **(M-2)** Should a reader role exist
(for a client contact) or is external sharing always by issued PDF?

## 4. Roles: separate administration from engineering approval — implemented in 0.99.1 ([ADMIN_ROLE_0991_INCREMENT.md](ADMIN_ROLE_0991_INCREMENT.md), EDR-H40)

The enterprise review noted that the account **approver** also administers accounts and the policy. Proposal: add an
**administrator** role that manages accounts, the policy and project membership and has **no** engineering review authority (it
cannot record `reviewed` or `accepted`). The approver keeps engineering acceptance and loses account administration. Existing
approvers are given both roles on upgrade so no workspace locks itself out; the first bootstrap account (`scripts/create_admin.py`)
becomes an administrator, and the firm then names its approvers.

Accounts may hold more than one role (a small firm's principal is often both); the review event records which role acted. The
independence rule is unaffected: it compares accounts, not roles.

## 5. Identity and MFA

| Layer | Pilot (as deployed for the PE evaluation) | Proposed next | Later |
|---|---|---|---|
| Who may reach the service | Cognito user pool at the ALB, self-registration off, authenticator MFA required, 15-minute ALB session | Same, one pool per firm (§2) | Federation of the firm's own identity provider (SAML/OIDC) through the firm's pool; SCIM provisioning if buyers require it |
| Who the application knows | Separate Workbench account and password; sign-in limits (0.97.2) | **Single sign-in:** the application validates the `x-amzn-oidc-data` header the **load balancer** signs (ES256): it fetches the public key named by the JWT header's `kid` from the regional endpoint `https://public-keys.auth.elb.<region>.amazonaws.com/<kid>`, checks that the header's `signer` is the expected ALB ARN, that `exp` has not passed and that the request arrived through that ALB, then maps the claims' subject to the Workbench account by its stored subject or e-mail; no second password; an unmapped identity is refused and audited. The header is not verified with Cognito's keys: Cognito signs the ID token, the ALB signs this header (Codex review R-07). | Direct OIDC in the application for deployments without an ALB |
| Sign-out | Application logout revokes the application session only; the ALB/Cognito session (≤ 15 minutes) is not cleared — a recorded gap | Logout revokes the application session, **expires every ALB authentication session cookie**: the listener's configured session cookie name (default `AWSELBAuthSessionCookie`, set per firm by Terraform and passed to the application as `FFS_ALB_SESSION_COOKIE`) with every shard the ALB may write, `-0` to `-3` (up to four shards), each set with an expiry in the past (Codex review R-08) and redirects the browser to **Cognito's `/logout` endpoint** with the client id and the firm's sign-in page as the return address, so all three layers end (AWS documents this sequence; there is no ALB-side logout endpoint). | — |
| MFA inside the application | None (Cognito provides it) | None needed while every path to the application passes the ALB; a direct-to-task path is blocked by the task security group (ALB group only) | TOTP in the application for non-AWS deployments, if ever needed |
| Account lifecycle | Operator one-off task creates accounts; administrator disables | Administrator invites (Cognito) and creates the mapped Workbench account in one step; disabling in either layer ends access (application sessions end on disable today) | SCIM |

Sign-in limits, the loopback-only local mode and the server-side first administrator (0.97.x) stay.

**Decision for the platform owner (P-3).** Approve the single sign-in mapping (the application trusts the header only when its `signer` is the ALB ARN configured as `FFS_TRUSTED_ALB_ARN`, its signature verifies against the ALB regional public key and the `iss` claim names the firm's pool) and the three-layer logout above. Source: [AWS ALB authentication guidance](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/listener-authenticate-users.html).
**(P-4)** Which firms need SSO federation in the first year? This decides whether federation is designed now.

## 6. Support and operator access

- **No standing support account** in any firm's workspace. Support works from the audit log, logs and the firm's own export unless the
  firm asks for hands-on help.
- **Break-glass:** a time-limited (default 4 hours) administrator account is created by a one-off task from a secret, as the first
  administrator is today (0.97.2), with the firm's written request recorded in the ticket; every action is audited under that
  account; the account is disabled by the same mechanism when the window ends and the firm's administrator can see it in Accounts.
- **Database access** only through operator tasks in the firm's stack (as the PE evaluation's verification and restore tasks were
  run), never with shared credentials. The RDS-managed secret rotates every seven days; the application must re-read it on
  rotation (open item in the launch plan: a running task does not refresh an injected secret). Proposal: the application reads the
  database password from Secrets Manager at connection time with a short cache, or the service is redeployed on rotation by an
  EventBridge rule.
- **Operator identity:** AWS console and CLI access through the owner's account with MFA; no long-lived access keys; CloudTrail on.
- **What the operator can see:** CloudWatch logs carry no record content (the application logs no request bodies); PDF rendering runs
  in the task; backups are encrypted snapshots in the firm's stack.

## 7. Onboarding and offboarding

**Firm onboarding** (one Terraform workspace per firm):

1. Provision the stack (`firm` variable: names, hostname, pool, budget alarm routed to the shared alerts topic).
2. Create the first administrator through the secret-referenced bootstrap task (0.97.2); the firm's administrator changes the
   password at first sign-in (or, with §5, is mapped to their Cognito identity).
3. The administrator sets the workspace policy (independence rule, evidence rules), names approvers, invites engineers and creates
   the first projects. The workspace name (`FFS_WORKSPACE_NAME`) is the firm's.
4. Hand-over record: hostname, administrator, alert routing, backup schedule, support contact, agreed retention.

**User offboarding:** disable the account (sessions end immediately today) and the Cognito user; records, reviews and comments the
person made stay attributed and immutable. Nothing is deleted.

**Firm offboarding:** export the workspace (a `scripts/export_workspace.py` that writes the SQLite form of the PostgreSQL database with
the existing copy-verification, plus every issued package once §6 of the review design exists), hand it over with its hashes, take a
final encrypted snapshot, then destroy the stack after the agreed retention. The firm owns its data; the export is the complete
record.

## 8. Migration implications

- Schema changes in §3 and §4 are **additive** (new table, new nullable columns, new role values) and keep SQLite and PostgreSQL in
  step through the existing migration path; existing records are untouched and remain reviewable.
- No data moves between databases for the silo pilots. The pooled option would need a `firm_id` on every table and row-level
  security; it is not scheduled.
- The local single-user workbench (open workspace on loopback) keeps working; project membership is bypassed when there are no
  accounts, as the identity rules are today.

## 9. Delivery plan

| Increment | Content | Evidence |
|---|---|---|
| **0.99.1 (done)** | Administrator role separate from approver (§4) | `tests/test_administrator_role.py` (role rules, legacy upgrade keeps both, first account, API split); access matrix regenerated; manifest `docs/evidence/adminrole-0991.json` |
| **0.99.31 (done)** | Project membership and visibility (§3); every record route checks the project; audit and lists filtered | Access matrix "Project check" column; `tests/test_project_membership.py` (every checked route as an outsider and as the lead, each role's needs, administrators, lists and audit, upgrade, local mode); browser `members.spec.cjs` |
| 0.98.6 | Single sign-in from the ALB identity header and the three-layer logout (§5) | Signed-header tests with a test ALB key pair and `signer` checks; a deployed check on the PE stack |
| Infrastructure | Terraform `firm` workspace, per-firm pool, alarms, credential refresh on rotation (§6) | `terraform validate` in CI; a second stack provisioned beside `ffs-pe-eval` |
| Independent review | Codex reviews each increment; the platform/security owner reviews the isolation design and a staging deployment | Review notes with finding IDs |

## 10. Decisions requested

P-1 silo per firm and cost envelope · P-2 pool per firm · P-3 single sign-in mapping and two-layer logout · P-4 federation timing ·
M-1 restriction from the first pilot or later · M-2 reader role for client contacts. Also still open from earlier increments: MFA and
SSO in the application itself, the sign-in lockout trade-off (0.97.2), and the platform/security owner's name and budget.
