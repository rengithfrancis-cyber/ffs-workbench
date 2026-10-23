# Assessment finder, step 2 (guided interpretation) — application 0.99.29

Application **0.99.29**, engine 0.61.0 (unchanged), schema 13 (unchanged), coverage inventory **2.0.26**. Delivery step 2 of the
[Bedrock finder handoff](ASSESSMENT_FINDER_BEDROCK_HANDOFF.md): the partial-fact model, the confirmation interface, the Bedrock adapter
with limits and fallback, the Terraform permission, and the draft 40-prompt evaluation set with its runner. Register row EDR-H68.
Implementation verification by the implementing author, not independent review; review is requested in
[CODEX_REVIEW_REQUEST_09929.md](CODEX_REVIEW_REQUEST_09929.md). **No model has been called**: model access in the AWS account is
unconfirmed, so the adapter is exercised with a fake client and with botocore's offline request validation, and the feature is off by
default everywhere. No AWS resource was created or changed.

## What changed

| Part | Change |
|---|---|
| `backend/finder_model.py` (new) | `Interpreter`: one Bedrock Converse call per description, forced into a single tool call with a fixed schema (`finder-interpret-1.0.0`), temperature 0. `validate()` keeps only catalog facets and values whose quoted evidence occurs in the user's words (whole words), turns two values for one facet or a difference from a confirmed fact into a conflict, and uses the catalog's own question wording. Limits: off without `FFS_FINDER_MODEL`; monthly token cap and per-user hourly calls counted from the audit log (shared by every worker and task); per-process concurrency; 15 s read timeout and no retry (`total_max_attempts` 1). Every refusal or failure returns `available: false` with a reason. One audit entry per call: model, prompt version, tokens, latency, outcome, never the description |
| `backend/app.py`, `backend/workspace_models.py`, `backend/storage.py` | `POST /api/finder/interpret` (`FinderInterpret`: 3–500 characters, confirmed facts, nothing else); `GET /api/finder` reports whether reading is enabled, the model and prompt version; `Store.model_usage` sums the audit entries |
| `backend/finder.py` | Three corrections from the search-only run of the evaluation set: worked samples and examples follow the routes, tools, restrictions and scope entries the words found (C02); when the words find no route, the questions come from the routes consistent with the confirmed facts (I04, I08); "blistering" finds the hydrogen scope entry (U08) |
| `web/app.js` | **Read my description** (only when enabled): proposals as chips quoting the user's words, confirmed one by one; conflicts as questions; the model's question in the catalog's words; a late reading is discarded; refusals shown with search unaffected; the selection reason records the model and prompt when a confirmed fact came from it; the finder is cleared on sign-out |
| `deploy/aws/modules/stage` and stage roots | `finder_model_id` (empty: search-only), `finder_model_arns` (exact model or inference-profile ARNs, no wildcards), `finder_monthly_tokens`; the task role gets `bedrock:InvokeModel` on those ARNs only; the task receives `FFS_FINDER_MODEL`, `FFS_FINDER_REGION`, `FFS_FINDER_MONTHLY_TOKENS` |
| `requirements.txt` | `boto3==1.43.94` (imported only when a model is configured) |
| `docs/finder_evaluation_set.json` (new) | 40 prompts (10 clear, 10 incomplete, 10 unsupported or misleading, 5 access or injection, 5 failure), with draft intended facts, acceptable entries, essential questions, forbidden readings and a repeated subset, for Mandeep and Harsh to refine |
| `scripts/run_finder_evaluation.py` (new) | Runs the set search-only, or with `--model` against the configured Bedrock model; failure scenarios are always simulated and must leave search unchanged. Search-only baseline: `docs/evidence/finder-evaluation-search-only-09929.json` |
| `docs/DEPLOYMENT.md` | Settings and [§ Finder description reading](DEPLOYMENT.md#finder-description-reading-bedrock): availability, pricing and quota checks, evaluation, Terraform, verification, switching off |

## Search-only baseline (author's run, draft set)

Clear cases with an acceptable entry in the first three: 10 of 10; incomplete cases where an essential fact is asked: 10 of 10;
unsupported cases with the acceptable entry in the first three: 10 of 10, with the expected label 9 of 9; failure fallbacks 5 of 5;
critical failures none. Caveats: the set was drafted by the author, three catalog corrections were made from its first run (before:
clear 9/10, incomplete 8/10, unsupported 9/10, one critical failure, U08) and one draft expectation was corrected to what the solution
guide offers (C02). This baseline is a regression guard, not the PE measure; the model columns are empty until a model is run.

## Acceptance criteria (handoff AF-01–AF-10) for this step

AF-01 search works with the model off (default) and after every failure; AF-02 a proposal is never applied and the start dialog still
requires the unestablished facts; AF-03 conflicts become questions and a late reading is discarded; AF-04 invented facets, values,
evidence and route identifiers are dropped and the model never sees route identifiers; AF-07 the endpoint requires sign-in (access
matrix) and accepts no scope parameter, private templates remain deferred; AF-08 sources still come from the catalog; AF-09 malformed
output, timeout, throttling, denial and the monthly cap fall back without retries; AF-10 the audit holds counts, not words, and the
selection reason records the model and prompt. AF-05 and AF-06 are unchanged from step 1.

## Not done

No call to a real model, so no measured extraction quality, latency or cost; the model is not chosen. Step 3 (PE trial in beta) needs
model access confirmed in the account, the owner's cost approval and the beta stand-up, which is tabled. The per-user limit counts by
account (the open local workspace counts as one user). The monthly cap can be exceeded by at most the calls in flight when it is
reached (concurrency × one call's tokens).
