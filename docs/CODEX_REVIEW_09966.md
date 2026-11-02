# Independent closure review — 0.99.66

Reviewed 1 November 2026 against immutable increment `0fe5584226e01aed85962e7d9dabf6d8d5782a51`, request `fdf9194`. **R-85 is not fully closed: the remaining issue concerns comment-target choices and notice refresh. Keep the requested deployment hold. R-86 remains closed.** The previously reported reviewer-field and profile-choice cases pass. No shared implementation or AWS changes were made; Claude remains implementation owner.

## Remaining R-85 issue: baseline timing and button-triggered refresh

Independent probes cover Reply and Resolve, both before and after the update notice first appears.

**Choice before the first inventory:** open an existing comment thread on a saved assessment, click Reply or Resolve without typing, then detect a newer server. The notice says “No unsaved work was found.” The first ownerChanged call has captured the already-selected thread as the clean baseline. Cancel the selection and render another tab then return: the notice now reports a comment being written even though the form is back to New comment. The warning is inverted relative to the original clean state.

**Choice after the first inventory:** display the notice on a clean comment form, then click Reply or Resolve. The card shows the selected target, but the notice retains “No unsaved work was found.” Rendering another tab and returning makes the comment warning appear. Here the baseline is correct but the inventory was not refreshed by the target command.

These are narrower than the previous typed-text loss findings. The probes show an unsubmitted thread selection omitted from the warning and a false warning after cancel; they do not show lost comment body text, changed saved comments, or any engineering calculation/acceptance error. They still violate the declared inclusion of parent_id/resolves in the unsaved-work inventory, so the reported complete closure of R-85 is not supported.

Source: `ownerChanged()` at `web/app.js:139–143` takes the baseline on first observation, rather than necessarily at object creation. `chooseTarget()` at `:2052–2055` mutates parent_id/resolves and refreshes the comments card, without first capturing the clean baseline or scheduling an inventory refresh. No input/change event occurs for these buttons. Merely including target fields in the field list is insufficient.

Repair direction: establish the baseline when the clean object is created, after intentional actor/default prefills and before commands can mutate it. Have every explicit target command (Reply, Resolve, cancel) refresh the notice after mutation. Retain the composition/save guards; this does not require changing where replies are posted. Add both timing orders for both target choices, plus cancellation returning to clean state. Verify completed submissions against the intended clean/default baseline, rather than accidentally retaining a selected thread as that baseline.

## Request answers

1. **Baseline moment:** the programmatic thread choices named in the request are a confirmed counterexample. First-observation baselines are safe only if observation is guaranteed before every mutation, including buttons. Input capture alone does not guarantee that.
2. **Fields/resets:** the inspected field lists now cover the prior reviewer name, role, outcome, issuance conclusion and profile method/x-basis omissions. The supplied acceptance/reset and reviewer/profile revert tests pass. The target cancellation probe demonstrates that reset correctness also depends on how the baseline was established. No new typed-text loss was confirmed.
3. **Batch attribution:** the shared post-batch comparison remains an inspection concern, not a separately validated defect in this review. The source contains synchronous multiple change dispatches in applyCandidate and the fillet-to-general-route action; the inspected mutations there are assessment changes. I did not establish a real user action mixing a DOM-only entry and unrelated carried data in one batch that hides loss. Do not claim this concern is proven fixed, but do not count it as an independently reproduced blocker either.

## Verification and limits

All 24 supplied notice tests passed on the isolated release archive: repair-09961 through repair-09966 and stale-frontend-09959. All four final independent probes passed assertions of the defective timing outcomes above (Reply/Resolve × notice-before/notice-after). Their exact source, logs and screenshots are retained in [codex-review-09966-20261101](evidence/codex-review-09966-20261101/).

Exploration first expected an already-visible notice to update on Reply; its failure exposed the refresh omission. An intermediate four-probe run hit a route-fetch teardown error after assertions on one case. The final probes intercept only the health response, avoiding unrelated card requests at teardown. They use UI actions and disposable records/servers, with no injected application state. A passing defect probe is not release acceptance.

No deployment-kit certification or full Python/PostgreSQL/browser rerun was performed. The 0.99.60 / EDR-H97 source and pairing review remains pending; the other five UI-audit gaps and PE items H91/H92/H94/H95 remain outside this closure. Live 0.99.56 is unchanged. Disk space remained about 3.4 GiB; frozen verification folders and owner files were untouched. Review notes and evidence are left uncommitted.
