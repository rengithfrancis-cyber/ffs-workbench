# Claude review: 0.10.0 saved-study reports

This review was requested in [CLAUDE_REVIEW_0100_HANDOFF.md](CLAUDE_REVIEW_0100_HANDOFF.md) and done in the reviewer role set by [AGENTS.md](../AGENTS.md). I did not edit any implementation, test, fixture or shared record. Checks used temporary databases and my session scratchpad. Before the run, I copied the standard browser outputs, which held the 0.9.0 focused 3/3 run, to my scratchpad. Codex had already archived them.

The scope is application 0.10.0, engine 0.6.0, register 0.2.0 and study report template 1.0.0. All 79 files listed in [evidence/study-reports-0100.json](evidence/study-reports-0100.json) match their manifest hashes, checked before the browser run and again after all checks.

**Summary:** I found no confirmed defects. There is one low-severity hardening suggestion and two cosmetic notes. The desktop browser run passed **45/45**. The outstanding 0.9.0 check of the outside diagram at desktop width is now **closed**.

## 1. Desktop browser verification

Command: `bash scripts/verify-browser.sh`, with the default reporters.

- Start **2026-10-15T15:01:05.481Z**, duration 73.3 s.
- **45 passed**: 0 skipped, 0 unexpected, 0 flaky, exit 0.
- All 45 `browser-errors` attachments are empty.
- Evidence: `test-results/results.json` and `playwright-report/`.

**Desktop outside diagram, closing the 0.9.0 item:** the `outside-desktop` attachment shows CD1-2 at 1440 px. "Outside surface · pc = 0" sits on its own row above the 2c label and dimension line, with no overlap. The other values on the screenshot are correct: crack surface Outside, Kp 16.806 / 7.797 ksi√in and Lr 0.7374.

**Narrow study report:** the `narrow-study-report` screenshot (390 px) is readable. Case tables wrap within the page, long fingerprints wrap inside their cells, and the scenario asserts no page overflow.

## 2. Printed reports

I rendered every page with `.work/verification/render-report.swift` and inspected each one.

### `saved-study-report.pdf` (Example 9.5 mixed study, 21 pages)

- **Provenance:** study ID, save time, Standalone project, original study, engine 0.6.0, study/archive versions 0.1.0 / 1.0.0, template 1.0.0, and a fingerprint on one line.
- **Summary:** 1 calculated, 1 incomplete, 1 blocked, total 3. Numerically complete is "No" and the envelope status is "incomplete". The highest Lr and highest Kr are reported as separate observations, each naming its case and ID.
- **Original preview note:** labelled correctly.
- **Overview:** all three cases appear once, in request order, each with its ID. Unavailable values read "Not available", not zero. Navigation links match the cases.
- **Page breaks:** each case starts on a new page (pages 3, 11 and 19). Table headers repeat across breaks, as on page 20.
- **Blocked case:**
  - It shows the archived message and states "No Lr, stress intensity, FAD result or crack-face pressure is inferred".
  - It lists the recorded inputs in US units, and the submitted settings with unset ξ shown as "Not supplied".
  - It shows no result sections.
- **Formatting:** units and numbers are unbroken.

### `outside-study-report.pdf` (CD1-2 study, 19 pages)

- Both cases appear: "Source 500 psi" is calculated and "Context 800 psi" is incomplete.
- Each case keeps the outside wording:
  - "Assessment pressure (context only; crack-face pressure is zero)" with 500 or 800 psi.
  - A trace row showing **pc = 0 psi**.
  - "physical coordinate origin unverified".
  - The outside-coordinate source requirement.

### Assessment reports

`calculation-report.pdf` (11 pages) and `outside-report.pdf` (9 pages) match my renders after the 0.9.0 fixes. After removing run IDs and timestamps, the extracted text is identical. This agrees with Codex's byte-for-byte HTML regression. The `ksi√in` units remain unbroken.

## 3. API probes of the report endpoint

I ran these against a temporary database through `TestClient`. I saved a 5-case CD1-2 study with these cases:

| Case | Setup | Status |
|---|---|---|
| `b` | Baseline; label contains `<script>…&"'` | calculated |
| `p800` | Pressure 800, correct manual ξ at the base, stale binding at the edge | incomplete: base Kr shown, edge pending |
| `d08` | Depth 0.08 with stale manual outside rows | blocked |
| `y20` | Yield 20,000, so Lr 1.47 | incomplete; envelope outside |
| `zz` | Residual 0 | calculated |

Results:

- **No recalculation and no writes.** I wrapped the engine's `_calculate` to count calls. The report made **0** calls, the database file hash was unchanged, and the study and assessment counts were unchanged.
- **Ordering:** sections follow request order and carry the right `data-case-id` and status.
- **Values:** every archived Lr, Kr boundary, trace value, KP/KR/KSR, Φ0, KJ, X, ξ, Φ, Kr, A0 coefficient and per-case `input_hash` appears in its own case section, formatted to 9 significant figures. The study hash is present. **No value is missing.**
- **Overview:**
  - `p800` shows base 0.833587097 with edge "Not available".
  - `y20` shows Lr 1.47472255 with Kr "Not available" and envelope "outside envelope". The known exceedance stays visible while the case is incomplete.
  - `d08` shows "Not available" throughout.
  - The overall study envelope is `outside_envelope`.
- **Manual ξ:** the "Recorded manual ξ inputs" table shows the stale edge binding and its source, and "Pending" marks missing values.
- **Blocked outside case:** it lists the stale manual rows' source among the submitted settings. It has no "Load ratio" or "Primary K" section.
- **Escaping:** no raw `<script>` appears, and the escaped form does. Case anchors use `case-N`, not user IDs, and the JSON link uses `quote()`.
- **Errors:** `/api/studies/nope/report` returns 404. The 409 path for mismatched archives is covered by Codex's unit tests; I didn't build a corrupt archive myself.
- **Legacy fixtures:** the engine 0.4.0 and 0.5.0 fixtures render from the record without changing it. They show the legacy inside-surface note and no new pc row.

**UI wiring:** the "Open study report" link exists only in the saved-record view (`web/app.js:715`). The study help reads the study's own template through `studyExample()` (`web/app.js:460`), not the template open in the editor. Outside pressure and depth have their own wording at `web/studies.mjs:65–68`. The browser scenarios cover the report's identity while a copy is edited, and opening a report without any POSTs.

## 4. Regression evidence

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests`: **174 tests, OK**.
- `npm run test:unit`: **34 pass**.
- Browser: 45/45, as in §1.

## 5. Suggestions (no confirmed defects)

### S1: study report response lacks the assessment report's security headers (low; hardening)

- **Where:** `backend/app.py:84–90`.
- **Observed:** `GET /api/studies/{id}/report` returns HTML with no `Content-Security-Policy` and no `X-Content-Type-Options` header. `GET /api/assessments/{id}/report` (`app.py:117–122`) sets `default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'` and `nosniff`.
- **Impact:** the study report renders more user-supplied text than the assessment report: study names, case labels, ξ sources and evidence. Escaping is correct, as verified above, so this is defence in depth only.
- **Proposed fix:** apply the same headers to the study report, ideally from one shared constant. Add an API test that checks both routes.

### S2: blocked outside cases show a bare "Pressure" label (cosmetic)

- **Where:** `backend/reports.py`, in `input_rows()`.
- **Observed:** the context-only label depends on `result['primary_loading']`. A blocked case has no result, so the recorded pressure of a blocked outside case is labelled plain "Pressure".
- **Impact:** small. The case still says no crack-face pressure is inferred.
- **Proposed fix:** if useful, derive the label from the recorded `example_id`'s surface in the catalogue rather than from the result.

### S3: empty containers appear as `{}` in the settings table (cosmetic)

The blocked-case settings table prints "applicability / reviews: {}" on page 21 of the mixed report, because `_settings()` falls through to `str(value)` for an empty dict. Showing "None recorded" would read better.

## 6. Engineering questions (open; not software defects)

These are unchanged and are not addressed by a reporting increment:

- **Outside stress coordinates:** the FEA path definition for the outside polynomials is still needed.
- **Tref:** the inferred −12.825 °F vs the displayed −12.82 °F; the material basis needs confirming.
- **Discontinuities:** CD1-2 and CD2-2 have Lmsd = 0 and AB1-2 and AB2-2 have 4.6019 in; their effects need review.
- **Governing source:** governing-source and domain verification remains outstanding.

The passing tests and report reproductions do not establish engineering acceptance or full Part 9 applicability.
