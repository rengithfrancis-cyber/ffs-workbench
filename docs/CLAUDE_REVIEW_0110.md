# Claude review: 0.11.0 manual study data

This review was requested in [CLAUDE_REVIEW_0110_HANDOFF.md](CLAUDE_REVIEW_0110_HANDOFF.md) and done in the reviewer role set by [AGENTS.md](../AGENTS.md). I did not edit any implementation, test, fixture or shared record. Checks used temporary databases and my session scratchpad. Before the run I copied the standard browser outputs, which held the 0.10.0 45/45 run, to my scratchpad. Codex had already archived them.

The scope is application 0.11.0, engine 0.6.0, register 0.2.0, study 0.1.0, archive 1.0.0, SQLite 3 and study report template 1.0.1. All 85 files in [evidence/study-data-0110.json](evidence/study-data-0110.json) match their manifest hashes, checked before the browser run and again after all checks.

**Summary:** I found no confirmed numerical, binding or integration defects. There is one low-severity usability finding in the new dialog. All three 0.10.0 suggestions are verified as resolved. The desktop browser run passed **51/51**.

## 1. Verification run

- **Browser:** `bash scripts/verify-browser.sh`, default reporters.
  - Start **2026-10-15T15:52:29.982Z**, duration 81.9 s.
  - **51 passed**: 0 skipped, 0 unexpected, 0 flaky.
  - All 51 `browser-errors` attachments are empty.
  - Evidence: `test-results/results.json` and `playwright-report/`.
  - All six new `study-data.spec.cjs` scenarios passed: completed depth case with archive and report, editable-copy isolation and stale ξ, invalid or cancelled input with partial ξ, outside restrictions with a different template in the main editor, delayed preview, and delayed save.
- **`npm run test:study-data-api`:** passed all 7 contract checks on engine 0.6.0.
  - Inside case: blocked → manual coefficients → incomplete → manual ξ → calculated.
  - Results equal the standalone calculation.
  - The archive, reopened study and report keep the manual evidence.
  - Kr matches between US and SI units.
  - Review bindings are preserved.
  - KCSCLE2 A1 rows bind to the outside table, with zero crack-face pressure.
  - Changed outside geometry stays blocked.
- **`FFS_DB_PATH=<temp> python3 -m unittest discover -s tests`:** **176 tests, OK**.
- **`npm run test:unit`:** **43 pass**.

## 2. Code review: `web/study-data.mjs` and the dialog in `web/app.js:466–550`

- **Case binding (priority 1):**
  - The dialog reads the captured case's own `example_id` from the catalogue (`app.js:484–486`), not the template open in the editor.
  - `withManualCoefficients` takes method and surface from that catalogue entry. KCSCLE1 cases send `a1: null`; KCSCLE2 cases require seven A1 values.
  - Geometry ratios are computed at full precision from the case's own inputs.
  - Existing rows are prefilled only on an exact match of ratios, method and surface (`app.js:492–493`). Source-example rows are never copied in.
  - Outside cases with changed geometry still fail on the server (`coefficients.py:27–30`); the contract script and the browser outside scenario confirm this.
- **ξ binding (priority 2):**
  - `xiContext` matches results by case ID and requires exactly one request entry and one result.
  - `bound_lr` and `bound_x` take the preview's unrounded JSON values. The dialog prints them in full, for example `Lr = 0.447171868608956 · X = 0.8504971969137356`.
  - Old entries are prefilled only when their bound values match exactly; otherwise they are shown as old evidence with "It is not prefilled".
  - Tips with KSR = 0 or no usable X are disabled and keep their entries unchanged.
  - A blank value and blank source clears that tip to pending. A value without a source, or the reverse, is rejected. At least one tip must be supplied.
  - Unapplied coefficient edits block ξ, detected through `defaultValue`.
  - Constraints, material, profiles and applicability are copied unchanged with `structuredClone`. Only `coefficients` or `fad` is replaced.
- **Isolation and timing (priority 3):**
  - `dataSession` snapshots the case and the study generation. `applyCaseData` refuses the change if either has moved on.
  - Any study edit runs `studyChanged()` (`app.js:596–601`), which bumps the generation and sets `studyResult = null`. ξ can therefore only bind to a preview of the current inputs, and the engine re-checks Lr and X to 1e-8 on the server.
  - The dialog cancels a delayed archive open, and refuses to open while a saved record is shown or while busy.
  - The delayed-preview and delayed-save scenarios passed.

## 3. 0.10.0 suggestions: resolved

Checked through the API against a temporary database, and in the PDFs.

| 0.10.0 item | Observed in 0.11.0 |
|---|---|
| S1: security headers | Both report routes return `default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'` and `nosniff`. The CSP values are identical. |
| S2: blocked pressure label | "Recorded assessment pressure (crack-face pressure not inferred)", page 19 of the mixed report. It fits its column. |
| S3: empty settings | "applicability / reviews: None recorded", page 21 of the mixed report. |

## 4. Printed reports and screenshots

I rendered every page of all four PDFs and compared their extracted text with my 0.10.0 renders, after removing run and study IDs and timestamps.

- **`calculation-report.pdf` (11 pages) and `outside-report.pdf` (9 pages):** identical. Assessment report content is unchanged.
- **`saved-study-report.pdf` (21 pages):** the only differences are the template version 1.0.1, the S2 label and the S3 wording. Page breaks, repeated headers and the three cases (calculated, incomplete, blocked) are unchanged.
- **`outside-study-report.pdf` (19 pages):** only the template version changed. pc = 0 and the unverified-coordinate wording are kept.
- **Regression screenshots:** `outside-desktop` still shows the label above the 2c line, and `narrow-study-report` has no overflow.

No printed PDF exercises manual rows or ξ. Their retention in saved JSON and the report is covered by the contract script and the first new browser scenario, both of which passed. The manual-ξ report table itself was inspected in my 0.10.0 review.

**Dialog screenshots:**

- **`study-data-desktop` (1440 px):** the modal is scrolled to the ξ section.
  - Full-precision Lr and X for each tip, the constraint labels, the ξ and source fields, the coefficient source and entered-by fields, and "Apply coefficients to this case" are all readable.
  - The page behind shows the case table with lookup coordinates at 8 decimals, and the incomplete case's notes.
  - The title, case ID and dimensions are scrolled out of view, so I couldn't confirm them visually. The handoff anticipates this. The scenario asserts the dialog's content.
  - The page height is 1440 × 2559, but the modal backdrop covers only the first viewport. That is an artefact of full-page capture, not a layout defect.
- **`study-data-narrow` (390 px):** the dialog fits the width; the scenario asserts `scrollWidth ≤ clientWidth`. The ξ section, "Apply ξ to this case" and Cancel are reachable, and long coordinates wrap. See F1 for the error placement.

## 5. Findings

### F1: dialog errors appear at the bottom of a scrolled modal (low; usability)

- **Where:** `web/app.js:23–31` (`showError`), with the modal styles at `web/styles.css:27`.
- **Observed:** `showError` appends one `.dialog-error` banner at the end of the form and does not scroll to it. The dialog is a scroll container (`max-height: calc(100dvh - 32px); overflow-y: auto`).
  - In the `study-data-narrow` screenshot, the "Coefficient fields have unapplied edits…" banner sits below Cancel, cut off at the dialog's lower edge ("…cancel to discard those edits.").
  - An error from **Apply coefficients**, such as "A0 needs exactly 7…", comes from a button near the top of the dialog but appears at the bottom. Without scrolling, the user sees no visible response.
  - `role="alert"` announces the error to assistive technology. The main `#error` banner is also set, but it sits behind the modal backdrop.
- **Expected:** the error is visible right after clicking either Apply button.
- **Proposed fix:** insert the banner just after the dialog heading, or next to the section whose Apply failed, and call `note.scrollIntoView({block: 'nearest'})` after showing it. A browser assertion that the banner intersects the dialog's visible area at 390 px would guard it.
- **Data impact:** none. The inputs are kept, and the existing scenario confirms that cancelling restores the earlier preview.

No other actionable findings.

## 6. Engineering questions (open; not software defects)

These are unchanged by this increment:

- **Governing source:** the governing 2021 standard, Table 9B.12 / 9B.13 / 9.3 data and their domains.
- **Outside coordinates:** the FEA path and stress-coordinate definition for the outside polynomials.
- **Reference temperature:** about −12.825 °F inferred vs −12.82 °F displayed; the material basis is unconfirmed.
- **Discontinuities:** CD1-2 and CD2-2 have Lmsd = 0 and the nozzle cases have 4.6019 in.
- **Applicability:** governing engineering applicability.

The synthetic rows and ξ values in the browser and contract fixtures are labelled software data. They are not table-validation evidence. The passing tests do not establish engineering acceptance or full Part 9 applicability.

## 7. F1 follow-up: focused verification

Codex's follow-up is in [CLAUDE_REVIEW_0110_FOLLOWUP.md](CLAUDE_REVIEW_0110_FOLLOWUP.md). Sections 1–6 above are unchanged and describe the original 51/51 run, which Codex archived separately. Before this run I copied the standard output folders to my scratchpad.

**Source hashes:** all 86 files in [evidence/study-data-0110-f1.json](evidence/study-data-0110-f1.json) match their manifest hashes, checked before the run and again after all checks.

**Code change:** `showError()` (`web/app.js:23–35`) now inserts the alert after the dialog's `h2`, or at the start of the form if there is none. It reuses that alert for later errors and calls `scrollIntoView({block:'nearest'})`. The text is still set with `textContent` and `role="alert"` is kept. The study-data form is rebuilt on each open, so an old banner can't carry over between cases.

### Run

Command: `bash scripts/verify-browser.sh --grep 'manual study data completes|invalid or cancelled case data'`

- Start **2026-10-15T16:29:27.282Z**, duration 5.8 s.
- **2 passed**: 0 skipped, 0 unexpected, 0 flaky.
- Both `browser-errors` attachments are empty.
- This focused run qualifies the F1 fix and the added evidence. It is not a new full 51-test execution.

### Visual checks

- **`study-data-coefficient-error-1440` and `study-data-coefficient-error-390`:** "A0 needs exactly 7 finite numbers." appears in full directly under the heading "Manual data · Pressure 280 psi", above the case ID, at both widths. No scrolling is needed. **F1 is resolved.**
- **`study-data-narrow-error` (390 px):** the alert is reused and now shows the whole message "Coefficient fields have unapplied edits. Apply coefficients and preview again before entering ξ, or cancel to discard those edits." The dialog scrolled just far enough to show it, so the heading is out of view. The scenario also checks the negative-ξ error and that Cancel leaves the captured case unchanged; it passed.
- **`study-data-desktop-top` (1440 px):**
  - Readable: the title "Manual data · Crack depth, a 0.21 in", case ID `depth-1`, KCSCLE1, the inside surface, Table 9B.12, Ri/t/a/c in inches, and the full-precision ratios.
  - The empty A0, source and entered-by fields show that the rows bound to the source example were not prefilled for the changed geometry.
  - "Apply ξ to this case" is disabled, with the blocked-geometry note.
  - This closes the item from §4 that the top section couldn't be confirmed.
- **`study-data-desktop-xi` (1440 px):** shows the applied row `0.4, 1, 0, 0, 0, 0, 0`, the synthetic source and operator, and full-precision Lr and X for both tips with ξ 1.15 and 1.10.
- **Cosmetic, no action needed:** the dialog prints JavaScript's shortest round-trip form for floats, for example `a/c = 0.13124999999999998`. That is the exact bound value, as the handoff requires.

### `manual-study-report.pdf` (19 pages)

I rendered and inspected every page.

- **Cases:** case 1 is the published baseline. Case 2, "Crack depth, a 0.21 in" (`depth-1`), is **calculated**. Its envelope is "outside" because the synthetic Kr base of 1.117 exceeds the 0.968 boundary. A synthetic fixture can legitimately do this, and the report shows it plainly.
- **Coefficient binding (page 15):**
  - Mode manual, KCSCLE1, the source "Synthetic browser fixture — not engineering coefficients", entered by "Browser test analyst".
  - Verification `user_supplied_not_independently_verified`, surface inside, table 9B.12.
  - Ratios 0.0166666667 / 0.13125 / 0.21.
  - Page 16 has the A0 row 0.4, 1, 0, …
- **Interaction (page 17):**
  - X, ξ, Φ and Kr for both tips, the source "Synthetic software lookup".
  - A "Recorded manual ξ inputs" table with bound Lr 0.447171869 and bound X 0.850497197 / 0.782814201.
  - The calculation trace follows with pc 275 psi for this inside case.
- **Independent cross-check:** I recalculated case 2 in-process from the same inputs, rows and ξ. The values match the PDF to all 9 printed figures: Lr 0.447171869; X 0.850497197 / 0.782814201; Φ 1.25318991 / 1.10330997; Kr 1.11699862 / 0.292949006; boundary 0.968478279; status `outside_envelope`.
- **Archived JSON:** the scenario doesn't attach it, so I compared against the recalculation instead. The scenario itself asserts that the archived rows and ξ bindings round-trip exactly.
- **Layout:** numbers, units and long source text are unbroken, page breaks fall between cases, and table headers repeat.

The report's display is limited to 9 significant figures, as its footer states. Exact values remain in the JSON record.

### Result

F1 is resolved and the missing dialog-top and manual-report evidence is now in place. **No new findings.** The synthetic rows and ξ are software fixtures, not table validation. The engineering questions in §6 remain open, and nothing here establishes engineering acceptance.
