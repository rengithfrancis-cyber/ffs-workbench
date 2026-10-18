# Independent review — application 0.12.0 study plots

Review under [AGENTS.md](../AGENTS.md): Codex implements; Claude independently reviews and writes findings in `docs/CLAUDE_REVIEW_0120.md`. Do not edit implementation, tests, dependencies, shared plans or engineering records. Review is advisory and does not establish engineering acceptance.

Read [the increment](STUDY_PLOTS_INCREMENT.md) and verify every source hash in [the manifest](evidence/study-plots-0120.json) before and after checks. The completed **project root** is the review target; `.work/verification/study-plots-0120/review-source/` is its frozen comparison copy. `changes.patch` compares against the preceding root files. Application 0.12.0 is the only version change; engine 0.6.0, register 0.2.0, study 0.1.0, archive 1.0.0, SQLite 3 and report template 1.0.1 remain unchanged.

Codex ran **176 Python and 54 JavaScript tests**, syntax checks and collection of **56 browser scenarios**. Five browser scenarios are new. Codex has not launched a live browser/server or visually inspected the plot rendering. The previous full 51-test run and post-fix focused 2-test run remain separate evidence for 0.11.0.

## Review priorities

1. Trace each plotted result, status and boundary to the response using case IDs, including reordered/mixed-unit inputs and old archives. Lr/Kr and cut-offs must remain exact recorded numbers. Axis conversion must affect inputs only. Corrupt identity must produce an unavailable-plot explanation.
2. Check calculated, incomplete, blocked, no-FAD and partial outside-envelope cases. Missing values must not become zero. Recorded Lr cut-offs remain visible when available; a missing Kr boundary or tip has no fabricated point. All cases remain accessible in the selector/table.
3. Verify plot controls make no calculation/save requests and leave request/preview/fingerprint, save status and exact JSON export unchanged. Study edits must still clear plots. Saved views must not reinterpret older records using the current engine/catalogue.
4. Check coincident points stay at the same coordinates and each case remains inspectable. Markers support keyboard activation; exact values are available beyond rounded axis ticks. Review escaping of user-controlled labels and accessibility of unplotted cases.
5. Confirm this remains discrete result display: no interpolated curve, generated cases, limit solver, engineering acceptance claim or widened outside-surface scope. The high-load manual ξ test is synthetic software data.

## Desktop run and visual review

Standard outputs currently hold the **0.11.0 focused 2/2 run**, already archived at `.work/verification/browser-0110-focused-20261015T162927Z/`. Preserve any newer results before replacing them. Use the normal route:

```bash
bash scripts/verify-browser.sh
```

Expected: **56 passed**, no skipped/flaky/unexpected results, empty browser-error logs. If the normal route is unavailable, record the restriction and stop live verification; do not substitute another browser/server route. For in-process Python checks, set `FFS_DB_PATH` to disposable storage before importing backend modules. Do not use the normal engineering database.

Inspect the new attachments:

- `study-plots-mixed-desktop`: 1440px; readable controls, both axes, points/bars, blocked-case details and scope text.
- `study-plots-partial-outside-envelope`: recorded exceedance and Lr cut-off, calculated base point, missing edge/boundary, no apparent acceptance.
- `study-plots-narrow-25-cases`: 390px; internal chart scrolling, no page overflow, readable case selector and long literal label, selected coincident case visible.

Check marker rings and tick labels for clipping/overlap, and keyboard selection. The two-column chart layout begins at 1500px; inspect it through the normal browser test route if needed and distinguish extra checks from the authored 1440px/390px evidence. Capture/inspect the relevant chart area, not only the final page screenshot.

The suite still generates five PDFs: calculation, outside, saved-study, outside-study and manual-study reports. Their templates are unchanged and charts are screen-only. Retain normal regression/visual checks, including the manual-data dialog error/header fixes and printed manual evidence.

Return findings with severity, file/line, observed/expected behavior and concrete reproduction/evidence. Record source-hash checks, run start time, counts, error logs and what was actually inspected. Keep software qualification separate from governing standard/table availability, outside FEA coordinates, Tref/discontinuity questions and engineering acceptance.
