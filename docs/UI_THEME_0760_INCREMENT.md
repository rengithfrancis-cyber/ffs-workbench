# Web UI theme — application 0.76.0

Application **0.76.0** (web/styles.css, web/app.js chart colours, web/study-plots.mjs, web/favicon.svg). **Presentation only:** no behaviour, markup structure, API, engine or record change. Engine 0.32.1, report templates unchanged from 0.75.0.

**Owner context (2026-10-17):** after the report redesign (0.75.0) the owner asked for the application itself to match.

## What changed

- **One palette for app and reports.** Every colour token in the stylesheet was remapped from the former green theme to the report palette: ink `#1d1d1f`, secondary `#6e6e73`, tertiary `#8e8e93`, hairlines `#e5e5ea`/`#ececf0`, surface `#f5f5f7`, accent `#0a66ff` (hover `#0757d6`), sidebar near-black `#1d1d1f` with `#2c2c2e` active rows and a bright `#0a84ff` marker. Status colours: satisfied green `#1f8a4c` on `#ecfdf3`, requires-review orange `#9a3412` on `#fff7ed`, not-satisfied red `#b91c1c` on `#fff1f0`.
- **Typography.** Body font stack now leads with `BlinkMacSystemFont, -apple-system` (San Francisco), antialiased with tabular numerals; the Georgia brand mark, notice symbol and code icon become sans-serif.
- **Shape.** Cards 10 px radius, buttons 7 px, chips 5 px.
- **Charts on screen.** Current-FAD card (ink curve, blue base and green edge points, grey cut-off), geometry schematic (neutral wall, red crack), Level 1 screening curves (blue / green / orange for A / B / C), growth and study plots all use the report colours.
- **Favicon** accent blue.

## Checks (implementation verification — not an independent review)

- Visual review of the home, assessment, Method & coefficients, Studies, current-FAD and Level 1 views on a seeded demo workspace.
- JavaScript 62, Python 594, 9 contracts, full browser suite (116) on the final tree. See `docs/evidence/uitheme-0760.json`.

## Known limits

- Colour-only remap: layout and copy are unchanged, so any wording or spacing issue noted in the demo to-do list still stands.
- Register: covered by EDR-H13 (presentation); no engineering decision.
