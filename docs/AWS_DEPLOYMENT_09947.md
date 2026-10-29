# AWS PE evaluation deployment — application 0.99.47

Deployment operated by Codex in CloudShell on 2026-10-26 (UTC; 25 October Pacific) at the owner's request, from the kit Claude prepared
under `.work/pe-eval/deploy-09947/`. Claude remains the application implementation owner. This note records cloud operations, not
engineering acceptance. **It was written on 28 October 2026 from the evidence Codex returned on 25 October**; no deployment record had
been written at the time, and Claude's kits for 0.99.49 to 0.99.56 were prepared against the superseded 0.99.25 baseline (schema 13)
until the 0.99.56 pre-deploy check failed on the live schema 14 and this omission was found.

## Release identity

- Source commit: `57c0b71d36f5c327f86b504818ca37d3d82c4ee6` (review request 0.99.47, recording application commit 0.99.47).
- Application 0.99.47; engine 0.68.1; database schema 14 (migrated from 13 by this deployment; the 0.99.32 project-access tables).
- Image: `333033966533.dkr.ecr.us-east-2.amazonaws.com/ffs-pe-eval/workbench@sha256:3b6da5f8aa54559db3feef9426e003424989ee1f7647edefd58716e73110151f`.
- Private ECR tag: `0.99.47-5948c681`; compressed size 362,811,198 bytes.

## Pre-deployment checks (all passed; summary checked at `2026-10-26T02:37:47 UTC`)

- Read-only preflight: PASS; running digest `sha256:04d47741…` (the 0.99.25 image), one running task, Cognito authenticate + forward,
  MFA on, self-registration disabled.
- Build in CloudShell: exit 0; publish: PASS with the digest above.
- Disposable Fargate image check (isolated SQLite, no live database or credentials): exit 0; 0.99.47 / engine 0.68.1 in production mode,
  six anonymous route denials, bundled administrator CLI, secure cookie, authenticated project save, PDF of 87,808 bytes, logout revocation.
- Read-only live PostgreSQL records check before: PASS, TLS, schema 13; 9 assessments, 5 draft revisions, no studies, tool runs,
  issuances or library items.
- Encrypted pre-upgrade RDS snapshot `ffs-pe-eval-pre-09947-20261025`: available.

## Deployment and verification

- Rollout requested `2026-10-26T02:43:06 UTC` by updating the ECS Express service `ffs-pe-eval` (us-east-2) to the immutable digest;
  container settings and secret references retained; log stream prefix `app-09947`.
- Rollout `ecs-svc/8789201146551487969` COMPLETED; checked `2026-10-26T02:54:27 UTC`: one running task
  (`4cf610ba9ab9480d903935046db506cb`) on the new digest, zero pending, 100 % of traffic to the healthy new target, old target draining.
- Read-only live records check after: PASS, TLS, **schema 14**; every assessment and draft-revision row fingerprint identical to the
  before check (9 and 5 rows); `project_members` and `project_visibility` present.
- Eight signed-out HTTPS boundary checks passed: seven routes redirected to Cognito, an unmatched Host returned 404.
- Final evidence archive `ffs-pe-eval-evidence-09947.tar.gz`, SHA-256 `afdd1bb574032ffe47b83960957bc5153d206e33e57c56b18ac6194abdaf6452`,
  downloaded from CloudShell and verified locally; copied under `.work/pe-eval/deploy-09947/codex-deploy/` (ignored operational workspace).

## Recovery and retained constraints

The 0.99.25 image remains recorded as the image rollback target (`ffs-pe-eval-rollback-09947.json`, digest `sha256:04d47741…`, log prefix
`app-09925`). **It refuses a schema-14 database**, so a rollback to it is a restore of the snapshot `ffs-pe-eval-pre-09947-20261025` to a
new instance with the old image pointed at it, a separate, deliberate operation. Later images (0.99.49 onward) use schema 14 and can be
rolled back among themselves by image digest alone.

The AWS account plan, network boundary, Cognito MFA and account roles were retained. No tags, GitHub releases or application edits were
made by this operation.

Demo: https://ff-3ec9bdf1e72148f6a68cade3cc58a870.ecs.us-east-2.on.aws/
