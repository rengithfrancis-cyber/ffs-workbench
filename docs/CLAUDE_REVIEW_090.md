# Claude review: 0.9.0 outside-surface report reproductions

This review was requested in [CLAUDE_REVIEW_090_HANDOFF.md](CLAUDE_REVIEW_090_HANDOFF.md) and done in the reviewer role set by [AGENTS.md](../AGENTS.md). I did not edit any implementation, test, fixture or shared record. Checks used temporary databases and my session scratchpad. The browser run replaced the 0.8.0 reports in the standard output folders; I copied those to my scratchpad before the run. Codex's archive is untouched.

The scope is application 0.9.0, engine 0.6.0 and applicability register 0.2.0. I hashed all 72 files listed in [evidence/outside-090.json](evidence/outside-090.json), plus the source PDF, both before the browser run and after the other checks. **All of them match the manifest.**

**Summary:** I found no confirmed numerical, integration or limit-bypass defects. I have three low or cosmetic layout suggestions and several engineering questions. The desktop browser run passed **42/42**.

## 1. Desktop browser verification

Command: `bash scripts/verify-browser.sh` with the default reporters, on Node 20.0.0, Playwright 1.56.1 and Chromium 1194.

- Start **2026-10-15T14:22:14.887Z**, duration 65.4 s.
- **42 passed**: 0 skipped, 0 unexpected, 0 flaky, exit 0.
- All 42 `browser-errors` attachments are empty (`[]`).
- Evidence: `test-results/results.json` and `playwright-report/`. The previous 0.8.0 run (32/32) was copied to my scratchpad first.

### Screens checked

- **CD1-2 at 1440 px:**
  - The schematic is labelled "Outside surface · pc = 0" and shows the crack on the outside face.
  - Ri, t, a, c and σ0–σ4 are shown as "fixed", read-only fields.
  - Pressure is labelled "Assessment pressure (context only)", with the note on the reported polynomial and unverified origin.
  - Kp is 16.806 / 7.797, Lr 0.7374, and the FAD legend shows **Base 0.8336 / Edge 0.3844**.
- **Sidebar:** shows nine templates (eight Demethanizer cases plus Example 9.5), with the note "8 source cases · outside-surface cases use bounded report reproduction".
- **Reference library:** shows "8 / 8 NUMERICAL CASES". The four outside rows read "Bounded report reproduction; original geometry/polynomial only. Physical stress coordinates require engineering review." The page ranges are correct (see §2).
- **390 px layout:** no horizontal overflow, the fixed fields stay readable, and the schematic scales.
- **Profile options:** the browser test checks that the polynomial and weld residual options and the polynomial secondary option are disabled.

### Printed reports

I rendered both with `.work/verification/render-report.swift` and inspected every page.

- **`outside-report.pdf`** (AB1-2, 9 A4 pages):
  - Engine 0.6.0, register 0.2.0, and the "Outside-surface physical stress coordinates" check shown as a source requirement with status *Requires review*.
  - The pressure row reads "Assessment pressure (context only; crack-face pressure is zero)". The trace shows **pc = 0 psi**.
  - Surface is outside and table 9B.13. The A0/A1 rows match the source.
  - Kr is 0.78538928 / 0.265699239, boundary 0.820671612. The lookup source is PDF 79.
  - The residual and secondary coordinate rows say "Uniform or zero profile; coordinate independent".
  - Nothing states an established outside origin, and nothing adds 500 psi to the crack face.
- **`calculation-report.pdf`** (Example 9.5, 11 pages; 10 in 0.8.0):
  - The inside basis text is unchanged.
  - The new pc row shows 275 psi with its source.
  - Temperatures carry inline °F units, and fingerprints and numbers are not split.
  - The extra page comes from the added trace row and text. See S1.

## 2. Source data, checked against the PDF independently

I extracted text from physical PDF pages 27–35, 49–57, 73–80 and 92–99 with PDFKit and rendered the same pages. The source SHA-256 `c68a71e5…189c` matches. I compared the values with the source pages directly, not with the runtime `expected` dictionaries.

| Item | CD1-2 | CD2-2 | AB1-2 | AB2-2 |
|---|---|---|---|---|
| Input page; surface "Outside" | 27 ✓ | 49 ✓ | 73 ✓ | 92 ✓ |
| Ri = ID/2 + FCA; t = tnom − FCA | 120.0625; 2.6175 ✓ | same ✓ | 4.0625; 2.2188 ✓ | same ✓ |
| a; 2c → c | .075; .7962 → .3981 ✓ | .065 ✓ | .045 ✓ | .045 ✓ |
| T; P | −200 °F; 500 ✓ | −200; 500 ✓ | −150; 500 ✓ | −200; 500 ✓ |
| σ0…σ4 | all 5 ✓ | all 5 ✓ | all 5 ✓ | all 5 ✓ |
| Uniform residual | 10,000 ✓ | 10,000 ✓ | **9,500** ✓ | **9,500** ✓ |
| σys used | 40,000 (30) ✓ | 40,000 (52) ✓ | **37,500** (75; heading 38 ksi on 74) ✓ | **37,500** (94) ✓ |
| Tref; Kmat | −13.3; 27,632.62 (29) ✓ | same (51) ✓ | −12.82; 28,498.91 (74) ✓ | −12.82; 27,626.95 (93) ✓ |
| Table 9B.13 A0/A1 (7 + 7) | all 14 ✓ (30) | all 14 ✓ (52) | all 14 ✓ (76) | all 14 ✓ (95), identical to AB1-2 |
| Primary SIF uses "(σ0 + 0)" | ✓ (33) | ✓ (55) | ✓ (78) | ✓ (97) |
| ξ base / edge | 1.1825 / 1.1826 ✓ (34) | 1.1904 / 1.1905 ✓ (56) | 1.2012 / 1.2016 ✓ (79) | 1.1943 / 1.1946 ✓ (98) |
| Printed Kr / Kr(max) | .8336 / .3844 / .8597 (35) | .8323 / .3515 / .8429 (57) | .7854 / .2657 / .8207 (80) | .8073 / .2732 / .838 (99) |

These match `outside_examples.py` and `fad.py:18–25`.

**Engine against printed intermediate values** (my API run at the original inputs):
- **KP (psi√in):** CD1-2 16,805.54 / 7,796.86, CD2-2 17,091.45 / 7,261.69 and AB1-2 edge 5,978.44 match exactly. The nozzle base values are 17,542.69 vs 17,542.68 printed and 17,490.94 vs 17,490.93, within the documented 0.03 allowance for the 2.21875 in thickness.
- **KR (psi√in):** 5,176.2 / 2,386.63, 4,874.66 / 2,057.37 and 3,952.45 / 1,325.98 all match.
- **Lr, Φ0, Kr and FAD boundary:** all match the printed four decimals.

**Property presets:** source pages are printed 28, 50, 73 and 92, which are PDF 29, 51, 74 and 93. That is consistent with printed page = PDF page − 1.

**Precision arguments**, which I re-derived:
- **CD1-2 edge Φ:** ξ ∈ [1.18255, 1.18265) × Φ0 1.000711 gives [1.18339, 1.18349). That overlaps the interval for a printed 1.1835, which is [1.18345, 1.18355). ✓
- **CD2-2 base Φ:** ξ ∈ [1.19035, 1.19045) × 1.01802 gives [1.21180, 1.21190). That overlaps the interval for a printed 1.2118. ✓
- **AB1-2 KIR:** −12.82 °F gives 28,498.787662. The difference from the printed value is 0.1223, against an allowance of 0.1273. ✓
- **AB2-2 KIR:** 27,626.888727. The difference is 0.0613, against an allowance of 0.0645. ✓
- **Independent support:** if I invert KIR from the printed Kmat, both nozzle cases give **Tref = −12.8250 °F**. That is −12.825000850 for AB1-2 and −12.825145696 for AB2-2. So the source software appears to have used about −12.825 °F and displayed it as −12.82. AB1-2's printed 28,498.91 sits at the ±0.005 °F edge of the interval, and the 0.005 psi√in half-digit covers the remaining gap. The tolerance is derived from source precision, not fitted to the result, and it is sound. Because the margin is tight (about 0.005 psi√in), do not narrow this tolerance later.

## 3. Bounded-reproduction contract and bypass probes

I used `/api/calculate`, `/api/applicability`, `/api/studies/preview` and `/api/studies` against a temporary database. Every response has disposition `not_evaluated` and `assessment_complete: false`.

| Probe (CD1-2 unless noted) | Result |
|---|---|
| All four originals | Complete. Kr values in §2. |
| One primary σ4 changed by +1 psi; or σ1–σ4 set to zero | 422: original primary polynomial required |
| Depth 0.08 with **manual outside rows bound to the new ratios** | 422: original geometry required, even with manual rows |
| Manual outside rows at original geometry | Calculated. ξ is incomplete because published ξ needs example mode. |
| Manual rows with **no surface** sent to an outside template | 422: not interchangeable (defaults to inside) |
| Manual rows marked `outside` on inside CD1-1 with the same ratios | 422: not interchangeable |
| Legacy inside manual rows with no surface, on CD1-1 | Accepted, as before |
| Residual `polynomial [10000,0,0,0,0]`, which is uniform in value | 422; secondary `polynomial` of zeros is also 422 |
| Residual 5,000; yield 41,000; base plane strain | Incomplete; published ξ refused |
| Pressure 800 or 0 | Lr, KP and KSR unchanged; published ξ refused, which is conservative |
| Pressure 800 with manual ξ bound to the shown Lr and X | Complete, identical Kr |
| Temperature −100 °F with supplied Kmat | Unchanged and complete |
| Declare `crack_surface: inside` or `stress_coordinate: inside_x_over_t` on outside | 422, blocked by the applicability check |
| Inside CD1-1 declared `source_report_polynomial` | 422 |
| All declarations correct and all nine reviews satisfied and bound | Register still requires review: `outside_coordinate_source` and `governing_source` stay open |
| SI with exact conversion | Same results as US |
| SI with primary stress rounded to 0.001 MPa | 422, because the lock is enforced in US units at relative tolerance 1e-9 |
| AB2-2 study: base, pressure 800, depth 0.08, changed primary, −100 °F | calculated / incomplete / blocked / blocked / calculated |
| Saving that study | 201. The archived pc is 0 and the table is 9B.13. |

Every write route I checked reaches the engine only through `calculate()`. That covers `/api/calculate`, assessments, draft runs, study preview and study save (`backend/app.py:83–160`). So the locks in `coefficients.py:27–30` and `properties.py:14–20` cannot be bypassed through another route. `/api/applicability` reports a changed primary polynomial as `property_inputs: not_satisfied`.

## 4. Fixtures and legacy archives

- **`saved-study-response.json` vs `engine-050-saved-study-response.json`, matched by trace symbol and not by index:** every existing trace value, Lr and Kr is identical.
  - Additions: the `pc` trace row (275 / 280 psi), `primary_loading`, provenance surface/table and new limitation text.
  - Changed: engine and register versions, references, fingerprints, hashes, IDs and timestamps.
  - Removed: nothing.
  - The blocked depth case stays blocked.
- **The 0.4.0 and 0.5.0 archive fixtures** contain no `primary_loading` or `surface` fields; they are kept raw. Python reopen tests and the saved-study browser scenarios cover opening them without recalculation.

## 5. Regression evidence

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests`: **162 tests, OK**.
- `npm run test:unit`: **33 pass**.
- Browser: 42/42, as in §1.

## 6. Suggestions (low or cosmetic; no confirmed defects)

### S1: report trace "Unit" column now wraps `ksi√in` (low, layout regression)

- **Observed:** in both printed reports the Kmat row's unit renders as `ksi√i` / `n` on two lines. This is page 10 of `calculation-report.pdf` and page 8 of `outside-report.pdf`. In the 0.8.0 report the same row read `ksi√in` on one line.
- **Cause:** the new pc row's long Reference text widens that column. Non-numeric cells use `overflow-wrap:anywhere`, set at `backend/reports.py:144`, and the trace table marks only column 2 as numeric at `reports.py:164`.
- **Proposed fix:** keep the unit cells from breaking. For example, add `numeric_columns=(2, 3)` to the trace table, or a no-wrap class for the unit column.

### S2: schematic label overlaps the 2c dimension line (cosmetic)

- **Observed:** on the outside-template flaw schematic, the "Outside surface · pc = 0" text runs over the 2c dimension line above the crack. This shows at both 1440 px and 390 px in the CD1-2 screenshots.
- **Proposed fix:** move the label to the left of the dimension line, or put the dimension line on a separate row.

### S3: "· fixed" tag wraps awkwardly at 390 px (cosmetic)

At narrow width, "Polynomial coefficient, σ0 · fixed" breaks into "Polynomial coefficient, · / σ0 fixed", splitting the separator from its tag. A shorter label such as "σ0 · fixed", or keeping the tag together with non-breaking text, would fix it.

### Note: no change requested

Published ξ is refused after a pressure-only edit on outside cases, even though Lr and X do not change. That is conservative and documented as intentional, so I request no change.

## 7. Engineering questions (open; not software defects)

- **Physical coordinate origin.**
  - The outside cases substitute the *same* σ0–σ4 vectors as their inside counterparts: CD1-2 = CD1-1, CD2-2 = CD2-1, AB1-2 = AB1-1 and AB2-2 = AB2-1.
  - With an inside origin, the outside-face stress for CD1-2 would be Σσi = 27,424 psi, against σ0 = 32,712 psi used as the crack-mouth stress. That is about a 16 % difference in the dominant G0 term.
  - The Pb sign convention for an outside flaw is also unresolved.
  - The app reproduces the report faithfully and flags this. Whether the report's FEA polynomials were exported from an outside origin needs the FEA path definition.
- **Nozzle t/Ri.** The coefficient table header 0.54615 matches t = 2.21875 in rather than the displayed 2.2188. This is the same issue as AB1-1 and AB2-1; it is documented, but the tables were evidently interpolated at the unrounded thickness.
- **Discontinuity proximity.** CD1-2 and CD2-2 show Lmsd = 0 near a circumferential weld seam (PDF 27, 49). *Corrected in §8: AB1-2 and AB2-2 show 4.6019 in (PDF 73, 92).*
- **Tref.** The source evidently used Tref ≈ −12.825 °F (§2). The material basis for Tref should be confirmed.
- **AB1-2 temperature.** AB1-2 is assessed at −150 °F, unlike the −200 °F of the other nozzle case. The cases were probably meant to differ; this is noted only so the operating envelope gets reviewed.

The passing browser run and these reproductions do not establish engineering acceptance, the physical outside-surface coordinates, availability of source tables or domains, or full Part 9 applicability.

## 8. Follow-up after Codex's presentation fixes

Codex's resolution is recorded in [OUTSIDE_SURFACE_INCREMENT.md](OUTSIDE_SURFACE_INCREMENT.md#review-findings-resolved). Sections 1–7 above describe the original 42/42 build. They are unchanged apart from the marked discontinuity correction in §7. Codex archived that run separately. I copied the standard output folders to my scratchpad before this follow-up run.

### Focused browser run

Command: `bash scripts/verify-browser.sh --grep 'outside reproduction enforces|outside saved report|project revisions'`

- Start **2026-10-15T14:35:50.065Z**, duration 7.6 s.
- **3 passed**: 0 skipped, 0 unexpected, 0 flaky.
- All three `browser-errors` attachments are empty.
- This is a focused rerun. It does not replace a full-suite run of the post-fix build.

### Visual checks

**S1, report units: resolved.** I rendered both new PDFs: `calculation-report.pdf` has 11 pages and `outside-report.pdf` has 9. Every page was inspected.
- The Kmat trace unit now reads `ksi√in` on one line: calculation report page 10, outside report page 8.
- Columns stay readable.
- I compared the extracted text with the original 0.9.0 renders. Apart from run IDs and timestamps, the only differences are the unit cell and one line-break shift in a footnote. There are no numerical or wording changes.
- Run IDs and fingerprints are not split.

**S2, schematic label: resolved at 390 px.** On the narrow CD1-2 screenshot, "Outside surface · pc = 0" sits on its own row above the 2c label and dimension line, with no overlap.

**S2 at desktop width: not checked.** None of the three scenarios leaves the outside schematic on screen at 1440 px. I tried a scratch capture, but its local server never started, so it produced no screenshots. The handoff says not to use another browser route, so I did not pursue it. Desktop width remains unchecked. It could be confirmed later from the full-suite run's `published example demethanizer-cd1-2` screenshot.

**S3, "· fixed" tag: resolved.** At 390 px each tag stays whole on the right of its label, for example "Polynomial coefficient, σ0" with "· fixed" alongside. The field text wraps instead, and the page has no horizontal overflow; the scenario asserts this.

### Correction to §7

The discontinuity bullet in §7 was wrong for the nozzle cases. I rechecked the extracted text:
- **CD1-2 and CD2-2:** Lmsd = **0 in** (PDF 27 and 49).
- **AB1-2 and AB2-2:** Lmsd = **4.6019 in** (PDF 73 and 92).

Codex's clarification is correct. Neither distance establishes applicability.

### Result

No new findings. S1 and S3 are resolved, and S2 is resolved at 390 px. The open engineering items in §7 are unchanged: the FEA coordinate definition, the inferred Tref and the discontinuity effects. These checks do not establish engineering acceptance or full Part 9 applicability.
