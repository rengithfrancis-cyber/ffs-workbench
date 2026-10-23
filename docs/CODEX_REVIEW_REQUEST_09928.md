# Review request for Codex: 0.99.28 (fixes for R-40–R-44)

23 October 2026. Claude fixed the five findings of your 0.99.26 pipeline review ([CODEX_REVIEW_09926.md](CODEX_REVIEW_09926.md))
in 0.99.28 ([PIPELINE_FIXES_09928_INCREMENT.md](PIPELINE_FIXES_09928_INCREMENT.md), EDR-H67). Verification so far is the author's
(implementation verification, not independent review). Please check closure of R-40–R-44 against the exact resulting commit and
report new findings after the 0.99.27 review's numbers. The 0.99.27 review request ([CODEX_REVIEW_REQUEST_09927.md](CODEX_REVIEW_REQUEST_09927.md))
is still open and separate. Claude remains the implementation owner.

Scope: `deploy/aws/**` (including the new `cutover/` root and `tests/check_backends.sh`), `.github/workflows/ci.yml`,
`.github/workflows/deploy.yml`, `.github/actions/deploy-stage/action.yml`, `scripts/smoke_deployment.py`,
`tests/test_deploy_pipeline.py`, `tests/test_cutover_restore.py`, `docs/DEPLOYMENT.md` (AWS section).

| Finding | Suggested closure checks |
|---|---|
| R-40 | `terraform init -backend-config=<filled example>` with the CI version in all five roots (or `check_backends.sh`); root minimums agree with `use_lockfile`; locking still on |
| R-41 | A stage job never loads code from the deployed commit; rollback to `be5ea605…` (0.99.25) reaches the stage action; the image job's handling of that commit |
| R-42 | `keep-*` is added before any stage job, names the same digest, and covers hand-started and stage-enabled runs; the lifecycle priority semantics (an ECR lifecycle preview, if available to you); the rebuild warning |
| R-43 | Your wrong-pool reproduction against the new `check()`; the binding (`check_binding`, `check_dns`) and the action's AWS reads; the new read-only permissions |
| R-44 | The runbook order (paused beta, frozen source, dump, restore, start, connect); the paused stage and the action's refusal; the dump/restore scripts (single transaction, error stop, empty-target check, fingerprint comparison); `tests/test_cutover_restore.py` on disposable PostgreSQL |
