# Claude review: 0.15.0 full inside-pressure Eq. 9B.187

This review was requested in [CLAUDE_REVIEW_0150_HANDOFF.md](CLAUDE_REVIEW_0150_HANDOFF.md). It is an **independent review of Codex's unchanged 0.15.0 work**. I did not edit any implementation, test, fixture, dependency or engineering record. Checks used temporary databases and my session scratchpad. Before the run I copied the standard browser outputs, which held the final 0.14.0 65/65 run, to my scratchpad.

The scope is application 0.15.0, engine 0.9.0, register 0.5.0, study report template 1.0.4 and inventory 1.1.0.

**Summary:** the full-pressure calculation is correct.
- Eq. 9B.187 and the whole 9C.5.10 reference-stress chain match the supplied PDF.
- The engine agrees with my own weight-function integration to within 5e-15 at every one of 305 geometries.
- The default mode matches engine 0.8.0 exactly in 42 variants.
- Saved records open without recalculation.

The desktop browser run passed **69/69**. I found three low-severity findings, all in the user interface, and three suggestions. None of them affects a calculated or archived number.

## 1. Integrity and verification runs

- **Manifest:** all 123 files in [evidence/pressure-0150.json](evidence/pressure-0150.json) matched before the run. The source PDF SHA-256 is `1935bc58…8545a66` before and after.
- **Changes during the review:** at 20:35 local time, five documentation files changed: `AGENTS.md`, `CLAUDE.md`, `README.md`, the 0150 handoff and `docs/NEXT_INCREMENT.md`. `docs/CLAUDE_DEVELOPMENT_HANDOFF.md` was also added. These edits record a development-ownership transfer and are covered by [evidence/claude-development-transfer.json](evidence/claude-development-transfer.json); all 124 of its files match. Every implementation, test and data file still matches the original 0.15.0 manifest, so the reviewed code did not change.
- **Browser:** `bash scripts/verify-browser.sh`, with the default reporters.
  - Start **2026-10-16T03:34:30.321Z**, duration 116.9 s.
  - **69 passed**: 0 skipped, 0 unexpected, 0 flaky.
  - All 69 `browser-errors` attachments are empty.
  - All four `pressure-solution.spec.cjs` scenarios passed.
- **`FFS_DB_PATH=<temp> python3 -m unittest discover -s tests`:** **234 tests, OK**.
- **`npm run test:unit`:** **56 pass**.

## 2. Source check

I rendered PDF pages 550, 566–567, 776–778, 782, 785, 790 and 799–800 from the supplied PDF myself and compared them with the code (`backend/ffs/pressure.py`, `backend/ffs/engine.py`).

| Item | PDF | Result |
|---|---|---|
| Eq. 9B.187 multiplier and terms | 550 | Multiplier pRo²/(Ro²−Ri²); terms 2G0 − 2G1(a/Ri) + 3G2(a/Ri)² − 4G3(a/Ri)³ + 5G4(a/Ri)⁴; times √(πa/Q). **Matches.** The factored denominator t(2Ri+t) is algebraically identical. |
| Crack-face pressure counted once | 550 | I expanded the Lamé hoop stress myself. pRi²/(Ro²−Ri²)·(1 + Ro²/r²) plus the face pressure p gives pRo²/(Ro²−Ri²)·(2 − 2x/Ri + 3(x/Ri)² − …). So the 2G0 term already contains p, and the engine adds nothing else. **Correct.** |
| G0/G1 from A0/A1 (9B.189–190) | 550 | Base uses the sum of all seven A terms (β = 1); edge uses A₀ only. **Matches.** |
| M1–M3, N1–N3 and G2–G4 (9B.267–280) | 566–567 | Every coefficient matches at both tips. |
| Pm = pRi/t and Pb = p/2 (9C.48–49) | 785 | **Matches.** In full mode, `automatic` gives Pb = 0.1375 ksi even at the original geometry. |
| Mt (9C.8) at λa = 1.818c/√(Ri·a) (9C.19) | 776, 778 | **Matches**, including the 1.533×10⁻⁶ λ⁴ term. |
| Ms = 1/(1 − a/t + (a/t)/Mt(λa)) (9C.18) | 777 | **Matches.** This is the rectangular net-section area; 9C.17, 9C.20 and 9C.21 are not selected. |
| g = 1 − 20(a/2c)^0.75 α³ (9C.32) | 782 | **Matches.** Note (d), which applies when a > c, cannot arise because a/c ≤ 1. |
| σref (9C.85) and α = (a/t)/(1 + t/c) (9C.86) | 790 | **Matches**, including (1 − α)² both inside the square root and in the denominator. |
| Heavy-wall 9C.14 / Table 9C.2 | 799–800 | Not implemented. The t/Ri < 1 restriction is worded as a project limit, not a limit of Table 9B.12 or 9C.5.10, in the error message, UI note, report, register and increment document. |

**Inventory:** 1,652 identifiers, 722 equations and 101 named methods, unchanged. Exactly 11 equations moved from `mapping_pending` to `partial`: 9B.187, 9B.189, 9B.190, 9C.8, 9C.18, 9C.19, 9C.32, 9C.48, 9C.49, 9C.85 and 9C.86.

**Coefficient data:** the Table 9B.12/9B.13 and Table 9.3 datasets are byte-identical to the 0.14.0 files. In `backend/`, only the coverage JSON changed among data files.

## 3. Independent calculation

I wrote my own checker (`scratchpad/r0150/indep.py`). It shares nothing with the engine or with Codex's 50-digit check except the table lookup, which was reviewed in 0.14.0.

- **Method:** it numerically integrates the 9B.262/263 weight functions with 60-point Gauss–Legendre quadrature, using my own substitutions (x = a(1 − u²) at the base, x = a·v² at the edge). It computes M/N directly from the printed formulas, so it bypasses the closed-form G2–G4 entirely.
- **Weight-function sanity check:** uniform and linear stress reproduce G0 and G1 to within 5.3e-15.
- **Pressure K:** I applied the printed fourth-order traction. Over the sample geometry, four fixed geometries (including t/Ri = 0.99 with a/t = 0.8, and a/c = 0.03125) and 300 random geometries (t/Ri 0.002–0.999, a/t 0.01–0.8, a/c 0.031–1), the worst relative difference from the engine is **5.0e-15**.
- **Reference stress:** recomputed from the PDF formulas; the worst difference is **4.4e-16**.
- **Sample values:** K base 15.582586110802977 and edge 5.423961141403402 ksi√in; Lr 0.4470161664015031. These agree with the engine and with the table in the increment document.

**API probes (`scratchpad/r0150/probe.py`, TestClient, temporary database): 46/46 passed.**
- **A1 requirement:**
  - Refused for example coefficients and for manual input with only A0.
  - Manual A0+A1 rows equal to the table give identical K.
- **Reference choices:**
  - `neglect_small_bending` is refused.
  - `include_bending` gives the same result as `automatic`.
  - Default G0 mode still neglects Pb at the original geometry.
- **Heavy wall:**
  - t/Ri = 1 and 1.5 are refused by `/api/calculate` and `/api/assessments`, and blocked in a study preview and saved study.
  - t/Ri = 0.9999 is calculated.
- **Wrong templates:** full mode is refused for CD1-1 (KCSCLE2) and for the outside templates CD1-2 and AB1-2.
- **ξ handling:**
  - Published ξ is unavailable in full mode.
  - Manual ξ bound in G0 mode becomes "different Lr/X pair" after a mode switch.
  - The applicability scope fingerprint changes with the mode.
- **Scaling and units:**
  - US and SI agree: K to 1e-6 relative and Lr exactly.
  - Scaling every length by k multiplies K by √k exactly and leaves Lr unchanged.
  - K and Lr are linear in pressure.
- **Zero pressure:** K = 0 and Lr = 0, with the zero-primary Table 9.3 bypass giving ξ = 1.
- **Primary polynomial:** changing the stored primary polynomial changes nothing.
- **Nonuniform profiles:**
  - Residual and secondary profiles match my own weight-function integral to within 1.1e-15.
  - A negative residual SIF is refused.
  - G0 mode still refuses nonuniform profiles.
- **Saved studies:**
  - A study with full, G0 and heavy-wall cases saves, opens and prints with **0 engine calls** (counted by wrapping `_calculate`).
  - Every recorded pressure term and reference-stress value appears in the report to 9 significant figures.
  - The pressure section appears only once, for the full-mode case.
- **Legacy fixtures (engine 0.4.0 to 0.8.0):** each opens unchanged, with 0 engine calls, no pressure section and no `equation_9b_187`.
- **Drafts and comparison:** drafts and draft runs keep `pressure_sif`, and `/api/compare` shows both modes.

**Compatibility (`scratchpad/r0150/legacy.py`):** I ran the frozen `before-source` engine 0.8.0 and the current engine on **42 default-mode variants**.
- **Variants:** for each of the nine examples, the published case, SI and automatic tables. For the inside templates, also changed geometry and pressure, `include_bending` and zero pressure.
- **Result:** every result field is identical except `engine_version`, `input_hash` and the applicability register's version, fingerprint and the intentionally reworded `reference_stress` row. This is wider than Codex's comparison, which covered the nine published cases only.

## 4. Browser screenshots and printed reports

### Screenshots

- **`full-pressure-trace` (1440 px):**
  - The full selector is in Method & coefficients.
  - The trace shows all five Gi values: base 1.19182 / 0.70236 / 0.53005 / 0.43939 / 0.38235; edge 0.41420 / 0.04868 / 0.01760 / 0.00914 / 0.00564.
  - It shows Kᴾ 15.58259 / 5.42396, the λa, Mt, α and g rows, and pc labelled "already included".
  - See F2 and F3 for the banner and the scope wording.
- **`full-pressure-method-narrow` (390 px):** readable, with no page widening. The selector, note and reference choices fit, and the FAD table scrolls inside its own box.
- **`full-pressure-manual-study`:** shows only the finished study: 2 calculated, depth 0.21 with Lr 0.4472. The dialog itself is not captured. The scenario asserts what matters: the A1 field is visible and "A1 needs exactly 7" appears after the main editor has returned to G0 mode.

### PDFs

The run generated eight PDFs. I extracted the text of all of them and rendered pages as images.

- **`full-pressure-study-report.pdf`, all 19 pages inspected:**
  - Pages 1–2: provenance (engine 0.9.0, template 1.0.4), 1 calculated and 1 blocked, the case overview.
  - Pages 3–6: case 1's applicability register, including the new reference-stress text.
  - Pages 7–9: inputs, methods, A0/A1 rows and the Table 9B.12 lookup.
  - Pages 10–12: "Recorded full pressure solution", with the source PDF page and hash, publication status "unverified", reference equations and pages, scope, and the base and edge term tables with bracket sums.
  - Pages 12–15: paired reference stress, results, FAD and trace.
  - Page 16: sources.
  - Pages 17–19: blocked case 2 shows the heavy-wall message, "No Lr … is inferred", its inputs and `pressure_sif equation_9b_187`.
  - I compared 35 numbers (terms, brackets, reference stress, K, Lr and Gi) against `full-pressure-study-archive`. **All match** to 9 significant figures, and the study ID matches.
- **The other seven PDFs:** the page counts equal the 0.14.0 run: automatic study 35, calculation 11, coefficient study 45, manual study 20, outside 9, outside study 20, saved study 23.
  - After removing IDs and hashes, the numbers are identical except the version strings (0.8.0 → 0.9.0, 0.4.0 → 0.5.0) and the new register references "9C.2.3" and "9C.5.10".
  - In `outside-report.pdf`, a page break moved by one table between pages 6 and 7 because of the new heading rule. The content is unchanged.
- **Old reports:** these seven reports come from fresh calculations in the tests. Archived-record behaviour was checked separately with the 0.4.0–0.8.0 fixtures in §3.
- **Carried-over heading check, closed:** in `cylinder-coefficients-study-report.pdf`, "Coefficient corner 1" now starts at the top of page 22 together with its table; it was previously stranded at the bottom of page 21. An automated scan of every page in both coefficient-bearing study reports found no corner or pressure heading left without content on its page.

## 5. Findings

### F1: switching back to G0 mode leaves a hidden A1 row in manual coefficients (low; usability)

- **Where:** `web/app.js:440–447` (the `#pressure-sif` change handler).
- **Observed:** choosing full mode with manual coefficients adds `a1 = Array(7).fill(null)` when no A1 row exists. Switching back to "Example reproduction · G0" leaves `state.coefficients.a1` in place, but the A1 inputs are hidden, because `needsA1()` is false for KCSCLE1 in G0 mode.
  - If the row was left blank, the next applicability check or calculation sends seven nulls and gets a raw 422 validation error (`coefficients.manual.a1.0 … Input should be a valid number`). The user cannot see the field to fix it.
  - If the row was filled in, the unused A1 row is silently stored with G0-mode runs and drafts. The numbers are unaffected, because G0 mode uses only G0 when profiles are uniform.
- **Reproduction (API):** `payload('sample-9-5', manual=True)` with `coefficients.a1 = [None]*7` → **422**. With `a1 = [0.1]*7`, the result is 200 with K identical to `a1 = None`.
- **Expected:** when returning to G0 mode on a KCSCLE1 template, drop the A1 row added for full mode, or at least an all-null row, so the request matches the visible form.
- **Proposed fix:** in the handler's `else` branch, set `state.coefficients.a1 = null` when the mode is manual and `!needsA1(requestPayload(), state.example)`. Add a browser or JS assertion for full → G0 → calculate with manual coefficients.

### F2: the development-preview banner still says v0.14 (low; cosmetic)

- **Where:** `web/index.html:29`.
- **Observed:** the `full-pressure-trace` and `full-pressure-manual-study` screenshots show "v0.14", while `/api/health` reports 0.15.0. Earlier releases updated this label.
- **Expected:** v0.15, or the label drawn from `/api/health`.

### F3: in full mode the calculation scope still says the example neglects pressure bending (low; wording)

- **Where:** `web/app.js:121`, where the scope card prints `example.notes`; `backend/ffs/examples.py:19`.
- **Observed:** in the full-mode screen trace, the first scope sentence reads "The original example neglects the pressure bending component for reference stress." A few lines below, the same card says "Reference stress includes Pb = p/2". The same statement also shows in G0 mode at changed geometry, where bending is included, so the issue predates 0.15.0 but is more visible now.
- **Impact:** screen only. Printed reports do not include `example.notes`, which I checked in the study and assessment reports.
- **Expected:** describe the template's origin without asserting the bending treatment, or omit that sentence when full mode or `include_bending` applies.

## 6. Suggestions

- **S1, report labels:** the "Paired reference-stress calculation" table (`backend/reports.py:102`) prints the raw keys `pm`, `pb`, `lambda_a`, `mt`, `ms`, `alpha`, `g` and `sigma_ref`. The trace and screen use Pm, Pb, λa, Mt, Ms, α, g and σref with names. Use the same labels in print.
- **S2, punctuation:** the coefficient card note reads "…pending independent review.. Full Eq. 9B.187…", with a double full stop. `backend/ffs/coefficients.py:55` ends with "." and the template in `web/app.js` adds ". ".
- **S3, inventory:** full mode now depends on the 9B.14.2/9B.14.3 weight-function equations (9B.262–263 and 9B.267–280), which remain `mapping_pending`. They are worth mapping in the next inventory pass alongside the eleven already mapped.

## 7. Engineering observations (not software defects)

- **The printed series vs exact Lamé stress:** Eq. 9B.187 is the fourth-order truncation of the Lamé field. I integrated the exact Lamé traction with the same weight functions, giving the ratio of exact to printed K:

  | Case | Base | Edge |
  |---|---|---|
  | t/Ri = 0.99, a/t = 0.8 (a/Ri = 0.792) | 0.788 | 0.990 |
  | t/Ri = 0.5, a/t = 0.8 | 0.991 | 1.000 |
  | t/Ri = 0.2 | 0.99992 | 1.000 |
  | Sample geometry | 1 − 3.5e-13 | 1 − 1e-14 |

  The printed series therefore overstates K near the t/Ri < 1 boundary, which is conservative. Whether that conservatism, or a heavy-wall method, is appropriate is an engineering decision that belongs with the 9C.14 review.
- **Unchanged open items:**
  - Publication status of the supplied PDF.
  - Approval of the interpolation methods.
  - Level 2 and component eligibility.
  - The choice of collapse model and restraint (9C.17 vs 9C.18, the g bending-restraint factor).
  - Outside FEA coordinates.
  - The Tref basis.
  - The chart y-axis scrolling at 390 px from earlier reviews.

No passing run or assistant review here establishes full Part 9 applicability or equipment acceptance.

## 8. Ownership note

The documentation edits in §1 record a transfer of implementation to Claude. This review was done strictly as an independent review of the frozen Codex target; I made no implementation changes. Any fixes for F1–F3 that I make later would be implementation by Claude, not independent review, and should be recorded that way.

## 9. Resolution in 0.15.1 (Claude implementation — not independent review)

After the owner confirmed the ownership transfer directly, Claude implemented the fixes below. Checks on these changes are **implementation verification by their author**; a later independent review remains separate.

| Item | Change |
|---|---|
| F1 | `web/app.js` `#pressure-sif` handler: returning to G0 mode with manual coefficients on a template that does not need A1 now clears the hidden A1 row. New browser scenario *returning to the G0 method drops the hidden manual A1 row* asserts the A1 inputs disappear, the request carries `a1: null` and K equals the original example. |
| F2 | `web/index.html` banner now reads v0.15. |
| F3 | `backend/ffs/examples.py` Example 9.5 note now says the original worked example neglected pressure bending and that each result states its own treatment. Catalog text only; it is not in calculation fingerprints. |
| S1 | `backend/reports.py` prints named labels with equation references (for example "Reference stress, σref (9C.85)"); archived keys are unchanged. Python report test asserts two labels. |
| S2 | The coefficient card strips a trailing full stop from the recorded source before adding its own. |
| S3 | Deferred to the next inventory update (eligibility increment). |

Versions: application **0.15.1**, study report template **1.0.5**. Engine 0.9.0, register 0.5.0, inventory 1.1.0, datasets, SQLite schema and archive envelopes are unchanged; no numerical result changes.

Checks actually run (logs in `.work/verification/review-fixes-0151/`):

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **234 tests, OK**.
- `npm run test:unit`: **56 pass, 0 fail**. `npm run test:study-data-api`: **passed**. `node --check` on `web/app.js`: passes.
- `bash scripts/verify-browser.sh` (default reporters): start **2026-10-16T03:57:55.509Z**, 109.4 s, **70 passed**, 0 skipped/unexpected/flaky; **all 70 browser-error logs empty**. The previous 69/69 review run was archived first at `.work/verification/browser-0150-claude-review-20261016T033430Z/`.
- The regenerated `full-pressure-study-report.pdf` (19 pages) contains the new labels and template 1.0.5, with no double full stop.

The manifest for this state is [evidence/review-fixes-0151.json](evidence/review-fixes-0151.json).
