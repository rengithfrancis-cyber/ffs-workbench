# Historical Claude implementation task for saving and reopening studies

**Superseded assignment:** The owner now requires Codex to own all implementation and Claude to independently review completed changes, as recorded in [AGENTS.md](../AGENTS.md) and [CLAUDE.md](../CLAUDE.md). Do not start or resume implementation from this document. Claude's delivered work and [completion note](CLAUDE_SAVED_STUDIES_COMPLETION.md) are preserved; Codex owns remaining integration and fixes. The original brief below is retained as historical requirements and verification context.

Implement the saved-study frontend package in `/Users/Jackie/Documents/ASME software`. Read `docs/SAVED_STUDIES_PLAN.md`, `docs/SAVED_STUDY_API.md`, `docs/INTEGRATION_REVIEW.md`, and the existing Studies code first. Codex has completed storage, migration and the API, with 137 Python tests passing. The contract is frozen; the numerical engine and preview endpoint do not change. Use the actual API and the new `docs/fixtures/saved-study-*.json` examples for integration.

## File ownership

You own `web/app.js`, `web/studies.mjs`, `web/styles.css`, `web/index.html`, `tests/test_study_options.mjs`, new `tests/browser/saved-studies.spec.cjs`, and new `docs/CLAUDE_SAVED_STUDIES_COMPLETION.md`.

Do not edit backend files, existing browser specs/fixtures, launchers/configuration, package/lock/version metadata, source documents, other docs or `data/`. Do not replace prior work or revert Codex's integration fixes. Record any proposed shared-file changes in your completion note. Keep the current browser-native JS stack and CommonJS browser tests; no dependency installation is required.

## Interface tasks

1. Add **Save study** for a current nonstale preview, with an existing-project selector and a **Standalone** option. Do not require a project. Use `POST /api/studies` exactly as documented, supplying `preview.request`, its hash and a UUID retry key. Retain the same key/body for a failed network retry; changing the body requires a new key. Do not submit client-computed results.
2. Add a **Saved studies** list inside Studies, available even before starting a new study. Load it on entering the view and after saving. Show name, saved time, project/standalone, case counts, numerical completeness and engine version. Support All projects / a selected project and next/previous pagination using total/limit/offset. Do not change the current assessment or active study merely by changing the list filter.
3. **Open** must call GET and display the archived preview without POSTing to preview or calculate. Keep a visible **Saved immutable study** label, source ID when present, and project/date/version metadata. Hide or disable case mutation controls and preview/save actions in the saved view. Handle the original unsaved-preview note according to the API contract; the exported snapshot must stay exact.
4. Add **Create editable copy**. Deep-copy the archived request, restore `baselineId` from the actual first case ID, retain project/source association, clear the saved identity and old result, and require a new preview. All existing case editing/manual-data recovery stays available in this working copy. Saving produces a new record; the source remains unchanged.
5. Add **Export saved study JSON** using the wrapper in the contract. Keep unsaved-preview export separate and unchanged. No import is required yet.
6. Keep unsaved study work when a save/load fails; handle 404, 409 and 422 with clear messages. A 409 should instruct the user to re-preview or explain conflicting retry reuse. Do not mark anything saved until the API succeeds. Protect replacement of an unsaved working study with a confirmation using the existing app patterns; tab changes and list filters should not discard work.
7. Guard asynchronous save/open/filter operations so stale responses cannot overwrite newer state. Disable duplicate save actions while one is in flight. A late successful save can refresh the list but cannot claim newer inputs are saved. Discarding/opening a different study must invalidate pending view updates.
8. Update persistence wording accurately: unsaved work is lost on reload; explicitly saved records can be reopened from the list. Saved study state must not set the assessment's snapshot/report identity. Reuse the current layout and make the new list/controls work at 390/1024/1440 pixels.

## Tests

Extend the existing JavaScript study tests for immutable restoration/editable copies, preserved baseline IDs, saved export and retry-key handling. Add browser tests in your new spec using the unchanged temporary-server fixture. Cover:

- Save a preview, reload and reopen identical results without calculation requests on load.
- Standalone and project-linked records, project filtering and pagination (API-seeded fixtures are fine for enough rows).
- Source record unchanged after editing/saving a copy; new ID and source link are correct.
- Save incomplete/blocked cases without turning them into acceptance or dropping their messages.
- Missing ID/stale hash/network retry behavior, including preserving work and preventing a late response from relabelling new inputs as saved.
- Saved JSON matches the GET response, with exact snapshots and hashes.
- A real server restart using `appServer.restart()`; saved studies remain available.
- Responsive controls and no page overflow. Preserve all existing 16 browser workflows.

Use the existing 0.6.0 checks as regression coverage. `npm run test:unit` already includes `tests/test_study_options.mjs`. Run syntax checks and list tests with `--reporter=list` to avoid erasing earlier reports. Execute Chromium only where normal browser/loopback operation is permitted; do not bypass environment restrictions.

Backend status is tracked in `docs/SAVED_STUDIES_PLAN.md` and is ready for your integration. Use temporary databases for verification; set `FFS_DB_PATH` to a temporary bootstrap path when running Python tests because importing `backend.app` creates its default app. The browser fixture already isolates its database. Record changed files, exact commands/results, observations and remaining gaps in `docs/CLAUDE_SAVED_STUDIES_COMPLETION.md`. Codex will review/integrate the package and update the shared release version.
