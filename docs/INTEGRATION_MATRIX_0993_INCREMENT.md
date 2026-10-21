# Coverage integration matrix and reconciliation — application 0.99.3

Application **0.99.3**, engine 0.44.0, coverage inventory 2.0.2. First increment of the [coverage integration plan](COVERAGE_INTEGRATION_PLAN.md),
the owner's direction after Codex's coverage audit of 0.99.2. Implementation verification by the implementing author.

## What changed

- **`scripts/build_integration_matrix.py` → [COVERAGE_INTEGRATION_MATRIX.md](COVERAGE_INTEGRATION_MATRIX.md).** One row per named K solution:
  the paired R solution, inventory status, the calculator tool, the assessment routes the solution guide offers it under (the generator
  enumerates every declaration the guide accepts and collects the candidates marked available), the guided samples that exercise it (each
  sample's request is calculated and the engine's method read), the tests the coverage map names for its clause, and a gap class. The
  counts reproduce the audit exactly: 36 routes, 14 standalone-tool solutions, 18 with a guided sample. `tests/test_integration_matrix.py`
  fails when the page is stale or the counts move without a matching change.
- **Reconciled texts.** The plate solution rows said the Table 9B.3 fits and the 9B.41/9B.42 width forms "remain"; they have been in the plate
  tool since 0.98.5 (EDR-C109–C111). The texts now say what is true: in the tool, not yet in the saved-assessment model (plan 0.99.5).
- **The plan.** Increments 0.99.5–0.99.11 with their matrix effect; the Annex 9E and 9F helper tools stay calculators by design (EDR-H42).

## Verification

Manifest `docs/evidence/integrationmatrix-0993.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full
browser suite. Inventory regenerated with its hash; gap analysis, validation records and the matrix regenerated.

## Next

0.99.4: the Codex closure finding R-19 (PostgreSQL writers and the issuance lock, [CODEX_REVIEW_0992.md](CODEX_REVIEW_0992.md)); then 0.99.5: outside-surface longitudinal cylinder cases as normal templates.
