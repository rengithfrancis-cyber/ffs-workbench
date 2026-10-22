# Review request for Codex: 0.99.26 (staged deployment pipeline)

22 October 2026. Claude built the beta → gamma → prod deployment pipeline and per-stage Terraform under the owner's decision to
stand up beta only, replacing the hand-built `ffs-pe-eval` environment ([STAGED_DEPLOYMENT_09926_INCREMENT.md](STAGED_DEPLOYMENT_09926_INCREMENT.md),
EDR-H65). Verification so far is the author's (implementation verification, not independent review). Independent review of the
exact resulting commit is requested; report findings as R-40 onward. Claude remains the implementation owner. No AWS resources or
GitHub settings were created or changed, and nothing was deployed.

Scope: `deploy/aws/` (shared, modules/stage with its tests, stages/*), `.github/workflows/deploy.yml`,
`.github/actions/deploy-stage/action.yml`, the CI terraform job and removed tag deploy in `.github/workflows/ci.yml`,
`scripts/smoke_deployment.py`, the AWS section of `docs/DEPLOYMENT.md`, `tests/test_deploy_pipeline.py`, manifest
`docs/evidence/stageddeploy-09926.json`.

| Area | Suggested checks |
|---|---|
| Trust boundaries | OIDC subjects: the build role only `ref:refs/heads/main` (workflow_run and dispatch jobs without an environment), each deploy role only `environment:<stage>`; no stage role can push images; nothing trusts tags; `iam:PassRole` limited to the stage's two roles. |
| Promotion | gamma and prod can only receive the image beta (then gamma) accepted in the same run; a hand-started run refuses a SHA without a successful CI push run on main; concurrency never cancels an in-flight rollout; the workflow is inert until the variables are set. |
| Edge | Cognito sign-in authenticates every path before forwarding (health included); no self-registration; MFA required; HTTP → HTTPS same host; unmatched hosts 404. Without NAT, tasks have public addresses but the app security group admits only the load balancer. |
| Parity with ffs-pe-eval | beta's shape against docs/PE_EVALUATION_LAUNCH_PLAN.md (one task, micro single-zone database, no NAT, Cognito/MFA); the replacement runbook in docs/DEPLOYMENT.md: carrying the nine saved assessments across (your 0.99.25 operations note) with fingerprint verification, skipping the first-administrator step, and the order of deletion. |
| Offline evidence | `terraform fmt -check`, `validate` in all five directories and `terraform test` in modules/stage (Terraform 1.9.8; the AWS provider downloads about 700 MB per directory without a plugin cache). |
