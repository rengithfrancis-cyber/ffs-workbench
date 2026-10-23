# Independent review: 0.99.26 staged deployment pipeline

Reviewed **e52b6dd27e414800b992301eefe77d4bb5351e61**, including the main increment `e8089eb` and the PyYAML CI fix, against **be5ea605acc16045c2d955cb3831a5e6c3d71744**. Application 0.99.26, engine 0.61.0, schema 13. Request: [CODEX_REVIEW_REQUEST_09926.md](CODEX_REVIEW_REQUEST_09926.md). Review date: 23 October 2026. Claude remains the implementation owner.

**Five actionable findings, R-40–R-44, remain open. Fix these before using this pipeline to replace `ffs-pe-eval`.** These concern deployment and operations; no new engineering-calculation defect was identified in this increment. The review does not change the earlier closures or establish engineering acceptance.

## Findings

### R-40 — Medium: the prescribed backend configuration cannot initialize with the CI Terraform version

Locations: `deploy/aws/shared/backend.hcl.example:6`, the corresponding three stage examples, `deploy/aws/shared/versions.tf:4`, `deploy/aws/stages/beta/versions.tf:4`, `.github/workflows/ci.yml:176`, `docs/DEPLOYMENT.md:92`.

All four backend examples require `use_lockfile = true`, but CI pins Terraform **1.9.8** and the roots/documentation allow **1.6 or later**. Using the supplied 1.9.8 executable, I ran `terraform init -input=false -no-color -backend-config=backend.hcl.example` independently in shared, beta, gamma and prod. All four exit 1 with **Unsupported argument: use_lockfile** before accessing AWS. Filling in the bucket/account placeholders does not resolve this parser error.

The ordinary CI check initializes with `-backend=false`, so its successful validate/mock runs cannot catch this setup failure. Native S3 locking requires Terraform 1.10 or later. [AWS backend guidance](https://docs.aws.amazon.com/prescriptive-guidance/latest/terraform-aws-provider-best-practices/backend.html).

Expected correction: align the root minimum versions, CI pin and setup instructions with the backend feature, or supply a locking configuration supported by the declared versions. Add a check that exercises backend configuration parsing rather than disabling it. Keep state locking enabled.

Independent evidence: `.work/codex-review-09926/backend-init-all.log`.

### R-41 — Medium: the advertised rollback cannot deploy the preceding 0.99.25 revision

Locations: `.github/workflows/deploy.yml:103–106` (also gamma/prod), `.github/actions/deploy-stage/action.yml:79`, `docs/DEPLOYMENT.md:172–175`.

Every stage checks out the **application SHA being deployed**, then loads `./.github/actions/deploy-stage` from that checkout. That action and `scripts/smoke_deployment.py` were introduced in 0.99.26. They do not exist at the preceding main revision `be5ea605acc16045c2d955cb3831a5e6c3d71744`, which reports application 0.99.25. Its [CI push run 39700990150](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/39700990150) succeeded, so it satisfies the workflow's advertised eligibility test.

A manual rollback to that SHA passes the CI eligibility check and can build/reuse its image, but beta cannot resolve the local action after checkout. The fallback emergency `update-service` command does not make the documented workflow rollback work. This is an executable-file availability defect, established by the workflow source and independent `git cat-file` checks; I did not dispatch a deployment.

Expected correction: keep deployment tooling at a known, compatible pipeline revision, separate from the application source/image revision. Use explicit paths for that tooling, including its smoke script. Test rollback to a successful pre-pipeline commit. If backward compatibility is intentionally restricted, reject unsupported revisions before building and provide a tested route for the currently hosted 0.99.25 release.

Independent evidence: `probe-results.json` → `previous_version_rollback`; `rollback-target-ci.json`.

### R-42 — Medium: image cleanup can expire an image still deployed in a stage

Locations: `deploy/aws/shared/main.tf:13–20`, `deploy/aws/shared/variables.tf:24–28`, `.github/workflows/deploy.yml:80–86`.

The sole lifecycle rule selects **all images**, including tagged images, and expires everything beyond the latest 60 by push time. It has no protection for currently deployed or designated rollback digests. The image job also pushes green main builds while stage deployment is disabled, as the setup guide explicitly describes.

Concrete case: retain image A in a stage, temporarily disable its deployments, and push 60 newer successful main revisions. A becomes image 61 and is eligible for expiration even though the service still uses it. Existing tasks can continue running, but replacement/scale-out tasks and an emergency rollback can no longer pull A. This follows the policy and AWS's documented count semantics; the retained offline 61-image trace is **not** represented as a live ECR preview. [AWS lifecycle evaluation rules](https://docs.aws.amazon.com/AmazonECR/latest/userguide/LifecyclePolicies.html).

The workflow's missing-tag fallback rebuilds the old source, rather than recovering its previously accepted bytes. `Dockerfile` uses a floating base image and package installation, so rebuilding is not a guarantee of the same digest.

Expected correction: protect active stage images and a defined rollback set from expiration, and retain/promote their digests. A simple initial policy may retain all release-tagged images until a safe cleanup mechanism exists. Test the case where a deployed image is older than the general retention window; increasing the count alone postpones the failure.

Independent evidence: `probe-results.json` → `active_image_retention`, plus the committed policy and AWS semantics.

### R-43 — Medium: Cognito smoke checks accept the wrong pool, client and callback

Locations: `scripts/smoke_deployment.py:49–55`, `deploy/aws/modules/stage/outputs.tf:10–22`, `.github/actions/deploy-stage/action.yml:79`.

The script promises that protected paths redirect to **that stage's** Cognito domain, but only checks whether the destination hostname ends in `.amazoncognito.com`. It receives no expected domain/client identity. I independently supplied responses for `https://beta.ffs.example.com` that redirect every HTTPS path to another stage's Cognito domain, with a different client and a callback on `other.example.com`. `check()` returned **`[]`**, meaning success.

Consequently a copied environment variable, wrong identity-provider configuration or redirect to a different Cognito application can satisfy the promotion gate. The separate ECS image check does not verify the identity provider or associate the public URL with that service. This is a false acceptance by the smoke test; it is not evidence that the checked-in Terraform itself bypasses sign-in.

Expected correction: supply the expected stage Cognito domain and client from Terraform and require their exact identities, the authorization endpoint and the correct stage callback. Include negative cases for another genuine Cognito pool, client and callback. Also bind the expected public endpoint to the stage being checked, rather than treating an arbitrary configured URL as proof of that stage's edge.

Independent evidence: `probe-results.json` → `wrong_cognito_pool`; reproducible with the pinned script and injected responses, without network access.

### R-44 — Medium: the replacement runbook restores into a running, automatically deployed destination

Location: `docs/DEPLOYMENT.md:152–163`, especially steps 1 and 3; related setup at lines 115 and 137–140.

The replacement procedure says to stand up beta using the preceding steps, skipping only first-administrator creation. Those steps start its ECS service and enable automatic beta deployments. The procedure then stops **the source** `ffs-pe-eval` service and runs `pg_restore --clean --if-exists --no-owner` against beta without stopping destination tasks or holding the deployment workflow.

Beta is therefore not an inactive restore target. `create_app()` constructs `Store` at startup, and `Store._init_postgres()` creates/migrates database objects. A green main build or task replacement during restore can start that initializer while the restore is dropping and recreating objects. Existing readiness checks only execute `SELECT 1`, so they do not establish restore completeness. The prescribed restore also lacks transaction/error-stop options; PostgreSQL otherwise continues after individual SQL errors. [PostgreSQL 16 pg_restore documentation](https://www.postgresql.org/docs/16/app-pgrestore.html).

This is a confirmed omission in the operational procedure, with the concurrency consequence established by source reading. **No live or disposable PostgreSQL restore race was executed, and no corruption of the existing workspace is claimed.** The later verification and owner-confirmed deletion steps are useful, but do not establish exclusive access during the copy.

Expected correction: keep beta out of automatic deployment, stop and verify termination of destination application tasks, and prevent autoscaling or other writers from restarting them. Freeze the source before taking the migration snapshot/dump. Restore with explicit failure handling, preferably one transaction for this small workspace, and require a zero exit status plus the record/table checks before starting beta and enabling deployment. Use a specified restore task/image with PostgreSQL client tools. Keep the source recoverable until acceptance.

Independent evidence: `probe-results.json` → `cutover_quiescence`; `deploy/aws/modules/stage/app.tf:91–128`, `backend/app.py:103–113`, `backend/storage.py:103–109` and `209–240`.

## Review coverage and verification

The source was exported from the exact Git commit into a disposable directory. I reviewed the stage roots, shared ECR/build role, module resources and mock tests, CI/deploy workflows, composite action, smoke script, changed tests, deployment instructions and both author manifests. Only version/inventory stamps changed in the calculation application; there is no new calculation or UI feature in this increment.

No additional actionable finding was identified in the exact OIDC subject/audience conditions, build-versus-deploy permission split, stage service/PassRole scoping, promotion dependency order, default inert behavior, or the checked-in Cognito/MFA and security-group configuration. These conclusions are source review, not AWS policy simulation or a live sign-in test. Required reviewers and branch restrictions for prod remain GitHub configuration prerequisites, not resources proven present by this review.

Independent checks performed:

- **30 Python tests passed**: `test_deploy_pipeline` and `test_access`, on disposable SQLite data with production-mode checks where required. `FFS_DB_PATH` was set before importing the application. The first two runner attempts failed because the default local venv lacked FastAPI and the test directory was absent from `PYTHONPATH`; both complete diagnostics are retained. The final run used the existing clean dependency venv and the pinned source/test paths.
- **Terraform 1.9.8 formatting passed** recursively. **All four backend-enabled initialization probes reproduced R-40.** Independent provider initialization with the backend disabled failed because `registry.terraform.io` could not resolve in this execution environment; consequently I did not independently rerun provider-based validate or mock apply. This environment failure is not attributed to the implementation.
- **actionlint 1.7.7 passed**, with shellcheck disabled, matching the author's stated lint scope.
- Independently executed the wrong-pool smoke reproduction and prior-revision file-availability checks; retained explicit source/policy traces for image expiration and cutover. No AWS deployment, ECR deletion or database restore was executed.
- Audited both author evidence snapshots: **838/838** and **839/839** source hashes match. The first differs from the review commit's runtime/test inputs only in `requirements-dev.txt`; the follow-up matches those inputs. Retained logs corroborate 1,007 Python tests on SQLite (1,002 passed, 5 skipped), 1,007 on PostgreSQL (1,000 passed, 7 skipped), 62 JavaScript passes, passing API contracts and 174 browser passes. The extra PostgreSQL and clean-venv log hashes match. These remain author-generated runs, not independent reruns. The Terraform/actionlint claims in those manifests have no attached log paths.

GitHub was checked for the exact review commit: [CI run 39755858226](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/39755858226) completed successfully with all six verification jobs green, including Terraform and the production image smoke test; the tag-only Publish image job was skipped. [Deploy run 39757645303](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/39757645303) was skipped. Passing CI therefore supplies no live evidence for deployment or migration.

## Evidence and ownership

Evidence index: [codex-review-09926.json](evidence/codex-review-09926.json). Independent scripts, results, full logs, GitHub status and the author-evidence audit are in `.work/codex-review-09926/`. `workspace.json` identifies the disposable archive; reconstruct that exact commit and adjust the path if the temporary source is removed. Use throwaway data for any further checks.

The existing launch plan, Bedrock handoff and 0.99.25 deployment note retain their pre-review hashes. Other in-flight implementation edits appeared in the shared workspace during review; they were neither changed nor included in this commit-pinned review. I made no implementation edit, commit, push, release, tag, invitation or live AWS change. Claude owns the fixes and their implementation verification; independent closure should target the resulting immutable commit.
