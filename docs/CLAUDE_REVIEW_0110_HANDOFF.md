# Independent review — application 0.11.0 manual study data

Review under [AGENTS.md](../AGENTS.md): Codex implements, Claude independently reviews and records findings in `docs/CLAUDE_REVIEW_0110.md`. Do not edit implementation, tests, fixtures, dependencies or engineering records. Review is advisory and does not establish engineering acceptance.

Read [STUDY_DATA_INCREMENT.md](STUDY_DATA_INCREMENT.md) and verify [evidence/study-data-0110.json](evidence/study-data-0110.json) before and after checks. The completed root integration is the review target; `.work/development/study-data-0110` is the preserved development copy, not a second live app. Versions: application 0.11.0, engine 0.6.0, register 0.2.0, study 0.1.0, archive 1.0.0, SQLite 3, report template 1.0.1.

Codex's local checks: **176 Python, 43 JavaScript**, syntax checks, the real frontend-helper/in-process API contract script, and **51 browser scenarios collected**. Codex has not executed a browser/server. The six new scenarios and final presentation remain unqualified until desktop execution.

## Review priorities

1. Check the dialog against the selected case's complete request, including when the main editor has another template. Ratios, method, surface, source and entered-by must be preserved exactly. KCSCLE1 needs A0; KCSCLE2 needs A0/A1. No source-example rows should silently populate a changed geometry. Outside changed geometry must still fail even after applying new manual rows.
2. Check ξ binding uses full-precision current preview Lr/X and matches by case ID. Coefficient application requires another preview. Dirty coefficient fields block ξ application. Stale manual ξ should be visible as old evidence but not prefilled for changed coordinates. Blank eligible tips become pending, zero driving force needs no lookup, and undefined X remains unsupported. Constraints and applicability bindings must not be silently changed.
3. Check isolation and timing: other cases and the main assessment remain unchanged; archives have no manual editor; editable copies retain source/project links; delayed preview/save responses cannot replace newer inputs or mark them saved. Check cancellation and parse errors retain the original captured case.
4. Verify saved JSON and printed report retain manual rows, exact lookup coordinates, sources and fingerprints, with no new engineering acceptance claim. Test script fixtures are synthetic software data, not table-validation evidence.
5. Review the three 0.10.0 suggestions implemented in this build: shared report headers, neutral blocked-case pressure wording without catalogue reinterpretation, and empty settings shown as None recorded. Calculated assessment report content is unchanged; study report template is now 1.0.1. Inspect the changed report layout after printing.

## Desktop verification

The standard reports currently contain the **45/45 0.10.0 run**, already archived by Codex in `.work/verification/browser-0100-20261015T150105Z/`. Preserve any newer run before replacing outputs. Use the normal desktop route:

```bash
bash scripts/verify-browser.sh
```

Expected: **51 passed**, no skipped/flaky/unexpected results, empty browser-error logs. If the normal route is unavailable, stop live verification and record the restriction; do not substitute another browser/server route. Use disposable databases for in-process checks, with `FFS_DB_PATH` set before importing `backend.app` or Python test modules. The cross-language check is `npm run test:study-data-api` and manages its own temporary database.

Inspect both new dialog screenshots and scroll through the modal at 1440px and 390px: title/case ID, dimensions, ratios, row inputs, source/operator, full-precision lookup coordinates, old bindings, errors, Apply buttons and Cancel should be readable/reachable without sideways page scrolling. Screenshots may show only the scrolled viewport; inspect both the top and ξ section. Check all four printed report PDFs, especially the longer blocked pressure label and empty-setting wording. The existing outside-desktop diagram check was closed by your 0.10.0 review; retain its normal regression check.

Return severity, file/line, observed/expected behavior and concrete evidence. Record run start time, source-hash checks, counts and visual observations. Preserve the separation between software checks and unresolved governing standard/tables, FEA-coordinate basis, reference temperature, discontinuity and engineering-applicability questions.
