# Codex review fix R-28 — application 0.99.13

Application **0.99.13**, engine 0.51.0 (unchanged), schema 13, coverage inventory **2.0.10**, templates **1.0.2**. Fixes the one new finding
of [CODEX_REVIEW_09912.md](CODEX_REVIEW_09912.md), which closed R-20–R-27 against 258686e. Implementation verification by the implementing
author, not independent review; closure is requested in [CODEX_REVIEW_REQUEST_09913.md](CODEX_REVIEW_REQUEST_09913.md). Register row EDR-H52.

## The fix

R-28 (Medium): the journey's step map sent the Level 3 Method B curve (`fad_curve`) to the solution step, which a template always keeps, so an
unchecked "Material and toughness" still carried the previous stress–strain curve, its strengths and its source into the next assessment.
`backend/ffs/journey.py` `step_of` now assigns:

- `fad_curve` to the material step: its modulus, yield and tensile strengths, every stress–strain point and its source are cleared when
  material values are not kept; its metal, data type and strain basis stay as choices, so Method B stays selected.
- The Method D material data in `ductile_tearing` (J-R constants C_R, n_R, J_i, the modulus, Poisson's ratio and the J-R basis) to the
  material step; the extension settings (maximum extension, steps, increments, the length option) and the J-R source and table choice stay
  with the solution.

The missing-input list names the cleared curve fields under the material step, so the replacement data are asked for. A template that keeps
material values round-trips unchanged, and a Method A template behaves as before.

## Verification

`tests/test_review_fixes_09913.py` (4 tests): the step map; Codex's API reproduction (a Method B template created with material unchecked
stores no curve values, stays incomplete after only the scalar material inputs are refilled, and uses the replacement curve and source once
entered); the kept-material round trip and the unchanged Method A template; the Method D J-R data cleared with the extension settings kept.
Manifest `docs/evidence/reviewfixes-09913.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite.
