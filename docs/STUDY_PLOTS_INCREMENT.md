# Study result plots — application 0.12.0

Current study previews and saved immutable studies now show two plots: Lr and base/edge Kr. The horizontal axis can be case order, assessment pressure, temperature or crack depth. A point or the Inspect case selector opens exact recorded values and missing-data explanations. The existing case table remains available.

## Display contract

- Inputs and results are matched by case ID. Duplicate/missing IDs, mismatched labels/statuses and duplicate crack-tip results prevent plotting instead of silently pairing different cases. Case order follows the stored request.
- Lr, Kr, numerical-envelope status, Lr cut-off and Kr boundary come directly from the recorded response. Grey boundary bars belong to individual cases. No boundary equation or engineering calculation runs in the browser.
- Only finite, available coordinates become points. Missing values remain unavailable, never zero. A blocked case remains selectable even with no markers. Partial results can retain an outside-envelope status when the engine already establishes an exceedance.
- Points are unconnected: no interpolation, extrapolation, operating-limit search or new cases. Equal coordinates remain coincident; selecting a case draws its points last with rings, without moving the data.
- US/SI controls convert only the chosen horizontal input, using each case's original unit system. Dimensionless result values are unchanged. Details retain the original input and unit. A case-order axis disables the unit selector.
- Details and marker titles retain JavaScript's full numeric representation. Axis tick labels are shortened for readability. Invalid/nonfinite display conversions are omitted with an explanation. Scale normalization avoids overflow for distant finite values.
- SVG markers support click, Enter and Space. The case selector provides access to coincident and unplotted cases. At narrow widths, each chart scrolls internally; the case table and page retain their existing layout.

## State, archives and compatibility

Plot preferences live only in browser display state. They cause no API requests and do not change the preview, fingerprint, save destination, saved status or exported record. Actual study edits still invalidate the preview and remove its plots. Saved views use their archived inputs/results without recalculation, catalogue lookup or engine-version substitution. Unit tests include original engine 0.4.0 and 0.5.0 archive fixtures.

Plots currently appear on screen only. Printable assessment/study reports and JSON formats are unchanged. A saved study still archives inputs/results, not chart settings or rendered SVG.

Only application metadata advances to 0.12.0. Numerical engine 0.6.0, applicability register 0.2.0, study contract 0.1.0, archive 1.0.0, SQLite schema 3 and report template 1.0.1 remain unchanged. No dependencies, coefficient/interaction data, numerical functions or engineering fixtures change.

## Implementation and verification

`web/study-plots.mjs` owns the pure display model, input-unit conversion, finite chart scaling, SVG and selected-case detail. `web/app.js` integrates it with previews/archives and binds display-only controls. Styles provide responsive controls and chart scrolling. The API static-file test checks that the new module is served correctly.

Completed local checks:

- 176 Python tests, using a disposable bootstrap database set before backend imports.
- 54 JavaScript tests, including 11 plot tests for exact values, mixed units, absent/zero results, recorded limits, corrupt identity, coincident selection, extreme scales, escaping and legacy archive immutability.
- JavaScript syntax checks and collection of 56 browser scenarios in seven files.

Five new browser scenarios cover mixed result states/stale removal, display-control isolation from preview/export/save, mixed-unit archives, partial outside-envelope results, and 25 coincident cases at 390px. **They have been collected, not executed.** No live browser/server or visual rendering check was performed by Codex. The full desktop run and screenshot inspection remain pending.

Evidence is indexed in [the manifest](evidence/study-plots-0120.json), with logs, display-model dumps, generated SVGs, a source diff and frozen review files under `.work/verification/study-plots-0120/`. Generated SVGs are machine evidence, not a claim of visual inspection. The prior 0.11.0 focused browser outputs, review note and normal engineering database remain unchanged. [The review handoff](CLAUDE_REVIEW_0120_HANDOFF.md) identifies the desktop checks.

## Engineering boundaries

Plots show supplied scenarios, not a continuous validity domain or an accepted operating range. Pressure changes do not rescale imported stress polynomials; supplied toughness does not vary with temperature automatically. Every changed geometry still needs valid coefficients, and each changed interaction state needs its applicable ξ. The outside-case fixed geometry/polynomial restrictions remain enforced by the engine.

This increment supports the DEM-02 workflow but does not validate the source depth grids or close DEM-01/02. Governing text/tables, outside FEA coordinate origin, reference-temperature basis, proximity to discontinuities and full method applicability remain unresolved. All results retain unevaluated FFS acceptance. Synthetic test coefficients/ξ remain software fixtures rather than engineering data.
