# Independent review: application 0.68.0–0.73.0

Codex reviewed Claude's six frozen increments on 2026-10-17, using an isolated copy of the 0.73.0 snapshot (engine 0.32.1). **Two confirmed medium-severity report defects remain.** The earlier hole/vacuum-ring findings and single-crack question are resolved. No numerical defect was found in the calculations exercised in this review. This is not an exhaustive review of the engineering decisions register, engineering acceptance, or full Part 9 applicability.

Claude remains implementation owner. No application, test, dependency, configuration or shared-plan files were edited by Codex. Only this review and its evidence were added.

## F1 — Medium: Method B engineering report draws the wrong FAD and attributes the stored limit to Eq. 9.22

**Locations:** `backend/engineering_report.py:526`, `:531–534`; `backend/figures.py:771`.

**Observed:** `fad_blocks` labels the archived Method B `kr_limit` with the general Eq. 9.22 formula and caption. Its `fad_chart` call constructs a fresh general curve, irrespective of `fad.material_curve`. The engineering report also omits the material curve's provenance and conversion basis in the reproduced case.

**Reproduction:** `probes.py` uses the synthetic material payload from `EngineIntegrationTests.material_payload()`, adjusts only toughness so that the governing point lies between the two boundaries, saves an assessment through the API and fetches its engineering report. The archived values are:

| Quantity | Recorded value |
|---|---:|
| Lr | 0.44701616640150316 |
| Method B limit | 0.8392486725446353 |
| General Eq. 9.22 limit at the same Lr | 0.9685050429654918 |
| Governing Kr | 0.9038768577550634 |
| Recorded result | outside_envelope |

The chart therefore places the governing point inside the general envelope while the recorded Method B comparison is outside. The result table retains the correct material limit, but presents it as the output of the wrong equation. This is a misleading engineering record, beyond a cosmetic report-polish item. It does not change the stored calculation.

**Expected:** Use the archived material ordinates, respect the recorded effective cut-off, identify Eqs. 9.19/9.20, and include the recorded material-data basis, fingerprint and uncertainty limitation. General and legacy reports must retain their original basis. Until implemented, explicitly refuse this report type for material-curve records rather than render a conflicting curve.

**Verification requested:** a report test with Kr between the two boundaries, checking both the plotted data and equation label; material data/source round trip; SI and legacy reports unchanged. Include a material-curve saved-study report if it shares report paths.

The limitation is already disclosed in `METHODB_UI_INCREMENT.md`; disclosure does not make the generated chart correct. Method B is not yet end to end through engineering reporting.

## F2 — Medium: saved-tool printable reports silently omit structured inputs and results

**Locations:** `backend/tool_report.py:24–26`, `:44–46`, `:62–64`.

**Observed:** `_rows` excludes all dictionaries and lists. The request section is nevertheless headed “Request (exact, as validated and recalculated at save)”. Results are limited to top-level scalars and a small common crack-front table.

**Reproduction through the real API:**

- Save the growth payload in `tests/test_tool_runs.py`. Its request contains only `calculation` and `growth`, both dictionaries. The printed request table is empty: no original geometry, loads, material selection or growth settings are printed there. Some settings reappear in the scalar result summary, but that does not reproduce the request. The growth history and remaining-life block are also omitted.
- Save that test's weight-function payload. The archived request and result both retain `stress_points`, but the report omits them entirely. The report cannot reproduce the applied stress profile used for the calculation.

The immutable JSON records contain the omitted data and are intact. Opening/exporting those records does not lose data. The defect is the printable representation and its claim of exact input reproduction.

**Expected:** Render the structured request and relevant result blocks (tool-specific sections or a complete escaped structured-data appendix), including stress-point arrays, nested assessment/growth settings, and applicable growth history/remaining-life evidence. Render stored data only; do not recalculate. Avoid labelling a partial request as exact.

**Verification requested:** assertions on actual nested values in growth and weight-function reports, plus coverage of other nested tool requests. Current tests check HTTP success, fingerprint and disclaimer, which pass even when the request table is empty.

## Earlier findings

- **0.68 F1 closed:** the exact alpha = 1 hole case now returns HTTP 422 with a remaining-ligament explanation; no HTTP 500.
- **0.68 F2 closed:** the external-vacuum example now records sigma_mc = 0 and sigma_ref = 4411.357230346144 psi, matching the literal Eq. 9C.83 branch checked previously.
- **Q1 closed:** one-crack finite-width factors now use n = 1; the implementation and passing regression agree with the previously inspected Eq. 9B.117 instruction.

## Independent verification and limits

- All six source snapshots match their manifests: 409, 412, 414, 420, 425 and 429 files respectively. The working tree initially matched frozen 0.73.0 in all 429 files.
- Independently reran **583 Python tests, 62 JavaScript tests and nine frontend/API contract checks**: all passed, using disposable databases and the isolated source copy.
- Independently read the archived browser JSON: **116 passed, zero skipped/unexpected/flaky; all 116 browser-error attachments decode to empty arrays**. This was inspection of Claude's recorded run, **not a new browser run**. No live browser/server or alternate route was used.
- Visually inspected source PDF pages **150, 152, 473 and 515**. Eq. 9.19/9.20, engineering-to-true conversion and the selected average-flow-stress equation match the implemented formulas. Interpolation, origin-chord treatment, data adequacy and material applicability remain engineering interpretations; this check does not approve them.
- Independently evaluated **2,000 material-envelope ordinates** over four synthetic stress-strain curves: maximum absolute difference **2.22e-14**. The exercised full-engine US/SI pair gives the same material limit, **0.8392486725446353**.
- Checked the saved-tool endpoints with growth, weight-function and ring requests. Existing tests additionally exercise all 16 tool registries, immutability, migration, idempotency and reopen without recalculation.
- Source PDF SHA-256 remains `1935bc585d0e1987a73e60b54d98e26b9c1a53c28dd43de99ff5ce16f8545a66`.
- No fresh printed-PDF layout inspection, live-browser verification or exhaustive 176-entry EDR review was performed. Formatting/disclosures were reviewed by source and the rerun tests; that is not a new visual walkthrough.

During review Claude advanced the working tree to **0.73.1**, fixing the earlier growth block-source issue. All tests and findings here remain explicitly bound to frozen **0.73.0**. The two report modules cited above were unchanged at the post-review check. No review conclusion is extended to the in-flight increment.

Evidence: `docs/evidence/codex-review-0730.json`; reproducible probes, generated HTML/JSON, test logs and source-page renders: `.work/verification/codex-review-0730/`. Generated report HTML was checked programmatically/source-wise, not rendered as a printed PDF.
