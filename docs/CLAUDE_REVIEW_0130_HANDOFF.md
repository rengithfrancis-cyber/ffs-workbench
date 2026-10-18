# Independent review — application 0.13.0 / engine 0.7.0

Codex implements; Claude reviews under [AGENTS.md](../AGENTS.md). Record findings in `docs/CLAUDE_REVIEW_0130.md`; do not edit implementation, tests, fixtures or shared plans. Review is advisory. The owner confirmed that the new PDF's publication status is unknown.

## Review follow-up — closed for the corrected build

The full official rerun passed **60/60** at **2026-10-16T01:40:32.679Z**, with empty browser-error logs and no retries, skipped or flaky tests. Claude's [§7 review](CLAUDE_REVIEW_0130.md#7-follow-up-corrected-build-f1f2) closes F1/F2 and records 193 Python / 55 JavaScript passes. Codex verified all 102 tested source hashes and archived the successful run in [the final evidence record](evidence/browser-0130-final-20261016.json). This closes the 0.13.0 browser check. The evidence record also identifies documentation-only closure updates after verification. N1 and engineering questions remain open. Other screenshots/PDFs were not re-inspected on this rerun; their earlier review remains applicable to unchanged calculation/report/chart code.

The instructions and source manifests below are retained as the historical review request, not a request for another unchanged rerun.

The initial review is complete in [CLAUDE_REVIEW_0130.md](CLAUDE_REVIEW_0130.md). The official **59/60** run is archived and indexed in [its evidence record](evidence/browser-0130-20261016.json). Codex corrected F1 to assert `readonly`, and F2 to remove ξ from the 9D card and describe the default 100 ksi√in cap with an optional override in 9F. Numerical code/data, input contracts, storage and versions are unchanged. Cosmetic N1 (the y-axis scrolls out of view at 390px) is retained as a follow-up; no chart change is part of this patch.

Use [the post-fix manifest](evidence/governing-0130-review-fixes.json) for the **current 102-file** root and frozen source, before and after the rerun. It supersedes the older root hashes for this follow-up without replacing the original source/evidence. Codex ran **24 focused Python tests**, browser-spec syntax and collection of **60 scenarios**, all passing. Codex did not rerun the live suite or inspect new browser artifacts.

Run `bash scripts/verify-browser.sh` through the normal desktop route for an official **60/60** record. In particular, confirm that the formerly failing scenario reaches the 800 psi outside result comparison, the open outside-coordinate requirement and manual a/t = 0.81 rejection. Inspect the Reference library screenshot for the corrected 9D/9F descriptions. Preserve any newer standard reports first; the recorded 59/60 run has already been archived. If only a focused check is run, use `--grep 'new interaction mode preserves outside|automatic Table 9.3 is explicit'` and label it as focused, not a full-suite pass. No alternate browser/server route if normal execution fails. Engineering questions remain open.

## Original review scope and source baseline

Documentation-only scope clarification after the 0.13.0 freeze: the owner reaffirmed complete Part 9/Annexes 9A–9F coverage as the product target. README, the implementation plan and this handoff were updated; runtime code, data, tests and verification results are unchanged. [The scope addendum manifest](evidence/scope-clarification-0130.json) records these three current hashes against the preserved original manifest. Use its overrides for those files when checking the current root; the original frozen review source remains available.

Review the project root against [evidence/governing-0130.json](evidence/governing-0130.json), before and after checks. Frozen before/review source, diff, test logs, transcription evidence and source renders are under `.work/verification/governing-0130/`. Read [the source increment](GOVERNING_SOURCE_INCREMENT.md) first. Source PDF SHA-256 must match its manifest; inspect the actual supplied pages independently rather than relying only on Codex's renders.

Final local checks: **193 Python, 55 JavaScript, seven frontend/API contract checks and syntax pass; 60 browser tests collect**. All nine original published-mode numerical records compare identically between frozen engine 0.6.0 and engine 0.7.0. Automatic ξ results and high-temperature indexed-cap behavior intentionally follow the new provider rules.

## Numerical and source review

1. Check all Table 9.3 cells on PDF 487 (printed 9-33), row/column orientation, the blank origin and terminal ≥2 / ≥5 headings. Review the bilinear interpolation choice separately from transcription. Check exact nodes, interior arithmetic, zero-weights/boundaries and no inference through the blank origin. Retain nonmonotone values as printed.
2. Verify all published example ξ comparisons within source rounding, and changed-load lookups from current Lr/X. New mode is explicit; old defaults/manual bindings stay intact. With K-primary=0, PDF 471 Step 10.3 bypasses the table and uses Φ0. No negative-load or general pressure solution is newly enabled.
3. Check domain guards against PDFs 550–551, including SI boundaries, manual rows, long-flaw exclusion and outside geometry/polynomial restrictions. Assess the documented G0-only pressure approximation; no claim of full Eq. 9B.187 implementation is made.
4. Check indexed default truncation against PDF 882: 100 ksi√in in the engine's US basis, consistently converted to SI; explicit overrides retain evidence and higher-cap warnings. Low-temperature benchmark values stay unchanged. Older archives must not acquire the new cap unless explicitly recalculated as a new record.
5. Inspect the source registry and open gate. Publication status is unknown; corrections, 9.4.3.1 eligibility and complete mapping are unresolved. The copy's cross-reference to 9.2.2(e)(1) needs reconciliation against issued text/corrections before automatic assessment eligibility. Do not close the gate or treat the source footer as proof of either a valid issued edition or a confirmed draft.
6. Confirm fingerprint/archive/report provenance: dataset/source hashes, exact coordinates, corners, weights, terminal-bin flags, inactive manual entries, no recalculation on open/export/report. Inspect compatibility with 0.4.0/0.5.0 and the newly preserved 0.6.0 archive. Input formats are backward compatible; current engine/register fingerprints intentionally change.

## Browser and report verification

Use the normal authorized desktop route:

```bash
bash scripts/verify-browser.sh
```

Expected: **60 tests**, no skipped/flaky/unexpected results and empty browser-error logs. Four new tests are in `interaction-table.spec.cjs`. Standard outputs currently contain the 0.12.0 **56/56** run, already archived at `.work/verification/browser-0120-20261015T164917Z/`. Preserve any newer output first. No alternate browser/server route if normal execution fails. Codex performed in-process checks and collection only.

Inspect the new automatic-study PDF against its attached archived JSON, including all pages, hashes, corners/weights and publication caveats. There are now **six PDFs** on a full run. Existing reports gain source-gate/basis wording; new indexed results record the cap; report template is 1.0.2. Verify calculations and long hashes remain readable rather than assuming unchanged pagination.

Inspect `registered-source-library` and `indexed-default-cap`, plus the plot screenshots at 1440, 1600 and 390px. Confirm prior F1 (selected markers visible at 390), F2 (readable round ticks and separated y labels), and S1 (keyboard focus retained). The wide screenshot now covers the formerly uninspected two-column layout. The assertions alone do not establish visual quality.

For Python checks, set `FFS_DB_PATH` to disposable storage **before** backend imports. The manifest records exact local test counts/logs and initial corrected test expectations. Do not use the normal engineering database. Return severity, file/line, observed/expected behavior, source evidence, run start/counts/errors and what was actually inspected. Engineering acceptance remains separate.
