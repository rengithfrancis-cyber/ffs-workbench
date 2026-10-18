# Master Curve toughness (9F.4.3) — application 0.21.0

Application **0.21.0**, engine **0.13.0**, applicability register **0.10.0**, coverage inventory **1.7.0**. Study report template (1.0.9), SQLite schema and archives are unchanged.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review.

## What changed

A third toughness method, **Master Curve · transition region (9F.4.3)**, joins supplied Kmat and the indexed KIC/KIR curves.

| Step | Source (PDF) | Implemented |
|---|---|---|
| T0, supplied | 9F.4.3.2 Options B–D (884–887) | Entered with its basis (for example ASTM E1921 testing or a CVN-based estimate); the Option B–D derivations are not automated |
| T0, Option A | Eqs. 9F.54–9F.59 (884) | From the ASME exemption curve (A–D), sulfur class (≤ 0.01 % or above) and specified minimum yield. Includes the source's +27 °C (48.6 °F) shift. Each printed °C constant matches its °F counterpart within 0.2 °F. |
| Pf | 9F.4.3.3 STEP 2 (887) | Default 0.05 (the recommended 5 % lower bound); any 0 < Pf < 1 |
| L | Eq. 9F.83 (887) | min[2c, 100 mm (4 in)], with 2c from the assessment crack |
| KJc | Eq. 9F.84 SI, Eq. 9F.85 US (888) | As printed, at the assessment temperature |
| Upper shelf | 9F.4.4.2 Option B (888) | Capped at the 9F.4.2.1(e) upper bound: 100 ksi√in unknown-chemistry default, or a user override recorded for review. Option A (Wallin J1mm correlation) is not implemented. |

**Check against the source's own numbers:** at T = T0, Pf = 0.5 and L = 25 mm, Eq. 9F.84 gives 20 + 88(ln 2)^0.25 = 100.3 MPa√m. In US units with L = 1 in, Eq. 9F.85 gives 91.2 ksi√in. Both match the "100 MPa√m (91 ksi√in)" note on PDF 883.

**US and SI:** the two printed equations are close but not identical (for example 0.0190/°C against 0.0106/°F, and L normalized by 25 mm against 1 in). Each unit system uses its own equation. For Example 9.5 at 50 °F and T0 = 0 °F, SI gives 0.39 % less toughness than US after unit conversion. This is recorded, not hidden.

**Not covered:** service degradation (temper embrittlement, hydrogen) must be represented by a higher T0, as 9F.4.3.1 says. That shift, Cr-Mo specific guidance (9F.4.3.4), dynamic and arrest toughness (9F.4.5), and the Wallin upper shelf remain open. The material-family declaration (ferritic) is now required for Master Curve as well as indexed toughness.

## Records

The resolved material record includes:
- method, T0 and how it was obtained (equations for Option A);
- assessment temperature, Pf and L with unit;
- the KJc equation, uncapped KJc, the cap with its basis and whether it applied;
- source and applicability notes.

Reports list it with the existing generic material table. The previous current fixture is preserved as `docs/fixtures/engine-0120-saved-study-response.json`.

## Inventory 1.7.0

- 9F.4.3, 9F.4.3.2, 9F.4.3.3 and 9F.4.4.2 are `partial`.
- Equations 9F.54–9F.59 and 9F.83–9F.85 are `partial`.
- Counts: 850 not implemented, 119 partial, 653 mapping pending, 24 reference only, 6 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/master-curve-0210.json](evidence/master-curve-0210.json).

- **`tests/test_master_curve.py` (7 tests):**
  - Eq. 9F.85 by hand; Eq. 9F.84 median about 100 MPa√m; US median about 91 ksi√in.
  - L caps at 4 in and 100 mm.
  - Probability, temperature and size trends.
  - Option A values and °C/°F constant consistency.
  - Kmat enters Kr.
  - Material-family row.
  - Upper-shelf cap and override.
  - Option A within a request.
  - US/SI difference within 2 % and non-zero.
  - Validation.
- **`tests/test_property_options.mjs`:** Master Curve unit-conversion round trip.
- **`tests/browser/master-curve.spec.cjs`:** supplied T0 by hand, Option A T0 and equations, SI switch to Eq. 9F.54, and 390 px layout.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **285 tests, OK**. `npm run test:unit`: **58 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`: start **2026-10-16T06:41:33.988Z**, 122.0 s, **77 passed** on the first run, 0 skipped/unexpected/flaky, **77 empty browser-error logs**.

## Open

- T0 Options B–D derivations from CVN data (Eqs. 9F.60 onward).
- Wallin upper shelf (9F.4.4.2 Option A).
- Dynamic and arrest toughness, degradation shifts, and the remaining 9F material and crack-growth data.
