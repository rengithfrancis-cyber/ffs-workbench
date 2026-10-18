# Claude completion note — saved studies frontend

Package: [CLAUDE_SAVED_STUDIES_HANDOFF.md](CLAUDE_SAVED_STUDIES_HANDOFF.md), against archive contract `1.0.0` in [SAVED_STUDY_API.md](SAVED_STUDY_API.md). Preview contract `0.1.0` and engine `0.4.0` are unchanged. Completed 14 October 2026 (local time). Ready for Codex review and integration.

Codex's 0.6.0 integration edits in my files were kept: stricter blank-input validation, persistence wording and the version label. Everything below builds on them.

## Changed files

| File | Change |
|---|---|
| `web/studies.mjs` | Added `saveCommand`, `retryKey`, `editableCopy`, `savedStudyExport`, `isOriginalPreviewNote`, `pageText`, `saveErrorMessage` and `SAVED_PAGE_SIZE` (10). Existing exports are unchanged. |
| `web/app.js` | Save panel, Saved studies list (filter and paging), immutable saved view, editable copy, saved export, and generation guards for save, open and list. Small edits to existing study functions: summary/table take a saved flag and baseline ID, wording, control sync, and list load on entering the tab. |
| `web/styles.css` | Appended a `/* Saved studies */` block. |
| `tests/test_study_options.mjs` | 5 new tests (22 JS unit tests in total with the property tests). |
| `tests/browser/saved-studies.spec.cjs` (new) | 8 Chromium scenarios. |
| `web/index.html` | Unchanged (Studies tab already present). |

Not edited: `backend/`, existing browser specs and `fixtures.cjs`, scripts and config, package and lock files, other docs, `data/`.

## Behaviour

- **Save study** appears only with a current, nonstale preview. It has a **Store in** selector: Standalone (the default) or an existing project. It sends `POST /api/studies` with `study: preview.request` and `expected_study_hash: preview.study_hash`. It also sends `project_id`, `source_study_id` and an `idempotency_key` from `crypto.randomUUID()`. No results or metadata are sent.
- **Retry key**: the key and command are kept as pending until success. The key is reused only when the new command is deep-equal to the pending one. Any change to the study, hash, project or source gets a new key. The button is disabled while a save is in flight and once the current preview is saved.
- **Saved status**: a working study counts as saved only while `studySavedAs.generation === studyGeneration` and the displayed preview hash matches. If a save finishes after the inputs changed, it refreshes the list but does not mark the newer inputs as saved. The status line then says an earlier version was saved and the current inputs are not.
- **Saved studies list**: shown on the start screen, in the working study and in the saved view. It loads on entering the tab and after each save. Each row shows name, local save time, project or Standalone, calculated/incomplete/blocked counts, numerically complete, engine version and a "copy of …" source marker. Filter options are All projects or one project; pages hold 10 rows with Previous/Next driven by `total`/`limit`/`offset`. Filter and page changes touch only the list. Responses are guarded by `savedListGeneration`. An unknown project (404) resets the filter to All and says so.
- **Open** only issues `GET /api/studies/{id}`. It never posts to preview, calculate or applicability; the browser test checks this. The view shows a **SAVED IMMUTABLE STUDY** label with record ID, local and UTC save time, project or Standalone, a clickable source study ID, record/study/engine versions and the baseline case. No case-edit, preview or save controls are rendered. The archived limitation saying the preview is "not saved to the workspace" is shown as **Original preview note (before archiving)**. The stored and exported JSON is not modified. A working study whose current preview is saved gets the same label. Opening a saved study never sets the assessment snapshot/report identity.
- **Create editable copy** deep-copies `preview.request` and sets `baselineId` from the first archived case's ID. It keeps `project_id` and sets `sourceStudyId` to the opened record's ID. It clears the saved identity, results, pending save and errors, then requires a new preview. All case editing and manual-data recovery work as before. If unsaved working work exists, `window.confirm` (the existing discard pattern) is shown; cancelling keeps both the work and the saved view. Saving the copy creates a new linked record, and the source record is unchanged.
- **Export saved study JSON** downloads `{format: "ffs-saved-study", saved_to_workspace: true, exported_at, record: <exact GET response>}`. The unsaved preview export is unchanged.
- **Errors**: the working study is never cleared on failure.
  - 409: the server message plus "Run the preview again, then save. Your study inputs are unchanged."
  - 404: "Choose another project or Standalone."
  - 422: the locations name the case label; `body.study.cases.N` is mapped like the preview locations.
  - Network failure: nothing saved, and the retry reuses the same key.
  - Open 404: "not found; current work unchanged."
- **Wording**: "Working studies are kept while you switch tabs. Reloading this page discards unsaved work. Save a current preview to keep it in the workspace; saved studies can be reopened from the list below." The working-study chip shows `UNSAVED WORKING STUDY`, `EDITABLE COPY · UNSAVED` or `SAVED · <id>`.

## Verification (owner's desktop session, Node 20.0.0, Chromium 1194; temporary databases only)

| Command | Result |
|---|---|
| `npm run test:unit` | 22 pass, 0 fail |
| `node --input-type=module --check < web/app.js` · `node --check web/studies.mjs` | pass |
| `FFS_DB_PATH=<temp>/bootstrap.sqlite python3 -m unittest discover -s tests` | 137 tests OK (regression only; backend untouched) |
| `bash scripts/verify-browser.sh --list --reporter=list` | 24 tests in 3 files |
| `bash scripts/verify-browser.sh` (default reporters) | **24 passed**, 0 skipped, 0 unexpected, 0 flaky; start 2026-10-15T06:45:43.726Z. This covers the 9 original workflows, the 7 study workflows and the 8 new saved-study scenarios. Evidence: `test-results/results.json`, `playwright-report/`. |

This run replaced the previous `test-results/` and `playwright-report/`. Before running, I copied them to my session scratchpad. Codex's archived evidence in `docs/evidence/` is untouched. Iteration runs used `--reporter=list`.

Saved-study browser scenarios:

1. Save a preview of Example 9.5 with indexed KIC at 40/60 °F (standalone). The record's preview equals the displayed preview, and the save button is disabled. After a reload, opening the record shows identical statuses and Kr values with **zero** POSTs to calculate, preview or applicability. No mutation controls appear, the assessment report link is hidden, and GET equals the save response.
2. 7 Plant A and 5 standalone records are seeded through the API. The list shows `1–10 of 12` → Next `11–12 of 12` → Previous. Filtering to Plant A shows `1–7 of 7`, every row in Plant A. The working study (2 cases) and assessment title are unchanged. Saving into Plant A gives `1–8 of 8`; All gives `1–10 of 13`.
3. Open the fixture 1/1/1 record: incomplete shows missing ξ with Lr/X, blocked shows the geometry message, the envelope is incomplete, project shown. Create an editable copy: the chip, source ID and baseline chip appear, results are empty and a fresh preview is required. Rename, add a temperature case, preview, save. The new record has a new ID, the source ID and the same project, statuses `calculated/incomplete/blocked/calculated` with messages kept. The source GET is unchanged. The source link opens the original. Back to the working study keeps the edit.
4. Confirmation: cancelling **Create editable copy** keeps the 3-case working study. Accepting replaces it with the copy.
5. Failures:
   - A direct API save to a missing project returns 404 and creates nothing.
   - UI save with the hash rewritten → real server 409, with the re-preview message.
   - UI save with the project rewritten → real server 404, with the project message.
   - Aborted request → network message; work and the unsaved chip are kept.
   - Retry → 201. All 4 attempts used **one** key. Replaying that key with the same body returns 200 and the identical record; total stays 1.
   - Late save: the response is held, a label is edited during the save, then released → 201. The working study stays `UNSAVED WORKING STUDY`, the status says the current inputs are not saved, the list refreshes to 2, and a new preview can be saved.
6. Saved JSON export: format, `saved_to_workspace: true`, valid `exported_at`. The record equals GET, with the same study hash and per-case input hashes. A label with HTML is shown escaped.
7. `appServer.restart()`: the record stays in the list, opens, and GET equals the original save response.
8. 1440/1024/390 px for the working study with the save panel and list, then the saved view: controls are visible, the page has no horizontal overflow, and the row's Open button is reachable at 390 px.

Visual check: I captured desktop and 390 px screenshots of the saved working study, list and saved view. That review led to two fixes. The original-preview-note label now also applies to a saved working study, and the project selector width is capped.

### Test-harness note

`fixtures.cjs` is unchanged. Its `browserErrors` auto-fixture only tolerates 422 console messages. Chrome logs the deliberate 404/409 responses and the aborted request as console errors. `saved-studies.spec.cjs` therefore extends `browserErrors` locally with the same checks, plus one narrow exception: console messages located at `/api/studies` that mention status 404/409 or `ERR_FAILED`. Page errors, 5xx responses and all other console errors still fail. If Codex prefers, this exception can move into the shared fixture (proposal 2).

## Observations

- Successive study states share case `calculation` objects. Rename and replace copy each case object, not its calculation. This is safe because no code mutates a stored calculation in place, but a unit test written to mutate one exposed it. `editableCopy` and `saveCommand` deep-copy.
- The list shows the `project_name` recorded when the study was saved. If a project is renamed later, the list still shows the old name. That follows the contract.

## Remaining gaps

- No JSON import (out of scope).
- Saved studies have no report or print view, and there is no delete (by contract).
- A saved study can't be opened directly into the assessment editor; use **Create editable copy** → **Open in editor** on a case.

## Proposals for Codex (shared files, not changed)

1. README, `docs/BROWSER_VERIFICATION.md` and `docs/NEXT_INCREMENT.md`: describe the saved-study UI and the 8 new scenarios, and record the 24-test run. Version bump at your discretion.
2. Optional: add the narrow `/api/studies` 404/409/`ERR_FAILED` console exception to `tests/browser/fixtures.cjs`, then drop the local override.
3. Optional contract addition: a `GET /api/studies?standalone=true` filter. The UI currently offers All projects or a single project only, as the contract specifies.
