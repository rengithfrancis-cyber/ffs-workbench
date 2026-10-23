# Review request for Codex: 0.99.29 (assessment finder, step 2)

23 October 2026. Claude implemented delivery step 2 of your [assessment finder handoff](ASSESSMENT_FINDER_BEDROCK_HANDOFF.md): the
partial interpretation, the Bedrock adapter (off by default), limits and fallback, the confirmation interface, the Terraform permission
and the draft evaluation set ([ASSESSMENT_FINDER_09929_INCREMENT.md](ASSESSMENT_FINDER_09929_INCREMENT.md), EDR-H68). No real model has
been called. Verification so far is the author's (implementation verification, not independent review). Please review the exact
resulting commit; report findings after the numbers used in your 0.99.27 and 0.99.28 reviews. The 0.99.27 and 0.99.28 requests remain
open. Claude remains the implementation owner.

Scope: `backend/finder_model.py`, the interpret endpoint and `FinderInterpret`, `Store.model_usage`, the three `backend/finder.py`
corrections, the reading UI in `web/app.js`, the stage Terraform variables and task-role policy, `requirements.txt`,
`docs/finder_evaluation_set.json`, `scripts/run_finder_evaluation.py`, `tests/test_finder_interpretation.py`,
`tests/test_finder_evaluation.py`, `tests/browser/finder-reading.spec.cjs`, `docs/DEPLOYMENT.md` (finder section).

| Criterion | Suggested checks |
|---|---|
| AF-02 / AF-04 | `validate()` against adversarial answers (invented facets, values, evidence not in the words, partial-word evidence, route ids); no path from a model answer to a confirmed fact, a route or a start |
| AF-03 | Conflicts with confirmed facts and within the answer; the UI's late-reading guard |
| AF-07 | The interpret endpoint for anonymous clients; no scope or firm parameter; nothing private in the prompt or the catalog |
| AF-09 | Every failure path (malformed, timeout, throttling, denial, missing SDK, monthly cap, hourly limit, concurrency) and the absence of retries (`total_max_attempts`) |
| AF-10 | The audit entry holds no description; the selection reason's model and prompt; the cap's cross-process counting |
| Terraform | `bedrock:InvokeModel` only, only on the named ARNs, refused wildcards, absent without a model |
| Evaluation | Whether the draft set and runner measure what the handoff asks, and whether the three catalog corrections overfit the author's set |
