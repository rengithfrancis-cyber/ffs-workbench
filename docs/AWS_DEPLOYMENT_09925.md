# AWS PE evaluation deployment — application 0.99.25

Deployment operated by Codex on 2026-10-22 at the owner's request. Claude remains the application implementation owner. This note records cloud operations, not engineering acceptance.

## Release identity

- Frozen source: `be5ea605acc16045c2d955cb3831a5e6c3d71744`; runtime changes: `17949398e604ac0c3a9acf02f9adb1b2d35b3cc1`.
- Application 0.99.25; engine 0.61.0; database schema 13.
- GitHub CI run `39700990150`: all six verification jobs succeeded. Its publish and deploy jobs were skipped; this deployment used the existing private ECR/ECS Express path.
- Allowlisted source archive: 330 files, 4,717,256 bytes; SHA-256 `274b68481014f0069755919f97b4ec5e5f132164c4939a837174d6d9aa6387e3`. No user database, credentials or engineering source PDFs included.
- Image: `333033966533.dkr.ecr.us-east-2.amazonaws.com/ffs-pe-eval/workbench@sha256:04d477417dc8efa368248fa7bff9fca7799925b5872c8a3125c2ba6ad5edb845`.
- Private ECR tag: `0.99.25-274b6848`.

## Deployment and verification

The existing `ffs-pe-eval` ECS Express service in `us-east-2` was updated by immutable image digest. Its container settings and secret references were retained, with a separate log prefix for this revision. No database migration was required.

- Encrypted pre-upgrade RDS snapshot `ffs-pe-eval-pre-09925-20261022`: available. No restore rehearsal was performed for this update.
- Disposable Fargate image check: exit 0; six anonymous route denials, bundled administrator CLI, authenticated project save, secure cookie, logout revocation and PDF rendering passed. PDF output was 73,014 bytes. This check used isolated SQLite, not the live database.
- Read-only live PostgreSQL checks: exit 0 before and after; TLS enabled, schema 13. All nine assessment rows retained identical SHA-256 fingerprints. There were no saved study or tool-run rows.
- Eight signed-out HTTPS boundary checks passed: seven routes redirected to Cognito and an unmatched Host returned 404. Browser refresh reached the Cognito sign-in page.
- Final managed rollout: `ecs-svc/8261696519657165484`, `COMPLETED` at verification time `2026-10-22T08:30:35.608968+00:00`. One running task, zero pending, the expected new image digest, and 100% traffic to the healthy new target. The old target had zero traffic and was draining.
- Final evidence archive: 20 files, 32,143 bytes; SHA-256 `67701a59b6fc60dd5e1fd211d8ad3a3bc8e3b1c5087f78ad01fa9638014d89d9`. Downloaded from CloudShell and independently verified locally. `deployment-manifest.json` records individual file hashes and the final AWS status; extracted evidence is in `aws-evidence/` under the operations directory below. All three one-off verification tasks stopped with exit 0.

## Recovery and retained constraints

The previous 0.99.4 image remains the image rollback target:
`333033966533.dkr.ecr.us-east-2.amazonaws.com/ffs-pe-eval/workbench@sha256:628c12979406cf0f9451150f53626a22bc445377be809f419465089f9ecb5d27`.

Its full container configuration is retained in the AWS operations evidence. A rollback is a separate operation; schema compatibility alone does not establish that older application code understands records created with newer features. The pre-upgrade snapshot is retained separately.

The existing AWS account plan, network boundary, Cognito MFA and account roles were retained. The owner previously deferred adding a second approver, so the existing restriction on self-acceptance remains. No tags, GitHub releases, application edits or invitation emails were created for this operation. Existing edits to `docs/PE_EVALUATION_LAUNCH_PLAN.md` were preserved.

Local build, CI and operator evidence is under `.work/pe-eval/deploy-09925/` (ignored operational workspace).

Demo: https://ff-3ec9bdf1e72148f6a68cade3cc58a870.ecs.us-east-2.on.aws/
