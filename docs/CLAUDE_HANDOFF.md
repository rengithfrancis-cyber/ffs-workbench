# Historical Claude implementation task for the scenario study interface

**Completed historical assignment:** The original brief below records the delivered preview interface. It is not an active implementation assignment. The owner's standing strategy is now Codex implementation with Claude independent review, documented in [AGENTS.md](../AGENTS.md) and [CLAUDE.md](../CLAUDE.md). Preserve existing work; do not resume this split-work assignment.

Work in `/Users/Jackie/Documents/ASME software`. The owner has authorized Codex and Claude to share this folder. Implement the interface package below. Codex owns the backend and integration documentation; preserve those files. Do not change the numerical engine, relax applicability gates, or add table values.

Read `README.md`, `docs/NEXT_INCREMENT.md`, `docs/STUDY_API.md`, `web/app.js`, and the existing browser fixture before editing. The app is a FastAPI service with browser-native JavaScript; retain this stack and the current original visual design. The installed Playwright runner uses CommonJS because this desktop has Node 20.0.0.

Backend readiness: the study API and `docs/fixtures/study-preview-request.json` are implemented; 16 study tests and the full 121-test Python suite pass. Codex also revised report formatting after reviewing the baseline PDF. Preserve `backend/reports.py` and include the existing project/report browser case in the next full run so its new print output can be reviewed.

## Owned files

- `web/app.js`, `web/index.html`, `web/styles.css`.
- New `web/studies.mjs`: keep study state transformations, case construction and export helpers separate from the main application where practical.
- New `tests/test_study_options.mjs` and `tests/browser/studies.spec.cjs`; reuse `tests/browser/fixtures.cjs` unchanged.
- New `docs/CLAUDE_COMPLETION.md` for changed files, test commands/results, limitations, and any proposed contract changes.

Do not edit `backend/`, existing tests, `package.json`, `package-lock.json`, Playwright configuration, launcher scripts, other documentation, source publications, or `data/`. Codex will handle shared version/test-script updates at integration. No dependency installation is needed for this task. If a shared file needs a change, record the exact proposal in your completion note.

## Build the Studies view

1. Add a **Studies** workspace tab. Capture the current `requestPayload()` as an independent baseline input snapshot with an editable label. Maintain the study name and two to 25 cases separately from ordinary assessment state. All cases must share `example_id`; make a change of example explicit instead of mixing unrelated cases.
2. Offer explicit case values for one selected variable: pressure, temperature, or crack depth. Use the baseline's units and preserve every other field. Do not generate an unbounded sweep. A temperature change with supplied toughness does not imply a temperature-dependent material property; describe that accurately. Imported primary stresses do not automatically change with pressure.
3. Allow adding the current assessment inputs as a case, replacing a selected case from current inputs, renaming and removing cases. This is the path for entering different manual coefficients or ξ per trial: open a case in the normal editor, complete its existing manual-entry workflow, and explicitly replace that case. Keep the case ID stable on replacement. Opening a case must use existing unsaved-draft safeguards, detach saved-run identity, invalidate old results, and not alter the stored case until replacement is requested.
4. Send the full case list to `POST /api/studies/preview`. Display per-case `calculated`, `incomplete` or `blocked` state, units, relevant changed inputs, Lr, base/edge Kr, numerical envelope state, and missing-data/blocking messages. Use the engine-provided values. Display available Lr/X pairs for incomplete manual ξ cases. Do not calculate engineering quantities in JavaScript.
5. Show the summary exactly as described in `docs/STUDY_API.md`. Highest observed Lr/Kr are not a governing-case result. Retain the visible incomplete-applicability/acceptance status.
6. Mark results stale after any study input change, including labels. Disable result export while stale or calculating. Guard against a late API response replacing newer state. Switching tabs alone should retain the study. Captured study cases remain fixed when the ordinary assessment editor changes.
7. Export the current response as JSON including all request snapshots, complete results and fingerprints. Label the study preview as unsaved; do not imply it was archived in the database. Escape user labels and backend messages; handle HTTP 422 errors and empty/nonnumeric input without silently converting blanks to zero.
8. Make the case table horizontally scrollable at narrow widths while keeping controls reachable. Preserve the current nine browser workflows.

## Verification

Write useful JavaScript unit tests for independent case copies, explicit variable edits, preserved coefficient/ξ/review bindings, blank/nonfinite entries, and no accidental source-input mutation. Run:

```bash
node --test tests/test_property_options.mjs tests/test_study_options.mjs
node --input-type=module --check < web/app.js
node --check web/studies.mjs
bash scripts/verify-browser.sh --list
```

Add browser scenarios in your new spec for complete numerical cases, changed-pressure missing ξ, changed-depth stale coefficients, explicit case replacement, stale results/export, JSON provenance, and narrow layout. Use the temporary server/database fixture. A meaningful complete case can use the original example and a changed toughness/temperature case with unchanged interaction coordinates; do not invent table entries for changed geometry.

Run `bash scripts/verify-browser.sh` only where your execution environment permits normal Chromium and loopback servers. Record actual results and any environment limitation truthfully. Never bypass a tool/browser policy rejection. The owner's desktop run of the original nine tests already passed.

When finished, write `docs/CLAUDE_COMPLETION.md` and give the owner a concise summary. Codex will review the changes, perform integration checks and update shared release documentation. Do not claim a full code assessment or production release.
