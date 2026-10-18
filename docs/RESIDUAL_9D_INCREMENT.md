# Annex 9D cylinder weld residual profiles — application 0.19.0

Application **0.19.0**, engine **0.12.0**, applicability register **0.9.0**, study report template **1.0.9**, coverage inventory **1.5.0**. SQLite schema 3 and study/archive envelopes are unchanged.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review.

## What changed

Until now the only Annex 9D residual stress was the Example 9.5 branch: a uniform maximum of 1.230σys_r over the seam, attenuated for distance/width from 1 to 2. The new residual profile **Annex 9D · cylinder weld profile** covers both weld types that apply to the implemented longitudinal flaw:

| Weld | Stress direction (flaw) | Clause | As-welded profile in x/t | Attenuation from the weld centreline |
|---|---|---|---|---|
| Longitudinal seam | perpendicular to the weld (longitudinal flaw) | 9D.6.1, PDF 825 | σys_r[1.230 − 9.269u + 17.641u² − 8.660u³] (Eq. 9D.22) | full to w; linear to 0 at 2w (9D.23/9D.24) |
| Circumferential girth weld | parallel to the weld (longitudinal flaw) | 9D.5.2, PDF 824–825 | σi + (σo − σi)u (Eq. 9D.14), σo = σys_r (9D.15) | full to w; linear to 0 at 1.5w (9D.20/9D.21) |

σi for the girth weld depends on thickness through t* = t·C_ul in mm (C_ul = 25.4 for inches, from the 9D.14 nomenclature):
- σys_r for t ≤ 15 mm (9D.16);
- σys_r[1 − 0.0143(t* − 15)] for 15 < t ≤ 85 mm (9D.17);
- 0 for t > 85 mm (9D.18).

At exactly 85 mm the printed Eq. 9D.17 gives −0.001σys_r rather than 0. The printed formula is used, and the small step is recorded as a source note.

- **Effective yield (9D.3.3):** σys_r = σys + 10 ksi (Eq. 9D.2, US) or σys + 69 MPa (Eq. 9D.1, SI). Alternatively the actual yield strength is used as supplied. Each unit system uses its own printed constant, so a specified-minimum profile differs slightly between US and SI (69 MPa = 10.008 ksi); with actual yield the two are equivalent.
- **Uniform PWHT (9D.4.1):** 0.2σys_r perpendicular to the seam (Eq. 9D.3) or 0.3σys_r parallel to the girth weld (Eq. 9D.4). 9D.4.1 states no attenuation, so none is applied. The register row reminds the user that the as-welded profile is required if uniform PWHT per the construction code cannot be established.
- **Reference side (9D.2.6):** profiles are measured from the side opposite the widest groove or last pass. If that side is the outside surface, the polynomial is re-expressed exactly from the inside surface (u → 1 − u by binomial expansion), so the engine's inside-origin coordinate stays consistent.
- **Not applied:** pressure-test reductions (9D.4.2, which need case-specific quantification) and profiles near geometric discontinuities. Joints other than cylinder seam and girth welds, and stress perpendicular to a girth weld (a circumferential flaw, which has no implemented solution), are also not covered.

The as-welded profiles are nonuniform. As for imported polynomials, they need KCSCLE2 or full Eq. 9B.187 with A0/A1; the G0 reproduction mode accepts only the uniform PWHT values. The outside report templates still accept only uniform residual stress.

## Records, register and reports

- `stress_profiles.residual` records the coefficients and an `annex_9d` block: clause, equations, condition, yield basis and equation, reference side, t* and σi/σo for girth welds, attenuation factor and note, effective yield in display units, weld width and distance.
- Register row `residual_profile_basis` (requires review, non-blocking) lists the user statements the profile depends on.
- Reports list nested profile evidence field by field (for example "Annex 9d · clause"), instead of printing a raw record.

## Compatibility

The previous current fixture is preserved as `docs/fixtures/engine-0110-saved-study-response.json`. The Example 9.5 `weld_9_5` branch is unchanged. The nonuniform-profile check now applies after any provider resolves a profile, with the same rule and message as before.

## Inventory 1.5.0

- Clauses 9D.2.6, 9D.3.3, 9D.4.1, 9D.5.2 and 9D.6.1 are `partial`, mapped to `backend/ffs/residual_9d.py`.
- Equations 9D.1–9D.4 and 9D.14–9D.24 are `partial`.
- Counts: 860 not implemented, 91 partial, 673 mapping pending, 24 reference only, 4 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/residual-9d-0190.json](evidence/residual-9d-0190.json).

- **`tests/test_residual_9d.py` (9 tests):**
  - Eq. 9D.22 coefficients with Eq. 9D.2 and 9D.1 and with actual yield.
  - Girth σi at 10, 15, 30, 85 and 90 mm with σo = σys_r, and the 85 mm note.
  - PWHT values without attenuation.
  - Seam and girth attenuation points.
  - Outside reference side mirrored at five depths and an exact binomial example.
  - SIF identical to the equivalent imported polynomial; register row.
  - G0 refusal and acceptance of uniform PWHT; outside templates refused.
  - US/SI equivalence with actual yield (relative 1e-12).
  - Report rows with no raw dicts.
- **`tests/test_property_options.mjs`:** 9D unit conversion round trip.
- **`tests/browser/residual-9d.spec.cjs`:** G0 refusal through the applicability check, seam and girth in full mode, SI conversion, actual-yield switch, and 390 px layout.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **271 tests, OK**. `npm run test:unit`: **57 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`: start **2026-10-16T05:01:42.219Z**, 125.2 s, **75 passed** on the first run, 0 skipped/unexpected/flaky, **75 empty browser-error logs**. The girth-profile screenshot shows the linear 40,861 → 48,000 psi profile and K residual 38.4963 / 13.1626 ksi√in.

## Open

- Other 9D joints (spheres and heads, storage tanks, nozzle corner joints, tee joints, repair welds) and welding-simulation profiles (9D.13).
- Pressure-test reduction (9D.4.2).
- Engineering acceptance that the remote-from-discontinuity profiles apply at a given flaw.
