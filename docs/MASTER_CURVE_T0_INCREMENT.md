# Master Curve T0 from Charpy and toughness data — application 0.22.0

Application **0.22.0**, engine **0.14.0**, coverage inventory **1.8.0**. Register (0.10.0), report template (1.0.9), SQLite schema and archives are unchanged. This extends [the 0.21.0 Master Curve increment](MASTER_CURVE_INCREMENT.md).

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review.

## New T0 options (9F.4.3.2, supplied 2021 PDF 884–887)

Equations were read from the rendered pages; the text extraction of this section is garbled.

| Option | Inputs | Implemented |
|---|---|---|
| **B** · one average full-size CVN result | CV at TCV; specified yield. Optional lower-shelf and upper-shelf energies, percent shear area (ferritic or duplex), fitted tanh C. | Lower shelf by Eq. 9F.60/61 if not supplied. Upper shelf from shear area (9F.62/63) or the sulfur defaults (9F.64–67). C by Eq. 9F.68/69 unless fitted. T28J / T20ft-lb by Eq. 9F.70/71 when CV_LS < CV < CV_US, or by Eq. 9F.72/73 (upper-shelf data only) when CV ≥ CV_US. Refused at or below the lower shelf. |
| **C** · known T28J / T20ft-lb | Reference temperature from a fitted or interpolated curve; upper-shelf energy; specified yield | Eq. 9F.74/75 |
| **B and C** · T0 | — | Eq. 9F.74/75 with the Level 2 shift ΔT0 = +18 °C (+32.4 °F) |
| **D** · lowest of three tests at one temperature | K directly, J (Eq. 9F.76) or CTOD (Eqs. 9F.77/78), with specimen thickness B | Size adjustment to 25 mm / 1 in (Eq. 9F.79/80), then T0 by Eq. 9F.81/82. Refused if the adjusted K does not exceed the median floor of 30 MPa√m / 27 ksi√in (logarithm undefined). |

The source's warnings are recorded with the result: energies below 13.5 J (10 ft-lb) may be inaccurate, and upper-shelf energies above 200 J (147 ft-lb) are not validated.

### Source interpretation: the β condition

Eq. 9F.70/71 prints "β = 0.25 if C_V ≥ T28 Joules" and "β = 1.0 if C_V < T28 Joules", which compares an energy with a temperature. The text says the factors keep the extrapolation conservative, and with the tanh model the logarithm is positive when CV exceeds 28 J. So the condition is read as **CV ≥ 28 J (20 ft-lb)**, equivalent to TCV ≥ T28. That gives β = 0.25 when extrapolating down from above, and 1.0 when extrapolating up, both conservative. With a fitted C, β = 0.5 is used, as printed. Each result states which β applied and records this interpretation.

**Independent check:** an exact tanh transition curve, CV = LS + (US − LS)/2·[1 + tanh((T − Tm)/C)], has T28 = Tm + C·atanh(2(28 − LS)/(US − LS) − 1). With C known (β = 0.5), Option B recovers this exactly from any single point on the curve (four temperatures tested). So β = 0.5 is the exact inversion and the other β values are conservative departures from it.

### Units

- Energies are in J (SI) or ft-lb (US); temperatures and the tanh C follow the input temperature unit.
- J is in kJ/m² (SI) or in·lb/in² (US); CTOD and B use the input length unit.
- Measured K is in MPa√m or ksi√in.
- Switching units converts all of these; C converts as a temperature difference.

## Records

- `material.t0_detail` holds the intermediate values: shelf energies, C, β, reference energy and temperature, ΔT0, or test K and size-adjusted K.
- `material.t0_notes` holds the β interpretation, ΔT0 and the source warnings.
- `material.t0_equations` lists the equations used.
- The previous current fixture is preserved as `docs/fixtures/engine-0130-saved-study-response.json`.

## Inventory 1.8.0

- 9F.4.3.2 is `partial` for Options A–D.
- Equations 9F.54–9F.85 are `partial`.
- Counts: 850 not implemented, 142 partial, 630 mapping pending, 24 reference only, 6 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/master-curve-t0-0220.json](evidence/master-curve-t0-0220.json).

- **`tests/test_master_curve.py` (5 new tests, 12 total):**
  - Option B US by hand for both β branches, and Eq. 9F.75.
  - Option B SI with shear area (Eq. 9F.62), duplex (Eq. 9F.63), the upper-shelf-only branch (Eq. 9F.72), lower-shelf refusal and both warnings.
  - Exact-tanh recovery.
  - Option D with K, J (SI), CTOD (US), thickness adjustment and refusal.
  - All options through requests, plus validation.
- **`tests/test_property_options.mjs`:** Options B–D unit conversion round trip.
- **`tests/browser/master-curve.spec.cjs`:** extended with Option B by hand and the β note.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **290 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`: start **2026-10-16T06:49:30.081Z**, 123.7 s, **77 passed** on the first run, 0 skipped/unexpected/flaky, **77 empty browser-error logs**.

## Open

- Charpy transition-curve fitting (9F.2.3) and subsize correction (9F.2.2(c)).
- ASTM E1921 data reduction.
- Wallin upper shelf; dynamic and arrest toughness; degradation shifts.
