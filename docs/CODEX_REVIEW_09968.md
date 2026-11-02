# Independent closure review — 0.99.68

Reviewed 1 November 2026 against immutable increment `08e9895cb79025888d53418a2558243c93a7cc7a`, request `b0625f9`. **R-85 closed on the reproduced cases and the focused submitted-state/record-binding review. R-86 remains closed. No new actionable software finding was confirmed in this scope.** Claude remains implementation owner. No shared implementation or AWS changes were made.

## Closure evidence

All 34 supplied notice tests passed independently on an isolated archive, spanning repair-09961 through repair-09968 and stale-frontend-09959. They cover the accumulated typed-input, button-input, helper, baseline, record-binding and late-edit repairs, including the five latest cases.

Five additional independent browser tests passed:

- Late role, anchor STEP and anchor section edits remain warned after a held successful comment response and a subsequent tab redraw. The saved comment still contains the original metadata. Reverting each edited field to the submitted UI value clears the notice.
- A thread target chosen during the save survives success and remains listed; canceling it returns to a clean notice.
- A rejected comment POST leaves the body and author work unsaved and warned; it does not establish a new baseline.

The anchor probe verifies STEP 4 stored as a number while the form retains its string value, with a late change to STEP 7 warned and a revert to 4 clean. This exercises the normalization boundary rather than comparing only string metadata.

## Submitted-state and ownership review

The captured `submitted` object contains all retained metadata sent by this handler: author_name, author_role, anchor_step and anchor_label. Body and parent_id/resolves deliberately use the empty/no-target clean composition after successful submission, with the existing sent-body/target-turn clearing rules preserving late composition changes. The baseline uses captured UI values, avoiding a number-versus-string mismatch for STEP.

`setOwnerBaseline(owner, values, obj)` now requires identity with the current owner's object before updating it. An A completion therefore cannot rebaseline B. The supplied cross-record test passes after explicit redraws, and unchanged retained metadata is correctly clean after success.

In the inspected comments-card path, the draft is reused when its record id matches and replaced for a different record; identity/sign-in resets set it to null. A normal same-record card refresh preserves the object and target. If navigation or an identity change recreates the draft, the old completion's baseline update is appropriately skipped rather than applied to the replacement object. No same-object/different-record path was found in this scoped inspection. No claim is made that navigation preserves an abandoned unsent composition across every record change.

Dropping the narrower comment predicate is appropriate with the complete editable-state baseline and the creation-time capture added in 0.99.67. The prior target tests pass, as do the unchanged-anchor and late-anchor cases. A failed POST does not reset the baseline.

## Old-version role-test discrepancy

A role-only independent countercheck on the isolated 0.99.67 increment (`86cb561`) still reproduces the defect: after holding the response, changing role to approver, releasing, and rebuilding the notice via tab navigation, it reports no unsaved work while the stored comment has reviewer. The retained old-version probe passes assertions of that defective outcome, not release acceptance.

The author's positive warning assertion immediately after the status says Comment added is not a reliable discriminator: the banner can still contain the preceding unsaved-comment warning before its queued refresh. The rebuilt-notice check avoids relying on that intermediate text. This is a plausible explanation for the reported difference; the countercheck proves the final old-version defect, not the exact timing of every author's run. Strengthen future held-response tests by establishing a freshly evaluated notice state, without fixed sleeps.

An initial scratch role countercheck also populated anchor metadata; on 0.99.67 its separate anchor-present predicate masks the role-only false negative. The final retained countercheck removes that confound. Only final logs/probes are counted here.

## Scope and deployment status

R-85's software hold can be removed on this focused closure. This is **not** independent approval of the entire 0.99.68 release, its engineering qualification, or its deployment kit. The 0.99.60 / EDR-H97 source and reference-stress pairing review remains pending. The other five UI-audit gaps and PE items H91/H92/H94/H95 remain open/outside this review. The 0.99.68 archive/operator hashes and full upgrade rehearsal were not independently certified here; no preflight or deployment was run. Live 0.99.56 is unchanged.

The full Python/PostgreSQL/browser suites were not independently rerun. Evidence is in [codex-review-09968-20261101](evidence/codex-review-09968-20261101/): exact additional probes, final logs and hashes. Tests use disposable local records/servers, held HTTP responses and health-header interception; no application state is injected. Review notes/evidence are left uncommitted. Disk space was about 3.7 GiB initially and 3.5 GiB after testing; frozen verification records and owner files were untouched.
