# Saved studies implementation plan

Add explicit save/load for complete, incomplete and blocked study previews, optional project linkage, and persistence across browser/server restarts. A saved study is immutable. Editing an older study creates a separate working copy and a new saved record; it never overwrites earlier inputs, results or fingerprints.

## Ownership

| Package | Owner | Files |
|---|---|---|
| Save/load contract, service and API | Codex | `backend/saved_studies.py`, `backend/app.py`, `docs/SAVED_STUDY_API.md`, new saved-study fixtures |
| Storage and schema 3 migration | Codex | `backend/storage.py`, `tests/test_saved_studies.py`, necessary existing migration assertions |
| Save/load and editable-copy interface | Codex (integrating Claude's delivered package) | `web/app.js`, `web/studies.mjs`, `web/styles.css`, `web/index.html`, `tests/test_study_options.mjs`, `tests/browser/saved-studies.spec.cjs` |
| Integration and release evidence | Codex | Shared package/version metadata, README, verification records and final fixes |
| Independent review of completed changes | Claude, when requested | Read implementation and evidence; report findings and proposed fixes without editing implementation files |

The owner has adopted **Codex as the single implementation owner and Claude as an independent reviewer**, for this and future increments. [AGENTS.md](../AGENTS.md) is the standing agreement. The earlier [Claude implementation handoff](CLAUDE_SAVED_STUDIES_HANDOFF.md) is historical; preserve its delivered work and technical requirements. Codex owns remaining implementation, integration and fixes. The preview contract, numerical engine, coefficient providers and applicability gates remain unchanged.

## Save and load sequence

1. Preview the captured study using the existing endpoint.
2. Submit the full request, expected preview fingerprint, project/source association and a unique retry key. The server reproduces the preview and checks its fingerprint before saving. It does not accept client-calculated results.
3. Archive the exact verified response and metadata in a single SQLite transaction. Retries of the same command return the same saved record; reusing a retry key for changed content is a conflict.
4. List saved studies with pagination/project filtering. Opening a record loads its archived inputs/results without invoking the calculation engine.
5. Use **Create editable copy** before changing a saved study. Re-preview against the current engine before saving a new record linked to its source.

## Acceptance gates

- Existing assessment/project/revision payloads are unchanged by migration from the old schemas. Failed migrations roll back; unsupported newer schemas are not downgraded.
- Save verifies the displayed preview hash and retains complete per-case inputs, source/evidence records, missing-data errors, versions and fingerprints. A mismatch returns 409 and writes nothing.
- Save is atomic and idempotent under concurrent duplicate requests. Missing project/source IDs and invalid requests create no saved study.
- Reads, exports and server restarts do not recalculate archived studies. The API has no update/delete operation for saved records.
- The UI distinguishes unsaved preview, saved immutable record and editable copy; changes and late responses cannot mislabel unsaved work as saved.
- The original 16 browser scenarios continue passing; added scenarios cover persistence, project filters, editable copies, conflicts/retries and saved JSON export.

## Status

Contract frozen for the initial implementation. **Backend and frontend are integrated in application 0.7.0 development preview.** The API implements save, exact retry, load, project filtering and pagination. Schema 3 migration preserves existing payloads and rolls back on failure. Verification passes 137 Python tests and 32 JavaScript tests (Python result retained; latest correction changes only test setup).

Codex reviewed Claude's delivered frontend and fixed destination changes, uncertain saves, delayed opens and filter fallback. The initial 0.7.0 desktop run passed 25 of 27 tests and exposed a fixture-option parsing defect, now corrected with a regression through Playwright's actual loader. **The corrected project's official rerun passed all 27 tests with zero skipped/flaky/unexpected results; the 0.7.0 release browser check is closed.** Codex verified and archived the report and all 27 empty browser-error logs, and inspected the two previously failing scenarios' final screenshots. Details and evidence are in [SAVED_STUDIES_INTEGRATION_REVIEW.md](SAVED_STUDIES_INTEGRATION_REVIEW.md). No code or version metadata changed during closure. Codex's API checks used temporary databases, and browser verification ran in the permitted desktop session. Claude's role remains review and verification under the standing agreement.

Application/package/UI version is 0.7.0; storage schema becomes 3 when the updated server starts. Archive contract is 1.0.0; preview contract 0.1.0 and engine 0.4.0 are unchanged. No production/cloud deployment or engineering acceptance is included.
