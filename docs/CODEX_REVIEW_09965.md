# Independent closure review — 0.99.65

Reviewed 1 November 2026 against immutable increment `12e3e05c1d1668be4d3483c4248fb01df70b3a5c`, request `1d0af62`. **R-85 remains open (P2); hold deployment. R-86 remains closed.** Claude remains implementation owner. No shared implementation or AWS changes were made.

## R-85 — staged classification suppresses edits its owner does not report

The previous profile-text, Charpy, first-order-stress and library-default cases are repaired. The new classification still has a false-negative boundary: `editLedgerItems()` unconditionally skips `kind === 'staged'` (`web/app.js:188`), assuming the owner's state-based warning covers every edit. Several owner checks only cover a subset of their editable fields.

Independent browser reproductions on the release archive:

1. Save an assessment, open Basis & revisions, and type only `UNSAVED REVIEWER` into Reviewer name. Detect a different server version. The notice says **No unsaved work was found**. Reload and reopen that same record: Reviewer name is blank.
2. On a fresh saved assessment, choose only Accepted in the review Outcome selector, without submitting it. The notice gives the same assurance. Reload and reopen: the choice is gone. This is loss of an unsubmitted choice, not a change to any recorded engineering acceptance.
3. With a dirty draft, open the primary-profile builder and change only the x-column basis to Distance. The notice lists only the draft; the save-and-reload button omits the other-work-loss wording. This probe verifies the missing warning for the selection; the review probes above verify loss across reload.

The review snapshot includes name, role and outcome, so their handlers classify edits as staged. But `unsavedWork()` at `web/app.js:95–96` checks only notes and dispositions. Likewise STAGED.profile checks text, source or a result, not method or x_basis. Once classified as staged, none reaches the conservative fallback.

This remains the R-85 inventory/false-assurance contract, not a separate R-87. The first two probes involve no dirty assessment and no tab-wide inference, so adding more tab exceptions cannot fix them.

Repair direction: a staged classification must not by itself suppress the warning. Suppression requires evidence that the specific owner/edit is represented by a warning, has been saved/applied, or has reverted to its baseline. Compare complete editable state with explicit initial/saved baselines, or retain a fallback until that coverage is established. Review all fields in each owner together, rather than only adding reviewer_name: reviewer_role and review state also matter; issuance.conclusion is another statically identified omission in its current predicate, and profile.method/x_basis are editable choices. The issuance path was inspected statically, not independently reproduced in this review. Preserve the clean-form and after-save controls to avoid stale warnings.

## Review-request answers

1. **Classification:** the confirmed defect is not a debounce; synchronous handlers correctly change the owner's state, but the staged classification is treated as proof of warning coverage. I did not establish that all asynchronous handlers are covered. Also review batching carefully: settleEdits compares each queued pre-event snapshot with a shared final persisted snapshot, so attribution should not assume a change necessarily belongs to that control. This is an inspection concern, not a separately reproduced finding.
2. **Owner map:** finding an owner is insufficient. The map and its editable-state comparison must agree with the owner-specific notice predicate. Confirmed mismatches are review and profile. The prior helper forms now have owners and their reported cases pass. The default library comparison now passes both untouched and edited controls.
3. **Forgetting:** an independent mixed-edit control types DOM-only first-order stress, then changes a calculator-state radius. Both warnings remain. Applying the stress removes the staging warning and leaves the calculator warning. This confirms that tested handoff, not every render or delayed-handler sequence. Avoid treating `render()` alone as proof that all unrelated DOM controls or asynchronously committed state can be forgotten; validate the affected owner/control lifetime.

## Verification and evidence

All 21 supplied notice tests passed on an isolated archive: repair-09961 through repair-09965 plus stale-frontend-09959. The final independent suite contains three assertions of defective outcomes (review name, review outcome and profile coordinate choice) and one mixed-edit control. All four passed their assertions; the three defect probes are not release-acceptance tests. No application state is injected: UI actions and API version-header interception simulate the update; test records use disposable servers/databases.

Evidence: [codex-review-09965-20261101](evidence/codex-review-09965-20261101/), including exact probes, final logs, screenshots and hashes. Review notes/evidence are left uncommitted.

Free space was 3.7 GiB before and about 3.6 GiB after these focused tests. No frozen verification directories or owner files were deleted. This is not a full Python/PostgreSQL/browser rerun or deployment-kit certification. The independent 0.99.60 / EDR-H97 source/pairing review remains pending, as do the other five UI-audit gaps and PE items H91/H92/H94/H95. Live 0.99.56 is unchanged.
