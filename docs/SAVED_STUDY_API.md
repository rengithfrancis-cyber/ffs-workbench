# Saved study API contract

Archive contract `1.0.0`. Existing `POST /api/studies/preview` and its `0.1.0` response are unchanged. A saved record contains the exact verified preview snapshot plus immutable metadata. Engine and applicability behavior are unchanged.

## Example fixtures

The backend is implemented. [saved-study-request.json](fixtures/saved-study-request.json) is an executable standalone save command. Its [saved-record response](fixtures/saved-study-response.json) and [list response](fixtures/saved-study-list-response.json) were generated through the actual API against a disposable database. They retain the prior three-case preview unchanged: one calculated, one incomplete and one blocked case. The example record ID and timestamp belong only to that discarded fixture database; a new save generates its own metadata. Generate new retry keys for real user save attempts.

## Save a preview

`POST /api/studies`

```json
{
  "study": {"name": "Operating cases", "cases": ["FULL StudyCase OBJECTS"]},
  "expected_study_hash": "64 lowercase hex characters from the current preview",
  "project_id": null,
  "source_study_id": null,
  "idempotency_key": "7109b36f-f49c-49bc-8061-427963f1cba7"
}
```

The placeholder strings above represent real objects/values. `study` is exactly the `StudyRequest` sent to preview: a name and 2–25 full cases. `project_id` is an existing project ID or null for standalone storage. `source_study_id` is the existing saved study from which an editable copy originated, or null for a new study. An explicit copy may be saved into another project; its source link remains provenance. IDs are nonempty strings of at most 100 characters when supplied.

`idempotency_key` is a UUID, normally `crypto.randomUUID()`. Generate it once for a save attempt and reuse it only for retries with the same body. A changed study, expected hash, project or source requires a new key. The server stores a digest of the normalized save command. It returns the original record for an identical retry, including after restart; conflicting reuse returns 409.

The server calculates the submitted study using the current engine, compares its `study_hash` with `expected_study_hash`, then archives it. The API accepts no `preview`, `result`, `created_at`, `engine_version` or client-provided record ID. A stale/different preview hash returns 409; the client should retain its inputs and request a fresh preview. Saved incomplete/blocked cases remain incomplete/blocked and do not imply acceptance.

- **201:** newly archived record.
- **200:** identical retry, exact same saved record. No recalculation for an already completed retry.
- **404:** project or source study does not exist.
- **409:** stale preview hash or conflicting idempotency-key reuse; no new record.
- **422:** invalid request/schema, including invalid UUID/hash, unknown fields and invalid nested study inputs.

## Saved record

Save and `GET /api/studies/{id}` return:

```json
{
  "record_version": "1.0.0",
  "id": "server-generated UUID",
  "name": "Operating cases",
  "created_at": "UTC ISO 8601 timestamp",
  "project_id": null,
  "project_name": null,
  "source_study_id": null,
  "saved_to_workspace": true,
  "preview": {"...": "exact verified preview response"}
}
```

The preview's request, case results, summary, engine metadata and study hash are retained unchanged. Its original limitation saying it was an unsaved preview remains inside this snapshot for hash verification. When displaying a saved record, the wrapper establishes that it is archived; label that one old limitation as an **original preview note** or omit it from the saved-view rendering, without editing the stored/exported JSON.

The baseline is the first case in `preview.request.cases`; preserve its actual case ID when restoring the working model. `project_name` is the project name recorded when saving. Opening a saved study reads its archived payload without validating it against a newer calculation schema or rerunning the engine. A missing saved ID returns 404. There are no PUT, PATCH or DELETE operations.

## List saved studies

`GET /api/studies?project_id=PROJECT_ID&limit=50&offset=0`

- Omitting `project_id` lists all records, including standalone studies. An unknown project ID returns 404.
- `limit`: 1–100, default 50. `offset`: nonnegative integer, default 0.
- Stable order: `created_at` descending, then `id` descending.

Response: `{items: [...], total: integer, limit: integer, offset: integer}`. Each item has:

`id`, `name`, `created_at`, `project_id`, `project_name`, `source_study_id`, `example_id`, `study_hash`, `study_version`, `engine_version`, `standard`, `edition`, and the archived `summary` object. Full inputs/results are fetched only when opening the record. An empty list has `items: []` and `total: 0`.

The existing catalogue adds `study_options.archive_version: "1.0.0"`. No existing field is removed or renamed.

## Frontend behavior

Keep saved-record identity separate from editable study state. A saved record is read-only. **Create editable copy** clones its request, retains source linkage and project selection, clears old results/record identity, and requires a fresh preview before another save. Renaming a working copy changes its request/hash; do not rename an archived record.

Saving requires a current, nonstale preview. Build the command from that response's `request` and `study_hash`. Keep the working inputs if save fails. Disable duplicate saves while a request is active. If the user changes/opens another study during a request, its response may refresh the saved list but must not overwrite newer editor state or mark newer inputs as saved. Use a generation guard for save/load/filter responses as well as previews.

Saved-record export is a client download of `{format: "ffs-saved-study", saved_to_workspace: true, exported_at, record: <exact GET/save response>}`. Existing unsaved preview export stays unchanged. JSON import, mutable study drafts and organization authorization remain outside this contract. Application 0.10.0 adds the separate read-only report described below without changing any archive payload.

## Printable report

`GET /api/studies/{id}/report` returns HTML, rendered only from the saved record. Open a saved study and choose **Open study report**. Unsaved previews have no report endpoint. The response carries provenance, archived counts/extrema and ordered per-case evidence, including incomplete/blocked cases and their explanations. Each case retains its own units and manual-input evidence. The original unsaved-preview limitation is labelled as a historical preview note.

The renderer neither runs the engine nor normalizes older requests against the current schema. It joins results to inputs by case ID and preserves request order. Missing records return 404. Inconsistent IDs/labels or case-status/result pairs return 409 instead of displaying misassociated evidence. Reporting does not create assessment runs or mutate studies. The exact archived JSON remains available separately; printable numerical results use up to nine significant digits.

Study report template `1.0.0` is independent of archive contract `1.0.0`; later layout changes do not rewrite saved payloads. See [the increment record](STUDY_REPORTS_INCREMENT.md) for coverage, legacy behavior and pending visual verification.

## Storage and verification

SQLite schema 3 adds a separate saved-studies table, project/source foreign keys, list indexes, a unique retry key and update/delete prevention. Existing assessment and revision payloads are not rewritten. Migrations are transactional and refuse a newer unsupported schema. Backend verification must use isolated temporary databases; do not test against `data/workbench.sqlite`.
