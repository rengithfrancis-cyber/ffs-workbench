# AWS deployment — application 0.93.1

Application **0.93.1**, engine 0.43.0 (unchanged), workspace schema 10 (unchanged), coverage inventory 1.70.0 (version only).
Owner decisions (2026-10-18): "lets use the cyber account" — private repository **rengithfrancis-cyber/ffs-workbench**, pushed
(the first CI run is the first build of the Docker image) — and "lets use a cloud provider" → **AWS**. Operating guide:
[DEPLOYMENT.md § AWS](DEPLOYMENT.md#aws).

## What changed

- `deploy/aws/` (Terraform, AWS provider 5.x): VPC over two availability zones (public subnets for the load balancer only,
  private subnets for tasks and database, one NAT gateway); ALB with an ACM certificate (validated through Route 53, or an
  existing certificate), HTTP→HTTPS, TLS 1.2/1.3 policy, and a listener rule that forwards **only the configured domain** (other
  hosts get 404); ECS Fargate service (2 tasks, CPU target tracking to 4, circuit-breaker rollback, readiness health check);
  ECR (immutable, scanned, last 30 images); RDS PostgreSQL 16 (private, encrypted, `rds.force_ssl`, Multi-AZ by default, 14-day
  backups, deletion protection, final snapshot, Performance Insights, logs to CloudWatch) with its master password managed by
  RDS in Secrets Manager; CloudWatch log group (90 days) and alarms (unhealthy tasks, 5xx, database CPU, free storage) to an SNS
  email; GitHub OIDC provider and a deploy role that trusts only version-tag runs of the repository and may only push this image,
  register task definitions, update this service and pass its two roles. Outputs give the GitHub variables and the migration
  task settings. Estimated about $190/month at the defaults (us-east-1).
- Application: `FFS_DATABASE_PASSWORD` (inserted into a URL that names only the user, `backend/db.with_password`) and
  `FFS_ALLOWED_HOSTS='*'` (host checking left to the load balancer).
- `scripts/migrate_sqlite_to_postgres.py`: `--source` takes an https download link (S3 presigned URL) and `--target environment`
  uses the application's own database settings, so the copy runs as a one-off task inside the VPC.
- CI: a `terraform` job (fmt check, init, validate) and a `deploy-aws` job on version tags after every check passes, active once
  the repository variables from the `github_variables` output are set (build, push to ECR, render the task definition, rolling
  update, wait for stability). Dependabot also watches the Terraform provider.

## Not done here

Nothing was created in AWS: it needs the owner's account, region, domain and cost approval. Terraform was not validated on this
machine — the Mac's disk was full (about 300 MB free) when the provider downloaded, so the session's own scratch files were
removed and validation moved to CI (`terraform` job). The owner's project files were not touched.

## Tests

`tests/test_deployment.py` adds: the password variable (URL-encoded, refused when the URL already carries one), the wildcard host
admitting a request addressed to a task IP (the load balancer's health check), and the https download of a migration source.
