# Deployment — PostgreSQL, production container, AWS and CI

Application 0.93.1. **Production target chosen by the owner (2026-10-18): AWS** ([§ AWS](#aws)); the Docker Compose stack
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

`deploy/aws/` is Terraform for the production environment (EDR-H29):

| Part | AWS service |
|---|---|
| Network | A VPC across two availability zones: public subnets for the load balancer only; private subnets for the tasks and the database; one NAT gateway |
| HTTPS | Application Load Balancer with an ACM certificate (TLS 1.2/1.3), HTTP redirected to HTTPS; only `domain_name` is forwarded, any other host gets 404 |
| Application | ECS Fargate service (2 tasks by default, CPU auto-scaling to 4; 1 vCPU / 2 GB each), image in ECR (immutable tags, scanned on push), rolling deployments that roll back automatically when the new tasks fail `/api/ready` |
| Database | RDS PostgreSQL 16: private, encrypted, TLS required, Multi-AZ (default), 14 days of automated backups with point-in-time restore, deletion protection, final snapshot |
| Secrets | The database password is generated and held by RDS in Secrets Manager and reaches the tasks only as `FFS_DATABASE_PASSWORD`; nothing secret is in Terraform, the image or GitHub |
| Operations | Logs in CloudWatch (90 days), alarms for unhealthy tasks, server errors, database CPU and free storage (email via SNS) |
| Deployment | GitHub Actions assumes an AWS role through OIDC (no stored keys); only version tags of this repository may deploy, and the role can only push this image and update this service |

Rough monthly cost at the defaults (us-east-1, on-demand, before free tier or savings plans): Fargate 2 tasks ≈ $72, RDS
db.t4g.small Multi-AZ ≈ $55 plus storage, load balancer ≈ $20, NAT gateway ≈ $35, logs/secrets/ECR a few dollars — **about $190
a month**; single-AZ database (`db_multi_az = false`) saves about $27. Check the AWS pricing calculator for your region.

### First deployment

What you need: an AWS account, an administrator (or equivalent) profile for the AWS CLI, Terraform 1.6 or later, a domain name
(ideally a Route 53 hosted zone; otherwise an issued ACM certificate in the same region), and Docker to push the first image.

1. `cd deploy/aws && cp terraform.tfvars.example terraform.tfvars` and set `region`, `domain_name`, `route53_zone_id` (or
   `certificate_arn`) and `alarm_email`. Optionally configure the S3 state backend in `versions.tf` first.
2. Create the image repository first: `terraform init && terraform apply -target=aws_ecr_repository.app`.
3. Push the first image (tag = the version in `image_tag`):
   ```bash
   aws ecr get-login-password --region <region> | docker login --username AWS --password-stdin <account>.dkr.ecr.<region>.amazonaws.com
   docker build --platform linux/amd64 -t <ecr_repository_url>:0.93.1 . && docker push <ecr_repository_url>:0.93.1
   ```
4. `terraform apply` (about 15 minutes; RDS Multi-AZ is the slowest part). Without Route 53, point your DNS at the
   `load_balancer_dns_name` output.
5. Create the first administrator with a one-off task (the service answers nothing but sign-in until then). The password reaches
   the task only as a Secrets Manager reference (0.97.2, review R-03); never put it in a task override, a command-line argument or
   a committed file, where it would be kept in the task details, CloudTrail or the shell history.
   1. In `terraform.tfvars` set `admin_bootstrap = true`, `admin_bootstrap_username` and `admin_bootstrap_display_name`, then
      `terraform apply`. This adds an empty secret, read access to it for the execution role only, and a one-off task definition.
   2. Put a generated password into the secret (it is never typed, so it is not in the shell history):
      ```bash
      aws secretsmanager put-secret-value --secret-id <admin_bootstrap.secret_arn> --secret-string "$(openssl rand -base64 24)"
      ```
   3. Run the task once (no overrides) and wait for it to stop; its log (stream prefix `admin-bootstrap`) names the account, never
      the password:
      ```bash
      aws ecs run-task --cluster <cluster> --task-definition <admin_bootstrap.task_definition> --launch-type FARGATE \
        --network-configuration "awsvpcConfiguration={subnets=[<private subnets>],securityGroups=[<security_group>]}"
      ```
   4. Read the password once (`aws secretsmanager get-secret-value --secret-id <arn> --query SecretString --output text`), sign
      in and change it at once (Verification & administration → Accounts → Change your password).
   5. Set `admin_bootstrap = false` and `terraform apply`: the secret is deleted without a recovery window, with its permission and
      the task definition. Then add the other accounts and set the workspace policy.
6. Enable automatic deployments: copy the `github_variables` output into the repository's Actions **variables** (Settings →
   Secrets and variables → Actions → Variables). From then on, `git tag v0.93.2 && git push origin v0.93.2` runs every check and,
   if all pass, builds the image, pushes it to ECR and rolls it out.

### Moving the local workspace to AWS

Optional — the local workspace holds one test project. Upload the file to a private S3 bucket, then run the copy once as a task
inside the VPC with a short-lived download link:

```bash
aws s3 cp data/workbench.sqlite s3://<bucket>/workbench.sqlite
url=$(aws s3 presign s3://<bucket>/workbench.sqlite --expires-in 900)
aws ecs run-task --cluster <cluster> --task-definition <task_definition> --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[<private subnets>],securityGroups=[<security_group>]}" \
  --overrides '{"containerOverrides":[{"name":"app","command":["python","scripts/migrate_sqlite_to_postgres.py","--source","'"$url"'","--target","environment"]}]}'
```

Values come from the `migration_task` output. `--target environment` uses the task's own database settings (the URL plus the
password from Secrets Manager). The task's CloudWatch log shows the per-table report. The target must still be empty, so run it
before anyone signs in, and delete the S3 object afterwards.

### Backups and restore on AWS

RDS takes daily snapshots and keeps transaction logs for point-in-time restore (14 days by default). A restore creates a **new**
instance (`aws rds restore-db-instance-to-point-in-time`); point the task definition's `FFS_DATABASE_URL` at it (or rename the
instances) and redeploy. Test one restore after go-live. For long-term records, copy a manual snapshot (or a `pg_dump`) to another
account or region.

### Upgrades and teardown

Application upgrades come through version tags (above). `terraform apply` changes the infrastructure; Terraform does not undo a
version CI deployed. To remove everything, first set `deletion_protection = false` on the database and apply, then
`terraform destroy` (a final snapshot is kept).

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
| Python tests (PostgreSQL) | the whole suite again on a PostgreSQL 16 service (`scripts/run_tests_postgres.py`), plus `tests/test_postgres.py` (schema parity, append-only enforcement, writer serialisation, the verified copy of a seeded workspace with byte-identical API responses and reports) |
| JavaScript units and API contracts | `npm run test:unit`, `npm run test:study-data-api` |
| Browser tests | the Playwright suite (`scripts/verify-browser.sh`); the report is uploaded when it fails |
| Production image smoke test | builds the image, starts it on PostgreSQL, checks readiness, production mode, PDF output and the unprivileged user |
| AWS infrastructure | `terraform fmt -check` and `terraform validate` of `deploy/aws` |
| Publish image | on a version tag `v*` after every other job passes: pushes `ghcr.io/<owner>/<repo>:<version>` and `latest` |
| Deploy to AWS | on a version tag, after every check passes, once the AWS variables are set: image to ECR, new task definition, rolling update, waits until stable |

Dependabot (`.github/dependabot.yml`) proposes weekly updates for pip, npm, the actions and the base image.

Locally, the PostgreSQL run is `FFS_TEST_DATABASE_URL=postgresql://... python3 scripts/run_tests_postgres.py`; it creates and drops
one schema per test workspace in that database.

**What stays out of the repository** (`.gitignore`): the reference PDFs and the owner's workbooks (licensed or owner material;
`docs/workbook_option_map.json` records what the app takes from the workbooks), workspace databases, `.env` files and local
verification output. No test needs them.
