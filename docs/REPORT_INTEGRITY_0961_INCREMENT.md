# Report integrity: recorded text verbatim, qualification in every report — application 0.96.1

Application **0.96.1**, engine 0.44.0 (unchanged), schema 10 (unchanged), coverage inventory 1.74.0 (version only).
Engineering report template **2.24.0**, saved-run report **1.1.0**, saved study report **1.2.0**, tool-run report **1.3.0**,
re-run comparison **1.1.0**, qualification block **1.0.0**.

Closes enterprise review finding **E-03** ([CODEX_ENTERPRISE_REVIEW_0960.md](CODEX_ENTERPRISE_REVIEW_0960.md)), task 2 of
[ENTERPRISE_START.md](ENTERPRISE_START.md). Implementation verification by the implementing author; independent review of this fix is
requested from Codex.

## What was wrong (0.96.0)

0.96.0 passed every printed report, and every screen, through a list of regular expressions. They also matched recorded text.
The enterprise review stored the reviewer note
`Probe note: source publication status unverified; pending independent review; PDF 123.` and the engineering report printed
`Probe note:; (see Verification);.` The rules also removed the source-publication and committee-use qualifications from reports
that leave the application.

The same rules ran over the HTML of the screens, including form contents, so a recorded note or basis field containing a matched
term could be shown altered in its input and saved back altered. This was found by inspecting the 0.96.0 code during this fix,
not reproduced. It is the reason the screen layer is removed as well.

## What changed

- **No text rewriting anywhere.** Removed `backend/display.py`, `backend/ffs/data/display_rules.json`, the `ReportHTML` response, the
  `display_rules` field of `GET /api/journey`, and the web app's `displayClean` and its mutation observer. Reports and screens show
  recorded text exactly as stored, with normal HTML escaping.
- **Application-owned wording from 0.96.0 is kept** where it accurately describes the capability. These were direct edits to the
  application's own labels, not rules: Verification & administration, Release checks, the standards page and its "Before production
  use" list, report banners, the recommended policy name, NOT AVAILABLE chips.
- **The printed traceability rows are back.** The publication-status and publication-note rows in the Table 9.3, cylinder-coefficient
  and pressure-solution evidence tables match 0.95.0 again (`backend/reports.py` is identical to 0.95.0 apart from the block below).
- **Source and Method Qualification** (`backend/report_qualification.py`) prints in every standalone report: engineering report
  (a band before the closing note), project report (a final section listed in the contents), saved run, saved study, tool run and
  re-run comparison. It states:
  - the governing source with the registered copy's SHA-256;
  - publication, errata and procedure-review status, and the registered publication note (committee-use footer);
  - that no complete assessment method is independently qualified (inventory status);
  - that EDR references point to the engineering decisions register;
  - the disposition (not evaluated);
  - **this rendition**: when it was generated, by which template version and application version, that recorded text prints verbatim,
    and that it is a rendition of the stored record, not an issued deliverable.
- **Evidence generator.** The manifest freezer is now in the repository (`scripts/freeze_manifest.py`). It records Python tests run,
  passed and skipped separately, counts inventory implementation and qualification statuses from the real fields, supports removed
  files and new version keys, and refuses to overwrite an existing manifest. The 0.96.0 manifest stays as frozen; its "726 passed"
  means 726 run (721 passed, 5 skipped) and its inventory statuses read `null` (the real counts are in the review).

## Proof

- `tests/test_report_integrity.py`: the review's synthetic note and a recorded field containing every pattern the 0.96.0 rules matched
  (EDR IDs, PDF pages, "Supplied", "provisional source", "the template's", "not implemented", "prototype", version tags, the committee
  footer, slide provenance) print verbatim in the engineering, saved-run, project, tool-run and study reports. The note also prints
  verbatim in the PDF (text extracted with PyPDF2). Every report kind carries the qualification block and its renderer version. The
  stored review note is unchanged, and no rewriting module, rule file or client function remains.
- Tests changed in 0.96.0 to expect cleaned text are back to their 0.95.0 expectations (stored text verbatim):
  `test_tool_runs` (every stored value prints), `test_demethanizer`, `test_residual_basis`, `test_interaction_table` and the
  crack-growth, embedded-engine, figures-report and interaction-table browser specs.
- Method B plotted-curve and complete nested-tool-data regressions (the Codex 0.68–0.73 report findings) remain in the full suite.
- Printed layout was inspected on rendered PDF pages of the engineering, project and tool-run reports with the long evidence text: the
  text wraps within the value column, the qualification block fits on one page, and the footer and page numbering are intact.

Results: Python 726 run, 721 passed, 5 skipped (PostgreSQL only); JavaScript 62; API contracts passed; browser suite in
`docs/evidence/integrity-0961.json`.

## Not done here

- **E-01** (anonymous reads) is the next, separate change.
- **E-04** (review and issuance semantics) is open. The rendition statement only says a report is not an issued deliverable; it does
  not provide issuance.
- Old reports are re-rendered with the new template when opened (there is no stored issued original to compare with until issuance
  exists).
