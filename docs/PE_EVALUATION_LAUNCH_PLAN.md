# Private PE evaluation launch

18 October 2026. The owner authorized preparing the hosted evaluation and then asked Codex to set up the newly opened AWS account. Claude remains the application implementation owner under [AGENTS.md](../AGENTS.md). This is the launch and evaluation package; it does not change application code, transfer development ownership or lift the GitHub-push hold.

## Outcome and timing

Give the owner and two Professional Engineers individual access to a working, private FFS Workbench evaluation. Use one deliberately shared workspace with synthetic cases. Learn whether a consultancy engineer can prepare, inspect, revise and review an assessment and its report.

Target: **2–3 working days after cloud spending is agreed and the required release/access changes are ready**, with up to five days if account restrictions, container publishing or authentication integration need work. This is an estimate, not a booked launch date. A deployable container and working identity boundary are on the critical path.

The enterprise qualification and confidential-customer pilot gates in [ENTERPRISE_SAAS_OBJECTIVES.md](ENTERPRISE_SAAS_OBJECTIVES.md) remain separate. Full Annex 9A–9F scope is unchanged.

## Observed starting point

| Item | Observed state | Consequence |
|---|---|---|
| AWS | Signed-in console for project **Escape Velocity**, account ending **6533**, region **us-east-2 (Ohio)** | Owner has asked for setup in this account; no local access keys are needed in chat |
| AWS inventory | Route 53 shows **0 hosted zones**; ECS shows **0 clusters in Ohio** | No existing DNS zone or Ohio ECS service to reuse; other services/regions have not been exhaustively inventoried |
| Account plan | Console displays a free plan | Check service eligibility and credits before provisioning; do not assume the stack is free or upgrade the plan silently |
| Local tooling | AWS CLI, Terraform and Docker were not found; no local AWS profile was configured | Use an authorized cloud build/deployment route or install tooling separately; a console login does not authenticate a local CLI |
| Existing infrastructure | `deploy/aws/` already describes Fargate, ALB, RDS, networking and monitoring | Reuse its application/container contract; existing defaults are production-oriented |
| Existing listener | `deploy/aws/edge.tf` forwards directly to the application | Add and verify the access boundary before any populated application is reachable |
| Release | Claude is preparing 0.96.1 report-integrity changes; application files are still changing | Wait for a completed immutable manifest and verification before selecting an image |
| Authentication | E-01 anonymous reads remains open in the reviewed source | An outer sign-in boundary must protect every path until application authentication is implemented and verified |
| Demo data | The local seed includes source-report-derived cases and documented shared demo credentials | Do not upload the normal database or reuse the local seed unchanged |
| Repository | Owner's GitHub-push hold remains in force | Do not trigger a tag deployment; decide an explicit artifact-publication route |

These observations establish the starting state, not a successful application deployment. See the setup log below for subsequent changes.

### Setup log — 18 October 2026

- Owner authorized **up to US$200/month** for the PE demo and supplied the administrator/alert email in chat. Do not repeat the spending-authorization question unless the scope or amount changes.
- Created private ECR repository **`ffs-pe-eval/workbench`** in **us-east-2**. The console confirms successful creation, immutable tags and AES-256 encryption. Scan on push was selected at creation; verify effective registry scanning configuration before the first build. Repository is empty; no application image has been uploaded.
- AWS billing shows **$100 credits remaining**, **183 days** on the free plan, and **$0.00 due** at inspection. These are account observations at this time, not a promise of free hosting or a complete cost forecast.
- Created recurring budget **`ffs-pe-eval-monthly-200`**, US$200/month from October 2026, using unblended costs with credits/refunds excluded. Alerts are configured at actual cost above 50%, 85% and 100%, and forecast cost above 100%. No automated budget actions are attached.
- Initial direct-email alert delivery failed: the budget showed 0/1 verified recipients and status Inactive. Sending that verification email was denied for `notifications-contacts:CreateEmailContact`, `notifications-contacts:SendActivationCode` and `notifications-contacts:ListEmailContacts`. This failure remains distinct from the successful SNS route below.
- Follow-up: the signed-in `managed/AccountFullAccessRole` already has `AdministratorAccess` and no permissions boundary. AWS documents an explicit `notifications-contacts:*` denial for the simplified project-account experience. Adding another administrator policy is not a remedy. Investigate the documented SNS budget-notification route instead of changing the account's managed guardrails. Sources: [project policies](https://docs.aws.amazon.com/accounts/latest/reference/scps-and-rcps-for-projects.html), [SNS budget notifications](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-sns-policy.html).
- Created SNS topic **`ffs-pe-eval-alerts`** in Ohio, preserved its owner policy and allowed `budgets.amazonaws.com` to publish only for this account and the `ffs-pe-eval-monthly-200` budget ARN. Connected all four budget notifications to the topic. The owner confirmed the email subscription; a subsequent `list-subscriptions-by-topic` response returned a subscription ARN rather than `PendingConfirmation`. The SNS email subscription is active. No actual threshold-triggered budget email has been observed yet; the original direct-email recipient may still show inactive.
- Created **`ffs-pe-eval-vpc`**, ID **`vpc-09e3deb4d92badb0b`**, CIDR **`10.40.0.0/16`**, with two public and two private subnets in Ohio AZs a/b, DNS resolution/hostnames enabled, an internet gateway and separate public/private route tables. Resource tag: `Environment=pe-eval`. Console workflow reports Success. No NAT gateway or VPC endpoint was requested. No app, database or public application ingress has been attached.
- AWS CloudShell is available with Python/boto3 and Docker 25.0.16. It provides a cloud build/deployment route without local access keys or a GitHub push. Available image-build disk space still needs checking separately from the 1 GiB persistent home directory.
- Claude froze application **0.96.1** in `docs/evidence/integrity-0961.json`. Codex verified all **589** source-snapshot hashes against that manifest, with no mismatches. Its recorded checks are implementation verification: 726 Python tests run (721 passed, five PostgreSQL skips), 62 JavaScript tests, API contracts, and 141 expected browser results with zero unexpected/flaky/skipped. A Docker build and PostgreSQL suite were not run for that increment. Claude's next access-control changes are in flight; do not build from the mutable working tree.
- Ohio's AWS Price List API returned **US$0.032/hour** for PostgreSQL `db.t4g.small`, single AZ (US$23.36 at 730 hours), excluding storage, backups and other charges. RDS reports PostgreSQL **16.15** orderable on that instance with gp3 storage starting at 20 GiB.
- The seven-day database request was rejected with `FreeTierRestrictionError`. The owner explicitly chose **keep the free plan for now**. Codex exited the unsubmitted upgrade workflow; no payment method was entered and no paid-plan upgrade was submitted. A US$200 project spend limit was selected during the abandoned wizard; do not treat it as active or confuse it with the existing budget alerts.
- RDS accepted the revised **`ffs-pe-eval`** database: PostgreSQL **16.15**, **`db.t4g.micro`**, **20 GiB gp3**, single AZ, private, encrypted, **one-day automatic backup retention**, deletion protection and an RDS-managed master secret. Initial response: **creating**. Database security group **`sg-0642b2a1b201d77dc`** has no inbound rules. This is a free-plan trial configuration, not the proposed seven-day-backup deployment.
- Created ECS cluster **`ffs-pe-eval`** (Active, no service yet). Created service roles `ffs-pe-eval-execution`, `ffs-pe-eval-task`, and `ffs-pe-eval-infrastructure`. The execution policy permits ECR login, image reads from only `ffs-pe-eval/workbench`, writing only `/ecs/ffs-pe-eval` logs, and reading only this database's secret. The task role has no application AWS permissions. The infrastructure role uses AWS's standard `AmazonECSInfrastructureRoleforExpressGatewayServices` policy. No managed account role or account guardrail was changed.
- Created Cognito pool **`us-east-2_8Em30ehx9`**, named **`ffs-pe-eval`**, with self-registration disabled, required authenticator MFA, deletion protection and domain prefix `ffs-pe-eval-333033966533`. No app client or user has been created. Pool configuration alone does not protect an application; ALB integration and external checks remain outstanding.
- Created application and PostgreSQL CloudWatch log groups with **14-day retention**. CloudShell's Docker volume has approximately 10 GiB free, separate from its 1 GiB persistent home.
- Codex reran three report-integrity regression checks against the verified 0.96.1 snapshot: all passed (verbatim recorded text, qualification on all report types, removal of presentation rewriting). Log: `.work/pe-eval/integrity-0961-focused.log`. This is focused verification, not complete independent review or hosted/PDF validation.
- App hosting, integrated access boundary and invitations are not yet completed. No live application URL exists.

## Proposed AWS configuration

Environment name: **ffs-pe-eval**. Region: **us-east-2**. Initial population: three named people. Duration: an initial two-week evaluation, followed by an owner decision to continue or close it.

| Component | Initial configuration |
|---|---|
| Application | Existing Linux/x86 container; one steady-state Fargate task, 1 vCPU / 2 GiB; port 8787; readiness `/api/ready`; allow transient replacement capacity during deployment |
| Database | Free-plan trial: private PostgreSQL 16.15, `db.t4g.micro`, 20 GiB gp3, single AZ, encrypted, one-day automated backups. The original `db.t4g.small` / seven-day configuration requires a later plan decision |
| Network | Dedicated evaluation VPC; private subnets for the database. For the Express Mode route, app tasks can use public subnets for outbound image/secrets access, with inbound traffic allowed only from the load balancer security group. Verify this restriction before placing application data there. No public database or direct application ingress. No NAT gateway initially |
| Web address | First try the AWS-provided HTTPS address from **ECS Express Mode**, so buying a domain is not a prerequisite. Confirm identity-rule integration before choosing this route. If it cannot preserve the required protection, use the existing Terraform route with an owner-selected domain and certificate |
| Access | Invitation-only Cognito user pool with self-registration disabled, MFA, HTTPS ALB authentication before forwarding on every application path; unmatched hosts rejected |
| App identity | Separate named app accounts until verified SSO mapping exists; owner manages users, PEs receive only the roles needed for evaluation. Explain the temporary two-sign-in flow if retained |
| Storage and secrets | Private image repository, immutable release digest, managed secrets; no standards PDF, source workbooks, customer database or credentials in the image |
| Operations | CloudWatch logs with bounded retention, readiness/failure alerts, owner notification destination, backup/restore check, recorded rollback image |
| Cost control | One steady-state app task, no automatic scale-out for the initial three users, small database, bounded log retention; spending notifications and an owner review before extending the trial |

ECS Express Mode supplies an HTTPS service address and supporting Fargate/load-balancer resources. It still incurs charges for underlying services. Its managed resources can be customized, but conflicting future updates must be checked. This is a proposed deployment route, not something currently implemented in this repository. See [AWS getting-started documentation](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/express-service-getting-started.html), [created resources](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/express-service-work.html) and [customization behavior](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/express-service-advanced-customization.html).

For the access boundary, configure an HTTPS authenticate action before forwarding, with unauthenticated access rejected or redirected to sign-in. AWS documents [ALB authentication](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/listener-authenticate-users.html). An ALB session is separate from the application session: test complete logout, expiry and account removal across both. Do not claim app-level tenant isolation or SSO from the presence of an outer login screen.

### Authorized cost envelope

The owner authorized **up to US$200 per month**, with a preliminary working estimate of roughly **US$120–170 per month** for a continuously running small evaluation stack. This is a planning allowance, not a verified Ohio quote or a hard billing cap. Confirm the chosen region's compute/database prices, service availability and final network configuration before creating paid resources.

**Latest constraint: remain on the free account plan.** The earlier allowance does not authorize upgrading after the owner's subsequent decision. Resources consume available credits; this is not unlimited free hosting. The account showed US$100 of credits before provisioning. The smaller database and omission of NAT reduce the earlier estimate; actual credit consumption and service eligibility must be checked as hosting is brought online. Do not promise uninterrupted operation after credits or the trial expire.

The estimate assumes one app task, one small single-AZ database, one ALB, modest traffic and logs, and potentially one NAT gateway. AWS's published N. Virginia Fargate example rates imply approximately $36/month for one 1-vCPU/2-GiB Linux/x86 task at 730 hours; the Ohio NAT example is $0.045/hour (about $33/month), plus processing. The ALB example base rate is $0.0225/hour (about $16/month), plus capacity and public IPv4 charges. Database, storage, secrets, logs, transient deployment capacity and transfer need their own line items. No domain purchase, paid support subscription or long-term savings commitment is proposed.

Sources: [Fargate pricing](https://aws.amazon.com/fargate/pricing/), [VPC pricing](https://aws.amazon.com/vpc/pricing/), [load-balancer pricing](https://aws.amazon.com/elasticloadbalancing/pricing/). Credits may offset the bill but are not assumed. [AWS Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html) provides monitoring and alerts; an alert is not a guaranteed spending stop.

## Implementation handoff and launch sequence

| Step | Owner / dependency | Completion evidence |
|---|---|---|
| 1. Confirm spending and operating contact | Product owner — supplied | US$200/month authorized; administrator/notification address supplied in chat |
| 2. Freeze release candidate | Claude | Stable source revision/manifest, completed checks, open limitations, build instructions; include report-fidelity fix |
| 3. Prepare access and clean data | Claude for application/config changes; cloud operator for provisioning | Production bootstrap closed, identity boundary configured, no shared demo credentials; fresh synthetic dataset; no source/customer files accidentally bundled |
| 4. Publish container privately | Cloud operator; select authorized artifact route | Reproducible build, private repository URI and immutable digest; preserve GitHub-push hold unless specifically lifted |
| 5. Create isolated AWS resources | Cloud operator, after spending decision | Resource inventory, HTTPS address, private database, identity policy, notification routing, cost estimate and rollback record |
| 6. Run hosted acceptance checks below | Codex review/verification with isolated test data | Actual results against deployed digest, not local or historical test results |
| 7. Give PEs access | Owner supplies names/emails and authorizes invitations | Both PEs sign in and complete the exercises; record issues and next review date |

Do not deploy the changing workspace directly or use the stale `0.93.1` default image tag. The hosted data must be recreated safely in its own database, with a tested administrative import/seed path. The current Docker image does not contain `scripts/seed_demo_workspace.py`, and that local seed is unsuitable unchanged.

## Hosted checks before PE invitations

Record each check as **pass / fail / unrun**, with timestamp, deployed digest and evidence location. All are currently **unrun**.

1. HTTPS works from an ordinary external browser. A signed-out client cannot retrieve the home workspace, project/record data, reports, PDFs, exports, account/audit information or invoke calculations through alternate routes/methods. Test direct ALB hostnames, application addresses and any extra listener rules as well as the advertised URL.
2. Only the three intended accounts can enter. Self-registration and public first-admin creation are closed. Password setup and MFA work. Test expiry, both layers of logout, disabled-user behavior and the emergency procedure to close all access.
3. Owner and each PE can complete their permitted workflow. Audit actions resolve to the named app actor. State clearly that everyone in this evaluation can see the shared sample workspace.
4. Each PE creates/saves a calculation, closes the browser, signs in again and reopens the same record. A new run preserves the earlier result. Changes to one draft are not silently lost when another user edits it.
5. Engineering, saved-run, study and tool reports retain the original notes, source qualifications and units. Open the server-generated PDF and compare it with the stored record. Include the E-03 synthetic note from the enterprise review as a regression case.
6. Two simultaneous PE workflows, including a calculation and a PDF request, finish without lost records or an unusable service. Record latency and failures; make no production capacity claim from this small check.
7. Restart/replace the application task and verify records persist. Restore a database backup to an isolated test target and verify a known record and its fingerprint. Rehearse rollback using the previous compatible image and record any schema constraint.
8. Verify the notification destination and cost alert configuration. Record the operator, how to disable access, and when evaluation resources will be reviewed. Never treat a budget notification as an enforced ceiling.

## PE evaluation kit

### Session format

Use a 45-minute first session with both PEs: 5 minutes of context and sign-in, 15 minutes per exercise, 10 minutes prioritizing findings. Ask each PE to work through both exercises independently afterward. Do not guide every click; capture where help was needed.

### Exercise 1 — prepare and revise an assessment

Use **PE-01: Synthetic cylinder**, created specifically for this evaluation. One PE acts as the assessment author. Enter component/flaw geometry, units, operating conditions and evidence basis; select a supported method, calculate, inspect applicability and save. Change one permitted input, save a second run, compare the runs and export the engineering report. Reopen the first run to confirm it remains intact.

Collect: missing inputs, confusing units/labels, unclear method selection, time to first saved report, occasions requiring help, and whether the report contains the evidence the firm normally expects. These are usability observations; numerical qualification needs a separate independently established reference case and tolerances.

### Exercise 2 — inspect and challenge a record

Use **PE-02: Synthetic review case**, containing a clearly identified missing/uncertain evidence item and a long reviewer note. The other PE acts as checker: identify the uncertainty, trace the input and method references, comment, request a revision and inspect the resulting report. Swap roles for the follow-up session using a fresh copy. Record any point at which the workflow implies acceptance or issuance that the evidence does not support.

Until E-04 is resolved, any review-status controls are being evaluated for workflow only. A saved or accepted record does not establish equipment fitness, independent method qualification or a formally issued report.

### Feedback worksheet — one record per issue

| Field | Entry |
|---|---|
| PE / session / build | |
| Exercise and record identifier | |
| What you were trying to do | |
| Steps taken | |
| Expected behavior | |
| Actual behavior / exact message | |
| Impact | Blocked task / misleading engineering information / extra effort / cosmetic |
| Evidence | Screenshot or sample report reference using evaluation data only |
| Suggested change | |
| Owner / next action / retest result | |

After both sessions, combine duplicates and rank the top five impediments. Separate usability improvements, confirmed calculation/report defects, source-qualification questions and requests for later product scope. Agree the next review date and one measurable outcome for each fix.

### Invitation draft — not sent

**Subject:** FFS Workbench — private PE evaluation

Thank you for helping shape FFS Workbench for engineering consultancies. We have prepared a private evaluation workspace for the three of us.

Access: **[verified HTTPS link]**. Your individual sign-in instructions will follow through the chosen account-invitation process.

For this first session, please use the supplied synthetic cases. All three participants can see the evaluation workspace. Reports and calculations are evaluation outputs; engineering qualification and formal issuance are still being developed.

We will spend 45 minutes preparing one assessment and reviewing another. Please note missing evidence, confusing steps and anything that would prevent use in your firm's workflow. The aim is to leave with a short, prioritized improvement list and two reference cases for subsequent validation.

**Session:** [agreed time]. **Feedback contact:** [owner's chosen address].

## Decisions still needed

- PE names/emails and the invitation timing. Administrator/notification email and US$200/month spending allowance have been supplied. No invitations have been sent.
- Completed release candidate and artifact-publication route while GitHub pushes remain on hold.
- Confirmation through implementation/testing that the managed HTTPS address can retain the complete access boundary; otherwise an owner-selected domain is needed.
