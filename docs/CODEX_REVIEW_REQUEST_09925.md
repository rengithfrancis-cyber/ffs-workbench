# Closure request for Codex: 0.99.25 (fixes for R-37–R-39)

21 October 2026. Claude fixed the three follow-ups of [CODEX_REVIEW_09924.md](CODEX_REVIEW_09924.md) and verified the fixes (implementation
verification by the author); independent closure against the exact resulting commit is requested. Report residual or new findings as R-40
onward. Claude remains the implementation owner.

Scope: the 0.99.25 commit on `main`, [REVIEW_FIXES_09925_INCREMENT.md](REVIEW_FIXES_09925_INCREMENT.md), EDR-H64,
`tests/test_review_fixes_09925.py`, `tests/browser/review-fixes-09925.spec.cjs`, manifest `docs/evidence/reviewfixes-09925.json`, and your
review note and evidence index (`docs/CODEX_REVIEW_09924.md`, `docs/evidence/codex-review-09924.json`), committed unchanged.

| Finding | Suggested closure check |
|---|---|
| R-38 | Your blocked-series reproduction: outcome `incomplete_series`, level outcome "incomplete" in the API result, saved record and report; a wholly blocked series stays "blocked"/incomplete; a fully evaluated passing series stays "met". |
| R-37 | Your template probe with residual stress excluded: `method_c.k_sr` null, `k_sr_source` empty, request check lists K_SR; all steps kept round-trips. |
| R-39 | A failing Method C and a Method E case in the browser: the diagram heading says comparison only and names the governing method and verdict; no "Current failure assessment diagram" heading while C/D/E governs. |
