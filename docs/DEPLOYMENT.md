# Deployment — PostgreSQL, production container, AWS and CI

Application 0.99.29. **Production target chosen by the owner (2026-10-18): AWS**, deployed through beta → gamma → prod stages ([§ AWS](#aws)); the Docker Compose stack
remains for a single Linux host or a test environment. The application runs in two configurations from the same code:

| | Local workbench (default) | Production |
|---|---|---|
| Database | SQLite file (`FFS_DB_PATH`, default `data/workbench.sqlite`) | PostgreSQL 14 or later (`FFS_DATABASE_URL`) |
| Server | `bash scripts/dev.sh` (one process, 127.0.0.1) | Container image, several workers, behind HTTPS |
| Hosts | localhost only | `FFS_ALLOWED_HOSTS` |
| Session cookie | HttpOnly, SameSite=Strict | also `Secure`, plus HSTS (`FFS_COOKIE_SECURE=1`) |

Both databases hold identical tables, columns and stored text (EDR-H28); the same test suite runs on both.

## Settings

| Variable | Meaning |
|---|---|
| `FFS_DATABASE_URL` | `postgresql://user:password@host:5432/database`. When set it is used instead of `FFS_DB_PATH`; a value that is not a PostgreSQL URL stops the application at start (it never falls back to a file). |
| `FFS_DATABASE_PASSWORD` | Optional: the password, inserted into a `FFS_DATABASE_URL` that names only the user (AWS injects it from Secrets Manager). |
| `FFS_DATABASE_SCHEMA` | Optional PostgreSQL schema for the tables (default: the database default, `public`). |
| `FFS_DB_PATH` | SQLite workspace file when no URL is set. |
| `FFS_ALLOWED_HOSTS` | Comma-separated host names the application answers (in addition to localhost); `*` when a load balancer in front already admits only your domain (AWS). |
| `FFS_COOKIE_SECURE` | `1` behind HTTPS: Secure cookie and HSTS. |
| `FFS_MODE` | Shown by `/api/health` (`production` in the image). Anything but `local-development` or `demo` is a deployment and always requires accounts. |
| `FFS_ACCESS` | `accounts` or `local` (0.97.0, E-01). A deployment (above, any `FFS_DATABASE_URL`, or `FFS_ALLOWED_HOSTS` naming a host other than localhost, 0.97.2) is always `accounts` and refuses to start with `local`; `local` is only the single-user workbench on one machine and answers only loopback requests that no proxy forwarded (403 otherwise). |
| `FFS_ADMIN_PASSWORD` | Only for `scripts/create_admin.py` run as a non-interactive task, injected from a secret store (on AWS, the `admin_bootstrap` secret reference); never a literal value in a command, override or file. |
| `FFS_WORKERS`, `FFS_PORT` | Image only: server processes (default 2) and port (8787). |
| `FFS_PDF_BROWSER`, `FFS_PDF_NO_SANDBOX` | Image only: the bundled Chromium for server-side PDF, run without its own sandbox inside the container. |
| `FFS_WORKSPACE_NAME` | Workspace name shown in the app. |
| `FFS_FINDER_MODEL` | Optional (0.99.29): the Amazon Bedrock model or inference profile id the assessment finder uses to read descriptions. Empty (the default): the finder is search-only. See [§ Finder description reading](#finder-description-reading-bedrock). |
| `FFS_FINDER_REGION`, `FFS_FINDER_MONTHLY_TOKENS`, `FFS_FINDER_USER_HOURLY_CALLS`, `FFS_FINDER_CONCURRENCY`, `FFS_FINDER_TIMEOUT_SECONDS`, `FFS_FINDER_MAX_OUTPUT_TOKENS` | Optional limits for that model: region (default `AWS_REGION`), tokens per calendar month across every worker and task (2,000,000), calls per user per hour (30), simultaneous calls per process (4), timeout in seconds (15), output tokens per call (700). |

`GET /api/health` reports version, mode and database kind; `GET /api/ready` answers 200 only when the database answers a query (503 otherwise) and is the probe for load balancers and orchestrators.

## Single host (Docker Compose)

`deploy/docker-compose.yml` runs PostgreSQL 16, the application image and Caddy, which obtains and renews the HTTPS certificate
for your domain. Only Caddy publishes ports (80, 443); the database is on an internal network.

1. A Linux host with Docker Engine and the Compose plugin, and a DNS record for your domain pointing at it.
2. `cp deploy/.env.example deploy/.env` and set `FFS_DOMAIN`, `ACME_EMAIL` and a long random `POSTGRES_PASSWORD`
   (`openssl rand -base64 36`). `deploy/.env` is ignored by git.
3. `docker compose -f deploy/docker-compose.yml --env-file deploy/.env up -d --build`
4. Create the first administrator on the server (there is no public sign-up; until this step every page asks for a sign-in and
   no API route answers an anonymous client):
   `docker compose -f deploy/docker-compose.yml --env-file deploy/.env exec app python scripts/create_admin.py --username <name> --display-name "<Name>"`
   (prompts for the password twice). Then open `https://<your domain>`, sign in, add the other accounts and set the workspace
   policy (Verification & administration → Policy & checklist).

To run a published image instead of building, set `FFS_IMAGE_TAG` and replace `build:` with
`image: ghcr.io/<owner>/<repo>:<version>` (published by CI for version tags).

**Upgrades.** Back up, then `docker compose ... up -d --build` (or a new image tag). The application creates its schema on first
start and refuses a database whose schema is newer than it supports; it never alters stored records.

## AWS

`deploy/aws/` is Terraform for a staged deployment (EDR-H29; stages since 0.99.26, EDR-H65), and `.github/workflows/deploy.yml`
is the pipeline that promotes one image through the stages:

| Directory | What it is | State |
|---|---|---|
| `deploy/aws/shared/` | The image repository (ECR, immutable tags, scanned on push), the GitHub Actions OIDC trust and the build role that only pipeline runs on `main` may assume | `ffs-workbench/shared.tfstate` |
| `deploy/aws/modules/stage/` | One stage: network, database, ECS service, load balancer, optional Cognito sign-in, alarms and the stage's deploy role. Tested offline by `terraform test` (mock provider) | — |
| `deploy/aws/stages/alpha`, `beta`, `gamma`, `prod` | Roots calling the module with each stage's sizing (`main.tf`); `versions.tf`, `variables.tf` and `outputs.tf` are identical in all four | `ffs-workbench/<stage>.tfstate` |
| `deploy/aws/cutover/` | Temporary, for [replacing ffs-pe-eval](#replacing-ffs-pe-eval): a private transfer bucket and two one-off tasks, a dump next to the source database and a verified restore next to the target. Tested offline by `terraform test` | `ffs-workbench/cutover.tfstate` |

**Pipeline.** After CI succeeds on a push to `main`, the Deploy workflow builds the image **once** (tag `sha-<12 hex>`, pushed by
the shared build role) and promotes that same image: **alpha → beta → gamma → prod**. Each stage job runs in the GitHub environment of the
same name; the stage's AWS role trusts only that environment, so beta's credentials cannot touch prod. A stage job registers a
task definition revision with the image, rolls the service (the ECS circuit breaker rolls back tasks that fail `/api/ready`),
confirms the service runs exactly that image, and checks the edge (`scripts/smoke_deployment.py`): the URL's listener rule must
forward to that service's target group, the host must resolve to its load balancer, and with the outer sign-in every anonymous
request must redirect to that stage's own Cognito domain and client with that stage's callback (0.99.28, review R-43). The stage
jobs take this tooling (the action and the smoke script) from the pipeline's own revision, the head of `main` that started the
run; the commit being deployed is used only to build its image, so rolling back to a commit older than the pipeline works
(review R-41). Before any stage can run an image, the pipeline tags it `keep-<12 hex>` to protect retention and gives every stage the same
`repository@sha256:<digest>` URI. The exact published image passes `scripts/check_release_image.py` against disposable PostgreSQL
(production mode, version, anonymous denials, secure session, project save, PDF, logout and non-root user) before alpha can run.
The stage configuration still accepts only a protected tag for bootstrap and the admin task. Reused images are smoke-tested too. The repository has no ECR lifecycle policy, because an ECR rule can
only expire images (a "keep" rule still expires them past its count). Instead each run deletes old images itself
(`scripts/ecr_cleanup.py`): only images whose tags are all `sha-*`, keeping the newest `IMAGE_RETENTION_COUNT` (60) and the run's own.
A `keep-*` image is never deleted by the pipeline, however many there are, so an image a stage runs or may roll back to stays in
ECR; remove one only by hand, after checking that no stage uses it (0.99.30, review R-42). A stage that is paused (`app_paused`) is refused. A stage runs only when it is
listed in the repository variable `DEPLOY_STAGES`. This must be empty or an ordered prefix: `alpha`, `alpha,beta`,
`alpha,beta,gamma`, or `alpha,beta,gamma,prod`; any other value fails before AWS authentication. Each cell needs its predecessor
to have succeeded in the same run. A failed rollout or smoke check stops promotion.
Configure the **prod** environment with required reviewers so a person approves every production deployment.
The workflow reads the actual environment settings and refuses production if the reviewer rule is absent or unreadable, both
before building and immediately before deployment. A manual workflow start does not substitute for that gate. Version tags
(`v*`) still publish the image to GitHub Container Registry as release markers; they no longer deploy to AWS.

| Cell | Purpose | Planned shape |
|---|---|---|
| alpha | Internal integration after CI | One task, no NAT gateway, single-zone micro database, Cognito/MFA, separate data |
| beta | User acceptance and PE evaluation | One task, no NAT gateway, single-zone micro database, Cognito/MFA, separate data |
| gamma | Production rehearsal | Two tasks, NAT gateway, single-zone small database, Cognito/MFA |
| prod | Approved releases | Two tasks, NAT gateway, Multi-AZ small database, Cognito/MFA, 14-day backups |

These are definitions, not running environments. Obtain a fresh cost estimate before activation; the existing $200/month
hosting ceiling does not authorize provisioning all four cells.

Common to every stage: HTTPS only (ACM certificate, TLS 1.2/1.3, HTTP redirected), only `domain_name` is forwarded (any other host
gets 404); RDS PostgreSQL 16, private, encrypted, TLS required, deletion protection and a final snapshot; the database password
is generated by RDS in Secrets Manager and reaches the tasks only as `FFS_DATABASE_PASSWORD` (nothing secret in Terraform, the
image or GitHub); CloudWatch logs and alarms for unhealthy tasks, server errors, database CPU and free storage (email via SNS).

**Current decision (owner, 2 November 2026): build and test first; keep the current AWS service.**
The existing `ffs-pe-eval` service now runs 0.99.76. The four cells remain unprovisioned, with no GitHub environments or
activation variables configured. This change does not import, replace or migrate that service. The historical beta cutover
procedure below is optional future work and requires a separate migration decision.

Activation also needs a controlled domain, a hosting-budget decision, per-cell administrators and a supported production
approval gate. GitHub documents that required reviewers for a **private** repository are unavailable on Free, Pro and Team;
confirm plan support before activating prod. The workflow fails closed if the gate cannot be configured.
See [GitHub environment requirements](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).

### One-time setup

What you need: an AWS account, an administrator profile for the AWS CLI (or AWS CloudShell), Terraform 1.10 or later (the state
backends use S3's native locking, `use_lockfile`, which older versions reject; CI checks every backend file with 1.11.4), and a domain
name for the stages (ideally a Route 53 hosted zone; otherwise an issued ACM certificate in the same region). The load balancer
needs a certificate for a name you control; it cannot use AWS's own load-balancer address.

1. **State bucket** (once per account; any unique name):
   ```bash
   aws s3api create-bucket --bucket <state-bucket> --region <region> --create-bucket-configuration LocationConstraint=<region>
   aws s3api put-bucket-versioning --bucket <state-bucket> --versioning-configuration Status=Enabled
   aws s3api put-public-access-block --bucket <state-bucket> --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
   ```
   (Omit `--create-bucket-configuration` in us-east-1.)
2. **Shared layer:** `cd deploy/aws/shared`, copy `terraform.tfvars.example` to `terraform.tfvars` and `backend.hcl.example` to
   `backend.hcl` and fill both in, then `terraform init -backend-config=backend.hcl && terraform apply`.
3. Copy the `github_repository_variables` output into the repository's Actions **variables** (Settings → Secrets and variables →
   Actions → Variables): `AWS_REGION`, `AWS_BUILD_ROLE_ARN`, `AWS_ECR_REPOSITORY`, `IMAGE_RETENTION_COUNT`. Leave `DEPLOY_STAGES`
   unset for now.
4. **First image:** from now on every green `main` build pushes `sha-<12 hex>` to ECR (the stage jobs are skipped while
   `DEPLOY_STAGES` is empty). Those images are **not protected** and the pipeline deletes the older ones, so a stage is never
   started from one. Run the Deploy workflow by hand (Actions → Deploy → Run workflow) with the full SHA of a `main` commit whose CI
   passed: a hand-started run adds the protected tag `keep-<12 hex>` to the same image. Note that tag from the run's "Build image
   once" job (step "Protect the image…"). The stage configuration accepts only a `keep-<12 hex>` tag (review R-42).

### Standing up a stage (alpha first)

1. `cd deploy/aws/stages/alpha`; copy and fill `terraform.tfvars.example` (`image_tag` = the `keep-` tag from step 4 above,
   `ecr_repository_url` = the shared output) and `backend.hcl.example`; `terraform init -backend-config=backend.hcl`.
2. `terraform apply` (about 10–15 minutes). Without Route 53, point your DNS at the `load_balancer_dns_name` output.
3. **Invite the people who may reach the stage** in the Cognito user pool (`cognito_user_pool_id` output; console → Cognito →
   Users → Create user, with an email invitation). Self-registration is off and every user must set up an authenticator (TOTP MFA).
4. Create the first application administrator with a one-off task (the application answers nothing but sign-in until then). The
   password reaches the task only as a Secrets Manager reference (0.97.2, review R-03); never put it in a task override, a
   command-line argument or a committed file, where it would be kept in the task details, CloudTrail or the shell history.
   1. In `terraform.tfvars` set `admin_bootstrap = true`, `admin_bootstrap_username` and `admin_bootstrap_display_name`, then
      `terraform apply`. This adds an empty secret, read access to it for the execution role only, and a one-off task definition.
   2. Put a generated password into the secret (it is never typed, so it is not in the shell history):
      ```bash
      aws secretsmanager put-secret-value --secret-id <admin_bootstrap.secret_arn> --secret-string "$(openssl rand -base64 24)"
      ```
   3. Run the task once (no overrides) and wait for it to stop; its log (stream prefix `admin-bootstrap`) names the account, never
      the password. Subnets, security group and public-address setting come from the `migration_task` output:
      ```bash
      aws ecs run-task --cluster <cluster> --task-definition <admin_bootstrap.task_definition> --launch-type FARGATE \
        --network-configuration "awsvpcConfiguration={subnets=[<subnets>],securityGroups=[<security_group>],assignPublicIp=<assign_public_ip>}"
      ```
   4. Read the password once (`aws secretsmanager get-secret-value --secret-id <arn> --query SecretString --output text`), sign
      in and change it at once (Verification & administration → Accounts → Change your password).
   5. Set `admin_bootstrap = false` and `terraform apply`: the secret is deleted without a recovery window, with its permission and
      the task definition. Then add the other accounts and set the workspace policy.
5. **Connect the pipeline:** create the GitHub environment `alpha` (Settings → Environments) and set the stage's
   `github_environment_variables` output as that environment's variables (`AWS_REGION`, `AWS_DEPLOY_ROLE_ARN`, `AWS_ECS_CLUSTER`,
   `AWS_ECS_SERVICE`, `AWS_TASK_FAMILY`, `APP_URL`, `EDGE_SIGN_IN`, `COGNITO_DOMAIN`, `COGNITO_CLIENT_ID`). Then set the
   repository variable `DEPLOY_STAGES` to `alpha`.
   The next green `main` build deploys to alpha automatically.

Beta, gamma and prod are stood up the same way, later, from their own directories. Before adding `prod` to `DEPLOY_STAGES` (for example
`alpha,beta,gamma,prod`), give the `prod` GitHub environment **required reviewers** and restrict it to the `main` branch.

### Replacing ffs-pe-eval

`ffs-pe-eval` (us-east-2) was built by hand for the PE evaluation (docs/PE_EVALUATION_LAUNCH_PLAN.md): ECS Express mode, one task,
`db.t4g.micro`, no NAT gateway, Cognito with MFA in front. The current deployment is 0.99.76 at schema 14; its deployment evidence fingerprints 13 assessments and six draft revisions.
The following is a future cutover procedure, not the current rollout plan. Refresh the baseline and record counts before using it. Beta reproduces the shape
from Terraform; the records must be carried across, not recreated. Nothing may write to either database while it is copied: the
source is frozen, beta runs no task (its application would create or migrate tables at start) and the pipeline cannot deploy to it
(0.99.28, review R-44). To switch over:

1. **Stand up beta paused.** Follow [Standing up a stage](#standing-up-a-stage-alpha-first) steps 1–3 with `app_paused = true` in
   `terraform.tfvars` before the first `terraform apply`, and **skip steps 4 and 5**: the copied database brings its accounts
   (`create_admin.py` refuses a workspace that has one), and the pipeline is connected only at the end. A paused stage has zero
   tasks and a scaling range of 0–0, and the deploy action refuses it. Confirm that nothing has run against beta's database:
   ```bash
   aws ecs describe-services --cluster <cluster> --services app --query 'services[0].[desiredCount,runningCount,pendingCount]'   # [0, 0, 0]
   aws ecs list-tasks --cluster <cluster> --query 'length(taskArns)'                                                            # 0
   ```
   Check that the repository variable `DEPLOY_STAGES` does not contain `beta`. Both environments run for a few days, so expect
   roughly double the evaluation cost for that period.
2. **Freeze the source.** Tell the users, scale `ffs-pe-eval`'s service to zero tasks (`aws ecs update-service ... --desired-count
   0`; for an Express-mode service also set its scaling minimum and maximum to 0), and wait until it reports no running or pending
   task. Then take a manual snapshot and wait for it: `aws rds create-db-snapshot --db-instance-identifier <source db>
   --db-snapshot-identifier ffs-pe-eval-cutover` and `aws rds wait db-snapshot-available --db-snapshot-identifier
   ffs-pe-eval-cutover`. The source stays intact and can be started again until the owner accepts beta.
3. **Create the copy tasks:** `cd deploy/aws/cutover`, copy and fill `terraform.tfvars.example` (the source's database and task
   network; beta's `terraform output database` and `terraform output migration_task`) and `backend.hcl.example`, then
   `terraform init -backend-config=backend.hcl && terraform apply`. The images are pinned: PostgreSQL 16 client tools and the AWS
   CLI from the public ECR gallery.
4. **Dump the source.** Run `terraform output -raw` of `run["dump"]` (an `aws ecs run-task` command that prints the task ARN), then
   `aws ecs wait tasks-stopped --cluster <source cluster> --tasks <arn>` and
   `aws ecs describe-tasks --cluster <source cluster> --tasks <arn> --query 'tasks[0].containers[].[name,exitCode]'`: both
   containers must report exit code 0. The task fingerprints every table (row count and SHA-256 of all rows), dumps the
   database (`pg_dump` custom format), fingerprints it again and fails if anything changed in between, then uploads the dump, its
   SHA-256 and the fingerprint to the transfer bucket.
5. **Restore into beta.** Run `run["restore"]` the same way, in beta's cluster; both exit codes must be 0. The task checks the
   dump's SHA-256, **refuses a target that has any table**, restores with `pg_restore --single-transaction --exit-on-error` (so a
   failure leaves beta's database empty, ready for another attempt), fingerprints beta's database and fails unless it is
   byte-identical to the source's. The log group `/ffs/cutover` (kept for ten years and not deleted with the root) shows both
   fingerprints and ends with "Restore complete". Any non-zero exit code: do not start beta; read the log, correct the cause and
   run the restore again.
6. **Start beta.** Set `app_paused = false`, `terraform apply` in `deploy/aws/stages/beta`, then
   `aws ecs update-service --cluster <cluster> --service app --desired-count 1` (Terraform sets the task count only when it creates
   the service) and `aws ecs wait services-stable --cluster <cluster> --services app`. Repeat the launch plan's hosted acceptance
   checks against beta, including the nine assessments and their fingerprints in the application.
7. **Connect the pipeline** ([Standing up a stage](#standing-up-a-stage-alpha-first) step 5, with `COGNITO_DOMAIN` and
   `COGNITO_CLIENT_ID`) and use `alpha,beta` for `DEPLOY_STAGES` after alpha passes.
8. Invite the evaluation users to beta's Cognito user pool (Cognito users and their authenticators cannot be copied; each person
   sets up MFA again) and send them beta's address, which replaces the Express address.
9. Only after the owner confirms beta, `terraform destroy` in `deploy/aws/cutover` (the transfer bucket and its dump, the task
   definitions and roles; the log group stays) and delete `ffs-pe-eval`: the Express service, its load balancer and target groups,
   its user pool, the database (its final snapshot is kept), the ECR repository `ffs-pe-eval/workbench`, its alarms, roles and log
   group. The budget alerts and the `ffs-pe-eval-alerts` SNS topic can be kept and pointed at beta's alarms.

### Finder description reading (Bedrock)

Optional and off by default (0.99.29, EDR-H68). With it, **Read my description** in the assessment finder sends the user's description
to one Bedrock model, which may only propose finder facts: each proposal is shown with the user's own words that support it and
counts only when the user confirms it; routes, sources and destinations still come from the catalog and the solution guide. Without
it, or whenever the model refuses, times out, is throttled or the monthly cap is reached, the finder carries on with search, filters
and questions. Nothing is stored except an audit entry per call (model, prompt version, tokens, latency, outcome; never the words).

Before enabling it in a stage, and only with the owner's approval of the cost:

1. In the AWS account and region, confirm that the chosen model is available to the account (Bedrock console → Model access, or
   `aws bedrock list-foundation-models`), that it supports the Converse API with tool use, its on-demand price, its quotas and, for a
   cross-region inference profile, which regions it routes to. The account's plan and the US$200 a month hosting ceiling still
   apply; budget alerts do not stop spending, the application's monthly token cap does.
2. Run the evaluation set with the model on disposable data and review the result with the PE evaluation partners:
   `FFS_FINDER_MODEL=<id> AWS_REGION=<region> python3 scripts/run_finder_evaluation.py --model --out report.json`
   (needs AWS credentials allowed to invoke the model; the descriptions are the set's own prompts, not customer data).
3. In the stage's `terraform.tfvars` set `finder_model_id`, `finder_model_arns` (the exact ARNs to invoke: the foundation model, or
   the inference profile and each foundation model it routes to; wildcards are refused) and, if needed, `finder_monthly_tokens`;
   `terraform apply`. The task role gains `bedrock:InvokeModel` on those ARNs only. The next pipeline deployment of the stage picks
   up the new task definition (the deploy action starts from the latest registered revision).
4. Check in the stage that **Read my description** appears and answers, and that the audit log has a `finder_model_call` entry.

To turn it off, set `finder_model_id = ""` and apply (the permission is removed); the finder is search-only after the next deployment.

### Rollback

A failed rollout rolls itself back (ECS circuit breaker) and the stage job fails, so later stages are not touched. To return a stage
to an earlier version, run the Deploy workflow by hand with that earlier commit's SHA. Every image a stage has run is still in ECR
(`keep-*`, never expired), so the same bytes are deployed again; the stage jobs use the current deployment tooling, so any earlier
commit with a Dockerfile can be deployed, including those from before the pipeline (an image that was never built in this
repository, such as 0.99.25's, is built from that commit, with a warning in the run). It promotes through the stages again, with
the prod approval. In an emergency, `aws ecs update-service --task-definition <family>:<earlier revision>` rolls one stage back at
once.

### Moving the local workspace to AWS

Optional — the local workspace holds one test project. Upload the file to a private S3 bucket, then run the copy once as a task
inside the stage's VPC with a short-lived download link:

```bash
aws s3 cp data/workbench.sqlite s3://<bucket>/workbench.sqlite
url=$(aws s3 presign s3://<bucket>/workbench.sqlite --expires-in 900)
aws ecs run-task --cluster <cluster> --task-definition <task_definition> --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[<subnets>],securityGroups=[<security_group>],assignPublicIp=<assign_public_ip>}" \
  --overrides '{"containerOverrides":[{"name":"app","command":["python","scripts/migrate_sqlite_to_postgres.py","--source","'"$url"'","--target","environment"]}]}'
```

Values come from the stage's `migration_task` output. `--target environment` uses the task's own database settings (the URL plus
the password from Secrets Manager). The task's CloudWatch log shows the per-table report. The target must still be empty, so run
it before anyone signs in, and delete the S3 object afterwards.

### Backups and restore on AWS

RDS takes daily snapshots and keeps transaction logs for point-in-time restore (1 day in beta, 7 in gamma, 14 in prod). A restore
creates a **new** instance (`aws rds restore-db-instance-to-point-in-time`); point the task definition's `FFS_DATABASE_URL` at it
(or rename the instances) and redeploy. Test one restore per stage after it goes live. For long-term records, copy a manual
snapshot (or a `pg_dump`) to another account or region.

### Upgrades and teardown

Application upgrades come through the pipeline (above). `terraform apply` in a stage directory changes that stage's
infrastructure only; Terraform does not undo a version the pipeline deployed. To remove a stage, first set `deletion_protection =
false` on its database (and `deletion_protection = "INACTIVE"` on its user pool) and apply, then `terraform destroy` in that stage
directory (a final snapshot is kept). Remove the stage from `DEPLOY_STAGES` first.

## Moving an existing SQLite workspace to PostgreSQL

```bash
python3 scripts/migrate_sqlite_to_postgres.py --source data/workbench.sqlite --target postgresql://ffs:<password>@<host>:5432/ffs
```

`--source` also takes an https download link, and `--target environment` takes the application's own `FFS_DATABASE_URL` and
`FFS_DATABASE_PASSWORD`.

Inside the stack: copy the file into the app container and run the script there, e.g.
`docker compose ... cp data/workbench.sqlite app:/tmp/w.sqlite` then
`docker compose ... exec app python scripts/migrate_sqlite_to_postgres.py --source /tmp/w.sqlite --target "$FFS_DATABASE_URL"`
(the variable is set inside the container).

The source is opened read-only and is never changed. The target must be empty. Every row of every table — record payloads, ids,
timestamps, audit sequence numbers — is copied unchanged in one transaction and compared table by table (row count and SHA-256)
before it commits; any difference commits nothing. The source must be at the current workspace schema (10); an older file is
migrated by opening it once with this release (back it up first).

## Backup and restore

- **Backup:** `deploy/backup.sh` writes `deploy/backups/ffs-<UTC time>.dump` (`pg_dump` custom format) and keeps 30 days locally.
  Schedule it (cron, systemd timer) and copy the dumps off the host. A managed PostgreSQL service's own backups also work.
- **Restore** into an empty database:
  ```bash
  docker compose -f deploy/docker-compose.yml --env-file deploy/.env stop app
  docker compose -f deploy/docker-compose.yml --env-file deploy/.env exec -T db \
    pg_restore -U ffs -d ffs --clean --if-exists --no-owner < deploy/backups/ffs-<time>.dump
  docker compose -f deploy/docker-compose.yml --env-file deploy/.env start app
  ```
  `--clean` drops and recreates the tables, including the append-only triggers, so a restore is the one sanctioned way to replace
  records. Test a restore after the first backup.
- **SQLite workspace:** stop the server and copy the file, or use `sqlite3 data/workbench.sqlite ".backup backup.sqlite"`.

## Security notes

- The image runs as an unprivileged user (uid 10001) and contains no reference PDFs, workbooks, tests or local records.
- Append-only tables (studies, tool runs, reviews, comments, audit log, policies, library, project events) refuse UPDATE,
  DELETE and TRUNCATE in the database itself, in PostgreSQL as in SQLite.
- Writers take one transaction-scoped advisory lock, so concurrent saves serialise exactly as in SQLite (revision checks and
  retry keys behave the same with several workers).
- Server-side PDF runs Chromium without its own sandbox inside the container, which is the isolation boundary; it renders only
  the application's own report HTML.
- **Access (0.97.0, E-01):** every deployment runs in the accounts mode. Only five API routes answer an anonymous client (health,
  readiness, session, sign-in, sign-out); every record, report, PDF, export, comparison, re-run, calculation, account and audit
  route answers `401 Sign in required.`; `/docs` and `/openapi.json` are off. The route-by-route list is
  [ACCESS_MATRIX.md](ACCESS_MATRIX.md). The first administrator is provisioned only with `scripts/create_admin.py`, which refuses a
  workspace that already has an account.
- **Local mode is loopback-only (0.97.2, review R-01):** with SQLite and no `FFS_MODE`, a server that names a network host in
  `FFS_ALLOWED_HOSTS` runs in the accounts mode; in the local mode any request from another computer, or carrying
  `Forwarded`/`X-Forwarded-For`/`X-Real-IP`, is refused with 403. A reverse proxy on the same computer that hides both the client and
  the original host name cannot be told apart from a local browser, so always set `FFS_MODE=production` for a server.
- **Sign-in limits (0.97.2, review R-02):** five failed sign-ins for one account name within 15 minutes refuse that name (429 with
  `Retry-After`) until the oldest failure is 15 minutes old, whether or not the account exists; a successful sign-in clears the count.
  Twenty failures from one client address within 15 minutes refuse that address the same way. Every failure is in the audit log,
  and the first refusal of each lockout. The account count is shared by all workers and tasks (it is read from the audit log), and
  each worker also counts the guesses it is still checking, so simultaneous guesses on one name get at most the limit per worker.
  The address is the last `X-Forwarded-For` entry, the one the proxy next to the application wrote (the AWS load balancer appends,
  Caddy replaces), so a caller cannot choose it; the address count is per worker, with bounded memory. This assumes exactly one
  proxy in front, as both shipped deployments have. Anyone can make an account wait 15 minutes by failing on its name; an
  approver cannot lift the wait early in this release (an owner decision for the pilot).
- Accounts are local (0.84.0), without multi-factor authentication; single sign-on is planned.
- **Not in this release (E-02):** project membership and firm isolation. Every signed-in account sees the whole workspace, so give
  each firm its own deployment and database.

## Continuous integration

`.github/workflows/ci.yml` runs on every push to `main`, every pull request and on demand:

| Job | Runs |
|---|---|
| Python tests (SQLite) | the whole Python suite |
| Python tests (PostgreSQL) | the whole suite again on a PostgreSQL 16 service (`scripts/run_tests_postgres.py`), plus `tests/test_postgres.py` (schema parity, append-only enforcement, writer serialisation, the verified copy of a seeded workspace with byte-identical API responses and reports), and `tests/test_cutover_restore.py` (the cutover dump and restore scripts run with the PostgreSQL 16 client tools) |
| JavaScript units and API contracts | `npm run test:unit`, `npm run test:study-data-api` |
| Browser tests | the Playwright suite (`scripts/verify-browser.sh`); the report is uploaded when it fails |
| Production image smoke test | builds the image, starts it on PostgreSQL, checks readiness, production mode, PDF output and the unprivileged user |
| AWS infrastructure | Terraform 1.11.4: `terraform fmt -check`, `terraform validate` of the shared layer, the stage module, the three stage roots and the cutover root, `terraform test` (offline mock applies of the stage module and the cutover tasks), and `terraform init` of every committed backend file against a local S3 emulator (`deploy/aws/tests/check_backends.sh`; no AWS access) |
| Publish image | on a version tag `v*` after every other job passes: pushes `ghcr.io/<owner>/<repo>:<version>` and `latest` |

`.github/workflows/deploy.yml` (0.99.26) starts after CI succeeds on `main`: it builds the image once and promotes it through the
stages listed in `DEPLOY_STAGES` (alpha → beta → gamma → prod, prod with a required approval). See [§ AWS](#aws). It does nothing until
the AWS variables are set.

Dependabot (`.github/dependabot.yml`) proposes weekly updates for pip, npm, the actions and the base image.

Locally, the PostgreSQL run is `FFS_TEST_DATABASE_URL=postgresql://... python3 scripts/run_tests_postgres.py`; it creates and drops
one schema per test workspace in that database.

**What stays out of the repository** (`.gitignore`): the reference PDFs and the owner's workbooks (licensed or owner material;
`docs/workbook_option_map.json` records what the app takes from the workbooks), workspace databases, `.env` files and local
verification output. No test needs them.
