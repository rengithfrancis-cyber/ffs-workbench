# Independent closure review — 0.99.64

Reviewed 1 November 2026 against immutable increment `add995cbd7b6d6c236e81779320e14e51f66a108`, request `e27d341`. **R-85 remains open (P2); hold deployment. R-86 remains closed.** Claude remains implementation owner. No shared application/test changes or AWS operations were made.

## R-85: staged work outside the measured-flaw helper is still suppressed

The previous measured-flaw probe is repaired, including its pending-assessment variant. However, `unsavedWork()` still suppresses a touched workspace tab whenever a draft is dirty or an assessment is pending, unless the event carries the narrow helper flag (`web/app.js:106–109`). The flag recognizes only measured-flaw/characterization controls (`:160`), and `unappliedHelpers()` (`:453`) does not cover other staged objects.

Two independent browser probes confirm remaining omissions:

- **Primary-stress profile builder:** open the demethanizer-cd1-1 reproduction, create a saved draft, and leave an unsaved Basis edit. On Assessment, open Build primary profile, enter six through-wall points and source `UNAPPLIED FEA PROFILE`, but do not apply. Simulate a newer server. The notice lists only draft edits as saved by Save the draft and reload. Execute that action: the PUT succeeds, the page reloads, and the saved draft lacks the source. Reopen that draft and the builder: both points and source are empty. This proves actual loss without the required warning.
- **Charpy helper:** with a dirty draft, type `23.456` into Sub-size Charpy energy on Material & stress. The notice again contains only the dirty-draft item. The helper value is not inventoried. This probe verifies the warning omission; the profile probe above verifies the full reload-loss sequence.

The profile builder stores `state.profileBuilder` and writes to `state.primaryProfile` only on Apply (`web/app.js:3768–3786`). The Charpy and temperature helper stores `state.toughnessHelper` (`:3355–3373`); it is not the standalone Charpy calculator's mapped form. Neither staging object is in `requestPayload()` (`:171`). Searching only for names ending in Draft misses both.

This remains R-85's inventory/false-preservation contract, not a new R-87. These entries exist before saving starts, so R-86's late-edit guard is not responsible.

Repair direction: remove the blanket inference that a dirty draft covers every touched tab. Suppress a warning only when the particular state or control is demonstrably carried by the save. Use an explicit inventory of editable surfaces with persistence ownership, including state-held staging and DOM-only staging, plus a conservative fallback for unclassified edits. Cover at least profileBuilder and toughnessHelper, and inspect the first-order stress helper controls (`linearHelper`, `:3344`) which keep input in the DOM until Apply. That latter path was inspected statically, not independently reproduced in this review. Avoid another repair limited to the single demonstrated helper.

## Library warning observation

An independent untouched-form control opens the materials library without entering anything; the notice nevertheless says a reference-library entry is being entered. The JSON/regular-expression test at `web/app.js:463` leaves nested object keys and the default boolean behind, so it is not an actual comparison with empty defaults. Prefer explicit defaults or a baseline comparison. This conservative false positive is secondary to the confirmed loss-warning omissions, not a separate deployment blocker.

## Answers to the review request

1. **Staging completeness:** no. The confirmed omissions are primary-profile staging and Charpy helper input. Load-case handlers were inspected: their entered values are represented by loadCasesPayload, with malformed polynomial data retained for validation rather than silently discarded. Open template/study-data dialogs are listed by the dialog inventory. These observations do not establish a complete inventory of all UI controls.
2. **Assessment-tab controls not carried by save:** yes, the primary-profile points/source before Apply. DOM-only first-order polynomial helper controls also warrant explicit ownership rather than tab-wide suppression. On Material & stress, the Charpy helper is a second confirmed omission.
3. **Should save-and-reload refuse:** an accurate, visible item-specific warning is consistent with the existing accepted contract; I do not require silently applying staging or making every helper block reload. The button saves only the draft. If it still discards other listed work, wording such as “Save draft and reload; other listed work will be lost” would make the consequence clearer. A refusal is a product choice, not a substitute for a correct inventory. The current hold is for missing warnings, not for allowing a knowingly warned reload.

## Verification and limits

All 16 supplied notice tests passed on the isolated archive: repair-09961, repair-09962, repair-09963, repair-09964 and stale-frontend-09959. All three independent probes passed assertions of the defective outcomes above. The first profile attempt used a home-card selector unavailable in that Home view and was interrupted after the reload; the final probe uses the saved-draft sidebar and proves the empty reopened helper. That interrupted attempt is not counted as a passing test.

Evidence: [codex-review-09964-20261101](evidence/codex-review-09964-20261101/), with exact probes, final logs, screenshots and hashes. Disposable local servers/databases were used. API version-header interception simulates the update; the probes do not inject application state. Review notes and evidence are left uncommitted.

This focused review does not certify the deployment kit or rerun the full Python/PostgreSQL/browser suites. The 0.99.60 / EDR-H97 source and pairing review remains pending. The other five UI-audit gaps and PE items H91/H92/H94/H95 remain open/outside this closure. Live 0.99.56 is unchanged.
