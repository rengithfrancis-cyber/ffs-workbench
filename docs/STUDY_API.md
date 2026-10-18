# Scenario study preview API

Contract version `0.1.0`. `POST /api/studies/preview` evaluates explicitly supplied scenarios using the current calculation engine. It does not write projects, draft revisions, saved assessments or studies. The preview can be exported as JSON. The same normalized request and engine produce the same response and study fingerprint; there is no creation timestamp or database ID.

## Request

```json
{
  "name": "Operating conditions",
  "cases": [
    {"id": "baseline", "label": "Baseline", "calculation": "FULL CalculationRequest OBJECT"},
    {"id": "trial-1", "label": "Trial condition", "calculation": "FULL CalculationRequest OBJECT"}
  ]
}
```

The string placeholders above must be replaced with actual objects, identical to the `/api/calculate` request contract. `requestPayload()` in `web/app.js` provides that object, including material/profile choices, applicability declarations/reviews and coefficient/ξ bindings. A runnable three-case fixture is provided in [fixtures/study-preview-request.json](fixtures/study-preview-request.json), with its generated [example response](fixtures/study-preview-response.json). It demonstrates one calculated, one incomplete and one blocked case.

- `name` and each `label`: trimmed nonempty strings, maximum 120 characters.
- `cases`: two to 25 in display order. Each `id` is unique, 1–48 ASCII letters/digits/underscores/hyphens, beginning with a letter or digit.
- All cases use the same `example_id`. Original per-case units are retained; dimensionless Lr/Kr are comparable across US/SI.
- All nested requests must pass the existing `CalculationRequest` schema. Missing fields, nonfinite values, invalid geometry relationships, duplicate IDs and unknown fields produce HTTP 422 for the request. The response's `detail` entries identify the input location.
- Schema-valid but unsupported calculations are isolated per case in a successful HTTP 200 response. The service never silently modifies bindings or clears failed/stale reviews.

The catalogue includes `study_options: {version, min_cases: 2, max_cases: 25}` and now adds `archive_version: "1.0.0"` for the separate [saved-study contract](SAVED_STUDY_API.md). FastAPI's `/openapi.json` exposes the request schemas.

### Explicit pressure selection (application 0.15.0)

Each nested `CalculationRequest` may set `pressure_sif: "example_g0"` (backward-compatible default) or `"equation_9b_187"` (full inside pressure). The full mode requires the inside KCSCLE1 template, automatic Table 9B.12 or manual A0/A1, compatible reference loading and the selected paired domain. Unsupported mode combinations become case-specific blocked results. A study may retain different pressure modes in cases of the same template; each case’s mode, rows and ξ binding stay independent of the main editor. Saved reports retain the result’s `pressure_solution` evidence without recalculating. Old archives missing the field are unchanged. See [the mode/domain contract](PRESSURE_SOLUTION_INCREMENT.md).

## Response

Top-level fields:

| Field | Meaning |
|---|---|
| `study_version` | `0.1.0`, study orchestration/summary contract version |
| `engine_version`, `standard`, `edition` | Actual calculation engine metadata |
| `name`, `request` | Study name and complete normalized request snapshot |
| `disposition` | Always `not_evaluated` |
| `cases` | Ordered case results described below |
| `summary` | Counts, numerical state and observed extrema |
| `limitations` | Explicit-case scope, incomplete applicability and preview persistence boundary |
| `study_hash` | SHA-256 of the entire response excluding this hash, serialized with sorted keys, compact separators, ASCII escapes and no nonfinite values |

Each case result contains `id`, `label`, `status`, `result`, and `error`:

- `calculated`: the engine returned a FAD with both Kr values resolved. `result` is exactly the standalone calculation result; it still describes a partial engineering assessment. Numerical envelope state may be within or outside.
- `incomplete`: a result exists but its FAD is absent or incomplete. Keep the full `result`, including any known outside-envelope state and per-point `missing`/Lr/X data.
- `blocked`: the engine rejected that case. `result` is null; `error` is `{code: "calculation_blocked", message: "engine explanation"}`.
- For other statuses, `error` is null. Every successful result retains its existing `input_hash`, coefficient/property provenance and applicability register. The corresponding input is `request.cases[index].calculation`.

`summary` contains:

- `total_cases` and `counts: {calculated, incomplete, blocked}`.
- `numerical_complete`: true only when every case is `calculated`.
- `envelope_status`: `outside_envelope` if any returned FAD establishes an outside point or cut-off failure, even with other incomplete/blocked cases; otherwise `within_envelope` only when every case is calculated and within; otherwise `incomplete`.
- `max_lr`: null if no calculation succeeded, otherwise `{case_id, label, value}` for the highest observed Lr.
- `max_kr`: null if no Kr is available, otherwise `{case_id, label, position, value}` for the highest observed base/edge Kr.

Extrema cover only available results, including available points in an incomplete case. Exact ties choose the first case in input order, and base before edge. They are separate descriptive observations, not a governing assessment, acceptance decision, safe limit or interpolated optimum. Always display counts/completeness beside them. Cases outside the supplied list have not been evaluated.

## Client state and manual data

Keep captured scenarios independent of later editor changes. Changing pressure, material inputs or flaw geometry can invalidate existing coefficient/interaction/review bindings. Preserve the bindings and present the engine's missing-data explanation. An analyst can open a case in the ordinary editor, supply the appropriate data, and explicitly replace the captured case. Previewing does not save the case or alter an earlier archived run.

Clear displayed study results on input changes and ignore stale responses. JSON export must describe the exact request that produced the shown results, not newer editor inputs. Explicit persistence is implemented by the separate [saved-study contract](SAVED_STUDY_API.md); calling preview itself still writes no records. Application 0.10.0 adds a printable report for saved studies through `GET /api/studies/{id}/report`; it does not change this preview contract or provide reports for unsaved previews.
