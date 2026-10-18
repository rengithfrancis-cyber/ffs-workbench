# Saved-study reports — application 0.10.0

Saved studies now have a printable report. Open an archived study in **Studies**, select **Open study report**, then use the browser's Print / Save as PDF command. The report includes its saved identity, project name at save time, source-study link, versions, fingerprint, archived summary, case overview and detailed evidence for every case. Unsaved previews and editable copies have no report action until saved.

This advances REP-01 using the existing calculation contracts. It does not expand numerical method coverage. Engine **0.6.0**, applicability register **0.2.0**, study contract **0.1.0**, archive contract **1.0.0** and SQLite schema **3** are unchanged. The study report template is independently versioned **1.0.0**. Automatic tables, physical outside-coordinate interpretation, source-domain verification and engineering acceptance remain open.

## Report behavior

`GET /api/studies/{id}/report` returns HTML from the immutable saved record. It does not call the engine, validate the request against current engineering schemas, create assessment runs or alter the study. A missing record returns 404. Duplicate/missing case identities, mismatched labels or incompatible stored case-status/result pairs return 409 rather than associating evidence with the wrong case. Results are matched to inputs by case ID and displayed in recorded request order.

- The overview retains the archived calculated/incomplete/blocked counts, numerical completeness, envelope status and separate highest observed Lr/Kr. These are observations over supplied cases, not a governing engineering case or a safe limit.
- Calculated and incomplete cases include archived applicability checks, original input units, material/stress methods, manual coefficient rows and geometry bindings, SIFs, FAD data, manual ξ evidence, calculation trace, sources and limitations. Missing values remain unavailable/pending; actual zeros remain zero.
- Blocked cases retain their original input values, submitted method settings/bindings and error explanation. They have no inferred Lr, SIF, FAD or crack-face pressure. Their settings are explicitly labelled submitted evidence, not validated results.
- The original preview's unsaved note remains in the archive and appears as **Original preview note (before archiving)**. The report itself is clearly a saved immutable study.
- Engine 0.4.0/0.5.0 archives render from their own records. Missing newer fields are not inserted into those archives. Legacy explanations follow the existing assessment-report behavior.
- Dimensional quantities retain each case's recorded units; Lr/Kr are dimensionless. Human-readable numerical results use up to nine significant digits. The exact archived JSON remains available from the report and the existing saved-study export.
- A report starts each case on a new printed page and repeats table headers across pages. Narrow screens allow the overview and case evidence to scroll horizontally within their sections. Case labels, notes and source text are HTML-escaped.

The shared report sections were extracted from `backend/reports.py` into `calculation_evidence()`, `input_rows()` and `report_document()`. Existing assessment-report HTML is **byte-for-byte identical for all nine current source templates**. `backend/study_reports.py` composes these sections using study provenance rather than inventing saved assessment-run IDs. The frontend adds a link only to an open saved record. Existing save, copy, export, generation guards and preview behavior remain intact.

## Study-help correction

During implementation, the study variable help was found to describe all polynomial cases as inside-surface cases. For outside templates it incorrectly said that changing pressure changes crack-face pressure and suggested changed depth could be repaired with manual coefficients.

The helper now receives the study template's surface from the catalogue. Outside pressure is described as context only, with zero crack-face pressure and conservative published-ξ eligibility. Outside changed-depth cases remain blocked even with manual rows. Inside-case explanations remain unchanged. This is a wording correction; no calculation, provider, input binding or study generation rule changed.

## Verification

Codex ran **174 Python tests** and **34 JavaScript tests**, all passing. JavaScript syntax checks pass, and **45 Playwright scenarios collect** across five spec files. Twelve new Python tests exercise mixed outcomes, missing/reordered evidence, no recalculation or database writes, old engine archives, outside pressure/scope limits, manual coefficients/ξ, US/SI, zeros versus missing values, text escaping, project/source provenance, nonexistent reports and 25-case studies. One new JavaScript test covers the surface-specific help correction.

API-generated examples, source snapshots, test logs and report-HTML regressions are under `.work/verification/study-reports-0100/`, indexed by [the evidence manifest](evidence/study-reports-0100.json). All checks used disposable databases with `FFS_DB_PATH` set before application imports. The normal engineering database was not used. Current study fixtures were not regenerated because the engine and archive payloads did not change.

**Live browser execution and visual review of the new study reports remain pending.** No browser or server was launched by Codex under the existing restriction. HTML generation and test collection are not print-layout verification. The prior 0.9.0 full 42/42 and focused 3/3 records are preserved and do not qualify the new report workflows.

The three new browser scenarios check mixed-case report opening without POSTs, outside loading and help text, report identity while editing a copy, literal user text and narrow-page overflow. They generate `saved-study-report.pdf` and `outside-study-report.pdf`. The outside scenario also captures the CD1-2 assessment at 1440px before leaving the Assessment tab, addressing the prior desktop-schematic evidence gap.

Use [the independent-review handoff](CLAUDE_REVIEW_0100_HANDOFF.md) for the normal desktop 45-test run and all-page print inspection. Engineering applicability and acceptance remain separate open work. Next numerical progress still requires governing source/domain evidence and reviewed per-geometry coefficient/interaction data; this reporting increment does not complete DEM-01, DEM-02 or Annexes 9A–9F.
