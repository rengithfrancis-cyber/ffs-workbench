# Automatic cylinder coefficients and A–F inventory

**Subsequent 0.15.0 work:** the selected full inside-pressure expression and paired reference-stress branch are now implemented; see [the pressure increment](PRESSURE_SOLUTION_INCREMENT.md). The 0.14.0 source, review and test record below remains historical. Table datasets are unchanged.

Application **0.14.0**, engine **0.8.0**, applicability register **0.4.0**, study report template **1.0.3**. SQLite schema 3, study/archive envelopes and dependencies are unchanged.

## Delivered behavior

The coefficient source selector now offers automatic Table 9B.12 for inside templates and Table 9B.13 for outside templates. Each calculation resolves its own geometry ratios; inside dimensions become editable, including generated depth-study cases. Manual and original-example modes remain available. Published example ξ cannot be reused with automatic coefficients: select automatic Table 9.3 or supply reviewed manual ξ bound to current Lr/X.

Results record both seven-term coefficient rows, dataset/source hashes, requested/evaluated coordinates, interpolation corners, raw corner rows, weights, printed ratio labels and any numerical snap. The editor shows lookup details after calculation and clears them on edits. Immutable runs and studies retain the evidence; opening, exporting or printing an archive does not recalculate it. Reports render recorded evidence, including older archives without these new fields.

The Reference library now shows the [full Part 9/A–F inventory](COVERAGE_INVENTORY.md), with all seven area summaries, 101 named solution identifiers and the complete JSON download. Read-only APIs support area/type filtering and pagination. This is a source coverage backlog; equation-level implementation mapping remains in progress.

## Source and extraction

Source: supplied `API 579-ASME-FFS-1_2021.pdf`, SHA-256 `1935bc585d0e1987a73e60b54d98e26b9c1a53c28dd43de99ff5ce16f8545a66`. Publication status remains **unverified**; the owner answered “Publication status unknown” and the pages carry the committee-use footer.

| Dataset | PDF pages | Printed pages | Nodes | Numerical coefficients |
|---|---|---|---:|---:|
| Table 9B.12, inside | 599–615 | 9B-75–91 | 420 | 5,880 |
| Table 9B.13, outside | 616–632 | 9B-92–108 | 420 | 5,880 |

Both grids have 12 t/Ri × 7 a/c × 5 a/t nodes, with seven polynomial terms for each of G0 and G1. The stored `a0`/`a1` arrays denote the A terms belonging to G0/G1, not two already-evaluated influence factors. All 11,760 numerical cells agree between reconstruction using G-row baselines and a separate full-column vertical ordering of the PDFKit word positions. All 840 node bindings and registered rows match that reconstruction. This is an internal consistency check using one PDF extractor, not independent engineering validation.

Codex rendered all 34 pages and inspected page layouts, headers, representative values, interpolation notes and unusual labels. It was not an independent manual re-entry of every cell. Claude subsequently checked all 11,760 values using Apple OCR on rendered pages, resolving OCR disagreements visually; see the review record below. Reproducible extraction/check tools are `scripts/extract_cylinder_words.swift` and `scripts/verify_cylinder_transcription.py`; extracted words, parsed nodes, verification logs and page renders are frozen with this increment.

Axes use the printed fraction when one is supplied, including 1/60 and 1/3, instead of silently substituting rounded labels 0.01667 and 0.3333. Raw labels remain attached to nodes. PDF 615 prints `3.03.0` beside `(3/1)`; the explicit fraction gives 3. PDF 614 has an incomplete parenthesis in a fraction. PDF 630 repeats `(2.5)` without a fraction; the decimal 2.5 is used. These interpretations remain reviewable.

## Interpolation and limits

The table endnotes on PDFs 615/632 permit interpolation of Gi in t/Ri, a/c and a/t. They do not specify linear order. This implementation uses trilinear interpolation of each A term at adjacent nodes. At a fixed crack-front angle, polynomial evaluation is linear in A, so this commutes with interpolation of Gi. Trilinear order and the exact-fraction convention are recorded project choices. Independent arithmetic/transcription review has completed; engineering approval remains open.

Exact nodes return the printed rows. Faces/edges use only their nonzero-weight corners. Roundoff within relative 1e-12 or absolute 1e-14 of a node snaps to that node and is recorded; broader extrapolation is rejected. Dataset integrity failure does not fall back to example or manual rows.

Data coverage includes a/c up to 2, but the calculation engine remains restricted to **0 < a/t ≤ 0.8, 0.03125 ≤ a/c ≤ 1, 0 < t/Ri ≤ 3**, at base/edge positions. Long-flaw extensions and other front locations are not enabled. KCSCLE1 retains the G0-only pressure approximation; computing A1 does not implement full Eq. 9B.187. Complete pressure loading is the next increment.

Outside templates still require original report geometry and primary polynomial, uniform secondary/residual profiles and zero crack-face pressure. Automatic lookup does not resolve the FEA coordinate-origin question. The source and outside-coordinate applicability gates remain open; all assessment dispositions remain `not_evaluated`.

## Numerical comparisons and compatibility

All nine existing original-mode examples match frozen engine 0.7.0 **exactly** for points, Lr, trace, FAD, material, stress profiles, primary loading and resolved inputs. Engine/register versions and current fingerprints intentionally change. A frozen engine-0.7.0 saved-study fixture joins the older compatibility fixtures; opening/reporting these records keeps their original values and versions.

Example 9.5's automatic A0 row matches its published row exactly, with unchanged stress intensities. The Demethanizer rows differ slightly: maximum absolute A0 difference is about 1.16e-5; A1 is about 4.67e-5. With automatic Table 9.3 held constant in both runs, the largest base-Kr difference is about 7.29e-7. The detailed comparisons are retained as evidence, **not passing tolerances**. Printed geometry/axis precision and the original workbook's numerical conventions need reconciliation before claiming exact reproduction by the new provider. Existing example rows were not altered to make these comparisons pass.

## Initial implementation verification

- 219 Python tests pass, including all 840 exact nodes, independently worked interior arithmetic, boundaries, invalid inputs, surface binding, US/SI results, archive/report behavior and inventory APIs.
- 55 JavaScript tests and seven frontend/API contract checks pass.
- JavaScript/Python syntax checks pass; **65 browser scenarios collect**. Five new scenarios cover automatic geometry, outside restrictions, a saved depth study/report, explicit ξ mode and inventory export.
- At the initial freeze, live execution and all-page inspection were pending. The subsequent 65/65 run and seven-PDF review are recorded below; older evidence remains preserved.

Initial checks caught two transcription typos in the independent test's expected values, stale fixtures/version expectations and old help-text assertions. Those were corrected against source/current behavior. Static workflow review also found and fixed the inside geometry editor's old manual-only unlocking condition. The final evidence manifest records the checks and frozen source.

See [Claude's handoff](CLAUDE_REVIEW_0140_HANDOFF.md) and [evidence manifest](evidence/coefficients-0140.json). Source publication/corrections, interpolation approval, full Level 2 eligibility, discontinuities, outside coordinates and material evidence remain open engineering work.

## Review findings and follow-up

Claude’s [0.14.0 review](CLAUDE_REVIEW_0140.md) reports no numerical, transcription, provenance or archive defect. The official run started at **2026-10-16T02:10:29.858Z**, passed **65/65** in **127.485 seconds**, and has 65 empty browser-error logs with no skipped, flaky or unexpected tests or retries. All 117 frozen source hashes matched before the follow-up. Codex verified and archived the reports and attachments in [the browser evidence index](evidence/browser-0140-20261016.json). Claude inspected all seven PDFs, including every page of the 45-page coefficient-study report, and checked all 11,760 coefficient values, 840 exact nodes and 4,000 independently interpolated points.

Implemented review fixes:

- **F1:** lookup metadata can wrap the full dataset hash at narrow widths. Reports now say `Source pages 599–615 (table range)` or `616–632 (table range)` instead of listing range endpoints as separate pages. Saved provenance is unchanged.
- **F2:** partial implementation status is assigned per clause, never inherited from a parent. Unimplemented eligibility, constraint, flaw characterization/interaction, limiting size, remediation and monitoring procedures now remain explicit gaps. Actual formula sections that cite references are no longer labelled reference-only.
- **F3:** the heading parser rejects wrapped cross-references. The three reported locations are corrected, along with the same parser defect at 9.10 and 9F.3. Ten equation parent links and two work-package assignments are corrected. No source identifier was removed.
- **N1 (lookup spacing):** scoped padding, alignment and row separators improve the two lookup tables; numerical columns retain local horizontal scrolling. The separate, earlier chart y-axis scrolling cosmetic item is unchanged.

Inventory data is now **1.0.1**. Application/engine/report versions, coefficient datasets, calculation code, request contracts, fixtures and archive schema are unchanged. After the fixes, **222 Python tests and 55 JavaScript tests pass**, changed-file syntax passes, inventory regeneration is deterministic and **65 browser tests collect**. Three new Python regressions check status boundaries and source-heading parsing/locations. Existing report/browser scenarios now check page-range wording, complete narrow hash layout and corrected exported clauses. The first syntax-check command treated browser ESM as CommonJS; rerunning in module mode passed without an application change. The seven earlier frontend/API contract checks were not repeated because those paths did not change.

Claude subsequently ran the **full 65-test suite**, rather than the requested three focused scenarios. The post-fix run started at **2026-10-16T02:36:16.773Z**, took **101.776 seconds**, and passed **65/65** with 65 empty error logs, no skipped/flaky/unexpected tests, no errors and no retries. All 117 [post-fix source hashes](evidence/coefficients-0140-review-fixes.json) matched before and after. Codex verified and archived the run in [the final browser evidence](evidence/browser-0140-final-20261016.json). The original full run remains separate. **F1, F2, F3 and lookup-spacing N1 are closed** under [Claude’s §10 review](CLAUDE_REVIEW_0140.md#10-follow-up-f1f3-and-lookup-spacing). Claude also reran 222 Python and 55 JavaScript tests. The corrected PDF page ranges, unchanged numeric content and identical saved study preview/fingerprint were confirmed; Codex independently compared the attached previews exactly.

Reconciliation lead from Claude: using rounded 0.01667 instead of 1/60 improves agreement with the cylinder example rows to about 7e-7, but worsens nozzle agreement (up to about 9.2e-5). This does not establish the workbook convention; no axis, source row, tolerance or calculated value was changed. Source publication/corrections, engineering approval of interpolation, full pressure Eq. 9B.187, selected 9C branches and full applicability remain open.

## Print-heading follow-up

The final review noted a pre-existing orphaned “Coefficient corner 1” h3 at the bottom of PDF page 21, with its table on page 22. Codex rendered the archived page and confirmed the observation. The shared print CSS already applied `break-after:avoid` to h2; it now applies to h2 and h3. No content, calculation, version, archive or test definition changed.

After this one-selector change, **18 existing report/archive tests pass**. Comparing seven archived/fixture study reports and 16 assessment renderings against the frozen reviewed renderer gives byte-identical HTML apart from that selector. Records remain unchanged and no recalculation occurs. The full 222/55 unit results and 65/65 browser result above belong to the reviewed pre-selector source; they were not repeated for this print-only edit.

This is not yet a visually verified print fix. Inspect the coefficient-corner heading and first table row on the same page in the next normally generated report, checking all lookup sections for awkward breaks. No alternate live browser/server route was used and no additional full-suite rerun is requested solely for this cosmetic rule. [The current manifest](evidence/coefficients-0140-print-heading.json) records the exact delta and checks; [the handoff](CLAUDE_REVIEW_0140_HANDOFF.md) records the next visual spot-check. The earlier chart y-axis cosmetic item and engineering questions remain unchanged.
