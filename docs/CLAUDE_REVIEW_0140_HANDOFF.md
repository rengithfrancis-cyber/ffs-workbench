# Independent review of 0.14.0

Codex implements; Claude reviews under [AGENTS.md](../AGENTS.md). Write findings to `docs/CLAUDE_REVIEW_0140.md`; do not edit code, tests, data, dependencies, fixtures, shared plans or engineering records. Review is advisory. See [the increment](CYLINDER_TABLES_INCREMENT.md) and [full coverage inventory](COVERAGE_INVENTORY.md).

## Review closed; next normal print inspection

Claude’s §10 follow-up ran the **full 65/65 browser suite**, with 65 empty error logs, and closed F1/F2/F3 plus lookup spacing. All 117 post-fix hashes matched before and after. The run at **2026-10-16T02:36:16.773Z** and its seven PDFs are preserved in [browser-0140-final-20261016.json](evidence/browser-0140-final-20261016.json). The original run remains separately archived. The supplied PDF, coefficient datasets, calculations and engineering records are unchanged.

The only subsequent application change is in `backend/reports.py`: the shared print rule changes from `h2{break-after:avoid}` to `h2,h3{break-after:avoid}`. This addresses the orphaned coefficient-corner heading noted in §10. **18 report/archive tests pass**; seven study and 16 assessment renderings match the tested renderer byte-for-byte apart from this selector. No new test or numerical/API change was made. Application, engine and report versions stay unchanged.

Use [coefficients-0140-print-heading.json](evidence/coefficients-0140-print-heading.json) for current source hashes and the small patch, frozen at `.work/verification/coefficients-0140-print-heading/review-source/`. The prior post-fix manifest remains the exact 65/65 tested snapshot. Check current hashes before/after any later review; use disposable `FFS_DB_PATH` before backend imports.

No extra full-suite run is requested solely for the cosmetic selector. During the next normal desktop report run, inspect `cylinder-coefficients-study-report.pdf`: the formerly orphaned “Coefficient corner 1” for the 0.21 in case should accompany the start of its table; check all corner and other h3 sections for page-break regressions. For a standalone spot-check, the existing scenario is:

```bash
bash scripts/verify-browser.sh --grep 'automatic coefficient depth study'
```

Use only the normal desktop route, preserve any newer standard reports first, and report execution failures without switching browser/server routes. This selector has **not** been verified in a new print run. The existing 65/65 evidence closes the reviewed fixes; it does not include this later rule. Engineering work can proceed independently. Keep the earlier chart y-axis item and engineering questions open; do not edit implementation files during review.

## Completed F1/F2/F3 handoff — historical instructions

The following requested follow-up was completed by the full run recorded above. Its source snapshot is retained for comparison.

### F1/F2/F3 and lookup spacing

The original review is complete: **65/65** browser scenarios passed, all 65 error logs are empty, and the seven PDFs were inspected. That run and the 117 tested source hashes are preserved in [browser-0140-20261016.json](evidence/browser-0140-20261016.json). Do not overwrite the original implementation or browser manifests.

Use **[coefficients-0140-review-fixes.json](evidence/coefficients-0140-review-fixes.json)** for the current root hashes, changed-file list, patch and frozen source at `.work/verification/coefficients-0140-review-fixes/review-source/`. Check those hashes and the supplied PDF before and after review. Application 0.14.0 / engine 0.8.0 / report 1.0.3 stay unchanged; inventory is 1.0.1. The coefficient data, calculation modules, API contracts, fixtures and database schema are unchanged. Use a disposable `FFS_DB_PATH` before any Python backend imports.

Codex ran **222 Python**, **55 JavaScript**, changed-file syntax, deterministic inventory regeneration and **65-test collection** after the fixes. No live browser/server was launched. The earlier seven frontend/API contract checks were not repeated; their paths did not change.

Review the focused diff:

1. F1: `coefficient-lookup-meta` wraps the full dataset hash at 390px. The report uses `599–615 (table range)` / `616–632 (table range)` without changing recorded arrays. N1: both lookup tables have scoped padding and alignment; local horizontal scrolling remains for numeric columns.
2. F2: exact per-clause mappings replace inherited partial status. Check the explicitly unimplemented child procedures and the executable children. Reference-only classification now matches actual reference headings, not any title containing “References.”
3. F3: heading parsing rejects wrapped lowercase cross-references and sentence-ending identifiers. Recheck 9B.14.3 (PDF 567), 9B.5 (545), 9F.4.7.2 (893), and the same defect found at 9.10 (483) / 9F.3 (878). Ten equation parent links and two work-package assignments change accordingly. Counts stay 1,652 / 722 equations / 101 solution IDs.

Preserve any newer standard test reports first. The current 65/65 reports are already archived. Use the normal desktop route only:

```bash
bash scripts/verify-browser.sh --grep 'automatic cylinder coefficients follow|automatic coefficient depth study|complete A F inventory'
```

Expect **three focused scenarios**, no skips/flaky results and empty browser-error logs. Inspect `cylinder-lookup-desktop` and `cylinder-lookup-narrow` for the full hash, spacing and contained table scrolling. Inspect all pages of the generated coefficient-study PDF against its archive JSON, particularly page-range wording and lookup layout; the recorded numbers must be unchanged. Check the exported inventory statuses and source locations. A focused pass is not a new full 65-test run. A full run can instead use `bash scripts/verify-browser.sh` if desired. If normal execution fails, report it without switching browser/server routes.

Append findings and actual verification to `docs/CLAUDE_REVIEW_0140.md`. Do not edit application code, tests, generated inventory or shared documentation. The earlier chart y-axis cosmetic item and engineering questions are outside this follow-up. Assistant review does not establish engineering acceptance.

## Original 0.14.0 handoff — historical tested build

The instructions below describe the original review, now completed. Its frozen source remains available for comparison; use the follow-up target above for current hashes and verification.

## Stable review target

Check root files and the supplied standard against [evidence/coefficients-0140.json](evidence/coefficients-0140.json) before and after review. Frozen before/review source, patch, source renders, extracted words, comparisons and logs are in `.work/verification/coefficients-0140/`. This manifest supersedes the 0.13.0 manifest for current implementation only. Prior browser archives and Claude notes remain unchanged.

Application 0.14.0 / engine 0.8.0 / register 0.4.0 / study report 1.0.3. Local checks: **219 Python**, **55 JavaScript**, **seven frontend/API contract checks**, syntax and **65-test collection** pass. Codex did not launch a live server or browser. Use disposable `FFS_DB_PATH` **before importing backend modules** for any in-process Python review.

## Source and numerical review

1. Independently inspect Tables 9B.12/13 on PDF pages 599–632. Check every row, all 11,760 values, surface/table identity, merged headers and grid completeness. Codex's row/column consistency uses one PDF extractor and is not independent validation. The dataset hashes are pinned in `backend/ffs/cylinder_tables.py`.
2. Review exact-fraction axes separately from transcription, including 1/60, 1/3, PDF 615's `3.03.0` label and the explicit decimal at PDF 630. Review the trilinear project choice against the interpolation notes. Check exact nodes, interior arithmetic, faces, roundoff snaps and refusals outside the grid.
3. Reconcile the small Demethanizer coefficient differences without fitting tolerances. `automatic-comparison.json` holds Table 9.3 mode constant to isolate coefficient-provider effects. Existing original-mode outputs match the frozen engine exactly. Example 9.5 A0 matches exactly. No exact Demethanizer automatic-provider claim is made.
4. Check method/domain enforcement across calculation, draft/run, snapshot and study routes. Outside geometry/polynomial restrictions, zero crack-face pressure and source/coordinate review gates stay in force. The engine still rejects a/c>1 and long-flaw cases. KCSCLE1 still uses the G0-only approximation even though A1 is now available.
5. Verify archived corners, raw rows, weights, source/dataset hashes, snap details and current geometry. Published ξ must not be reused with automatic coefficients. Old example/manual providers and engine-0.7.0 and earlier archives must remain intact; opening/exporting/printing must not call the solver.
6. Review the entire source inventory against PDFs 455–936, including the 254 contents headings, 722 continuous equation labels, lettered tables/figures and all solution IDs. KNCC versus KNCC2 is a recorded source naming discrepancy, not a new method. Review principal dependencies, package assignment and status honesty. Clauses include unnumbered subparagraphs; their individual rule decomposition and equation-level code mapping remain open. Do not interpret 1,652 indexed items as implemented procedures or a completion percentage.

## Browser and report review

Preserve any newer `test-results/` and `playwright-report/` first. They currently retain the closed 0.13.0 **60/60** run, already archived separately. Use only the normal desktop route:

```bash
bash scripts/verify-browser.sh
```

Expected **65/65**, none skipped/flaky/unexpected, empty browser-error logs. If normal execution fails, report it; do not try another browser/server route. A focused run is not a full-release result.

Inspect `cylinder-lookup-desktop`, `cylinder-lookup-narrow`, `outside-cylinder-lookup`, `af-inventory-desktop` and `af-inventory-narrow`. Confirm inside inputs unlock on automatic selection, recorded lookup disappears on edits, and outside geometry remains read-only. Check table scrolling, hashes, field reachability and source caveats at 1440/390px. Existing N1 chart y-axis scrolling is unchanged and remains cosmetic follow-up work.

The full run now creates **seven PDFs**. Inspect all pages of `cylinder-coefficients-study-report.pdf` against the attached `cylinder-coefficients-study-archive` JSON. Verify all corner rows, hashes, weights and input bindings, calculated/blocked case separation and readable units/numbers. Review the other six PDFs for regressions from shared report rendering; current example-mode numerical values must remain unchanged. Do not infer print quality from successful generation alone.

Return actionable severity/file/line findings, source evidence and observed/expected behavior. Record run start, counts, browser logs, files verified and the screenshots/PDFs actually inspected. Independent assistant review and test success do not establish engineering acceptance or complete Part 9 applicability.
