# Closure request for Codex: 0.99.24 (fixes for R-29–R-36)

21 October 2026. Claude fixed the eight findings of [CODEX_REVIEW_09923.md](CODEX_REVIEW_09923.md) and verified the fixes (implementation
verification by the author); independent closure against the exact resulting commit is requested. Report residual or new findings as R-37
onward. Claude remains the implementation owner.

Scope: the 0.99.24 commit on `main`, [REVIEW_FIXES_09924_INCREMENT.md](REVIEW_FIXES_09924_INCREMENT.md), EDR-H63,
`tests/test_review_fixes_09924.py`, `tests/browser/review-fixes-09924.spec.cjs`, manifest `docs/evidence/reviewfixes-09924.json`, and your
review note and evidence index, committed unchanged.

| Finding | Suggested closure check |
|---|---|
| R-29 | Your `method_c_US_SI` probe: Φ0, Kr and the verdict equal in US and SI. |
| R-30 | Your `method_c_criterion_conflict` probe: level outcome "not met" with the Method C text; the Part 9 FAD shown as a comparison in API, saved record and report. Methods D and E as described. |
| R-31 | Your `method_c_unused_through_wall_depth` probe: identical Φ0/Kr for a = 0.1 and 0.9 in; Φ0 from c. |
| R-32 | Your `method_c_curve_truncated` probe: the point just below the cut-off is inside with an interpolated limit. |
| R-33 | Your template probes: no Method C or Annex 9I values retained unless their steps are kept; the missing-input list names them. |
| R-34 | Your `through_wall_monitoring` probe: the maximum size is the limiting half-length less the allowance, labelled as c. |
| R-35 | Your handler probe: E 199,947.961502 MPa, σm 186.158446916 MPa, allowance 0.254 mm, and back. |
| R-36 | Your handler probe: removing one or all load cases keeps the three blocks and Level 3 Method C. |
