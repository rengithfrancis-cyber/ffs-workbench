# Annex 9D.12 repair-weld residual stress — application 0.31.0

Application **0.31.0**; engine **0.17.0**; coverage inventory **1.17.0**. The register (0.11.0), report template (1.0.11), growth (1.2.0), SQLite schema and archives are unchanged.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review. This was the candidate named after 0.30.0: of the remaining Annex 9D joints, 9D.12 is the one that applies to the cylinders the engine already assesses.

## Source (supplied 2021 PDF 833, checked on the rendered page)

- **Eq. 9D.64:** σʳ = σʳ_ys for x/t ≤ t_w/t.
- **Eq. 9D.65:** σʳ = σʳ_ys·[1/(1 − t_w/t)]·(1 − x/t) for t_w/t < x/t ≤ 1.
- x is measured from the surface of the **last repair pass**. The distribution assumes the repair is deep enough to dominate. For shallow repairs, or flaws on the side opposite the repair, the original distribution modified by yield over the repair depth should be used (9D.12.1(a)).
- Attenuation with distance follows the guidance for the **original** joint (9D.12.1(b), 9D.12.2(b)).
- The same distribution applies parallel to the seam (9D.12.2(a)).
- 9D.12.3: uniform yield over the repair depth, attenuating linearly to zero over the remaining thickness, in both directions.
- σʳ_ys follows 9D.3.3 (Eqs. 9D.1/9D.2).

## What changed

- **New weld type:** the Annex 9D residual option gains `weld = 'repair'`, with `repair_depth` t_w, `original_weld` (seam or girth, used only for attenuation) and `repair_fit`. Repairs are **as-welded only**; 9D.4.1 PWHT values are not applied to them. Attenuation requires the original joint and uses 9D.24 (seam) or 9D.21 (girth).
- **Fourth-order representation.** The engine's K solutions use σ(x) = Σσᵢ(x/t)ⁱ. The source gives no fit range (9B.2.2.3 only says to curve-fit), so the range is a **project choice**:
  - **`crack_depth_fit`** (default): least-squares quartic over the crack face 0 ≤ x ≤ a, the region that drives K. When a ≤ t_w, the profile is **exactly** uniform σʳ_ys. Otherwise the result records the maximum deviation (about 2.4 % of σʳ_ys at a/t = 0.5 and 3.9 % at 0.8, for t_w/t = 0.3) and the fit range. The fit is done in u = x/a for conditioning and converted to x/t. It is redone at every crack size, including during fatigue growth.
  - **`uniform_upper_bound`**: σʳ_ys through the wall, an upper bound of Eq. 9D.65.
- **Refused:** a repair whose last pass is on the outside (the flaw is on the inside surface), t_w > t, and repair fields on seam or girth profiles.
- **Applicability:** the `residual_profile_basis` row (requires review) lists the user statements. These are: that the flaw lies in the repair on its last-pass side; t_w; that the repair is deep enough (no criterion is printed); the yield basis; the original joint and distance. It also states that the fit is a project choice.
- **UI:** Material & stress → Annex 9D → **Repair weld (9D.12)** shows repair depth, profile basis and original joint; the PWHT condition is hidden. Switching the weld type removes the repair-only fields. The profile chart stops at x = a for a crack-face fit, because the polynomial isn't valid beyond it. Unit conversion includes t_w.
- **Engine 0.17.0:** the 0.16.0 saved-study fixture is archived as `docs/fixtures/engine-0160-saved-study-response.json`, and current fixtures were regenerated in a disposable database. A test reopens the archived study without recalculation.

## Interpretations (need engineering approval)

1. The fourth-order fit over the crack face, or the uniform upper bound, as the representation of a piecewise profile.
2. "Sufficient depth to dominate" is left to the user. There is no shallow-repair superposition with the original profile.
3. Inside-surface flaws in the repair only; outside-repair cases are refused rather than approximated.

## Inventory 1.17.0

- 9D.12, 9D.12.1 and 9D.12.2 are `partial`.
- Eqs. 9D.64/9D.65 are `partial`.
- Counts: 806 not implemented, 216 partial, 590 mapping pending, 24 reference only, 16 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/repair-weld-0310.json](evidence/repair-weld-0310.json).

- **`tests/test_repair_weld.py` (7 tests):**
  - Eqs. 9D.64/9D.65 at points.
  - An exact uniform profile within the repair.
  - The crack-face fit checked densely (1,001 points) against its recorded error.
  - **The least-squares mean over the crack face equals the exact mean within 2e-4.**
  - The upper bound; refusals.
  - Engine K_residual: equal to the upper bound when a ≤ t_w and below it when the kink lies on the crack face.
  - Attenuation by the original seam (y/w = 1.5 → ½).
  - The applicability row.
  - Growth past the repair depth with refitting.
  - Save and report; 422 refusal; the archived 0.16.0 study reopened unchanged without recalculation.
- **Browser, new scenario in `residual-9d.spec.cjs`:**
  - Select a repair: the condition field is hidden and the note is shown.
  - t_w = 0.3 gives a uniform 48 ksi; t_w = 0.05 gives a fitted profile with lower K_residual and a clipped chart.
  - An outside last pass is refused through the applicability check.
  - Switching back to a seam returns 9D.6.1.
  - 390 px layout.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **344 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`: start **2026-10-16T14:41:28.427Z**, 142.1 s, **83 passed** on the first full run, 0 skipped/unexpected/flaky, **83 empty browser-error logs**. Two earlier targeted runs of the new scenario failed on test assumptions (missing full-pressure setup; refusal message location), corrected before the full run.
- Sanity check: for Example 9.5 with t_w = 0.05 in, K_residual is 40.92 (base) and 15.27 (edge) ksi√in, against 44.31 and 15.40 for the uniform upper bound.

## Open

- Shallow-repair superposition with the original profile.
- Repairs at other joints and components (9D.7–9D.11 geometries).
- Pressure-test reductions (9D.4.2).
- Engineering approval of the fit choice.
