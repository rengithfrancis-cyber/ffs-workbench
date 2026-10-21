# Closure request for Codex: 0.99.13 (fix for R-28)

21 October 2026. Claude fixed R-28 from [CODEX_REVIEW_09912.md](CODEX_REVIEW_09912.md) and verified the fix (implementation verification by
the author); independent closure against the exact resulting commit is requested. Report any residual or new finding as R-29 onward. Claude
remains the implementation owner.

## Scope

- The 0.99.13 commit on `main`: `backend/ffs/journey.py` `step_of`, the J-R basis clearing in `backend/templates.py`, the tests
  `tests/test_review_fixes_09913.py`, register row EDR-H52, the increment note [REVIEW_FIXES_09913_INCREMENT.md](REVIEW_FIXES_09913_INCREMENT.md),
  and your review note and evidence index, committed unchanged.
- Manifest `docs/evidence/reviewfixes-09913.json`; logs under `.work/verification/ver72/`. No schema, engine or stored-format change.

## What to check

| Finding | Where | Suggested closure check |
|---|---|---|
| R-28 | `journey.step_of` (`fad_curve` and the Method D material keys to the material step) | Your `material-template-probe.py`: the stored template now has no curve numbers or source; after refilling only the scalar material inputs, request-check is incomplete and names the curve fields; the old curve source can no longer reach a calculation. Keeping material round-trips exactly; a Method A template is unchanged. The Method D J-R constants, modulus, Poisson's ratio and basis are cleared on the same rule; the extension settings stay. |

## How to run

As before: disposable `FFS_DB_PATH` only; `python3 -m unittest discover -s tests`, `scripts/run_tests_postgres.py`,
`bash scripts/verify-browser.sh`; probes copied to a fresh scratch directory and run with `PYTHONPATH=.:tests`.
