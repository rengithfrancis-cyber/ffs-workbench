# Desktop browser verification

**Current build: application 0.15.0 / engine 0.9.0 — live verification pending.** Full inside-pressure Eq. 9B.187 and its paired reference branch pass **234 Python tests, 56 JavaScript tests, nine frontend/API contracts and syntax checks**. **69 browser tests collect; no live browser/server was launched.** Four new scenarios cover mode switching/trace, US/SI/zero pressure, case-bound manual A1 and immutable pressure-report evidence. The normal run now generates eight PDFs, including `full-pressure-study-report.pdf` and its attached saved JSON. Review every page of the new report, check the other seven for regressions, and inspect the carried-over coefficient-corner heading placement. See [the frozen handoff](CLAUDE_REVIEW_0150_HANDOFF.md) and [manifest](evidence/pressure-0150.json). The prior standard reports remain the 65/65 run below.

**Application 0.14.0 / engine 0.8.0 — F1–F3 and lookup spacing verified and closed.** The full post-fix run at **2026-10-16T02:36:16.773Z** passed **65/65** in **101.776 seconds**, with no skipped, flaky or unexpected results, global/per-test errors or retries and **65 empty browser-error logs**. Codex verified all 117 post-fix source hashes, the unchanged PDF and normal database, and archived the JSON/HTML reports and seven PDFs at `.work/verification/browser-0140-final-20261016T023616Z/`. See [the final evidence index](evidence/browser-0140-final-20261016.json) and [Claude’s §10 review](CLAUDE_REVIEW_0140.md#10-follow-up-f1f3-and-lookup-spacing). Claude reran **222 Python and 55 JavaScript tests**. The earlier seven contract checks cover unchanged contracts and were not repeated.

Claude confirmed the complete 390px hash, contained corner-table scrolling, padded columns, table-range wording, corrected subclause statuses and all five heading locations. The 45-page coefficient-study PDF has unchanged numeric content; Codex independently confirmed that its attached preview/results and fingerprint match the preceding run exactly. The prior full run at **02:10:29.858Z** (65/65, 127.485 seconds) and its independent all-cell numerical/seven-PDF review remain preserved in [the original evidence index](evidence/browser-0140-20261016.json).

A subsequent cosmetic print-only change extends the existing `break-after:avoid` rule from h2 to h3, so coefficient-corner headings request placement with their following tables. **18 report/archive tests pass**, and seven study plus 16 assessment HTML renderings differ only in that CSS selector. This later change has not had a browser/print run; inspect heading placement during the next normal report run rather than treating the earlier 65/65 result as coverage of it. The [current follow-up record](evidence/coefficients-0140-print-heading.json) separates this change from the closed findings. No new full-suite run is requested solely for this cosmetic edit. Engineering questions and the earlier chart y-axis cosmetic item remain open.

**Previous build: application 0.13.0 / engine 0.7.0 — browser check closed.** The corrected official full run at **2026-10-16T01:40:32.679Z** passed **60/60** in **99.600 seconds**, with zero skipped/flaky/unexpected results, no global errors, no retries and **60 empty browser-error logs**. Codex verified all 102 post-fix source hashes, the source PDF and unchanged normal database before making these documentation-only closure updates. The final run is preserved at `.work/verification/browser-0130-final-20261016T014032Z/`; [its evidence index](evidence/browser-0130-final-20261016.json) records the tested source and subsequent documentation hashes.

Claude's [independent review, §7](CLAUDE_REVIEW_0130.md#7-follow-up-corrected-build-f1f2) closes F1/F2. The formerly failing test now reaches and passes the 800 psi outside comparison, zero crack-face pressure, open coordinate requirement and a/t = 0.81 rejection. The new reference-library screenshot confirms the 9D/9F wording. Claude reran the full Python/JavaScript suites: **193/55 pass**. Other screenshots and PDFs were not re-inspected on this rerun because no calculation, report or chart code changed. The preceding 0.13.0 review supplies the six-report inspection, 588-value transcription check, prior plot F1/F2/S1 closure and 1600px layout evidence. Cosmetic N1 (y-axis labels scroll out of view at 390px), source qualification and engineering questions remain open. Codex verified the recorded evidence without launching a live browser/server.

The earlier official **59/60** run at **2026-10-16T01:27:33.915Z**, lasting **147.883 seconds**, remains preserved separately in [its evidence record](evidence/browser-0130-20261016.json) and `.work/verification/browser-0130-20261016T012733Z/`. Its failed disabled-versus-readonly assertion was corrected before the successful run above; the earlier result is not relabelled as passing.

**Reviewed 0.12.0:** the run at **2026-10-15T16:49:17.546Z** passed **56/56** in **89.268 seconds**, with no skipped/flaky/unexpected results, no global errors and 56 empty browser-error logs. Codex verified all 91 source hashes and archived the standard outputs at `.work/verification/browser-0120-20261015T164917Z/`. [Claude's review](CLAUDE_REVIEW_0120.md) found no data-integrity defect. F1/F2 plot visibility/readability and optional S1 focus restoration were implemented in 0.13.0 and are now closed by the subsequent review above.

**Previous reviewed build: application 0.11.0 / engine 0.6.0, with the F1 dialog-error follow-up.** The reviewed 0.11.0 build passed **51/51** at **2026-10-15T15:52:29.982Z** in **81.863 seconds**, with no skipped/flaky/unexpected tests, errors or retries and 51 empty browser-error logs. All 85 source files matched. Codex verified and archived the run; Claude independently reviewed the calculation/binding behavior, four printed reports and available screenshots. See [the review](CLAUDE_REVIEW_0110.md) and [browser evidence](evidence/browser-0110-20261015.json).

**The F1 follow-up is closed.** The focused desktop run at **2026-10-15T16:29:27.282Z** passed **2/2** in **5.808 seconds**, with zero skipped/flaky/unexpected results, no global/per-test errors or retries and two empty browser-error logs. All **86 post-fix source hashes** matched before this documentation update. Codex verified and archived the run and artifacts; Claude confirmed full error visibility at 1440px and 390px, the desktop dialog title/case/geometry, and every page of the 19-page manual-data report. The independent recalculation matched the report to nine significant figures. The synthetic case correctly remains outside the numerical envelope; its values are software fixtures, not table-validation evidence. See [the focused evidence](evidence/browser-0110-focused-20261015.json) and [review §7](CLAUDE_REVIEW_0110.md#7-f1-follow-up-focused-verification).

This is a **full 51-test baseline plus a focused post-fix 2-test run**, not a new full-suite execution. The earlier post-fix 43 JavaScript tests, syntax and collection checks also passed; the 176 Python tests and seven contract checks cover unchanged backend/helper code. No code changed while recording this closure. The original review and both browser records remain preserved. Full governing applicability and engineering acceptance remain open.

**Reviewed 0.10.0 build:** the run at **2026-10-15T15:01:05.481Z** passed **45/45** in **73.324 seconds**, with zero skipped/flaky/unexpected tests, no global/per-test errors or retries and 45 empty browser-error logs. All 79 frozen source files matched. Claude inspected all pages of all four PDFs and the narrow study report; the CD1-2 screenshot at 1440px closes the prior outside-diagram item. Codex verified and archived the run data and source hashes. See [the review](CLAUDE_REVIEW_0100.md) and [archived browser evidence](evidence/browser-0100-20261015.json). This closes browser verification for the tested 0.10.0 implementation. S1–S3 were confirmed resolved in the subsequent 0.11.0 review.

The current full suite contains **69 tests**. It generates eight PDFs, including `automatic-study-report.pdf`, `cylinder-coefficients-study-report.pdf` and `full-pressure-study-report.pdf`, each with archived JSON for source/lookup comparison. Plots are screen-only. Codex has not launched a live browser/server under the existing restriction. Historical results below qualify only their tested builds.

**Previous build: application 0.9.0 / engine 0.6.0.** The official desktop run at **2026-10-15T14:22:14.887Z** passed **42/42** in **65.402 seconds**, with zero skipped/flaky/unexpected results, no global/per-test errors or retries and 42 empty browser-error logs. Codex verified and archived the JSON/HTML reports and decoded attachments. All 72 implementation-manifest files and the source PDF matched before follow-up edits. Claude completed source/code review and inspected every page of both printed reports. **The browser check is closed for that tested implementation.** See [the evidence index](evidence/browser-090-20261015.json) and [independent review](CLAUDE_REVIEW_090.md).

Three presentation fixes followed the run: trace units cannot wrap, the outside schematic label occupies a separate row, and the fixed-input tag stays together. The focused desktop run at **2026-10-15T14:35:50.065Z** passed **3/3** in **7.632 seconds**, with zero skipped/flaky/unexpected results, no global/per-test errors or retries and three empty browser-error logs. Codex verified and archived the evidence; all 72 post-fix source hashes and the PDF matched before this documentation update. Claude inspected every page of both new PDFs and the 390px layout; Codex confirmed the repaired unit cells and narrow screenshot. See [the focused evidence](evidence/browser-090-focused-20261015.json) and [resolution](OUTSIDE_SURFACE_INCREMENT.md#review-findings-resolved). The executed command was:

```bash
bash scripts/verify-browser.sh --grep 'outside reproduction enforces|outside saved report|project revisions'
```

S1 and S3 are resolved; S2 is resolved at 390px. **At the time of this focused run, the outside diagram at 1440px was still unchecked. The later 0.10.0 review closes that item**, as recorded above. The focused result is not a full 42-test run of the post-fix build. No application or calculation change was made while recording it, and engineering acceptance remains open.

The following 0.8.0/0.7.0 entries are historical records. Their later 0.9.0 full run is recorded above.

The official **0.8.0 / engine 0.5.0** desktop run at **2026-10-15 07:36:23.200 UTC** passed **32/32** in **50.936 seconds**, with zero skipped/flaky/unexpected results, no global/per-test errors and 32 empty browser-error logs. Codex verified and archived the report and attachments, matched the implementation files to the pre-run manifest, and inspected the new-case and inventory screenshots. **The 0.8.0 browser check is closed for the tested implementation.** See [the evidence index](evidence/browser-080-20261015.json) and [Claude’s independent review](CLAUDE_REVIEW_080.md).

Review follow-up corrected one documentation error, documented the unchanged conservative ξ rule and removed a forced sidebar line break. The cosmetic edit postdates the successful run; JavaScript syntax passes, but its final wrapping has not been visually rerun. It can be spot-checked during the next normal desktop run. No numerical, API, storage or dependency changes were made. Engineering acceptance and full Part 9 applicability remain open. See [the resolution](DEMETHANIZER_INCREMENT.md#review-findings-resolved).

The earlier 0.7.0 27/27 baseline remains closed and archived in [its integration review](SAVED_STUDIES_INTEGRATION_REVIEW.md).

## Run from the development desktop

Use Terminal in the project folder. Node/npm and Python with the application dependencies are required. The desktop currently has Node 20 and Python 3.11; the normal launcher checks available Python dependencies.

```bash
cd "/Users/Jackie/Documents/ASME software"
npm install
npx playwright install chromium
bash scripts/verify-browser.sh
```

The runner uses `FFS_PYTHON`, a usable project `.venv`, or `python3`, in that order. For an explicit environment:

```bash
FFS_PYTHON="$PWD/.venv/bin/python" bash scripts/verify-browser.sh
```

For an observable browser run, append `--headed`. To run a single scenario, append `--grep "Example 9.5 derived"`. The suite launches its own FastAPI server and does not require `scripts/dev.sh` to be running. It does not connect to or reuse the development server on port 8787.

Each test gets a temporary `ffs-browser-test-*` directory, its own SQLite file and a separate actual server process on an OS-assigned loopback port. The process and database are cleaned up at the end. The restart test stops the process and opens the same test database in a new process. The normal `data/workbench.sqlite` is not used. The server harness refuses a database path outside its naming contract.

Playwright is pinned to [version 1.56.1](https://github.com/microsoft/playwright/releases/tag/v1.56.1). Its browser-runner configuration follows the [official test configuration documentation](https://playwright.dev/docs/test-configuration). The test fixture owns server lifecycle and database isolation. The desktop installation has now provided the dependencies and `package-lock.json`; later installs can use `npm ci` for the same dependency set.

### Node module-loading error

The original `.mjs` test configuration triggered Playwright's “Node.js 18.19 or higher” error on Node 20.0.0. That runtime lacks `node:module.register`, which the installed Playwright ESM loader checks. The configuration, browser fixtures and browser specs now use CommonJS (`.cjs`) to avoid that loader requirement. The application JavaScript remains unchanged.

To check that the configuration and all 69 tests load without launching Chromium or a server, preserving prior JSON/HTML reports:

```bash
bash scripts/verify-browser.sh --list --reporter=list
```

Then run `bash scripts/verify-browser.sh` for the actual browser checks. No dependency reinstall is needed for this configuration fix.

## Authored scenarios

| Scenario | Evidence checked |
|---|---|
| Example 9.5 and all eight Demethanizer cases (nine tests) | Rendered primary SIF and FAD values at both points; partial applicability status |
| Demethanizer property presets (six tests) | CD2-1, AB2-1 and all four outside cases: KIR source/Tref, US/SI equivalence and unevaluated disposition |
| Demethanizer coverage inventory | All eight cases selectable, outside cases labelled bounded report reproductions |
| Derived properties and units | Example 9.5 KIC/weld result, US/SI equivalence, temperature change, removal of stale charts/results |
| Applicability workflow | Review entry/binding, stale review after changing pressure, uncloseable source requirement, incompatible surface declarations blocked |
| Outside reproduction limits | Fixed geometry/polynomial, zero crack-face pressure, disabled unsupported profiles, manual surface binding, uncloseable coordinate gate and narrow layout |
| Outside archive workflow | Saved report records the basis; saved study reopens without calculation; outside PDF available for visual review |
| Manual coefficients and interaction | Invalid/missing entries, copied source rows, manual ξ binding, completed FAD and changed-geometry rejection |
| Project workflow | Project/draft, revisions, immutable saved runs, report content, print-media rendering, generated PDF, JSON export and comparison |
| Actual server restart | Saved snapshot and exact archived payload survive a new server process |
| Responsive layout | Reachable controls and no viewport overflow at widths 1440, 1024 and 390 across principal tabs |
| Complete study cases | Explicit temperature cases match standalone engine results exactly |
| Incomplete, blocked and invalid studies | Changed-pressure ξ requirements, depth coefficient requirements, blank values and case-labelled HTTP 422 errors |
| Manual study coefficients | Depth changes retain and invalidate the original geometry binding |
| Study case editing | Open/capture separation, explicit replacement, stable ID and renamed case |
| Study result staleness | Edits clear results/export and a late response cannot overwrite changed inputs |
| Study JSON export | Exact request/result/fingerprint payload, unsaved status and escaped labels |
| Study responsive layout | Controls reachable and case tables scroll at 1440, 1024 and 390 pixels |
| Study result plots (five tests, 0.12.0) | Exact recorded values/limits, missing and blocked cases, axis units, stale-result removal, preview/save/export isolation, mixed-unit archives, partial outside-envelope status, keyboard selection and 25 coincident cases at 390 pixels |
| Full inside pressure (four tests, 0.15.0) | Explicit mode and all Gi, original-mode restoration, US/SI and zero pressure, captured-case A1 requirements, saved terms/reference evidence and blocked heavy-wall case/PDF |
| Automatic coefficients and A–F inventory (five tests, 0.14.0) | Inside geometry and US/SI, surface-bound outside limits, saved depth-study corner provenance/PDF, published ξ exclusion and full inventory download |
| Supplied-source integration (four tests, 0.13.0) | Explicit Table 9.3 selection, source status, changed pressure/units, zero primary bypass, study save/lookup PDF, outside restrictions, manual domain guards and indexed default/override cap |
| Saved preview reload | Identical archived results; opening makes no calculation request |
| Saved project filtering and paging | Standalone/project records, ten-row pages, independent working study and assessment |
| Saved incomplete/blocked cases and copies | Missing-data messages retained; edited copy gets a new ID/source link without changing its source |
| Save failures and retries | 404/409/aborted requests preserve work and retry keys; late responses cannot relabel newer inputs |
| Editable-copy confirmation | Cancelling retains unsaved work; viewing an archive keeps the working study |
| Saved JSON | Exact GET payload, hashes and escaped labels |
| Saved-study server restart | Immutable record survives an actual new server process |
| Saved responsive layout | Save/list/view controls reachable at 1440, 1024 and 390 pixels |
| Lost save acknowledgement (new) | Commit succeeds but response is lost; retry returns the existing record with no duplicate |
| Destination change (new) | Project changes preserve the preview and invalidate saved status, including while a response is pending |
| Delayed archive open (new) | Newer edits or closing a saved view invalidate delayed opens and release busy controls |

Unexpected JavaScript errors, unexpected browser-console errors and HTTP 5xx responses fail the tests. HTTP 422 resource-console messages from invalid input scenarios retain the existing exception. The shared fixture additionally accepts an explicit `expectedResourceErrors` option: only the intentional saved-study failure scenarios opt into 404/409/`ERR_FAILED` messages, for the exact `/api/studies` path. Other scenarios and subpaths retain the normal checks. The UI behavior and HTTP responses are asserted in the scenarios; page errors and server 5xx always fail. All tests run serially with no retries by default.

## Read the results

```bash
npm run test:browser:report
```

Artifacts:

- `playwright-report/`: interactive HTML report and attachments.
- `test-results/results.json`: machine-readable results.
- Per-test output folders: final page screenshot and server/browser error logs; failure trace/screenshot when applicable.
- Project and outside workflow output: `calculation-report.pdf` and `outside-report.pdf`. Study-report output: `saved-study-report.pdf`, `outside-study-report.pdf`, and `manual-study-report.pdf`. The manual report exercises entered A0 rows and ξ; `automatic-study-report.pdf` adds recorded Table 9.3 provenance and has an attached archived JSON. All are generated by Chromium’s print rendering; inspect every page of all six on a full run.

A complete verification record for the current code needs all 65 scenarios to pass, review of screenshots and all seven report PDFs, and any necessary corrections followed by rerunning affected tests. Inspect `study-plots-mixed-desktop`, `study-plots-wide-columns`, `study-plots-partial-outside-envelope` and `study-plots-narrow-25-cases` for readable ticks/titles and visible selected markers. Check `registered-source-library`, `indexed-default-cap` and the automatic-study PDF against its archived JSON. Also inspect the cylinder lookup and A–F inventory screenshots at desktop/narrow widths and every page of the cylinder-coefficients study PDF against its attached archive. Screenshot capture and PDF generation alone do not establish visual quality. This suite covers Chromium; Safari/WebKit and Firefox compatibility require additional execution if those browsers are supported for release. Native print-dialog behavior is not covered by Chromium PDF generation.

For manual inspection, start `bash scripts/dev.sh`, open `http://127.0.0.1:8787`, repeat the same scenarios, and record browser/version, application/engine version, date, findings and artifacts. Do not mark the browser gate closed solely because the page opens.

## Recorded execution and remaining review

### Saved studies

The corrected official rerun passed all 27 tests. [evidence/browser-070-final-20261015.json](evidence/browser-070-final-20261015.json) indexes the final JSON, decoded attachments and source copies in `.work/verification/browser-070-final-20261015T071558Z/`. Codex verified all counts/errors/logs and confirmed the application sources match the earlier 0.7.0 evidence; the saved-study spec differs only by the fixture tuple fix. Its two formerly failing scenarios now pass and their final screenshots show the expected unsaved/current and recovered-saved states. Claude's updated [review note](CLAUDE_REVIEW_070_BROWSER.md) resolves the finding. No code changed during final evidence review. The browser check is closed; separate code review, engineering acceptance and full Part 9 applicability are not established by this verification.

The earlier official 0.7.0 attempt took 49.712 seconds, with 25 expected passes, two unexpected failures, zero skipped/flaky results and no global errors. Codex checked the two fixture-parsing failures and the 25 passing scenarios' empty browser-error attachments. [evidence/browser-070-20261015.json](evidence/browser-070-20261015.json) indexes the preserved report and attachments in `.work/verification/browser-070-20261015T070635Z/`. The one-line fix and actual fixture-loader regression resolved that defect. Scratch-copy results supported the diagnosis; closure relies on the corrected official run above.

The earlier 24-test run reported in [Claude's completion note](CLAUDE_SAVED_STUDIES_COMPLETION.md) is verified and preserved separately. [evidence/browser-saved-studies-20261015.json](evidence/browser-saved-studies-20261015.json) records its counts, hashes and archived attachments. The original report and decoded images/logs are under `.work/verification/browser-saved-studies-20261015T064543Z/`. Codex inspected the saved-record desktop and narrow screenshots. Those records predate the application 0.7.0 fixes and added scenarios.

### Earlier preview integration

The owner ran the full suite successfully after the CommonJS compatibility fix. Codex inspected the saved JSON results and all nine browser-error attachments, which are empty. The evidence manifest with SHA-256 hashes is [evidence/browser-20261015.json](evidence/browser-20261015.json). A local copy of the original results and attachments is retained in `.work/verification/browser-20261015T054547Z/`, so a later test run does not erase this baseline evidence.

The initial print review found overly narrow applicability columns and wrapped numerical values in the interaction table. `backend/reports.py` now uses fewer columns, transposed coefficient rows and nonwrapping numerical cells. Claude's subsequent 16-test run exercised that revised code, and Claude reported inspecting all ten PDF pages with no split numerical values. The completion note identified missing inline temperature units, now corrected for both Tref and assessment temperature in US and SI reports.

Codex verified the 16-test JSON results and all 16 empty browser-error logs, and inspected the desktop and narrow Studies screenshots. The new evidence manifest is [evidence/browser-studies-20261015.json](evidence/browser-studies-20261015.json); original results and attachments are archived at `.work/verification/browser-20261015T060602Z/`. The initial nine-test manifest remains separate. Claude's detailed print review is recorded in [CLAUDE_COMPLETION.md](CLAUDE_COMPLETION.md).

After the final integration edits, the owner successfully reran the affected desktop checks:

```bash
bash scripts/verify-browser.sh --grep 'blank values|project revisions'
```

Both scenarios passed in 5.896 seconds, with no skipped, unexpected or flaky results, no global errors, and empty browser-error logs. Codex rendered the newly generated report using PDFKit and visually inspected pages 5, 6 and 9. Reference temperature displays 51 °F and assessment temperature displays 60 °F; the interaction and trace numbers remain unbroken. The Python tests separately verify both US and SI HTML values. The evidence manifest is [evidence/browser-integration-20261015.json](evidence/browser-integration-20261015.json), with local artifacts at `.work/verification/browser-20261015T062023Z/`. This closes the final targeted integration check without claiming that all 16 scenarios were rerun after the last edits.

The earlier agent-side dependency, local-server and browser-preview restrictions remain documented in VALIDATION.md; they are separate from the successful desktop execution. No alternate browser surface, proxy, or policy workaround was attempted. Future browser regression runs should use the normal desktop environment or an authorized CI environment with local process/network permissions.
