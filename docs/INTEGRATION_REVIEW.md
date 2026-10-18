# Scenario study integration review

Application 0.6.0 integrates the scenario study backend and Claude's interface. Engine version remains 0.4.0 and study contract remains 0.1.0. The calculation equations, source lookups and applicability disposition are unchanged.

## Accepted package

Codex reviewed `web/studies.mjs`, its integration in `web/app.js`, unit/browser checks and Claude's completion record. Cases are captured independently, bindings are retained, results come from the backend, changes invalidate previews, late responses are ignored, user text is escaped, and exports preserve the exact response. Cases pair by index according to the current ordered contract; no API change is needed for this release.

The saved browser report confirms 16 passes, zero skipped/unexpected/flaky cases, no global errors, and empty error attachments for every test. It includes the study service and revised report layout. Codex inspected the desktop and narrow Studies screenshots. Claude's inspection of all ten report pages is recorded in `CLAUDE_COMPLETION.md`. The run and attachments have been archived and hashed in `docs/evidence/browser-studies-20261015.json`.

## Integration changes

- Reports display the recorded temperature unit beside both reference and assessment temperatures. The existing report test now checks explicit °F and °C values while retaining escaped evidence and saved-record preservation checks.
- Study validation no longer skips stored scalar inputs just because a derived provider is active. The API still requires these inputs to be finite; the client now reports blanks before submission. Inactive values still do not drive derived engineering results.
- `npm run test:unit` includes both JavaScript suites. Package/application/UI versions are 0.6.0; only root version metadata changed in the existing lockfile, with dependency versions and integrity entries preserved.
- The Studies view explicitly says reloading discards studies and JSON export retains a record. README and browser/work-plan documentation now describe the implemented interface.

## Verification after integration

| Check | Result |
|---|---|
| `python3 -m unittest discover -s tests -v` | 121 tests pass |
| `npm run test:unit` | 17 tests pass |
| Application/study JavaScript syntax | Pass |
| `bash scripts/verify-browser.sh --list --reporter=list` | 16 tests in two files discovered |
| Previous full Chromium run | 16 pass; 2026-10-15 06:06:02.970 UTC |
| Browser execution after the small integration edits | Both affected scenarios pass; 2026-10-15 06:20:23.930 UTC |
| Updated report spot check | Pages 5, 6 and 9 visually checked; inline temperature units present and numerical values unbroken |

The prior full browser run predates the inline units, validation, persistence wording and version-label edits. The owner verified the affected workflows on the permitted desktop session:

```bash
bash scripts/verify-browser.sh --grep 'blank values|project revisions'
```

Both tests passed in 5.896 seconds with no skipped, flaky or unexpected results and empty browser-error logs. Codex rendered the new report using PDFKit and inspected pages 5, 6 and 9: reference temperature is 51 °F, assessment temperature is 60 °F, and the interaction/trace values remain on single lines. US and SI report values also remain covered by the earlier API checks. The evidence is archived and hashed in [evidence/browser-integration-20261015.json](evidence/browser-integration-20261015.json).

The application 0.6.0 integration follow-up is complete for the implemented preview scope. Governing-source applicability, engineering acceptance and production deployment remain separate open gates. Codex inspected existing desktop-produced artifacts; no alternate browser route was used to bypass its execution restrictions.

## Next feature

The subsequent saved-study increment is now integrated in application 0.7.0 development preview. Its separate [integration review](SAVED_STUDIES_INTEGRATION_REVIEW.md) records immutable save/load, project linkage, fixes and the pending 27-test browser follow-up. This document remains the historical review of the completed 0.6.0 preview increment. Saving a study does not imply engineering approval or close applicability requirements.
