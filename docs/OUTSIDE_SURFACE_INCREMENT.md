# Outside-surface report reproductions — application 0.9.0 / engine 0.6.0

CD1-2, CD2-2, AB1-2 and AB2-2 are selectable numerical reproductions. The app now contains all eight Demethanizer source cases and Example 9.5. This increment does **not** establish a general outside-surface solver: the physical stress-coordinate convention is unresolved, so outside cases retain their original geometry and primary polynomial, including when manual coefficients are used.

Codex implements and integrates; Claude independently reviews under [AGENTS.md](../AGENTS.md). The official 0.9.0 desktop run passed **42/42**, and independent review found no confirmed numerical, integration or scope-limit defects. The browser check is closed for that tested build. After three presentation fixes, the focused run passed **3/3** and print/390px checks passed. Only the outside diagram at desktop width remains visually unchecked; see [the resolution below](#review-findings-resolved). Both runs are archived separately.

## Source evidence

Source: `Demethanizer_Model-low-bound-indexing-method.pdf`, SHA-256 `c68a71e5ef2e0762bdaa971a305f1292480ec2e004cb6d3dc10405569e04189c`. Physical PDF pages are printed page + 1. Text was extracted across all four page ranges. Coefficient, primary/residual SIF and interaction pages below were rendered and visually inspected; all 56 coefficient entries, signs, zero crack-face pressure substitutions and eight published ξ values were checked. The coefficient rows are in `backend/ffs/outside_examples.py`; they are individual interpolated source rows, not a general table dataset.

| Quantity / physical PDF page | CD1-2 | CD2-2 | AB1-2 | AB2-2 |
|---|---:|---:|---:|---:|
| Full case | 27–35 | 49–57 | 73–80 | 92–99 |
| Input / toughness | 27 / 29 | 49 / 51 | 73 / 74 | 92 / 93 |
| Reference stress / coefficient table | 30 / 30 | 52 / 52 | 75 / 76 | 94 / 95 |
| Primary and residual SIF | 33 | 55 | 78 | 97 |
| Interaction / final FAD | 34 / 35 | 56 / 57 | 79 / 80 | 98 / 99 |
| Inside radius, in | 120.0625 | 120.0625 | 4.0625 | 4.0625 |
| Assessment thickness, in | 2.6175 | 2.6175 | 2.2188 | 2.2188 |
| Depth / half-length, in | .075 / .3981 | .065 / .3981 | .045 / .3981 | .045 / .3981 |
| Assessment temperature, °F | −200 | −200 | −150 | −200 |
| Assessment pressure / crack-face pressure, psi | 500 / 0 | 500 / 0 | 500 / 0 | 500 / 0 |
| Distance to major structural discontinuity Lmsd, in (source context) | 0 | 0 | 4.6019 | 4.6019 |
| Uniform residual stress, psi | 10000 | 10000 | 9500 | 9500 |
| Yield strength, psi | 40000 | 40000 | 37500 | 37500 |
| Supplied Kmat, psi√in | 27632.62 | 27632.62 | 28498.91 | 27626.95 |
| Optional KIR Tref, °F | −13.3 | −13.3 | −12.82 | −12.82 |
| ξ, base / edge | 1.1825 / 1.1826 | 1.1904 / 1.1905 | 1.2012 / 1.2016 | 1.1943 / 1.1946 |

All four use plane stress at both positions, no secondary stress, Table **9B.13** outside-surface coefficients and the displayed KCSCLE2/RCSCLE2 equations. Geometry already includes the report's corrosion treatment. Full length .7962 in becomes half-length .3981 in. The nozzle yield is 37,500 psi from Step 7, not the rounded 38 ksi heading. Outside nozzle cases have nonzero residual stress, unlike the inside nozzle cases.

Primary vectors, in psi, are substituted exactly as printed:

- CD1-2: `[32712, -14551, 31285, -65013, 42991]`.
- CD2-2: `[35341, -18737, 22045, -42543, 26841]`.
- AB1-2: `[42929, -62877, 64011, -50901, 20563]`.
- AB2-2: `[42821, -64049, 53568, -26982, 4285]`.

## Coordinate question and enforced bounds

The source uses these same vectors in its outside primary-SIF and reference-stress substitutions, without displaying a coordinate transformation. The FFSpro manual's general stress example describes x = 0 at the inside face (physical PDF 116–117), but that tutorial does not resolve the convention for the outside equations in this plant report. Matching the numerical substitution is evidence of reproduction, not proof of a physical coordinate origin or code applicability. We neither reverse the polynomial nor relabel it as an established outside-origin profile.

The explicit basis is `source_report_polynomial`. The outside templates:

- Fix the four geometry quantities and all five primary polynomial coefficients to their source values. Unit conversion is allowed within existing floating-point tolerances. The API enforces these restrictions even with new manually bound coefficient rows; the UI marks the fields read-only.
- Use **pc = 0** for primary SIF. The stored assessment pressure is context only, does not rescale imported loads and does not change Lr or SIF. It is labelled accordingly. This is not a pressure operating-envelope analysis.
- Accept supplied uniform residual stress and no secondary stress. Arbitrary polynomial profiles and the Example 9.5 weld provider are blocked, even if a polynomial happens to be uniform; physical profile conventions must be verified before extending the provider contract.
- Retain supplied or indexed toughness, US/SI conversion, supplied yield and manual ξ workflows. Changed residual/yield/constraints may require new ξ. Published ξ eligibility remains conservatively bound to the source pressure as well as geometry, coefficients, loading, yield and both constraints; changing source pressure invalidates published ξ even though the outside Lr/X pair is unchanged. A manual ξ bound to an unchanged Lr/X pair remains valid.
- Add an uncloseable `outside_coordinate_source` check alongside `governing_source`. An explicit inside-origin declaration conflicts with the outside reproduction basis. Declaring the report basis only satisfies the software-input condition; it cannot close either source requirement or establish acceptance.

Inside templates preserve their previous numerical behavior and editable/manual geometry workflow. Declaring an outside surface on an inside template still blocks calculation; select the actual outside source template instead.

Manual coefficient requests now include `surface: inside | outside`. Missing surface defaults to **inside** for legacy compatibility. A request cannot reuse a declared inside row as an outside row merely because geometry and method match. The UI records the selected surface; provenance and reports retain both surface and table. It remains the analyst's responsibility to supply actual rows from the appropriate reviewed table. Automatic 9B.12/9B.13 interpolation is not installed.

## Intermediate benchmarks and precision

`tests/test_outside_demethanizer.py` independently transcribes printed Pm, Pb, reference stress, Q, Ms, Lr, all ten Gi, both primary/residual SIFs, effective lengths, Φ0, KJ, X, ξ, Φ, Kr and the FAD ordinate. Runtime `expected` values are not used as test targets.

| Case | Calculated Lr | Calculated Kr base / edge | Report Kr base / edge | Calculated FAD boundary |
|---|---:|---:|---:|---:|
| CD1-2 | .737361275 | .833587097 / .384375566 | .8336 / .3844 | .859728076 |
| CD2-2 | .760670993 | .832306675 / .351478857 | .8323 / .3515 | .842881958 |
| AB1-2 | .788335309 | .785389280 / .265699239 | .7854 / .2657 | .820671612 |
| AB2-2 | .767022096 | .807298179 / .273194080 | .8073 / .2732 | .837999859 |

These are the **supplied-Kmat** defaults. Loading the KIR property preset calculates Kmat from the displayed Tref and can give slightly different results.

Tolerances follow printed precision: half a final digit for stresses, dimensionless quantities, SIFs and KJ. The existing nozzle primary-SIF allowance is 0.03 psi√in because the report displays thickness 2.2188 in while its table ratio is consistent with approximately 2.21875 in. With that more precise thickness, the nozzle base-SIF substitutions move about 0.007 psi√in toward their printed targets; the displayed input remains unchanged. No coefficients are adjusted to force agreement.

Four-decimal ξ carries half-digit uncertainty. Φ comparisons allow `0.00005 + Φ0 × 0.00005`; Kr comparisons allow `0.00005 + Φ0 × 0.00005 × KSR/Kmat`. This covers CD1-2 edge Φ (calculated 1.183441265, printed 1.1835) and CD2-2 base Φ (calculated 1.211850798, printed 1.2118) without changing ξ. This is a precision explanation, not knowledge of the source software's internal values.

AB1-2's displayed Tref = −12.82°F gives **28498.787662 psi√in**, versus printed 28498.91. AB2-2 gives **27626.888727**, versus 27626.95. The derivative of KIR with respect to Tref explains sensitivity to the displayed two-decimal input. Tests propagate ±0.005°F through the exponential and add the Kmat half-digit .005 psi√in: `(KIR − 26800) × expm1(.0144 × .005) + .005`. This yields approximately .1273 and .0645 psi√in allowances. The earlier 0.1 psi√in nozzle allowance was insufficient for AB1-2 at −150°F; the replacement is source-precision based, not a fitted output tolerance. Cylinder KIR comparisons keep the prior .01 psi√in allowance.

## Integration and verification

Application/npm version 0.9.0, engine 0.6.0 and applicability register 0.2.0 identify this change. Study preview 0.1.0, archive 1.0.0 and SQLite schema 3 are unchanged. New results include `primary_loading` and a crack-face-pressure trace; coefficient provenance includes surface/table. Reports render these archived fields. Earlier records without them use the legacy inside-branch explanation and are never recalculated on opening.

The source-condition button, geometry diagram, input locks, coefficient editor, property presets, profile choices and eight-case reference inventory use the selected surface. Saved snapshots, project revisions, comparisons and saved studies retain the new basis. A changed-depth outside study case is blocked; valid cases remain visible. Engine 0.4.0 and 0.5.0 saved-study fixtures are preserved and reopened unchanged under the new engine. Current study fixtures were regenerated through an isolated in-process API; existing previews need refreshing before a new save because their engine-bound fingerprints changed.

Verification: **162 Python tests**, **33 JavaScript tests**, JavaScript syntax checks, and **42 Playwright scenarios collected**. Python tests and API fixtures use temporary databases with `FFS_DB_PATH` set before app import. No engineering database, live server or browser was used. See [the evidence index](evidence/outside-090.json).

Claude subsequently completed the desktop run, visual inspection of all pages of both reports, and independent source/code review. [The review](CLAUDE_REVIEW_090.md) and [browser evidence index](evidence/browser-090-20261015.json) supersede the execution-pending status in the initial implementation manifest. The 42/42 run predates the three presentation fixes below.

Next engineering work: obtain governing 2021 outside-surface coordinate/domain evidence and the underlying FEA path definition; resolve bending sign and any required transformation against independent benchmarks; then enable changed outside geometry/stress profiles. Source table ingestion (9B.12, 9B.13 and 9.3), depth studies with valid data at every geometry, discontinuity applicability, full Part 9 assessment and broader Annexes 9A–9F remain open. DEM-01 is not complete merely because eight original numerical cases reproduce.

## Review findings resolved

The official desktop run started **2026-10-15T14:22:14.887Z** and took **65.402 seconds**: 42 passed, zero skipped/flaky/unexpected, no global or per-test errors, no retries, and 42 empty browser-error attachments. Codex verified the JSON and logs and archived the JSON, HTML report, screenshots, PDFs and original review note under `.work/verification/browser-090-20261015T142214Z/`. All 72 implementation-manifest files and the source PDF matched before these follow-up edits. Claude also reports 162 Python and 33 JavaScript tests passing. Claude subsequently added the focused-run result and a marked Lmsd correction to the working review note; both review versions are archived.

| Finding | Implemented response | Verification boundary |
|---|---|---|
| S1: toughness unit wraps in the printed trace | Apply the existing no-wrap cell style to trace units as well as values in `backend/reports.py`. | Resolved: Claude inspected all pages of both new PDFs; Codex confirmed unbroken units on inside page 10 and outside page 8. Six existing report/archive checks pass, and the four archived outside HTML comparisons changed only the unit-cell class. |
| S2: outside label overlaps the 2c dimension | Move the surface label to its own row above the dimension label/line in `web/app.js`. | Resolved at 390px: Claude and Codex inspected the screenshot. Desktop-width visual check remains open. Geometry, dimensions and calculations are unchanged. |
| S3: separator splits from “fixed” on narrow screens | Give the fixed-input tag `white-space: nowrap` and prevent flex shrinking in `web/styles.css`. | Resolved at 390px: tags stay whole and the focused browser scenario confirms no horizontal overflow. Tag text and input behavior are unchanged. |

Codex inspected the archived narrow screenshot and the affected PDF pages (inside page 10, outside page 8), confirming the reported layout issues. No new browser/server was launched here under the existing execution restriction. The initial full run is valid for its recorded build; it is not a post-fix run. Application 0.9.0, engine 0.6.0, register 0.2.0, dependencies, numerical providers, tests and fixtures are unchanged by this follow-up.

The focused desktop follow-up ran these **three existing scenarios**:

```bash
bash scripts/verify-browser.sh --grep 'outside reproduction enforces|outside saved report|project revisions'
```

It started **2026-10-15T14:35:50.065Z**, took **7.632 seconds**, and passed **3/3** with zero skipped/flaky/unexpected results, no global/per-test errors or retries and three empty browser-error logs. Codex verified and archived the JSON/HTML reports, screenshots, both PDFs and updated review note under `.work/verification/browser-090-focused-20261015T143550Z/`; see [the focused evidence index](evidence/browser-090-focused-20261015.json). All 72 files in the post-fix source manifest and the source PDF matched when these artifacts were checked, before this documentation-only update.

Claude inspected all 11 pages of the calculation report and all nine pages of the outside report. Their text comparison found only the repaired unit line, one footnote line break and run IDs/timestamps changing. Codex rendered both archived PDFs and confirmed the repaired units on pages 10/8, then inspected all three final screenshots. The outside screenshot is 390px wide; the two 1440px screenshots show a saved study and the inside Example 9.5 assessment. Neither provides the missing outside-desktop view.

**Only the outside diagram at 1440px remains to be visually checked**, using the `published example demethanizer-cd1-2` screenshot from the next normal full browser run. No extra browser route was used. This focused run verifies the affected workflows and available layouts; it is **not a full 42-test run after the presentation fixes**. No application, numerical, test, fixture, dependency or version changes were made while recording this result, so no further unit-test rerun is needed for this documentation update.

### Engineering record clarification

Claude's original discontinuity question said all outside cases have Lmsd = 0; Claude has now corrected and marked that bullet. The source gives **0 in for CD1-2/CD2-2** (physical PDF pages 27/49) and **4.6019 in for AB1-2/AB2-2** (73/92). Codex checked the text and rendered both nozzle input pages. This corrects the review summary only; neither distance establishes applicability, and no calculation or review gate was changed.

The identical inside/outside stress vectors still require the original **FEA through-wall path endpoints, direction, coordinate normalization, extracted stress component and polynomial-fit definition** for each case, together with the applicable 2021 equation/domain and bending-sign conventions. If CD1-2's polynomial originates at the inside wall, its outside-face value would be 27,424 psi instead of 32,712 psi. That conditional difference is evidence to investigate, not authority to transform the current inputs or modify the source reproduction. Keep outside geometry/profile limits and the source gate in place until reviewed evidence and independent transformed-profile benchmarks resolve it.

The nozzle KIR inversion suggesting Tref ≈ −12.825 °F is an inference from rounded outputs. The app retains the displayed −12.82 °F, supplied default toughness and existing source-precision tolerances. Material basis, discontinuity effects, governing applicability and equipment acceptance remain open.
