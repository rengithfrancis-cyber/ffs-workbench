# Independent closure review — 0.99.63

Reviewed 1 November 2026 against immutable increment `328f62412d98a3354a4ffca121ff6653a2b8605c`, request `32f8918`. **Hold deployment: R-85 remains open (P2), although its standalone-calculator preset case is repaired. R-86 remains closed.** Claude remains implementation owner. No shared implementation changes or AWS operations were made.

## R-85 — unapplied measured-flaw inputs are omitted when the assessment is dirty

The new form inventory fixes the reproduced circumferential preset loss warning. It does not inventory all work that the reload discards. `web/app.js:105` suppresses every touched workspace tab whenever a pending assessment or dirty draft exists, assuming its entries are covered by the assessment's save/preservation promise. That assumption is false for unapplied helpers.

Confirmed independent reproduction on the release archive:

1. Create a saved assessment and leave an unsaved Basis edit.
2. On Assessment, expand Derive a and c from measured dimensions. Enter measured length `12.345` and source `UNAPPLIED INSPECTION MEASUREMENTS`, without applying the helper.
3. Detect a differing server version. The notice contains exactly one unsaved item: draft edits, described as saved by Save the draft and reload. No item warns about the helper inputs.
4. Click Save the draft and reload. The PUT succeeds and the page reloads to Home. The saved draft contains neither the helper source nor the entered measured length.

The helper writes `state.characterizationDraft` (`web/app.js:438`, `:491`); the request serializes only `state.characterization`, which is assigned by Apply (`:503`). Multiple-flaw rows are also kept separately in `state.multipleFlaws` and are copied into the characterization only through the explicit use/apply path. These are not members of the 21-form map. The independent browser probe proves the characterization case, not every helper variant.

This is the existing R-85 inventory/false-preservation contract, not a new R-87. It is also distinct from R-86: these entries already exist before the save starts, so late-edit protection correctly does not prevent the reload.

Repair direction: distinguish persisted assessment fields from unapplied helper work. Track and name the latter, with its actual reload fate, even when a draft is dirty or a new assessment is pending. Do not suppress an entire tab merely because some fields on it will be saved. A conservative warning is preferable to claiming helper data is covered. Do not silently apply incomplete measured inputs just to persist them. Include dirty-draft and pending-assessment helper cases in regression coverage, plus the already-repaired calculator cases.

## Request answers

1. **Form coverage:** TOOL_FORMS matches all 21 TOOL_TABS. An independent UI sweep changes a numeric input in each and checks that its calculator is named both immediately and after navigating to another tab. The inspected growth history, rainflow results and block inputs reside in growthForm. However, measured-flaw characterization and multiple-flaw staging live outside those objects; the map is not a complete inventory of work on the page. The confirmed omission is above.
2. **Baseline timing:** the render microtask captures newly created forms before a subsequent user click. The original preset regression now passes. No preset-before-first-render path was confirmed in the inspected openTool and preset handlers. The map is explicit and must stay synchronized with new calculators; its current coverage is not a guarantee about future handlers.
3. **After saving a tool run:** keeping the baseline and warning is acceptable. The notice accurately distinguishes current calculator state from the immutable server record. Do not blindly reset the baseline on a save response: the response describes the captured request, while the live form may have changed during the save. A future refinement should compare with the exact saved request and retain warning coverage for unsubmitted staging inputs.

## Verification and scope

Twelve supplied notice tests passed on the isolated archive (0.99.59, .61, .62 and .63). The independent suite contains a UI check for each of the 21 calculator forms and one probe asserting the defective helper outcome. All 22 independent checks passed their assertions: 21 inventory checks and one reproduction of the defective outcome. Initial scratch setup used an incorrect relative path, and the first sweep was stopped to correct an exact Level 1 tab label; those attempts are not defect evidence.

Evidence is in [codex-review-09963-20261101](evidence/codex-review-09963-20261101/): exact probe, final logs, screenshot and hashes. Tests use disposable local servers and databases; API header interception simulates a newer deployment. No application state is injected by the probe.

This focused review does not certify the deployment archive or rerun the full Python/PostgreSQL/browser suites. The independent 0.99.60 / EDR-H97 source and pairing review remains pending, as do the five other UI-audit gaps and PE items H91/H92/H94/H95. Live 0.99.56 is unchanged. Review notes and evidence are left uncommitted.
