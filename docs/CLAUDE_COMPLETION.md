# Claude completion note — scenario study interface

Package: Study interface from [CLAUDE_HANDOFF.md](CLAUDE_HANDOFF.md) (including its 23:00 revision), built against study contract `0.1.0` in [STUDY_API.md](STUDY_API.md). I checked the revised handoff and contract against the implementation. The contract is unchanged; the revision's added items are handled under **Revised-handoff items** below. Completed 14 October 2026 (local time). It adds no backend, engine, table data or applicability changes. Ready for Codex review and integration.

## Changed files

| File | Change |
|---|---|
| `web/studies.mjs` (new) | Pure study state helpers: baseline capture, strict value parsing, single-variable case generation, add/replace/rename/remove, validation, request building, changed-input listing, per-case result pass-through, export wrapper, 422 location → case label mapping. No engineering calculations. |
| `web/app.js` | Studies tab: view, bindings, preview request with generation guard, open-case-in-editor, export. Small integration edits: import, state fields, render map, `syncControls` → `syncStudyControls`, header text for an opened study case, `state.studyCase` reset when an example, draft or saved run is opened. Existing workflows are otherwise unchanged. |
| `web/index.html` | One added **Studies** tab button after Compare runs. |
| `web/styles.css` | Appended a `/* Scenario studies */` block. Existing rules are untouched. |
| `tests/test_study_options.mjs` (new) | 13 Node unit tests, including one against Codex's `docs/fixtures/study-preview-response.json`. |
| `tests/browser/studies.spec.cjs` (new) | 7 Chromium scenarios using the unchanged `fixtures.cjs`. |

No changes to `backend/`, existing tests, `package*.json`, Playwright config, scripts, other docs, sources or `data/`.

## Behaviour

- **Start study from current inputs** captures `requestPayload()` as the baseline case (`id: baseline`, editable label). The study name and 2–25 cases are held separately from assessment state. They persist across tab switches for the browser session and are never written to the database.
- **Add cases for one variable**: pressure, temperature or crack depth. Values are an explicit list in baseline units. Each value copies the baseline with only that input changed. Coefficients, ξ bindings, material/profile choices and reviews are copied unchanged, never rebound. The total count is capped at 25. The note under the input changes with the variable. Temperature with supplied toughness states that Kmat does not change. With an indexed curve, it states that Kmat is recalculated from the supplied Tref. Polynomial cases state that imported primary stresses do not follow pressure. Depth states that coefficients stay bound to their recorded geometry.
- **Add current inputs as case** / **Replace with current inputs** (keeps case ID and label) / rename / remove (the baseline cannot be removed). A case from another example is refused with an explicit "start a new study" message. A warning appears when the editor shows a different example.
- **Open in editor** uses `mayLeave()`. It detaches the draft and saved-run identity, clears results and loads a copy of the case. The header shows "Study case editor · label". The stored case changes only when **Replace** is clicked.
- **Run study preview** sends the full case list to `POST /api/studies/preview`. The UI checks first and keeps preview disabled while it lists problems: blank labels or name, fewer than 2 cases, or blank/nonfinite inputs in a case. Inactive scalars, such as toughness under an indexed curve, are not required. Blanks are never converted to zero.
- **Results**: per case it shows status, units, changed inputs, Lr, base/edge Kr, envelope status, engine missing/blocking messages, the Lr/X pairs for incomplete manual-ξ cases, applicability status and the input fingerprint prefix. All values come from the response. The summary shows the counts, `numerical_complete` and the envelope status as worded in the contract. The highest observed Lr and Kr are shown separately, with the "not a governing case / acceptance / safe limit" wording. The limitations list, disposition and study fingerprint are also shown.
- **Staleness**: any study edit, including the name or labels, clears results, shows the stale state and disables export. A response that arrives after an edit is ignored through `studyGeneration`. Export is disabled while a preview is calculating.
- **Export** downloads `{format: "ffs-study-preview", saved_to_workspace: false, persistence_note, exported_at, preview: <exact response>}`. The preview object is unmodified, so `study_hash` stays verifiable.
- HTTP 422 details are mapped to the case label, e.g. `“Crack depth, a -0.1 in” · calculation.inputs.depth: Input should be greater than 0`. All user labels and backend messages are escaped. The browser test checks this with an `<img onerror>` label.
- The case and result tables sit in `.scroll-table` and scroll horizontally at narrow widths. Setup cards stack below 1120 px.

## Verification (run on the owner's desktop session, Node 20.0.0, Chromium 1194)

| Command | Result |
|---|---|
| `node --test tests/test_property_options.mjs tests/test_study_options.mjs` | 17 pass, 0 fail |
| `node --input-type=module --check < web/app.js` · `node --check web/studies.mjs` | pass |
| `bash scripts/verify-browser.sh --list` | 16 tests in 2 files |
| `bash scripts/verify-browser.sh` | **16 passed**, 0 skipped, 0 flaky (start 2026-10-15T06:06:02Z). Includes the original 9 workflows. Evidence: `test-results/results.json`, `playwright-report/`. |
| `python3 -m unittest discover -s tests` | 121 tests OK (regression check only; backend untouched) |

The browser runs replaced the previous `test-results/` and `playwright-report/` contents. Codex's 9-test evidence remains in `docs/evidence/browser-20261015.json`.

Browser scenarios:

1. Example 9.5 with source property methods, temperature 40/60 °F. All 3 cases are calculated and within the envelope. Each case result equals a standalone `/api/calculate` response exactly.
2. Pressure 280 is incomplete with the missing-ξ message and the Lr/X lookup coordinates. Depth 0.21 is blocked (geometry differs). The summary is incomplete. Invalid values (`''`, `abc`, `280, , x`) are refused. A schema-invalid depth gives a 422 naming the case, with no partial results. A blank editor pressure is captured as blank and blocks preview.
3. Manual coefficients bound at baseline geometry: the depth case is blocked with the binding message.
4. Open the pressure case in the editor and edit it there. The study keeps the old case until **Replace**. After replacement the ID is unchanged, the case is calculated and the rename is reflected.
5. A name edit clears results and disables export. A label edit during a delayed response leaves the results stale and ignores the late response.
6. Export JSON: format, `saved_to_workspace: false`, the preview equals the response, hashes are present, `disposition: not_evaluated`, no saved runs are created, and the escaped label does not execute.
7. 1440/1024/390 px: no page overflow, Run and preview are visible, the case table scrolls, and a remove action is reachable.

Test data uses only published example values and Example 9.5's source property methods. No ξ or coefficient values were invented for changed loading or geometry.

## Revised-handoff items

- **`backend/reports.py` preserved.** Not edited. It was modified at 05:58 UTC; the full browser run started at 06:06 UTC, so it exercised Codex's revised report code.
- **Project/report print review.** The full run included `project revisions, immutable runs, reports, JSON export and comparison` (passed). I rendered its `calculation-report.pdf` (10 A4 pages) with Codex's `.work/verification/render-report.swift` into my scratchpad and inspected the pages:
  - No numerical value is split across lines. This includes the 64-character fingerprint, 9-digit trace values, the interaction table (X, ξ, Φ, Kr) and the G0–G4 table.
  - The interaction table breaks across pages 8–9 with its header repeated. The partial-calculation banner, limitations and immutable-run footer are present.
  - Observation for Codex: the "Resolved toughness method" table on page 5 prints `Reference temperature  51` without a unit (°F). I did not change it because the file is outside my ownership.
- **Backend example response.** The new unit test runs my result handling on the real fixture response. It confirms that values pass through unchanged, that the Lr/X lookup pairs match the engine's points, that blocked messages are used verbatim, and that results pair with `request.cases` by index.

## Limitations

- Studies live only in browser memory. A reload discards them; JSON export is the only record, and there is no import yet. Saved studies are the next contract.
- Variable generation covers pressure, temperature and depth. Other changes use **Add current inputs**.
- Changed-input listing compares numbers only within the same unit system. For non-scalar sections it reports "differ" without detail.
- **Discard study** uses `window.confirm`. It is not covered by the browser tests, because Playwright dismisses dialogs by default.
- Only the numerical envelope is described; no FFS disposition is shown.

## Proposals for Codex (shared files, not changed)

1. `package.json` `test:unit`: add `tests/test_study_options.mjs`.
2. `README.md` and `docs/BROWSER_VERIFICATION.md`: add the Studies tab and the 7 new scenarios. Version bump at your discretion. The UI notice still shows `v0.5`; I left it alone for integration.
3. Contract: optionally return `example_id` in each case result, or the request baseline ID, so clients don't depend on case order. The UI currently pairs `cases[i]` with `request.cases[i]` as the contract specifies, which is fine.
