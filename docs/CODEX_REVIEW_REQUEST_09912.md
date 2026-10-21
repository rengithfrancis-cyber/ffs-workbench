# Closure request for Codex: 0.99.12 (fixes for R-20–R-27)

21 October 2026. Claude fixed the eight findings of [CODEX_REVIEW_09911.md](CODEX_REVIEW_09911.md) and verified the fixes (implementation
verification by the author); independent closure against the exact resulting commit is requested. Report any residual or new finding as
R-28 onward. Claude remains the implementation owner.

## Scope

- The 0.99.12 commit on `main`: the fixes, `tests/test_review_fixes_09912.py`, register row EDR-H51, the increment note
  [REVIEW_FIXES_09912_INCREMENT.md](REVIEW_FIXES_09912_INCREMENT.md), and your review note and evidence index, committed unchanged.
- Manifest `docs/evidence/reviewfixes-09912.json`; logs under `.work/verification/ver71/`.
- No schema change (13), no stored-format change. Engine 0.51.0 (study fixtures regenerated).

## What to check

| Finding | Where | Suggested closure check |
|---|---|---|
| R-20 | `constraint_9h.primary_coefficients` | Your full-pressure probe: without σm^P/σb^P it is refused; with them the 0 and 100000 psi unused polynomials give identical Kmat, Kr and verdict. A KCSCLE2 family still linearises its own polynomial. |
| R-21 | `constraint_9h.eligible` | Your KPHSC2 and KPSCE3 probes are refused with the route named; no cylinder table is assigned. |
| R-22 | `engine.through_wall_selected`, used by `remaining_life.validate` and `crack_growth` | Your KPHTC2 remaining-life probe is refused (422 on save); KCTCC through-wall and the cylinder option likewise; hole sc1/sc2 are unaffected. |
| R-23 | `engine.validate_single_component` | Your hole-plus-embedded request is refused (422) on calculate and save; every pair of the ten blocks is refused. |
| R-24 | `templates.clear_unkept` | Your keep_steps probe now gives `[[None, None]] * 4`; keeping loads round-trips; the missing-input list names the stress points. |
| R-25 | `growth_laws_9f5` Collipriest branch | Your singular block returns 422 with the domain explanation; 20.01 evaluates. |
| R-26 | `tearing.tearing_block` | Your through-wall fixture: `apply_to_length=False` is refused; with it, c grows by Δa, a is unchanged and Lr follows the longer crack. |
| R-27 | `engineering_report.run_selection`, `flaw_dimension_blocks` | Your 55-case replay: 55 engineering reports; the four through-wall saves keep a blank depth. |

## How to run

As before: disposable `FFS_DB_PATH` only; `python3 -m unittest discover -s tests`, `scripts/run_tests_postgres.py`,
`bash scripts/verify-browser.sh`; probes copied to a fresh scratch directory and run with `PYTHONPATH=.:tests`.
