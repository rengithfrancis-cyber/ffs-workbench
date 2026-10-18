# Report visual design — application 0.75.0

Application **0.75.0**: engineering report template **2.11.0**, flaw figures **2.11.0**, tool-run report template **1.1.1**, run/study report style (backend/engineering_report.py STYLE, backend/figures.py palette, backend/tool_report.py, backend/reports.py REPORT_STYLE). **Presentation only:** no equation, value, record, pagination rule, API or engine change. Engine stays 0.32.1.

**Owner context (2026-10-17):** "the reports look exactly like the sample report we generated from another software. Can we be creative with the font and color and make it cool, modern like an Apple engineer has created it."

## What changed

- **Typography.** System font stack led by `BlinkMacSystemFont`/`-apple-system` (San Francisco on Apple devices, Segoe UI on Windows, Helvetica/Arial elsewhere), antialiased, tabular numerals everywhere. Large tight-tracked titles (30 px, −0.022 em), semibold section titles, uppercase letter-spaced step labels in the accent colour with a trailing hairline.
- **Palette.** Near-black ink `#1d1d1f`, secondary grey `#6e6e73`, hairlines `#e5e5ea`, surface `#f5f5f7`, one blue accent `#0a66ff`; status words green `#1f8a4c` (inside envelope) and orange `#c2410c` (outside / caveats). The filled navy title bands, yellow label cells and boxed figures are gone: table titles are flush-left with a heavy underline, labels are grey text, grid headers sit on a light surface, figures carry a title rule and a grey caption.
- **Cover and contents.** Borderless cover with an accent eyebrow, grey definition labels, a left-rule caveat box and a hairline contents list with right-aligned page numbers.
- **Charts.** FAD charts: blue base marker, green edge marker, light-blue hatch, near-black curve and axes, grey ticks, report font. Flaw schematics: neutral grey wall, red crack, blue stress arrows, italic sans dimension labels (figures 2.11.0). The growth and study charts use the same colours.
- **Tool-run and run/study reports** share the tokens: uppercase grey section headings with an ink rule, grey label columns, left-rule caveat, blue links.

## What did not change

- Content, equations, numbers, captions, disclaimers and the record-only rendering rule.
- The pagination engine: row heights, paddings and line heights are unchanged, so the sheet estimates still hold. The mean glyph width constant was raised from 6.4 to 6.6 px because San Francisco measures about 5.7 px per character at 12 px against Helvetica's 5.4 — the estimate stays conservative on both.
- The step label text drops the sample report's trailing dots ("Step 12" instead of "Step 12.."); tests updated.
- Figure SVGs carry new colours, so a tool preview calculated on 0.75.0 has a different fingerprint from the same inputs on 0.74.0 (the figure is part of the fingerprinted response, as designed in EDR-H11). Saved records keep their own figures and fingerprints.

## Checks (implementation verification — not an independent review)

- Headless Chromium font probe: `-apple-system` alone falls back to a serif in the test browser, `BlinkMacSystemFont` resolves to San Francisco, hence the stack order.
- Visual review of the project cover/contents, flaw details page, worked-equations page, FAD page, tool-run report, run report and study report (scratch renders).
- Python 594, JavaScript 62, 9 contracts, full browser suite including the print-overflow and PDF page-count checks on the final tree. See `docs/evidence/reportdesign-0750.json`.

## Known limits

- The in-app current-FAD chart (web/app.js) keeps the application's own green theme; only printed/served reports were restyled.
- Register: EDR-H13; EDR-H08 cross-references this increment.
