# Claude review: 0.12.0 study plots

This review was requested in [CLAUDE_REVIEW_0120_HANDOFF.md](CLAUDE_REVIEW_0120_HANDOFF.md) and done in the reviewer role set by [AGENTS.md](../AGENTS.md). I did not edit any implementation, test, dependency, shared plan or engineering record. Checks used temporary databases and my session scratchpad. Before the run I copied the standard browser outputs, which held the 0.11.0 focused 2/2 run, to my scratchpad. Codex had already archived them.

The scope is application 0.12.0. Engine 0.6.0, register 0.2.0, study 0.1.0, archive 1.0.0, SQLite 3 and report template 1.0.1 are unchanged. All 91 files in [evidence/study-plots-0120.json](evidence/study-plots-0120.json) match their manifest hashes, checked before the browser run and again after all checks.

**Summary:** I found no confirmed data-integrity defects. Plotted values are the recorded values, missing data stays missing, nothing is recalculated, and archives are untouched. There are two low-severity presentation findings in the new charts, one of which affects the 390 px evidence the handoff asked for, and one accessibility suggestion. The desktop browser run passed **56/56**.

## 1. Verification run

- **Browser:** `bash scripts/verify-browser.sh`, default reporters.
  - Start **2026-10-15T16:49:17.546Z**, duration 89.3 s.
  - **56 passed**: 0 skipped, 0 unexpected, 0 flaky.
  - All 56 `browser-errors` attachments are empty.
  - All five new `study-plots.spec.cjs` scenarios passed.
- **`FFS_DB_PATH=<temp> python3 -m unittest discover -s tests`:** **176 tests, OK**.
- **`npm run test:unit`:** **54 pass**.
- **Extra checks:** I did not capture extra screenshots, such as the 1500 px two-column layout. The handoff allows that only through the normal test route, and none of the authored scenarios covers it. **The two-column layout is uninspected.**

## 2. Code review: `web/study-plots.mjs` and `web/app.js:566–600`

- **Tracing (priority 1):**
  - `studyPlotModel` pairs results with requests by case ID. If IDs are duplicated, missing or mismatched, a label or status disagrees, a blocked case has a result, or a crack tip is duplicated, it throws. The card then shows an "unavailable" alert (`app.js:581–582`) instead of pairing data wrongly.
  - Lr, Kr, `lr_max`, `kr_limit` and envelope status are copied from the response through `valueOrNull`, which turns non-finite values into null.
  - `plotInput` converts only the horizontal input, from each case's own `unit_system`.
  - No FAD formula, table lookup or interpolation runs in the browser.
- **Missing values (priority 2):** a series point is drawn only when both x and the value are non-null. Zeros stay zeros. No-FAD and missing-tip notes go into the detail panel. Blocked cases stay in the "Inspect case" selector.
- **Isolation (priority 3):**
  - Controls only update `state.studyPlotOptions` and re-render the card. They make no fetches.
  - Any study edit still clears `studyResult`, and with it the plots.
  - Saved views plot `state.savedRecord.preview` directly.
- **Coincident points and keyboard use (priority 4):**
  - Points are never jittered. The selected case is drawn last with a ring.
  - Markers are `role="button"` with `tabindex="0"`, respond to Enter and Space, and carry the full-precision value in `aria-label` and `<title>`.
  - The detail panel shows full JavaScript precision.
  - Labels pass through `esc()`. The browser scenario confirms the `<img onerror>` label renders literally, with no `img` element created.
- **Scope (priority 5):** the points are unconnected and boundaries are drawn per case. The scope text disclaims operating limits, maximum depth, remaining life and acceptance. Outside-case limits are unchanged; they are enforced by the engine.

## 3. Screenshots

### `study-plots-mixed-desktop` (1440 px)

- **Controls:** Crack depth axis, US units, "3. Crack depth, a 0.21 in · blocked" selected. The counts read "Lr 2/3 · base Kr 1/3 · edge Kr 1/3".
- **Load ratio:** two coincident Lr points at 0.2 in with cut-off bars at 1.
- **Crack-tip ratios:** the baseline base Kr is below its boundary bar of 0.96877, and edge Kr is shown as a triangle. The incomplete case has no Kr markers.
- **Blocked case:** it has no markers at 0.21 in. The detail panel shows "Not available" for every result and the archived geometry message. The scope text is present.

### `study-plots-partial-outside-envelope` (1440 px, archived)

- **Case 2, "High load · one synthetic ξ":** incomplete, with Lr 1.295861167008385 above its recorded cut-off of 1. Base Kr 1.4727628538661017 is plotted.
- **No fabricated values:** edge Kr and the Kr boundary read "Not available", with the "Enter Table 9.3 ξ" note, and no marker is drawn for either.
- **Status:** "outside envelope" is shown. No acceptance is implied.

### `study-plots-narrow-25-cases` (390 px, archived)

- No page overflow; both chart panes scroll internally, as the test asserts.
- The Inspect case selector is readable. The `<img src=x onerror=…>` label appears literally in the selector and the detail panel.
- The detail panel for case-24 shows exact values. **No plotted marker is visible.** See F1.

### Regression evidence

- **Manual-data dialog:** the five screenshots match the post-fix evidence. Two are byte-identical; three differ only in the version label, for example `v0.12` in the background banner. The F1 error banner under the heading is unchanged.
- **Outside schematic:** `outside-desktop` still shows the label above the 2c line.
- **PDFs:** I rendered all five and compared their extracted text with my previous renders, after removing IDs and timestamps. Calculation (11 pages), outside (9), saved-study (21), outside-study (19) and manual-study (19) reports are all **identical**. Charts are screen-only, as specified.

## 4. Findings

### F1: at narrow width, plotted points can sit outside the initially visible part of the chart (low; usability)

- **Where:** `web/study-plots.mjs` (`plotScale`, used for x with `includeZero = false`); `web/styles.css:42–43` (`.study-plot-svg{min-width:600px}` inside `.study-plot-scroll{overflow-x:auto}`); `tests/browser/study-plots.spec.cjs:107–125`.
- **Observed:** all 25 cases share 50 °F. For a single positive x, `plotScale` sets `lo = 0`, so the axis runs 0–50 and every marker sits at the right end, about 94 % across a 600+ px SVG.
  - At 390 px the scroll pane opens at `scrollLeft = 0`, showing ticks 0, 12.5 and 25 only. Both charts look **empty**, including the selected case's ring.
  - The x-axis title is also cut off ("Assessment tem…").
  - The handoff asks for "selected coincident case visible". The screenshot does not show that, and the scenario asserts only that the panes scroll, not that the selected marker is in view.
- **Expected:** the selected case's markers are visible without manual horizontal scrolling.
- **Proposed fix:** either is enough.
  - After render, scroll each pane so the selected `[data-plot-case][aria-pressed=true]` marker is in view, for example by setting `scrollLeft` from its bounding box. Avoid `scrollIntoView`, which also moves the page.
  - Or don't force zero into the x-range for non-case axes; centre a single value or pad around the data range.
  - Then add a browser assertion that the selected marker intersects the pane's visible rectangle at 390 px.
- **Data impact:** none. The values remain exact in the detail panel and table.

### F2: axis ticks are unrounded and the y-axis titles overlap the tick labels (low; cosmetic or readability)

- **Where:** `web/study-plots.mjs`, in `plotScale` ticks and in `studyPlotSvg` (y title at `x="18"`, tick labels right-aligned at `x="62"`).
- **Observed:**
  - Ticks are five evenly spaced fractions of the data range, so labels read 0.24219, 0.48439, 0.72658, 0.96877, or 0.32397, 0.64793, 0.9719, 1.2959.
  - In the partial-outside chart the 0.9719 gridline sits just below the cut-off bars at 1. A reader can mistake the cut-off for 0.97.
  - At 1440 px the rotated titles "Load ratio, Lr" and "Toughness ratio, Kr" visibly cross the tick labels, for example over 0.64793 and over 0.48439 and 0.24219.
  - The exact values are still available in the markers and the detail panel.
- **Proposed fix:** use round "nice" tick steps such as 0, 0.25, 0.5 … or 0.2 steps. Move the y title left, for example to x ≈ 12, or widen the left margin.

### S1: keyboard focus jumps to the case selector after a marker is activated (suggestion; accessibility)

- **Where:** `web/app.js:596–599`.
- **Observed:** activating a marker calls `refreshStudyPlots('study-plot-case')`, which re-renders the SVG and focuses the Inspect case `<select>`. A keyboard user moving through the markers loses their place.
- **Related:** with N cases there are up to 3N tab stops per chart, so 75 for the 25-case study.
- **Proposed fix:** restore focus to the matching marker, by its `data-plot-case` and series, after re-rendering. Consider a roving tabindex so each chart is one tab stop with arrow-key navigation. This is optional; the selector already gives full access.

## 5. Engineering questions (open; not software defects)

These are unchanged:

- **Governing source:** the governing 2021 text and Table 9B.12 / 9B.13 / 9.3 data and domains.
- **Outside coordinates:** the FEA path and stress-coordinate definition for the outside polynomials.
- **Reference temperature:** about −12.825 °F inferred vs −12.82 °F displayed; the material basis is unconfirmed.
- **Discontinuities:** CD1-2 and CD2-2 have Lmsd = 0 and the nozzle cases have 4.6019 in.
- **Applicability:** full method applicability.

The plots display supplied cases only. They do not validate depth grids, close DEM-01 or DEM-02, or establish an operating range. The high-load ξ is synthetic test data. Nothing here establishes engineering acceptance.
