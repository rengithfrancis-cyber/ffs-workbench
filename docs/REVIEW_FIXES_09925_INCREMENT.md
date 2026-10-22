# Codex closure follow-ups R-37–R-39 — application 0.99.25

Application **0.99.25**, engine **0.61.0**, schema 13, coverage inventory **2.0.22**, engineering report 2.41.0, templates 1.0.4. Fixes the three
follow-ups of [CODEX_REVIEW_09924.md](CODEX_REVIEW_09924.md) (closure review of 649a153, where R-30 and R-33 were partially resolved).
Implementation verification by the implementing author, not independent review; closure is requested in
[CODEX_REVIEW_REQUEST_09925.md](CODEX_REVIEW_REQUEST_09925.md). Register row EDR-H64.

| Finding | Severity | Fix | Where |
|---|---|---|---|
| R-38 | High | A Method D crack-extension series that stops before the requested extension (the extended flaw leaves the solution domain) is **incomplete**: the outcome `incomplete_series` replaces "no instability" or "stable tearing" when any point is blocked, the text says no conclusion is drawn for the requested extent, and the level outcome is "incomplete". A demonstrated instability before the block still stands; a fully evaluated series is unchanged. | `backend/ffs/tearing.py`, `backend/ffs/engine.py` `level_outcome` |
| R-37 | Medium | Method C `k_sr` and `k_sr_source` follow the **residual** journey step: a template that excludes residual stress clears K_SR and its source and the missing-input list names them. The existing rule still clears the whole Method C block unless geometry, loads and material are all kept. | `backend/ffs/journey.py`, `backend/templates.py` (1.0.4) |
| R-39 | Medium | When a Level 3 method with its own criterion governs (C, D or E), the results diagram is titled "Part 9 FAD · comparison only (Level 3 Method X governs)", carries a chip with the governing verdict (criterion met / not met / not evaluated), a separate chip with the comparison FAD status, the level-outcome text and an accessible label. Without Level 3 C/D/E the heading is unchanged. | `web/app.js` `referenceChart` |

## Verification

`tests/test_review_fixes_09925.py` (4 tests): the blocked series (Codex's repro: 5 psi, no residual stress, supplied J-R C 150, n 0.3,
extension 0.65 in, 10 steps) gives `incomplete_series` and level outcome "incomplete" through calculation, API save, saved record and report;
a short fully evaluated series remains "no instability" and "met"; a template excluding residual stress clears K_SR and its source with the
missing-input item; excluding loads still clears the block; all steps kept round-trips; the `/api/templates` route clears K_SR.
`tests/browser/review-fixes-09925.spec.cjs`: a failing Method C shows the comparison heading, "METHOD C · CRITERION NOT MET" and the
comparison status; Method E shows "NOT EVALUATED"; without Level 3 the heading is "Current failure assessment diagram". Engine 0.61.0: study
fixtures regenerated. Manifest `docs/evidence/reviewfixes-09925.json`.
