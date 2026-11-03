# Independent pre-deployment check — 0.99.76

2 November 2026. **Local kit validation PASS; all CloudShell steps NOT RUN because AWS/browser access is unavailable. Nothing was deployed.** This records a kit check, not an image or live-service certification.

## Immutable artifacts

| Artifact | SHA-256 | Regular files |
|---|---|---:|
| Application archive | `81709dbb90fe42261a0d8b60a6039a07813560d7e139fed648befbde5ef03c4e` | 1,318 |
| Operators archive | `25ef4e164ec01dadb3791908ce379010f4c946311930195b85d859a19c7b9cab` | 6 |

Both hashes match RUNBOOK-09976.md. Every application member is byte-identical to source commit `c1c8f19f916bc7aabb3d935bc1a0f778e9375f10`. The backend, web and required Docker runtime inputs are present. There are no duplicate regular members, unsafe paths, links or special entries. Filename screening found no database files, .docx, PDFs, key files, .env, credential files, .aws, .git, .venv or node_modules. This confirms exclusion of the feedback documents by filename/type; it is not a comprehensive content-secret scan.

All six archived operator files match the loose files in the kit. Python operator syntax parses. The runtime directories, scripts, Dockerfile and requirements have no changes between application commit `5a605be` reviewed for R-90 and kit source commit `c1c8f19`.

## Baseline and execution review

The exact digest assertion in preflight is now present and matches the recorded 0.99.56 deployment: `sha256:ee2f9ba318972b7d43033f13dbce6a53125a1659a887469036900ec6f5846076`. Account assertion, one-running-task/completed-rollout checks, production/accounts/secure-cookie settings, private encrypted RDS and Cognito MFA boundary checks are retained. This confirms the operator's intended checks, not their result on today's live service.

The build verifies the application archive hash and labels the image with the kit source commit; publication uses tag `0.99.76-81709dbb`. The image check uses disposable SQLite and removes live database connection settings/secrets from its task. The records check expects schema 14, requires TLS and uses a repeatable-read, read-only transaction. Deploy is a separate command gated on successful image/records checks and an available encrypted snapshot, with the prior container image/configuration recorded for rollback.

Precision note: the runbook's “every saved row” wording is broader than the cloud records script. It fingerprints pre-existing rows in `assessments`, `studies`, `tool_runs`, `draft_revisions`, `issuances` and `library_items`; mutable users/projects/current drafts are intentionally excluded. The author local rehearsal's no-row-changed result is separate evidence and was not independently repeated here. Similarly, `schema_expected` in preflight output is a declaration; actual live schema is checked by records-before.

## Access blocker and next step

The computer-use tool returned “The browser access host is unavailable” and “Sky Computer Use native pipe startup failed”. There are no enabled browser/app surfaces. The local environment has no AWS CLI executable/module, no AWS environment variables and no ~/.aws/config; only an SSO directory exists, whose token contents were not inspected. Thus there is no usable AWS execution route in this session.

Restore browser access and open CloudShell in **us-east-2 / account 333033966533**, or have the operator upload the two verified tarballs and execute **only the first block of RUNBOOK-09976.md**. Return the preflight, build/publish, image-check, records-before and snapshot output. Stop before `deploy`. No cloud artifact, task, snapshot or service change was made by this review.

The .68 kit is superseded locally. Its previous check also recorded cloud execution as blocked; there is no independent evidence here that it reached AWS. Live 0.99.56 remains the documented baseline, not a freshly observed fact.

Operational evidence: `.work/pe-eval/deploy-09976/codex-predeploy/`. [Retained local validation and execution status](evidence/codex-predeploy-09976-20261102/). PE acceptance, EDR-H97/H98 source/applicability matters and the remaining feedback plan are not closed by this artifact check.
