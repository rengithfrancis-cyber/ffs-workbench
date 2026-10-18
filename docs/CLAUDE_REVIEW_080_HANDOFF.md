# Independent review request — 0.8.0 Demethanizer cases

**Completed review request:** The official desktop run passed 32/32 and Claude returned [CLAUDE_REVIEW_080.md](CLAUDE_REVIEW_080.md). Codex resolved the documentation finding and addressed the suggestions in [the review resolution](DEMETHANIZER_INCREMENT.md#review-findings-resolved). The original handoff below is retained as the requested scope; its execution-pending statements are historical.
Codex has implemented CD2-1 and AB2-1 and the eight-case coverage inventory. Claude's role is independent review and permitted desktop verification, under [AGENTS.md](../AGENTS.md). Please report findings and proposed fixes; do not edit implementation, tests, fixtures or shared engineering records. Review notes and generated verification artifacts may be written.

Implementation source snapshots and hashes are indexed in [evidence/demethanizer-080-20261015.json](evidence/demethanizer-080-20261015.json), with calculation records under `.work/verification/demethanizer-080-20261015/`. These identify the reviewed implementation; check for later edits before relying on them.

## Review scope

Read [DEMETHANIZER_INCREMENT.md](DEMETHANIZER_INCREMENT.md), then check:

1. **Source data and interpretation:** `backend/ffs/examples.py`, `backend/ffs/fad.py`, `tests/test_demethanizer.py`. Compare against physical PDF pages 38, 40–46 and 83–89 in the supplied Demethanizer report, especially the A0/A1 rows, inside-surface coordinate, full versus half flaw length, 37,500 psi nozzle yield and both crack-tip constraints. Review the documented CD2-1 edge rounding interval and AB2-1 source precision issues. Flag confirmed discrepancies separately from engineering questions.
2. **Integration:** `backend/ffs/models.py`, `backend/app.py`, `web/app.js`, `web/property-options.mjs`. Confirm both cases load, derived-property presets use the correct printed page/Tref, catalogue coverage is accurate, pending outside cases remain unavailable, changed geometry/loading invalidates the applicable manual/published bindings, and applicability remains unevaluated.
3. **Regression evidence:** `tests/test_api.py`, `tests/test_property_options.mjs`, `tests/test_demethanizer.py`, `tests/browser/workflows.spec.cjs`, and regenerated `docs/fixtures/*study*.json`. The engine 0.4.0 archive fixture is retained for cross-version reopening. App/package/UI are 0.8.0 and engine is 0.5.0; no dependency, equation, storage schema or study contract change.

Codex ran 147 Python tests and 33 JavaScript tests successfully. Syntax checks pass and Playwright collects 32 tests. Temporary databases were used throughout. The original 0.7.0 27/27 browser evidence is preserved in `docs/evidence/browser-070-final-20261015.json` and `.work/verification/browser-070-final-20261015T071558Z/`.

## Desktop browser verification

The full 0.8.0 suite remains pending. Run in the permitted desktop environment:

```bash
bash scripts/verify-browser.sh
```

Expected: **32 tests**, zero skipped/flaky/unexpected results, empty browser-error logs. The deliberate saved-study failure rules and their explicit Playwright tuple are unchanged. Do not relax error handling or numerical comparisons to make the suite pass.

Inspect the new-case screenshots and the eight-row reference-library inventory. CD2-1 should show Kr base **0.8394**, edge **0.3713** using supplied Kmat; AB2-1 should show **0.7503 / 0.3698**. The report prints CD2-1 edge 0.3714: this known difference is documented and intentionally not copied into the output. Both KIR preset tests finish in SI and must preserve the corresponding US dimensionless FAD values. Check the existing printed-report scenario for layout regressions as part of the full run.

Please record start time, counts, browser errors, visual findings and any source/code findings in `docs/CLAUDE_REVIEW_080.md`, with file/line or physical PDF page references and reproduction steps. Preserve earlier reports before a run if needed. A passing browser run establishes neither engineering acceptance nor full Part 9 applicability.
