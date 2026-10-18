# Claude review: 0.13.0 supplied-source Table 9.3, bounds and toughness cap

This review was requested in [CLAUDE_REVIEW_0130_HANDOFF.md](CLAUDE_REVIEW_0130_HANDOFF.md) and done in the reviewer role set by [AGENTS.md](../AGENTS.md). I did not edit any implementation, test, fixture, dependency, shared plan or engineering record. Checks used temporary databases and my session scratchpad. Before the run I copied the standard browser outputs, which held the 0.12.0 56/56 run, to my scratchpad. Codex had already archived them.

The scope is application 0.13.0, engine 0.7.0, register 0.3.0 and study report template 1.0.2. Study 0.1.0, archive 1.0.0 and SQLite 3 are unchanged.

- **Before the run:** all 102 files in [evidence/governing-0130.json](evidence/governing-0130.json) matched.
- **After all checks:** three documentation files differed: `README.md`, `docs/IMPLEMENTATION_PLAN.md` and the handoff. Codex changed them at 01:29:50Z, during my browser run, as the documentation-only scope addendum. With the overrides in [evidence/scope-clarification-0130.json](evidence/scope-clarification-0130.json), all 102 files match. I read the three diffs: they only add the A–F completion target. No runtime, data or test file changed during my checks.
- **Source PDF:** SHA-256 `1935bc58…8545a66`, which matches the manifest.

**Summary:** I found no numerical, data-integrity or provenance defects. My own transcription of Table 9.3 matches all 588 values. My own bilinear calculation reproduces every lookup. Every published ξ is reproduced within source rounding.

**The official desktop run did not pass: 59 passed, 1 failed.** The failure is a defect in a new test, not in the application (F1). Two small wording findings and one cosmetic note follow.

## 1. Verification run

- **Browser:** `bash scripts/verify-browser.sh`, default reporters.
  - Start **2026-10-16T01:27:33.915Z**, duration 147.9 s.
  - **59 passed, 1 unexpected**: 0 skipped, 0 flaky.
  - All 60 `browser-errors` attachments are empty. No global errors.
  - **Failed:** `interaction-table.spec.cjs:72`, "new interaction mode preserves outside restrictions and enforces source geometry bounds". `expect(locator('#depth')).toBeDisabled()` timed out because the element is `<input readonly id="depth">`, which is enabled. See F1.
  - The other three new interaction-table scenarios passed.
- **`FFS_DB_PATH=<temp> python3 -m unittest discover -s tests`:** **193 tests, OK**.
- **`npm run test:unit`:** **55 pass**.
- I did not re-run Codex's seven contract checks or its syntax checks.

## 2. Source review against the supplied PDF

I rendered the pages myself with PDFKit at 3× and extracted their text separately from Codex's renders: PDF 457, 469–472, 487, 550, 551, 881 and 882.

### Table 9.3 (PDF 487, printed 9-33)

- **Transcription:** I parsed my own text extraction cell by cell against `backend/ffs/data/table_9_3_2021.json`, whose SHA-256 `9c7fa236…33ac54` matches the code constant.
  - **0 mismatches across 588 numbers.**
  - There are 31 Lr rows (0 … 1.9, ≥2) and 19 X columns (0 … 4.5, ≥5), in the same orientation as the dataset.
  - The row heading on the page is **Lrᴾ**, the primary load ratio. That is the same quantity as the engine's `lr`.
- **Visual check:** the only blank cell is at **Lrᴾ = 0, X = 0**. Row Lr = 0 shows 1 from X = 0.02 onward, and column X = 0 shows 1 from Lr = 0.01 onward.
- **Non-monotonic values:** these are kept as printed, for example 1.051 at (0.02, 4.5) and 1.047 at (0.02, ≥5), and 0.427 at (1.3, 3.5) after 0.426.
- **Interpolation method:** Step 10.4 on PDF 471 says only "Determine the parameter ξ from Table 9.3". The page specifies no interpolation method. The code and its records correctly label bilinear interpolation as a project choice that still needs independent review.

### Interpolation arithmetic (`backend/ffs/interaction_table.py`)

- **Arithmetic:** I wrote an independent bilinear implementation from my own extraction. It agrees with `lookup_xi` to within 1e-12 for every example and probe point. Spot checks:
  - Exact node (0.4, 1.0) gives 1.099 with a single corner of weight 1.
  - (0.005, 0.5) gives 1.0015.
  - (1.05, 0.75) gives 0.9865, with four weights of 0.25.
- **Terminal bins:** inputs are clamped to the labelled ≥2 and ≥5 bins, not extrapolated. Both requested and evaluated coordinates are recorded, with `terminal_bins_used` set from the requested values. (0.02, 7) gives 1.047; (3, 9) gives 0.266.
- **Blank origin:**
  - Every lookup with a non-zero weight on (0, 0) is refused with a manual-ξ message: (0, 0), (0.005, 0.01), (0, 0.01) and (0.005, 0).
  - Exact nodes next to it are not refused, because their (0, 0) weight is zero: (0.01, 0) gives 1 and (0, 0.5) gives 1.
- **Invalid inputs:** negative, NaN, infinite and boolean inputs are all rejected.

### Published examples, changed loads and zero primary load

| Case | Published ξ base / edge | Table 9.3 ξ base / edge | Largest gap |
|---|---|---|---|
| Example 9.5 | 1.101218 / 1.098344 | 1.1012178 / 1.0983441 | 1.9e-7 (half-unit 5e-7) |
| CD1-1 | 1.1826 / 1.1827 | 1.1825712 / 1.1827121 | 2.9e-5 |
| CD2-1 | 1.1905 / 1.1906 | 1.1904625 / 1.1906286 | 3.8e-5 |
| CD1-2 | 1.1825 / 1.1826 | 1.1824745 / 1.1826186 | 2.6e-5 |
| CD2-2 | 1.1904 / 1.1905 | 1.1903511 / 1.1905193 | **4.89e-5** |
| AB1-2 | 1.2012 / 1.2016 | 1.2012201 / 1.2015693 | 3.1e-5 |
| AB2-2 | 1.1943 / 1.1946 | 1.1942849 / 1.1945904 | 1.5e-5 |

- **Rounding:** every value is within the half-unit of the published last digit, which is 5e-5 for the Demethanizer values. CD2-2 base rounds to 1.1904 with only about 1e-6 to spare. It is consistent, but it is the tightest case.
- **Kr in automatic mode:** Kr differs from published mode by at most 9e-6.
- **AB1-1 and AB2-1:** these have K_SR = 0, so they keep the no-lookup path with ξ = 1.
- **Changed loads:** in automatic mode these now complete with ξ taken from the current Lr and X. Published mode still reports incomplete and asks for manual ξ. Checked cases:
  - CD2-1 at 510 psi.
  - Example 9.5 at 0.9 × yield.
  - CD1-1 at 20 ksi residual.
- **Default mode:** `published_example` remains the default (`models.py:58`).
- **Zero primary load:** with Kᴾ = 0 (pressure 0 and zero primary polynomial) in automatic mode, X is null and Φ = Φ0. The source text cites 9.4.3.2(j)(3), PDF 471, and says the table is bypassed. Manual and published modes stay incomplete. This matches Step 10.3 and Eq. 9.16 as rendered.
- **Negative inputs:** compressive primary load is still rejected (422, "outside this example reproduction branch"), and so is negative residual stress (schema ≥ 0). Steps 8 and 9 on PDF 471 clamp negative Kᴾ and K_SR to zero; that branch is correctly not implemented.
- **Units:** US and SI automatic results agree: ξ to 2e-16 and Kr to about 5e-10 relative.

### Geometry limits (PDF 550 9B.5.10.2(d)–(e); PDF 551 9B.5.11.2(a) "See paragraph 9B.5.10.2")

- **Source limits (read from my render):** 0.0 ≤ a/t ≤ 0.8, 0.03125 ≤ a/c ≤ 2.0 and 0.0 ≤ t/Ri ≤ 3.0. The long-crack extension (Eq. 9B.191–192) is for a/c < 0.03125.
- **Code (`coefficients.py:28–36`):** it enforces 0 < a/t ≤ 0.8, 0.03125 ≤ a/c ≤ 1 and 0 < t/Ri ≤ 3, for both example and manual rows. These are equal to or narrower than the source, as documented.
- **API probes with manual rows on CD1-1:**
  - a/t = 0.8, a/c = 1, a/c = 0.03125 and t/Ri = 3 are accepted.
  - a/t = 0.8(1 + 1e-9), a/c = 0.0312 and t/Ri = 3.001 return 422 with the domain message.
  - a/c > 1 is still refused at schema level.
- **Outside cases in automatic mode:**
  - CD1-2 at 800 psi gives the same FAD points as at 500 psi, with pc = 0 and `outside_coordinate_source` still `requires_review`.
  - A depth change returns 422.
  - These are the checks that the failed browser scenario never reached.
- **Pressure approximation:** Eq. 9B.187 has G0–G4 terms. Results carry the new KCSCLE1 limitation that only the worked-example G0 term is used (`engine.py:157–159`). That is a fair statement of an approximation, not a claim of a full implementation.

### Indexed toughness cap (PDF 882, printed 9F-12)

- **Source:** 9F.4.2.1(e)(1) gives "110 MPa√m (100 ksi√in) shall be used for materials with an unknown chemistry". 9F.4.2.2(d) says the truncations "shall be applied". Both confirmed.
- **Probes on CD2-1 with KIC, Tref −13.3 °F:**
  - At −200 °F and 0 °F the curve is below the cap and unchanged.
  - At 100 °F and 300 °F the cap is applied: 100,000 psi√in.
  - An override of 150 ksi√in raises the cap and records the warning about qualifying chemistry.
  - An override of 80 ksi√in lowers it with no warning.
- **SI:** the cap is 109.88434941 MPa√m, the exact conversion of 100 ksi√in. The engine does not use the rounded 110.
- **Older archives:** I used the frozen 0.6.0 source in `.work/verification/governing-0130/before-source` to make an indexed-toughness study at 300 °F and 200 °F. Then I opened it in 0.7.0 with `_calculate` patched to fail. GET returned the archive unchanged. The report shows **Uncapped toughness 3049420.94**, **Upper shelf toughness Not supplied**, **Cap applied No**. No cap was added afterwards.

### Source register and open gate

- **Register:** the source-requirement text says the PDF is registered, that its "FOR ASME COMMITTEE USE ONLY" footer leaves publication status unverified, and that corrections, 9.4.3.1 eligibility, clause mapping and engineering review remain open. User attestations cannot close the requirement.
- **9.4.3.1 cross-reference:** I confirmed that 9.4.3.1 (PDF 469) applies Level 2 to conditions in 9.2.2(e)(1). This is recorded as unreconciled (`applicability.py:44`). The gate is not closed, and no eligibility rule is automated.

## 3. Provenance and reports (API probes, temporary database)

I saved a three-case CD2-1 study:

| Case | Setup | Status |
|---|---|---|
| `t1` | Automatic mode at 510 psi, plus an inactive manual base entry (ξ 9.99, source `INACTIVE-ENTRY`) | calculated |
| `z0` | Zero primary load | calculated |
| `m1` | Manual mode with no entries | incomplete |

The report was then fetched with the engine instrumented:

- **No recalculation and no writes:** **0** `_calculate` calls, the database hash was unchanged, and the CSP header was present.
- **Archived lookup:** it contains the dataset ID, version and SHA-256; the source hash, page and status; requested and evaluated coordinates; terminal-bin flags; four corners with weights; and the verification flag.
- **Report contents:** the report shows the dataset and source hashes in full, the publication caveat and the bilinear-choice caveat.
- **Zero-primary case:** it shows "Table 9.3 bypassed".
- **Inactive entry:** it is listed under "Recorded inactive manual ξ inputs (not used)".
- **Escaping:** a `<b>` in the study name stays escaped.

**`printed-automatic-study-report.pdf`** (35 A4 pages), checked against its attached `automatic-study-archive.json`:

- **Header:** study ID, engine 0.7.0, template 1.0.2 and fingerprint `e5956841…aeca63`, the same as the archive's `study_hash`.
- **Cases:** baseline, 280 psi and 350 psi are calculated; the 0.21 in depth case is blocked.
- **Envelope:** the 350 psi case is correctly "outside envelope", with base Kr 0.98922625 above the boundary of 0.94072684.
- **Values:** I recomputed every archived ξ from my own table. The largest difference is 2.2e-16.
- **Lookup pages (9–10, 19–20, 29–30):**
  - "Recorded Table 9.3 lookup · base/edge" gives full-precision requested and evaluated Lr and X, terminal bins "False", and the corner table with printed ξ and 9-significant-figure weights. For the baseline base point these are 0.186775541, 0.358701697, 0.155632039 and 0.298890723, matching the archive.
  - The 64-character hashes fit on one line.
  - The evidence table header repeats where the block crosses a page break.
- **Gate text:** present on the screening page. The blocked case shows no result sections.

**The other five PDFs** (calculation 11 pp., outside 9, saved-study 23, outside-study 20, manual-study 20): I compared extracted text with my 0.12.0 renders after removing IDs, timestamps and hashes. The differences are only:

- Engine 0.7.0, register 0.3.0 and template 1.0.2.
- New fingerprints.
- The geometry-bounds row, now citing PDF 550 and stating the a/t, a/c and t/Ri limits.
- Source references updated to "Supplied 2021 Part 9, 9.3.6–9.3.7…".
- Check rows that move across page breaks, which explains the higher page counts.

A comparison of every decimal number with three or more places found **no value removed or changed**. The only number added is 0.03125, from the new bounds text.

## 4. Screenshots

- **`study-plots-narrow-25-cases` (390 px):** the selected case-24 markers, with rings, are visible in both panes. The test now asserts that the marker lies inside the pane. **Prior F1 is closed.** See N1 for a remaining cosmetic issue.
- **`study-plots-partial-outside-envelope` (1440 px):**
  - Ticks are 0, 0.5 and 1.
  - The y titles "Load ratio, Lr" and "Toughness ratio, Kr" are clear of the tick labels.
  - The Lr point at 1.296 sits above the cut-off at 1.
  - **Prior F2 is closed.**
- **`study-plots-wide-columns` (1600 px):** the two-column layout is now inspected.
  - The Load ratio and Crack-tip ratio charts sit side by side.
  - Ticks are 0 / 0.25 / 0.5 / 0.75 / 1, and 0.2 / 0.2025 / … / 0.21 on the x-axis.
  - No overlap.
  - The blocked case's message is in the detail panel.
- **Keyboard focus (prior S1):** `study-plots.spec.cjs:60–61` asserts that the activated marker keeps focus after Enter, and that scenario passed. **S1 is closed.**
- **`registered-source-library`:**
  - The supplied-standard card states 1,478 pages, the committee-use footer, unverified status, and that the automatic option is explicit.
  - The next-dependencies text is consistent.
  - The 9F coverage row is stale (F2).
- **`indexed-default-cap`:**
  - Kmat is 100,000.000 psi√in at T 300 °F and Tref 51 °F.
  - The uncapped curve is 3,049,420.938 psi√in.
  - It reads "Recorded cap 100,000.000 psi√in · applied", with the PDF 882 basis and the unverified status.

## 5. Findings

### F1: new browser test asserts `disabled` on a `readonly` field, so the official run fails 59/60 (medium for release qualification; test defect)

- **Where:** `tests/browser/interaction-table.spec.cjs:74`.
- **Observed:** `await expect(page.locator('#depth')).toBeDisabled()`. The app renders fixed outside inputs as `readonly` (`web/app.js:92`). Playwright treats a readonly input as enabled, so the assertion times out after 10 s.
- **Effect:** nothing after line 74 runs in the browser:
  - The 800 psi outside comparison in automatic mode.
  - The `outside_coordinate_source` status.
  - The UI rejection of manual rows at a/t = 0.81 with the "2021 cylinder domain" message.
- **Mitigation already in place:** I checked the same behaviour through the API (§2), and the Python suite covers it. The browser path itself is still unverified.
- **Expected:** use the existing convention, `toHaveAttribute('readonly','')`, as in `tests/browser/outside.spec.cjs:9` and `:33`.
- **Proposed fix:** change the assertion. Then run a focused desktop check, `bash scripts/verify-browser.sh --grep 'new interaction mode preserves outside'`, or a full run if the release record needs 60/60.
- **Application impact:** none found.

### F2: coverage card wording is stale for 9F and misleading for 9D (low; documentation in UI)

- **Where:** `backend/ffs/examples.py:112` and `:110`. These are shown in Reference library → Annex A–F coverage.
- **Observed:**
  - 9F reads "KIC/KIR indexed curves with supplied Tref and **optional supplied cap**". A 100 ksi√in default cap now always applies when no override is given.
  - 9D, Residual stresses, ends with "manual ξ lookup". ξ is the Table 9.3 interaction factor, not residual-stress data, and an automatic option now exists.
- **Proposed fix:**
  - 9F: something like "…supplied Tref; 100 ksi√in unknown-chemistry cap by default, override optional".
  - 9D: move the interaction wording to an appropriate row, or drop it from 9D.

### N1: at 390 px the y-axis is scrolled out of view (cosmetic note)

- **Observed:** the F1 fix scrolls each pane to show the selected marker. With all points at the right-hand x value, this leaves the y tick labels and the y title out of view. The x title is also cut ("…ment temperature (°F)"). The charts at that width have no visible y scale.
- **Why it's only a note:** the exact values remain in the detail panel and table, so there is no data impact.
- **Optional fix:** a sticky y-axis, or padding the x-range around a single repeated value so that less scrolling is needed. This is a choice for Codex, not a defect.

## 6. Engineering questions (open; not software defects)

- **Publication status:** status, errata and corrections for the supplied copy remain unknown. The footer proves neither an issued edition nor a draft.
- **Interpolation:** bilinear interpolation of Table 9.3 is a project choice that needs independent engineering acceptance.
- **Level 2 eligibility:** the 9.4.3.1 → 9.2.2(e)(1) conditions are unreconciled. These include thickness and discontinuity conditions that bear on the nozzle cases, and on CD1-2 and CD2-2 with Lmsd = 0.
- **Pressure solution:** the G0-only pressure approximation versus the full Eq. 9B.187, before any general pressure use.
- **Unchanged items:**
  - Outside FEA coordinate definition.
  - Tref basis, about −12.825 °F inferred vs −12.82 °F displayed.
  - The 9F material eligibility, and qualification for a higher cap.

The passing unit tests, the API probes and 59 browser scenarios do not establish engineering acceptance or full Part 9 applicability.

## 7. Follow-up: corrected build (F1/F2)

Requested in the updated [handoff](CLAUDE_REVIEW_0130_HANDOFF.md). Before the rerun I copied the standard outputs, which held my 59/60 run, to my scratchpad.

- **Hashes:** all 102 files in [evidence/governing-0130-review-fixes.json](evidence/governing-0130-review-fixes.json) match, checked before and after the rerun.
- **Code and test changes:** compared with the frozen review source, these are exactly two:
  - `tests/browser/interaction-table.spec.cjs:74` now uses `toHaveAttribute('readonly','')`.
  - `backend/ffs/examples.py:110,112` has the new 9D and 9F status strings.
  - The other changed files are documentation.
- **Browser:** `bash scripts/verify-browser.sh`, full suite with default reporters.
  - Start **2026-10-16T01:40:32.679Z**, duration 99.6 s.
  - **60 passed**: 0 skipped, 0 unexpected, 0 flaky, no global errors.
  - All 60 `browser-errors` attachments are empty.
- **Formerly failing scenario:** it passed, so every assertion after line 74 ran:
  - The 800 psi outside result has pc = 0 and the same FAD points.
  - `outside_coordinate_source` is `requires_review`.
  - Manual rows at a/t = 0.81 give `coefficient_binding` `not_satisfied` with the "2021 cylinder domain" message.
- **Unit suites:** `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests` gives **193 OK**. `npm run test:unit` gives **55 pass**.
- **`registered-source-library` screenshot:**
  - 9D reads "Example 9.5 weld attenuation; imported profiles".
  - 9F reads "KIC/KIR indexed curves with supplied Tref; 100 ksi√in unknown-chemistry cap by default; optional override".

**F1 and F2 are resolved.** N1 is still an open cosmetic follow-up. I didn't re-inspect the other screenshots or PDFs, because no calculation, report or chart code changed. The engineering questions in §6 are unchanged, and nothing here establishes engineering acceptance.
