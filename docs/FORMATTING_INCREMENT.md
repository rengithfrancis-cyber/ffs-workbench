# Number formatting and K-unit consistency (P1-1 part 1) — application 0.69.0

Application **0.69.0**. Backend, engine, API contracts, saved-record formats, reports and JSON exports are **unchanged** — a display-only frontend increment (web/app.js, web/property-options.mjs) implementing the owner's 2026-10-17 formatting decision (docs/DEMO_READINESS_TODO.md "Owner decisions", Codex review §P1-1).

## What changed (display only)

1. **Four significant figures on summaries.** Every tool-result summary and the workspace result metrics show four significant figures (scientific notation beyond 1e7 / below 1e-4), with the **exact full-precision value in the element's title** for hover inspection. The global `fmt` no longer pads trailing zeros ("16,500.0000 psi" → "16,500 psi"). Trace tables, comparisons, saved-record views, the profile-builder fit readout (7 significant figures), reports and exports keep their existing precision — evidence is never reduced.
2. **One K/Kmat unit per page (US: ksi√in).** Every displayed K value whose calculation unit is psi√in is shown in ksi√in (÷1000 for display; the title carries the raw psi√in value). The resolved-Kmat card, the uncapped/cap values, all 13 tool K columns and the through-wall/infinite-crack summaries follow it.
3. **Kmat editors in ksi√in (US).** The workspace "Supplied fracture toughness", the upper-shelf-cap override and all 13 tool Kmat fields display and accept **ksi√in**, converting to the stored/API **psi√in** by an exact string-based decimal shift (no binary float noise; round-trip identity unit-tested). State, payloads, drafts, templates and records stay psi√in — nothing is relabelled without conversion and no record is migrated (the master-curve test-K editor already worked this way). SI is unchanged (MPa√m everywhere).

## Near-envelope display

A value like Kr = 0.99996 displays as "1" at four significant figures. The UI's envelope verdicts (status chips, ✗ markers) come from the calculated booleans, never from displayed strings, and the exact value is in the title; tests/test_display_format.mjs pins both sides of the boundary.

## Checks (implementation verification — not an independent review)

- **JavaScript:** 62 unit tests (new tests/test_display_format.mjs: significant-figure policy, exact shift round trips, near-envelope boundary); 9 frontend/API contracts.
- **Python:** 565 tests (unchanged — no backend change).
- **Browser:** full suite; tool specs enter Kmat in ksi√in (80 / 100 / 150) and the API bodies still carry psi√in (80000 / 100000 / 150000), proving the boundary conversion; the resolved-Kmat card asserts the ksi√in display.
- **Full counts and freeze:** see `docs/evidence/formatting-0690.json`.

## Known limits

- Comparison tables, saved-record views and printed reports keep stored units and full precision by design (archival evidence). Report formatting is P1-5.
- The long-paragraph disclosure part of P1-1/D3 (one-line method summary + "Method notes & limitations" collapse) is the next increment.
- Register: EDR-C83.
