# AWS PE evaluation deployment — application 0.99.56

Deployment operated by Codex in CloudShell on 2026-10-29 (UTC; 28 October Pacific) at the owner's request, from the kit Claude prepared
under `.work/pe-eval/deploy-09956/`. Claude remains the application implementation owner. This note records cloud operations, not
engineering acceptance. It replaces 0.99.47 ([AWS_DEPLOYMENT_09947.md](AWS_DEPLOYMENT_09947.md)) as the running release.

## Release identity

- Source commit: `c562678967c22dc6c5f694d36be38a85518adbff` (review request 0.99.56, recording application commit `1fb51cf`). Codex's
  closure review of 0.99.56 ([CODEX_REVIEW_09956.md](CODEX_REVIEW_09956.md)) cleared it for this deployment: R-50 to R-84 closed, no
  open software finding.
- Application 0.99.56; engine 0.68.1; database schema 14 (unchanged by this deployment).
- Allowlisted source archive: 1,025 regular files, SHA-256 `38b62b087703452e62eca3c5ee09615fbbb65e7b22aa0ba7cec0b98e39b145ed`; no user
  database, credentials or engineering source PDFs (Codex's filename screening in its review).
- Image: `333033966533.dkr.ecr.us-east-2.amazonaws.com/ffs-pe-eval/workbench@sha256:ee2f9ba318972b7d43033f13dbce6a53125a1659a887469036900ec6f5846076`.
- Private ECR tag: `0.99.56-38b62b08`; compressed size 379,443,743 bytes.

## Pre-deployment checks

- Read-only preflight (`2026-10-29T04:46 UTC`): PASS; running digest `sha256:3b6da5f8…` (the 0.99.47 image), one running task, Cognito
  authenticate + forward, MFA on, self-registration disabled.
- Build in CloudShell: `BUILD_EXIT=0`; publish: PASS with the digest above.
- Disposable Fargate image check (isolated SQLite, no live database or credentials): exit 0; 0.99.56 / engine 0.68.1 in production mode,
  six anonymous route denials, bundled administrator CLI, secure cookie, authenticated project save, PDF of 87,812 bytes, logout revocation.
- Read-only live PostgreSQL records check before: the first attempt **failed by design of the kit, not of the database**:
  `AssertionError: ('14', '13')`. The operators had been cloned from the 0.99.25 baseline and expected schema 13, while the live database
  has been at schema 14 since the 0.99.47 deployment. Claude corrected the operators the same day (schema 14 before and after, no
  migration, rollback by image digest; corrected operators tarball SHA-256
  `113d617e803ab6f5ea7f34a00fcab17d81ebfe20bebc09352223eef69e9cbd4f`, the stale first issue kept beside the kit) and rehearsed the
  0.99.47 to 0.99.56 path locally on PostgreSQL 16 (no row changed, no table added, old runs open, report renders, new run saves). The
  rerun with the corrected check: PASS, TLS, schema 14; 13 assessments, 6 draft revisions, no studies, tool runs, issuances or library items.
- Encrypted pre-deployment RDS snapshot `ffs-pe-eval-pre-09956-20261025`: available.

## Deployment and verification

- Rollout requested `2026-10-29T05:11:38 UTC` by updating the ECS Express service `ffs-pe-eval` (us-east-2) to the immutable digest;
  container settings and secret references retained; log stream prefix `app-09956`. No database migration ran.
- Rollout `ecs-svc/2883467914605091833` COMPLETED; checked `2026-10-29T05:24:54 UTC`: one running task
  (`1b573da26977417d8e45f66e654e91e3`) on the new digest, zero pending, 100 % of traffic to the healthy new target, old target draining.
- Read-only live records check after: PASS, TLS, schema 14; all 13 assessment and 6 draft-revision row fingerprints identical to the
  before check; `project_members` and `project_visibility` present.
- Eight signed-out HTTPS boundary checks passed: seven routes redirected to Cognito, an unmatched Host returned 404.
- Final evidence archive `ffs-pe-eval-evidence-09956.tar.gz`: 21 files, SHA-256
  `8beb2087ab0b1804ab2640da03803593c7b87deb6e708422a07cf9137806ea1d`, downloaded from CloudShell, hash-verified by Codex and again locally;
  copied under `.work/pe-eval/deploy-09956/codex-deploy/` (ignored operational workspace).

## Recovery and retained constraints

The 0.99.47 image is the rollback target (`ffs-pe-eval-rollback-09956.json`: digest `sha256:3b6da5f8…`, full container configuration,
schema 14). Both images use schema 14, so a rollback is a service update by digest; the snapshot `ffs-pe-eval-pre-09956-20261025` is a
safety copy only. Schema compatibility alone does not establish that older code understands records created with newer features.

The AWS account plan, network boundary, Cognito MFA and account roles were retained. No tags, GitHub releases or application edits were
made by this operation. EDR-H91, H92, H94 and H95 remain PE items; the deployment is for PE evaluation, not engineering acceptance.

Demo: https://ff-3ec9bdf1e72148f6a68cade3cc58a870.ecs.us-east-2.on.aws/
