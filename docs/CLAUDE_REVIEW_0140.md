# Claude review: 0.14.0 automatic cylinder coefficients and A–F inventory

This review was requested in [CLAUDE_REVIEW_0140_HANDOFF.md](CLAUDE_REVIEW_0140_HANDOFF.md) and done in the reviewer role set by [AGENTS.md](../AGENTS.md). I did not edit any code, test, data, fixture, dependency, shared plan or engineering record. Checks used temporary databases and my session scratchpad. Before the run I copied the standard outputs, which held the closed 0.13.0 60/60 run, to my scratchpad.

The scope is application 0.14.0, engine 0.8.0, register 0.4.0 and study report template 1.0.3.

- **Files:** all **117** files in [evidence/coefficients-0140.json](evidence/coefficients-0140.json) match, checked before the browser run and again after all checks.
- **Source PDF:** SHA-256 `1935bc58…8545a66`, as recorded.

**Summary:** I found no numerical, transcription, provenance or archive-integrity defects.

- **Transcription:** an independent OCR transcription confirms all **11,760** coefficient values and every row label.
- **Interpolation:** my own trilinear implementation reproduces the provider exactly.
- **Browser:** the desktop run passed **65/65**.
- **Findings:** three low-severity findings (F1–F3) and one cosmetic note.

## 1. Verification run

- **Browser:** `bash scripts/verify-browser.sh`, full suite with default reporters.
  - Start **2026-10-16T02:10:29.858Z**, duration 127.5 s.
  - **65 passed**: 0 skipped, 0 unexpected, 0 flaky, no global errors.
  - All 65 `browser-errors` attachments are empty.
- **`FFS_DB_PATH=<temp> python3 -m unittest discover -s tests`:** **219 tests, OK**.
- **`npm run test:unit`:** **55 pass**.
- I did not re-run Codex's seven contract checks or its syntax checks.

## 2. Tables 9B.12 and 9B.13 (PDF 599–632): independent transcription

**Method.** I chose an extractor that does not use the PDF text layer that Codex's PDFKit-word reconstruction relies on.

- **First pass:** I rendered each of the 34 pages at 5× and ran **Apple Vision OCR** on the images.
- **Second pass:** I OCR'd the coefficient area again in four narrow column strips at 7×.
- **Alignment:** OCR rows were matched to dataset rows in page order by content, using a monotone alignment. Every one of the 7 A-columns was then compared as an exact decimal value.

**Results:**

| Check | Result |
|---|---|
| Cells read exactly equal to the dataset by at least one pass | **11,760 / 11,760** |
| Cells where both passes read something different | **0** |
| First-pass disagreements resolved | 32 dropped minus signs, all confirmed negative by the strip pass. Three misreads: PDF 602/609, 11.01459 vs −11.014593; PDF 612, OCR −11.034145 vs dataset **−11.034445**; PDF 628, OCR 0289217 vs **0.1870117**. I inspected the last two visually; the PDF shows the dataset values. |
| a/t labels (671) and a/c labels (168) vs node ratios | all consistent |
| t/Ri labels (316 OCR tokens) | consistent. The only flags were OCR garbles of "(1/10)", "(1/1)" and "(2/1)" and my parser's handling of "(1.5/1)". |

- **Grid:** each table has 12 t/Ri × 7 a/c × 5 a/t = 420 nodes, each with 7 A0 and 7 A1 terms. The title on PDF 599 and PDF 616 identifies the surface: inside for 9B.12, outside for 9B.13.

**Unusual labels, inspected visually:**

- **PDF 615:** the t/Ri cell reads "3.03.0 / (3/1)". Using 3 is the only sensible reading.
- **PDF 630:** reads "2.5 / (2.5)" with no fraction, so 2.5.
- **PDF 614:** reads "(2.5/1" with an incomplete parenthesis.
- **1/60 and 1/3:** both are printed beside the rounded labels 0.01667 and 0.3333.
- **Records:** the dataset keeps the raw labels for every node.

**Table notes (PDF 615 and 632, my render):**

1. Interpolation of Gi "may be used for intermediate values of t/Ri, a/c and a/t".
2. At φ = 0°, Gi = A0.
3. At φ = 90°, Gi = ΣAn.

The notes don't specify an interpolation order. Interpolating each A term linearly is equivalent to interpolating Gi at a fixed angle, because Gi is linear in A. The trilinear order and the exact-fraction axis convention are therefore correctly recorded as project choices still needing review.

## 3. Interpolation arithmetic and limits (`backend/ffs/cylinder_tables.py`)

- **Exact nodes:** all 840 nodes return their printed rows with one corner of weight 1, for both surfaces.
- **Interior points:** at 2,000 random points per surface, my own trilinear implementation agrees within 1e-11.
- **Faces:** they use only corners with non-zero weight. For example, t/Ri = 0.5 uses the two corners at 1/3 and 1.
- **Snapping:**
  - 1/60 × (1 + 5e-13) snaps to 1/60, and the snap is recorded in `snapped_axes`.
  - The rounded label 0.01667 does **not** snap. It interpolates with weights 0.9999 on 1/60 and 0.0001 on 0.05.
- **Refusals:**
  - Values beyond the grid on every axis are refused: t/Ri 3.0001, a/c 2.01, a/c 0.03 and a/t 0.81.
  - So are negative, NaN, boolean and missing keys.
  - If the dataset hash fails, there is no fallback.
- **Engine limits still in force:**
  - a/c > 1 and long-flaw geometries return 422.
  - a/t > 0.8 returns 422 on `/api/calculate`, `/api/assessments` and inside studies; in a study it is a blocked case.
  - Outside geometry changes return 422 in automatic mode.
  - CD1-2 at 800 psi in automatic mode keeps pc = 0 and `outside_coordinate_source` at `requires_review`.
- **Published ξ:** published ξ is refused with automatic coefficients (incomplete, "Enter manual ξ"), because `published_lookup_allowed` requires example mode.
- **Pressure approximation:** the KCSCLE1 G0-only limitation is still displayed.

## 4. Example comparisons and reconciliation

| Case | max dA0 | max dA1 | Kr difference, Table 9.3 held constant |
|---|---|---|---|
| Example 9.5 | **0** (exact node) | n/a | 0 |
| CD1-1 | 2.4e-6 | 2.9e-6 | 6.5e-7 |
| AB1-1 | 6.5e-6 | 4.7e-5 | 4.5e-7 |
| CD2-1 | 1.3e-6 | 2.4e-6 | 6.7e-7 |
| AB2-1 | 1.2e-5 | 4.2e-5 | 4.3e-7 |
| CD1-2 / CD2-2 | 4.6e-6 / 3.2e-6 | 4.4e-7 / 3.3e-7 | 7.0e-7 / 7.3e-7 |
| AB1-2 / AB2-2 | 4.6e-6 | 1.1e-6 | 3.7e-7 / 3.8e-7 |

- Lr is identical in every case.
- These values agree with Codex's comparison: largest A0 difference about 1.16e-5, A1 about 4.67e-5, and Kr about 7.3e-7.

**Reconciliation lead (not a fitted claim).** I re-ran the Demethanizer interpolation using the printed rounded labels 0.01667 and 0.3333 in place of 1/60 and 1/3, without changing any data.

- **CD cases** (t/Ri ≈ 0.0218, interpolated against the 1/60 node): the largest difference falls from up to 4.6e-6 to about **7e-7**.
- **AB cases** (t/Ri ≈ 0.546, against the 1/3 node): the difference grows to as much as 9.2e-5.
- **Rounded ratios:** rounding the geometry ratios to 4–6 decimal places makes every case worse.

This suggests the source workbook used the rounded 0.01667 label for the cylinder cases, but it does not explain the nozzle (AB) rows. I recommend recording it as a reconciliation lead and keeping the exact fractions, as Codex did. Do not change the axes to fit.

## 5. Provenance, archives and reports

- **Study archive check.** I compared `cylinder-coefficients-study-archive.json` with the dataset.
  - Cases: baseline (1 corner), 0.21 in (4 corners: 0.9025 / 0.0475 / 0.0475 / 0.0025) and 0.25 in (0.5625 / 0.1875 / 0.1875 / 0.0625) are calculated. The 0.81 in case is blocked by the a/t domain.
  - Each archived corner's raw A0 and A1 rows equal the dataset node.
  - The weights sum to 1.
  - Recombining the corners reproduces the stored A terms with a difference of 0.
  - The requested coordinates equal the recorded geometry.
  - The 0.21 in result (Lr 0.447171869) matches my 0.11.0 recomputation of the same geometry.
- **No recalculation.** I patched `_calculate` and `lookup_coefficients` to fail, then opened and reported the new archive and the 0.7.0 and 0.6.0 fixtures.
  - GET returned each archive unchanged and the reports rendered.
  - The older reports correctly show no coefficient-lookup section.
  - The database hash was unchanged.
- **Snapshot route:** `/api/assessments` with automatic coefficients saves the lookup. Its report includes the corner sections and the dataset hash.
- **`printed-cylinder-coefficients-study-report.pdf`** (45 pages), checked against the archive:
  - Header: engine 0.8.0, template 1.0.3, fingerprint `19f87692…599437`.
  - The overview separates the three calculated cases from the blocked one.
  - For each calculated case there is a lookup evidence table (pp. 9, 21, 35): dataset and source hashes on one line, interpolation and axis caveats, snapped axes, requested and evaluated ratios to 10 significant figures, and header notes on 3.03.0 and the incomplete labels.
  - Each corner then has its PDF page, weight, ratios, printed label and all 7 A0/A1 terms (pp. 22–23). I compared corner 1 against the archive.
  - The blocked case (pp. 43–44) shows the domain message, "No Lr … is inferred", its recorded inputs and settings, and no results.
  - Units and numbers are unbroken. See F1 for the "Source pages" field.
- **The other six PDFs:** I compared each with my 0.13.0 renders after removing IDs and hashes. The calculation, outside, saved-study, outside-study, manual-study and automatic-study reports differ only in version numbers and new hashes, plus intended wording changes:
  - "Select automatic cylinder tables or manual coefficients for this geometry" replaces "…full coefficient tables are not yet connected".
  - "Manual coefficients are user-supplied and not independently verified".
- **No numeric changes:** in all six, no decimal value was added or removed.

## 6. A–F inventory (PDF 455–936)

- **Equations:** I extracted all text from PDFs 455–936 myself. The label sequences are complete with no gaps and match the inventory's 722 equation entries:

  | Area | Labels |
  |---|---|
  | 9 | 9.1–23 |
  | 9B | 9B.1–300 |
  | 9C | 9C.1–124 |
  | 9D | 9D.1–65 |
  | 9E | 9E.1–32 |
  | 9F | 9F.1–178 |

- **Solution codes:** the parenthesized codes in the source are 50 K codes and 50 R codes. They agree with the inventory's 101 solution entries; the extra one is KNCC2. In the body text KNCC is unpaired and RNCC2 has no K partner, which confirms the recorded naming discrepancy.
- **Totals:** the inventory holds 682 clauses, 57 tables and 90 figures, and the status counts add up to 1,652. I did not independently re-enumerate the 254 contents headings, the tables or the figures.
- **Status counts:** 835 not implemented, 722 mapping pending, 49 partial, 43 reference only, and 3 implemented pending review (Tables 9.3, 9B.12 and 9B.13). The document and the UI say plainly that 1,652 is a backlog, not a completion measure.
- **Problems:** some statuses are inflated and some clauses are anchored to the wrong text (F2, F3).

## 7. Screenshots

- **`cylinder-lookup-desktop` (1440 px):**
  - Example 9.5 with automatic Table 9B.12 is shown at a = 0.3 in. The depth field became editable, which the test asserts.
  - The lookup panel shows the dataset, SHA-256, unverified status, "Snapped axes: None", the interpolated A0/A1 terms and four page-602 corners at 0.25 each.
  - The G0-only caveat and the published-ξ restriction are shown.
  - The test confirms that the lookup panel disappears when an input is edited.
- **`outside-cylinder-lookup`:**
  - CD1-2 with automatic Table 9B.13 shows 8 corners on pages 619–620.
  - The text states that outside cases keep their original geometry and stress restrictions, and that geometry changes are blocked.
  - Automatic Table 9.3 gives Kr 0.833583 / 0.384377.
- **`af-inventory-desktop`:**
  - The Annex coverage card is updated: 9B now reads "Automatic Tables 9B.12/13…".
  - The new "Part 9 / A–F coverage inventory" card shows "1652 SOURCE ITEMS" and an area table matching §6.
  - It has the JSON download and a collapsed named-solution list, with the backlog caveat.
- **`af-inventory-narrow` (390 px):** the cards stack, the area table fits, and there is no page overflow.
- **`cylinder-lookup-narrow` (390 px):** the corner table sits in a horizontal scroll container, but the **SHA-256 is clipped** (F1).

## 8. Findings

### F1: at 390 px the dataset hash in the lookup panel is clipped, and the reports' "Source pages" field is ambiguous (low; readability)

- **Where:** `web/app.js:420`, where the hash is inside `<p class="plain-note mono">` with no wrapping rule; and `backend/reports.py:139`.
- **Observed, narrow screen:** in `cylinder-lookup-narrow` the hash ends at "…4114e8dd", and the rest is cut off at the card edge. The handoff asks for hashes to be readable at 390 px.
- **Observed, reports:** "Source pages" prints `599, 615` (the dataset's `pdf_pages` range ends) next to corner pages of 602. It reads as two specific pages.
- **Proposed fix:**
  - Add `overflow-wrap:anywhere` to that note, or put the hash in a `scroll-table` / `<code>` block that wraps.
  - Render the range as "599–615 (table range)".
  - A narrow-width assertion that the hash's `scrollWidth` is no more than its `clientWidth` would cover it.

### F2: inventory status is inherited by sub-clauses that aren't implemented (low; status accuracy)

- **Where:** `backend/ffs/data/coverage_2021.json`, as shown in `docs/COVERAGE_INVENTORY.md` and the API.
- **Observed:** these sub-clauses are marked `partial` because their parent is, although the engine implements none of them:

  | Clause | Content | Actual state |
  |---|---|---|
  | 9.4.3.1 | Level 2 eligibility | The source gate keeps this open |
  | 9.4.3.3 | Annex 9H constraint | Not implemented |
  | 9.4.3.4 | Alternative SIF modification | Not implemented |
  | 9.4.3.5 | Limiting flaw size | Not implemented |
  | 9.4.3.6 | Actions on failure | Not implemented |
  | 9.3.6.4 / 9.3.6.5 / 9.3.6.6 | Branched cracks, multiple flaws, recategorization | The remaining-work text itself says "single-flaw dimensions only" |
  | 9.8.3 / 9.8.4 | Remediation, in-service monitoring | Reports do not cover these |

- **Expected:** for a list meant to report coverage honestly, `partial` should mean that some executable part of that clause exists.
- **Proposed fix:** set the status per sub-clause, and use `not_implemented` (or `reference_only`) where nothing executes. Keep the parent as `partial`.

### F3: three clauses are anchored to line-wrapped cross-references instead of their headings (low; inventory accuracy)

- **Observed:** a cross-reference that wraps onto the start of a line was treated as a heading. Each entry gets a wrong title and an extra page:

  | Entry | Inventory title | Pages listed | Real heading |
  |---|---|---|---|
  | `clause:9B.14.3` | "or 9B.14.4." | [533, 567] | PDF 567 only |
  | `clause:9B.5` | "for d1/t = 0.25 and d1/t = 0.50." | [539, 545] | PDF 545, "Stress Intensity Factor Solutions for Cylinders" |
  | `clause:9F.4.7.2` | "or 9F.4.7.3, as applicable…" | [891, 893] | PDF 893, "Effect of Tramp Elements…" |

- **Proposed fix:** fix the three entries. Make the generator reject heading candidates whose text starts with "or", "and", "for" or a lower-case word, or that sit mid-paragraph. Then re-run its reconciliation. I didn't check whether similar wrapped references affect figure or table entries.

### N1: lookup tables are cramped (cosmetic)

The A0/A1 and corner tables in the editor's lookup panel have almost no column spacing at 1440 px (for example "-9.588626525 -4.213683375"). Adding cell padding would help. The plot y-axis note from 0.12.0/0.13.0 is unchanged.

## 9. Engineering questions (open; not software defects)

- **Source:** publication status and corrections for the supplied 2021 copy.
- **Coefficient interpolation:** approval of trilinear interpolation and the exact-fraction convention, including the 0.01667-label lead in §4 for the Demethanizer CD rows.
- **Pressure loading:** full Eq. 9B.187 (the next increment); KCSCLE1 still uses the G0-only approximation.
- **Unchanged items:**
  - Bilinear interpolation of Table 9.3.
  - Level 2 eligibility (9.4.3.1 → 9.2.2(e)(1)).
  - Discontinuities.
  - Outside FEA coordinates.
  - Tref and the material basis.
- **Inventory:** rule-level decomposition and mapping each equation to code remain open.

The passing tests, the independent transcription and the inventory reconciliation do not establish engineering acceptance or complete Part 9 applicability.

## 10. Follow-up: F1–F3 and lookup spacing

Requested in the updated [handoff](CLAUDE_REVIEW_0140_HANDOFF.md). Before the run I copied the standard outputs, which held my 65/65 run, to my scratchpad.

- **Files:** all 117 files in [evidence/coefficients-0140-review-fixes.json](evidence/coefficients-0140-review-fixes.json) match, checked before and after. The source PDF hash is unchanged.
- **Browser:** I ran the **full suite** rather than the focused three tests, using `bash scripts/verify-browser.sh` with default reporters.
  - Start **2026-10-16T02:36:16.773Z**, duration 101.8 s.
  - **65 passed**: 0 skipped, 0 unexpected, 0 flaky, no global errors.
  - All 65 `browser-errors` attachments are empty.
- **Unit suites:** `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests` gives **222 OK**. `npm run test:unit` gives **55 pass**.

**F1 is resolved.**

- **Code:** `web/app.js:420` adds the `coefficient-lookup-meta` class, with `overflow-wrap:anywhere` in `web/styles.css`. `backend/reports.py:139` now prints the range with an en dash and "(table range)".
- **`cylinder-lookup-narrow` (390 px):** the full 64-character dataset hash wraps onto two lines and is completely readable. The A0/A1 table fits. The corner table scrolls inside its own container with no page overflow.
- **`printed-cylinder-coefficients-study-report.pdf`** (45 pages):
  - "Source pages" reads **599–615 (table range)** in all three lookup sections. The old "599, 615" no longer appears.
  - Comparing decimal values with my previous render, **none were removed or added**.
  - The attached archive's results and study hash are identical to the earlier run.

**N1 is resolved.** In `cylinder-lookup-desktop` both lookup tables now have padded, right-aligned monospace columns with row rules, and they read clearly.

**F2 is resolved.** Inventory 1.0.1 keeps 1,652 entries: 722 equations and 101 solution IDs, with unchanged IDs.

- **Status changes:** 41.
  - The previously inflated sub-clauses are now `not_implemented`: 9.3.6.1–6, 9.4.3.1, 9.4.3.3–6 and 9.8.1/3/4.
  - Executable children stay `partial`. Examples are 9B.14.2, 9B.14.3 (the endpoint equations 9B.274–280) and 9B.2.2.3.
  - 9B.14.4 is now `not_implemented`. I checked PDF 567: it is the general-angle method, which the engine doesn't use, so this is correct.
- **Reference-only entries:** these now cover only actual reference headings. 9.10 "References" became `reference_only`. "The Mode I Stress Intensity Factor (References […])" sub-clauses were reclassified; the KCSCLE1/2 ones (9B.5.10.1 and 9B.5.11.1) and 9C.5.10.1 became `partial`.

**F3 is resolved.** I checked the corrected entries against my own extraction of PDF 455–936:

| Entry | Title | Page |
|---|---|---|
| 9B.14.3 | "The weight function coefficients…" | [567] |
| 9B.5 | "Stress Intensity Factor Solutions for Cylinders" | [545] |
| 9F.4.7.2 | "Effect of Tramp Elements…" | [893] |
| 9.10 | "References" | [483] |
| 9F.3 | "Fracture Toughness" | [878] |

- **No other wrapped references:** no clause title now starts with a lower-case word, "or", "and" or "for".
- **Other field changes:** the only ones are 10 equation `parent_clause` links and 2 `work_package` assignments, as stated in the handoff.

**New observation (cosmetic, optional):** in the study PDF, the "Coefficient corner 1" heading for the 0.21 in case falls at the bottom of page 21, with its table on page 22. The previous render did the same. `break-after: avoid` on those headings would keep each heading with its table.

The F1–F3 findings and N1 are closed. The chart y-axis item from 0.12.0/0.13.0 and the engineering questions in §9 are unchanged. Nothing here establishes engineering acceptance.
