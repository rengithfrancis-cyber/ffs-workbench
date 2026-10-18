# Infinite-length crack in the assessment engine — application 0.29.0

Application **0.29.0**; engine **0.16.0**; applicability register **0.11.0**; study report template **1.0.11**; coverage inventory **1.15.0**. Infinite-crack calculator 1.1.0 is unchanged in output; its solver was split out so the engine can share it. SQLite schema 3 and the study/archive envelopes are unchanged.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review. This was the next candidate recorded in [the 0.28.0 increment](INFINITE_CRACK_POLYNOMIAL_INCREMENT.md).

## What changed

`CalculationRequest` gains **`crack_length`**: `finite` (default) or `infinite`. In **Method & coefficients**, the **Crack length** selector chooses between them for the inside-surface templates:

| Template | Infinite-length solution | Reference stress |
|---|---|---|
| Example 9.5 (KCSCLE1, pressure) | **KCSCLL1**, Eq. 9B.176 (crack-face pressure included) | 9C.64 with Pm = pRi/t, Pb = p/2 for t/Ri < 1; Eq. 9C.124 + Table 9C.1 for 1 ≤ t/Ri ≤ 3 |
| Demethanizer inside templates (KCSCLE2, polynomial) | **KCSCLL2**, Eq. 9B.178 with the template polynomial and crack-face pressure p | 9C.64 with Pm/Pb from Eqs. 9C.4/9C.5 at every t/Ri |

- The engine reuses the 0.27.0/0.28.0 solver (`infinite_crack.solve`), so G0–G4, K_P, K_residual and σref are the same code. A test confirms the engine and the stateless tab agree to 1e-10 on Example 9.5: K_P = 18.118 ksi√in, Lr = 0.5447, Kr = 1.0757.
- The secondary profile is added with the same G0–G4 (Eq. 9B.178, no crack-face pressure). Residual and secondary stress enter the existing FAD path (Φ0, X, Table 9.3 ξ or manual ξ).
- **One point**, the deepest, is reported under the existing `base` position with `location: deepest_point`. Saved runs, reports, studies, plots, manual ξ and comparison all work unchanged. The UI labels it "Deepest point" and hides the edge controls.
- **Refused combinations** (each with a message):
  - outside-surface templates (their coordinates are unverified);
  - manual A0/A1 rows (they belong to the semi-elliptical solution);
  - Eq. 9B.187 pressure mode;
  - the "neglect small bending" pressure reference.
- Published-example ξ is never used for an infinite crack.
- In infinite mode the geometry inputs are editable even with the example coefficient source, because Table 9B.10 covers any geometry in its range. The coefficient-source selector is disabled, and the half-length input is labelled unused.

### Applicability (register 0.11.0)

- The `crack_shape` declaration gains **`infinite_length`**. Infinite mode requires it, and declaring `semi_elliptical` blocks the calculation, as other scope mismatches do. Selecting the crack length in the UI updates the declaration.
- The geometry and coefficient-binding rows describe the Table 9B.10 domain: 0 < a/t ≤ 0.8 and 0.001 ≤ t/Ri ≤ 3, with no extrapolation.
- **Level 2 crack length, 9.2.2(e)(1)(iv):** an infinite crack is recorded as **not satisfied** under the literal reading (2c is unbounded). As with the other literal cross-reference rows, this is non-blocking and its interpretation is unresolved.

### Records and reports

- **Finite requests keep their payload shape:** `crack_length` is left out of `input_hash` and the scope fingerprint when it is `finite`. Existing hashes change only because of the engine version, as with every engine bump.
- Saved requests record `crack_length`.
- The calculation report adds **Infinite-length solution influence coefficients**: the Table 9B.10 corners, weights, PDF pages and G values, plus the paired reference-stress branch. The half-length row is marked unused. The study report adds a **Crack length** row for infinite cases (template 1.0.11).
- **Comparison** now compares only the points every selected run has. When finite and infinite runs are mixed it compares the base point only, with a note, and it records crack length per run. Before this fix, a single-point run would have crashed the comparison.
- **Fixtures:** the 0.15.0 saved-study response is archived as `docs/fixtures/engine-0150-saved-study-response.json`, and the current fixtures were regenerated in a disposable database (`.work/verification/infinite-engine-0290/regenerate-fixtures.py`). A test reopens the archived 0.15.0 study without recalculation and confirms it is unchanged.

## Interpretations (need engineering approval)

All the 0.27.0/0.28.0 interpretations carry over:
- Table 9C.1 "a/c" is read as a/t.
- The method changes at t/Ri = 1, and the result is discontinuous there.
- No heavy-wall switch for polynomial loading.
- Tensile branch only.
- Bilinear interpolation.
- One flagged Table 9B.10 value is used as printed.

New in this increment:
- KCSCLL2 applies the template's crack-face pressure p to σ0, as the finite KCSCLE2 branch does.
- The outside-surface infinite solution is available only in the stateless tab.

## Inventory 1.15.0

The notes for 9B.5.4, 9B.5.5 and KCSCLL1/2/RCSCLL1/2 now record engine selection. Statuses are unchanged: 810 not implemented, 210 partial, 592 mapping pending, 24 reference only, 16 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/infinite-engine-0290.json](evidence/infinite-engine-0290.json).

- **`tests/test_infinite_engine.py` (6 tests):**
  - The engine matches the stateless calculator (K, Lr, Kr, status).
  - KCSCLL2 by hand with crack-face pressure, residual and a secondary profile.
  - Every refusal, and published ξ being unavailable.
  - The crack-shape declaration (blocking mismatch, satisfied when matched) and the Level 2 length row.
  - The finite payload shape is preserved.
  - Save, report, a finite/infinite comparison, a 422 refusal through the API, and reopening the archived 0.15.0 study without recalculation.
- **Browser, `infinite-engine.spec.cjs`:**
  - Select infinite length: the coefficient source is disabled, and the pressure method and edge controls are hidden.
  - Run with Table 9.3 and check KCSCLL1 values, the solution header, the "Deepest point" metric and editable geometry.
  - Save; the report shows the Table 9B.10 section and the unused half-length.
  - Switch back to finite and back again; reload, reopen the snapshot and confirm infinite mode is restored.
  - 390 px layout.
- **Browser fix found by this test:** the FAD legend assumed two points; it now lists the points present.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **328 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`: start **2026-10-16T14:09:59.761Z**, 130.7 s, **81 passed** on the first full run, 0 skipped/unexpected/flaky, **81 empty browser-error logs**. Two earlier targeted runs of the new spec failed, which is how the disabled-selector and FAD-legend defects were found and fixed.

## Open

- Outside-surface infinite cracks in the engine, which need verified stress coordinates.
- KCSCLL3 (weight function, 9B.14.5); Tables 9C.3/9C.4, pending the thick-wall revisions.
- Engineering approval of the interpretations and a source check of the flagged G4 value.
