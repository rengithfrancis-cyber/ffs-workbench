# Staged deployment pipeline — application 0.99.26

Application **0.99.26**, engine 0.61.0 (unchanged), schema 13, coverage inventory **2.0.23**. Owner decision (22 October 2026):
build the beta → gamma → prod pipeline now, stand up **beta only**, and let beta **replace** the hand-built `ffs-pe-eval`
evaluation environment; gamma and prod wait for PE qualification and the firm-access decisions (P-1–P-4). Register row EDR-H65.
Implementation verification by the implementing author, not independent review; review is requested in
[CODEX_REVIEW_REQUEST_09926.md](CODEX_REVIEW_REQUEST_09926.md). No AWS resource was created or changed by this increment.

## Why

The pros and cons were discussed with the owner first. Nothing was provisioned through Terraform, so splitting stages now is
cheap; the PE review needs a hosted copy; the Terraform had passed `validate` but had never been applied; prod approval matches
the owner's release-approval rule. Against: the tool is not qualified (every disposition `not_evaluated`), so a "prod" would be prod
in name only; three stacks cost roughly twice one; the firm-access decisions shape prod. Hence: code for all stages, one live stage.

## What changed

| Part | Change |
|---|---|
| `deploy/aws/shared/` (new) | ECR repository (immutable, scanned, last 60 images), optional cross-account pull policy, GitHub OIDC provider, build role trusted only by `repo:<repo>:ref:refs/heads/main` (push only) |
| `deploy/aws/modules/stage/` (moved from `deploy/aws/*.tf`) | Stage name validated (beta/gamma/prod); per-stage VPC range; optional NAT gateway (without it tasks run in public subnets with a public address for outbound calls, inbound still only from the load balancer; the database stays private); optional invitation-only Cognito sign-in with required TOTP MFA authenticating every request before forwarding; deploy role trusted only by `repo:<repo>:environment:<stage>` and unable to push images; log retention, backups and Performance Insights per stage; outputs the GitHub environment variables |
| `deploy/aws/stages/{beta,gamma,prod}/` (new) | Roots with identical `versions.tf`/`variables.tf`/`outputs.tf` and per-stage sizing in `main.tf`; S3 backend with one state key per stage; `backend.hcl.example` and `terraform.tfvars.example` each |
| `deploy/aws/modules/stage/tests/stage.tftest.hcl` (new) | `terraform test` with a mocked AWS provider (offline, nothing created): beta shape, prod shape, no outer sign-in, unknown stage refused |
| `.github/workflows/deploy.yml` (new) | After CI succeeds on a push to `main` (or by hand for a commit whose CI passed): build the image once (`sha-<12 hex>`, skipped if it already exists), then beta → gamma → prod, each in its GitHub environment and only when listed in `DEPLOY_STAGES`; one deployment at a time, never cancelled midway; inert until `AWS_BUILD_ROLE_ARN` is set |
| `.github/actions/deploy-stage/` (new) | Register the task definition revision, roll the service and wait (circuit breaker rollback), confirm the primary deployment completed with exactly the promoted image, run the edge checks |
| `scripts/smoke_deployment.py` (new) | Edge checks: HTTP redirects to HTTPS on the same host; with Cognito every path (health included) redirects to the stage's Cognito domain; without it readiness, health version/mode/PostgreSQL, and 401 for anonymous record access |
| `.github/workflows/ci.yml` | The tag-triggered AWS deploy job is removed (version tags still publish to GitHub Container Registry); the Terraform job validates all five directories and runs `terraform test` |
| `docs/DEPLOYMENT.md` | AWS section rewritten: layout, pipeline, stage shapes and costs, one-time setup, standing up a stage, replacing `ffs-pe-eval`, rollback, backups, teardown |

## Stand-up prerequisites (owner)

A domain name for the stages (the load balancer needs a certificate for a name you control; Express mode's AWS address is not
available to a Terraform load balancer), an S3 state bucket, AWS administrator access through the CLI or CloudShell, and the
GitHub settings (repository variables, the `beta` environment, `DEPLOY_STAGES=beta`). The account's free-plan constraint and
credits (docs/PE_EVALUATION_LAUNCH_PLAN.md) apply: beta and `ffs-pe-eval` overlap for a few days during the switch. `ffs-pe-eval` was
upgraded to 0.99.25 by Codex on 22 October 2026 and holds nine saved assessments, so the switch-over copies its database into beta
(`pg_dump`/`pg_restore`, verified by per-record fingerprints) rather than recreating data ([DEPLOYMENT.md](DEPLOYMENT.md#replacing-ffs-pe-eval)).

## Verification

`tests/test_deploy_pipeline.py` (9 tests): identical stage-root files and module call, stage names, distinct address ranges and
state keys; beta mirrors `ffs-pe-eval`'s shape, gamma is prod-shaped, prod is Multi-AZ with 14-day backups; exact OIDC subjects (main
for the build role, the stage environment for each deploy role), no tag trust, stage roles cannot push; CI no longer deploys and
checks every Terraform directory; the promotion chain, gates, environments and the single build; the edge checks against fakes and
against the real application in production mode. `tests/test_access.py` follows the moved admin-bootstrap file. Terraform 1.9.8 (as
in CI): `fmt -check` clean, `validate` passes in all five directories, `terraform test` 4/4 passed; `actionlint` 1.7.7 reports no
problems in either workflow. Full suite run ver86 (ver85 found a SQLite-only assumption in the new smoke test under the PostgreSQL runner; fixed); manifest `docs/evidence/stageddeploy-09926.json`.

**CI follow-up.** The first push (e8089eb) failed both CI Python jobs: `tests/test_deploy_pipeline.py` imports PyYAML, which was
installed on the author's machine but not listed in `requirements-dev.txt`. Fixed by pinning `PyYAML==6.0.2` there (test-only; the
production image installs `requirements.txt` alone). The follow-up run ver87 adds the Python suite in a clean virtual environment
built only from `requirements-dev.txt`, the check that would have caught it; manifest `docs/evidence/stageddeploy-09926-cifix.json`.
