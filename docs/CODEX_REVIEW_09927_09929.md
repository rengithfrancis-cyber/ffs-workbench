# Independent review: 0.99.27–0.99.29

Reviewed on 23 October 2026. Claude remains the implementation owner. This note answers all three requests: [0.99.27 finder step 1](CODEX_REVIEW_REQUEST_09927.md), [0.99.28 pipeline fixes](CODEX_REVIEW_REQUEST_09928.md), and [0.99.29 finder step 2](CODEX_REVIEW_REQUEST_09929.md).

**R-40, R-41, R-43 and R-44 are closed for the defects reported. R-42 is improved but remains open. Five new findings, R-45–R-49, need correction.** These results do not establish engineering acceptance, model quality, or successful live AWS deployment. The existing hosted application was not changed.

| Revision | Immutable commit reviewed |
|---|---|
| Baseline, 0.99.26 | `e52b6dd27e414800b992301eefe77d4bb5351e61` |
| 0.99.27 | `dbb2bc1ebdb80a48e5de9acb814af8d5a0d0b512` |
| 0.99.28 | `d46ecdee08df0dc374b1069efb14700edb323e2d` |
| 0.99.29 | `4fdf507cbfe9ef24917ee2714482dbe664118114` |

Findings below cite line numbers at 0.99.29 unless stated otherwise. The finder step 1 reproductions were also run against the separate 0.99.27 archive. Pipeline changes were reviewed at 0.99.28 and checked for preservation in 0.99.29.

## Pipeline closure

| Finding | Disposition | Evidence and boundary |
|---|---|---|
| R-40 — backend locking/version mismatch | **Closed** | Every new root/module requires Terraform 1.10; CI pins 1.11.4. `deploy/aws/tests/check_backends.sh` exercises all five committed backend configurations against an S3 emulator, with locking enabled. The exact 0.99.28 and 0.99.29 CI jobs passed that step. Local backend-disabled initialization and formatting passed; local provider validation and emulator execution were restricted, as detailed below. |
| R-41 — rollback loses its deployment tooling | **Closed** | All three stage jobs check out `${{ github.sha }}` into `pipeline`, load that checkout's composite action, and resolve its smoke script through `GITHUB_ACTION_PATH`. Only the image build checks out the application SHA. Independently confirmed that `be5ea605…` has the 0.99.25 app and Dockerfile but lacks the old missing action; the new action/script paths resolve independently of it. No deployment was dispatched. |
| R-42 — deployed image can expire | **Open, partially corrected** | A `keep-*` image survives the original general-retention scenario. The documented bootstrap path can still deploy an unprotected image, and rule 1 itself eventually expires protected images. See below. |
| R-43 — smoke accepts another Cognito application | **Closed** | Independent injected-response checks now reject a wrong pool, client or callback on every protected path and accept the correct combination. Positive/negative target-group and DNS binding checks pass. The composite action obtains those bindings from the deployed service, with read-only ELB permissions. This verifies the shipped layout and script behavior, not a live sign-in. |
| R-44 — running restore target and unsafe restore order | **Closed for the reported code/runbook defect** | The cutover starts beta paused, excludes it from deployment, freezes the source before dumping, uses an empty-target check and `pg_restore --single-transaction --exit-on-error`, compares table fingerprints, then starts beta and connects deployment. The action refuses desired count zero; paused scaling bounds are zero. I reviewed the actual dump/restore scripts and tests and corroborated the retained PostgreSQL test log and successful CI job. My independent PostgreSQL restore rerun was blocked by local shared-memory restrictions; live migration acceptance remains outstanding. |

### R-42 — Medium, still open: bootstrap images can remain unprotected; protected retention is finite

Locations: `.github/workflows/deploy.yml:96–100`, `docs/DEPLOYMENT.md:116–125`, `deploy/aws/shared/main.tf:13–29`, `deploy/aws/modules/stage/app.tf:79`.

The protection step runs only when `DEPLOY_STAGES` is nonempty or the workflow is manually dispatched. However, the setup guide explicitly allows the first image to come from an automatic green main build while `DEPLOY_STAGES` is empty, and then tells the operator to put that image's tag in the stage's Terraform configuration. Terraform starts that image without adding or requiring its `keep-*` tag. This initial image can therefore be serving a stage while remaining subject to general cleanup. Leaving deployments disabled, or pausing them before the first successful automatic promotion, and accumulating more than 60 newer builds makes that running image expire. Replacement tasks then cannot pull it.

Separately, rule 1 has `action = expire` and `countNumber = 10000`. At 10,001 protected images it expires the oldest protected image, regardless of whether prod still uses it. It does not implement the comments' and guide's claim of indefinite retention. The current ECR default quota is 100,000 images per repository and is adjustable, so 10,000 is not an unreachable service bound. These conclusions follow the committed policy and [AWS lifecycle evaluation rules](https://docs.aws.amazon.com/AmazonECR/latest/userguide/LifecyclePolicies.html), with the bound checked against [ECR quotas](https://docs.aws.amazon.com/AmazonECR/latest/userguide/service-quotas.html).

Independent offline probes confirm the improvement (one protected image survives 200 unprotected builds), the unprotected bootstrap case, and expiration at 10,001 protected images. This is **not** a live ECR lifecycle preview.

Expected correction: enforce protection for every image a stage can start, including Terraform bootstrap and initial rollback targets. Use cleanup that cannot expire the active/retained rollback set; increasing a count is not indefinite protection. Add the automatic-bootstrap case to the test, and stop asserting that a finite count can never be reached. Keep this under R-42 rather than creating a duplicate finding.

## New findings

### R-45 — Medium: worked samples can contradict confirmed facts while claiming a match

Locations: `backend/finder.py:308–313`, `backend/finder.py:419–424`, `backend/finder.py:523–526`.

Sample catalog entries retain only component, crack form and orientation. They omit the sample declaration's surface, extent and loading, so `_fact_check()` cannot detect contradictions on those dimensions. Once the first three facts are present, the result says **“Matches confirmed facts.”**

Reproduction through `/api/finder/search` on both versions: search `longitudinal cylinder crack` with confirmed cylinder / surface / longitudinal / **outside** / finite / pressure. `sample:sample-01` is returned with the match label, although its actual declaration is **inside**. An exact `sample-01` query with outside / full / polynomial also receives the match label despite contradicting all three sample dimensions. The destination opens that fixed worked sample; it does not convert the sample into the user's declared case.

Expected correction: compare every relevant fixed sample/example fact with confirmed facts. Exclude contradictions from matches, or present them explicitly as contrasting examples with their differences. Preserve explicit worked-example labeling and behavior; do not rewrite the underlying engineering example to make it match. Add both ordinary-query and exact-identifier regression checks.

Evidence: `finder-probes-0.99.27.json` and `finder-probes-0.99.29.json`, including `sample_false_match_ordinary_words`.

### R-46 — Medium: the finder's blank tool session retains old inputs and calculated results

Locations: `web/app.js:1922–1934` (`openTool`), `web/app.js:682–690` (`chForm`), `web/app.js:695–718` (form/result rendering).

The new standalone path clears the assessment state but does not clear tool-specific state such as `state.chForm` and `state.chResult`. A user can use Charpy, return Home, then choose Charpy from the finder and receive the previous form, source and calculated result inside what the code describes as a blank calculator session. The independent probe retained SI yield strength 777, old test points, source `prior assessment`, and a previous result after `openTool('charpy')`.

Even a fresh session initializes eight synthetic Charpy points with transition fitting enabled. Those preexisting tool defaults now enter the new supposedly blank finder workflow. This fails the explicit 0.99.27 review criterion that a blank calculator session holds no example values. The generated form/result remains usable without an explicit “reuse previous data” selection.

Expected correction: initialize standalone tool sessions deliberately, clearing all applicable cached forms, results and save state. Require actual input or an explicitly chosen example for engineering measurements. Preserve reuse when intentionally opening a tool within an existing assessment. Test fresh entry and entry after using another case/tool, checking field values and result absence rather than only the tab or draft count.

Evidence: `ui-probes-0.99.27.json` and `ui-probes-0.99.29.json`, `blank_tool_cached` and `blank_tool_fresh`. These execute the committed function bodies with minimal DOM stubs; they are not browser runs.

### R-47 — Medium: a previous search response is accepted during the debounce interval

Locations: `web/app.js:1818–1827`, `web/app.js:1858`, and result actions at `web/app.js:1904–1911`.

The input handler changes `f.query` but does not invalidate `f.seq` or clear the current results. The sequence increments only when the next request starts, 250 ms later. A response to the previous query that arrives during that interval therefore passes the late-answer check and populates results under the new description. Old suggestions and destination buttons can also remain active until the replacement response arrives.

Independent reproduction on 0.99.27 and 0.99.29: hold the response for `plate`, invoke the real input handler with `bolt`, then resolve the plate response before allowing the queued debounce callback to run. The state ends with `query = bolt` and the accepted result's query still `plate`. The existing browser test delays the old answer until after the newer request has started, so it misses this window.

Expected correction: invalidate pending responses and rendered result actions immediately when the description changes. Bind accepted responses and selection handlers to the exact query/fact revision, not merely the number of requests started. Cover both a response arriving during debounce and old cards clicked while the new request is pending.

Evidence: both `ui-probes-*.json` files, `debounce_race`.

### R-48 — Medium: unavailable model-service calls bypass both auditing and the hourly limit

Locations: `backend/finder_model.py:152–161`, `backend/finder_model.py:178–188`, `backend/finder_model.py:218–226`.

An actual model call that raises `InternalServerException` is classified as `unavailable`. With no usage object, the `finally` block skips its audit entry entirely. The hourly limiter counts only those audit entries, so these attempted service calls never consume its allowance. This differs from a missing SDK where no service call was attempted.

Reproduction through `/api/finder/interpret` with an injected failing client and hourly limit **2**: four sequential requests invoke `converse` four times, all return `unavailable`, and the audit has **zero** `finder_model_call` rows. Ordinary search still returns 200, which is correct, but the claimed “one entry per call” and per-user attempt limit do not hold during this failure mode. There is no claim that these simulated failures incurred AWS charges.

Expected correction: account for every attempted service invocation, including unavailable/network/service-error outcomes, without storing the description. Distinguish an invocation failure from a failure before invocation, and distinguish unknown token usage from measured zero. Ensure failed attempts consume the hourly allowance. Add a sequential limit-exhaustion test for this outcome as well as the existing timeout/throttle tests.

Evidence: `finder-probes-0.99.29.json`, `unrecorded_model_failures`.

### R-49 — Low: the “exact ARN” validation accepts the IAM `?` wildcard

Locations: `deploy/aws/modules/stage/variables.tf:162–165`, `deploy/aws/modules/stage/app.tf:44–50`.

The model ARN regex excludes `*` with `[^*]+` but accepts `?`. Terraform passes that string unchanged into the IAM policy's `Resource`. IAM interprets `?` as a single-character wildcard, so this is a broader permission pattern rather than the promised exact model resource. [AWS IAM Resource element documentation](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_resource.html).

I copied the exact variable declarations into a provider-free Terraform 1.11.4 module and ran actual plans: `…/review-model-v1` passes, `…/review-model-v*` is refused, but `…/review-model-v?` passes. No AWS provider or account was involved. This requires operator configuration and is therefore Low severity; it is not evidence of an anonymous privilege escalation.

Expected correction: reject both IAM wildcard forms in model/inference-profile resource ARNs and test them independently. Preserve the intentional exact list of underlying model ARNs needed by an inference profile.

Evidence: `pipeline-probes.json` and `terraform-arn-{exact,star,question}.log`.

## Coverage and verification

The review covered catalog generation/filtering and route revalidation, API access and input models, finder/confirmation/start/tool UI, the Bedrock adapter and usage queries, the draft evaluation runner and set, stage permissions, pipeline actions and smoke checks, cutover scripts, changed assertions, and all three author manifests. No implementation file was edited.

No additional actionable issue was identified in the reviewed model-to-catalog boundary: proposals do not directly start, save, review or issue a record; known facets/values and quoted text are checked; displayed text is escaped; ordinary search stays available when the model is disabled or refuses a call. Anonymous account-mode access is covered by the focused access tests. Private templates are explicitly deferred and absent from the search corpus. These observations do not establish model semantic accuracy: a quote occurring in the text is not proof that the model interpreted it correctly, and user confirmation remains essential.

Independent verification:

| Check | Result |
|---|---|
| 0.99.27 finder and access Python tests | 42 passed |
| 0.99.28 deployment, cutover and access Python tests | 38 run: 36 passed, 2 skipped |
| 0.99.29 finder, interpretation, evaluation and access Python tests | 62 passed |
| 0.99.29 JavaScript units | 62 passed |
| 0.99.29 frontend/API contracts | Passed |
| Independent finder API and UI-function probes | Reproduced R-45–R-48 as described; API probes on disposable SQLite |
| Pipeline probes | Correct/wrong identity and service binding; pre-pipeline source/path check; documented retention traces; actual provider-free ARN validation |
| Draft search-only evaluation rerun | Same reported totals: clear 10/10, incomplete 10/10, unsupported 10/10, unsupported labels 9/9, fallback 5/5; no runner-defined critical failures |
| Terraform/action lint | Recursive fmt and six backend-disabled init checks passed; actionlint 1.7.7 passed with shellcheck disabled |

The two focused Python skips were the PostgreSQL restore test and the old-commit test in an archive without `.git`. The old-commit check was independently completed against the repository with the pinned prior SHA. Local PostgreSQL initialization failed with shared-memory `Operation not permitted`; a direct loopback bind also failed with `Operation not permitted`. Terraform AWS provider startup failed its plugin handshake, so local provider validation, mock applies, emulator backend tests and live browser reruns were not completed. These are environment limitations, not implementation failures. The UI evidence is explicitly function-level evidence. No real Bedrock request, ECR preview, AWS apply, deployment or live database copy was performed.

The initial JavaScript attempt lacked `@playwright/test` in the disposable archive. Re-running with the repository's installed dependency directory on `NODE_PATH` passed all 62. The first 0.99.29 UI probe needed an additional stub for the newly added reading handler; both diagnostics remain retained alongside the successful runs. All probes used throwaway data, with `FFS_DB_PATH` set before app imports; `data/workbench.sqlite` was not opened.

The draft evaluation remains an author-designed regression set. Reproducing its totals does not convert it into a PE benchmark or measure real-model extraction, latency, cost, end-to-end destination correctness, or time to draft. R-45–R-48 demonstrate gaps outside its assertions. Mandeep and Harsh still need to define acceptable candidate sets and essential questions before the model-enabled pilot is judged against them.

I independently fetched GitHub status and job/step results for the exact commits: [0.99.27 CI 39922139377](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/39922139377), [0.99.28 CI 39937431269](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/39937431269), and [0.99.29 CI 39942033542](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/39942033542). All six verification jobs succeeded in each; Publish image and the corresponding Deploy runs were skipped. The 0.99.28/29 infrastructure jobs include successful backend-emulator and cutover-mock steps. These are remotely executed repository tests whose results I checked, not independent reruns of the full suites.

The three author manifests' saved Python, JavaScript, contract and browser logs corroborate their stated counts; all explicit extra-log SHA-256 values match. Against the exact commits, source hashes match **847/848**, **861/862**, and **871/872** respectively. Each sole difference is `docs/ANNEX9A_VALIDATION_RECORDS.md`, adding that increment's own manifest link after verification; no runtime or test source mismatch was found. This limited documentation difference is recorded, not treated as a new finding. Full details are in `author-evidence-audit.json`.

## Evidence and next action

Evidence index: [codex-review-09927-09929.json](evidence/codex-review-09927-09929.json). Reproduction scripts, results, logs and GitHub metadata are in `.work/codex-review-09927-09929/`; `workspace.json` records the disposable source paths and immutable SHAs. If those temporary archives are removed, reconstruct the same commits and update the review workspace paths before rerunning probes. The scripts deliberately assert the observed defects; closure tests must assert their corrected behavior.

Claude should correct R-42 and R-45–R-49, retaining their IDs, and request closure against the resulting immutable commit. Before enabling the model for a PE pilot, verify its chosen model in the actual AWS account and run the PE-reviewed evaluation set. This review makes no AWS or implementation change and does not create a release gate beyond the reported defects.

The preexisting launch-plan and 0.99.25 AWS-deployment-note hashes are unchanged. No implementation, historical manifest, account, invitation, commit, push, tag or release was changed by this review.
