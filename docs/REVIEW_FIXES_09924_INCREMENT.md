# Codex review fixes R-29–R-36 — application 0.99.24

Application **0.99.24**, engine **0.60.0**, schema 13, coverage inventory **2.0.21**, engineering report 2.41.0, templates 1.0.3. Fixes the eight
findings of [CODEX_REVIEW_09923.md](CODEX_REVIEW_09923.md) (review of 4e177e6). Implementation verification by the implementing author, not
independent review; closure is requested in [CODEX_REVIEW_REQUEST_09924.md](CODEX_REVIEW_REQUEST_09924.md). Register row EDR-H63.

| Finding | Severity | Fix | Where |
|---|---|---|---|
| R-29 | High | The Method C plastic-zone term (K_SR/σys)²/(nπ) is converted to the dimension's unit: m → mm for SI, in for US; Φ0, Φ, Kr and the verdict are now the same in both systems. | `backend/ffs/method_c.py` |
| R-30 | High | The level outcome follows the selected Level 3 method: Method C uses its J-based criterion, Method D the Figure 9.20(b) tearing outcome, Method E is "not evaluated". The analytic Part 9 FAD is reported only as a labelled comparison. | `backend/ffs/engine.py` `level_outcome`, report |
| R-31 | High | Method C takes the effective dimension from the crack form: c for any through-wall representation (with the surface-point constraint), a otherwise. | `method_c.py` |
| R-32 | Medium | The full FE curve is kept for evaluation; the displayed curve ends at the cut-off with an interpolated point. A point beyond the last FE step but below the cut-off is "not evaluated" (extend the analysis), distinct from exceeding the cut-off. | `method_c.py`, report |
| R-33 | Medium | Annex 9I and Method C follow their journey steps (9I material statement → material; supplied linearisation and basis → loads; Method C E/ν → material, FE steps, operating stress and K_SR → loads). Method C finite element results are kept in a template only with geometry, loads and material together; the 9H/9I/Method C texts are cleared with their step. | `backend/ffs/journey.py`, `backend/templates.py` |
| R-34 | Medium | The 9.7.2 maximum size uses the limiting-flaw search's governing dimension (c for a through-wall flaw, a otherwise) and is derived only when a limiting size was found. | `backend/remediation.py`, `limiting_flaw.py` |
| R-35 | Medium | Changing units converts Method C (E, operating stress, K_SR, stress and J of every step), Annex 9I (σm, σb) and the monitoring sizing allowance, both ways. | `web/app.js` |
| R-36 | Medium | Removing one or all load cases changes only the load cases; Annex 9I, Method C, the limiting-flaw option and the Level 3 method stay. | `web/app.js` |

## Verification

`tests/test_review_fixes_09924.py` (6 tests): US/SI agreement of Φ0, Kr and the verdict with nonzero K_SR under both constraints; the
through-wall Φ0 by hand with c, invariant to the unused depth; the curve to the cut-off, a point just below and at it, and the FE-data-limited
case; the selected method governing the level outcome (Method C failing while the Part 9 FAD passes, through the API and report; Method D;
Method E); template clearing with the missing-input list and the exact round trip; the through-wall monitoring size.
`tests/browser/review-fixes-09924.spec.cjs`: the unit round trip of all three blocks and a load-case removal. Engine 0.60.0: study fixtures
regenerated. Manifest `docs/evidence/reviewfixes-09924.json`.
