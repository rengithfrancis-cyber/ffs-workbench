# Single code figure and primary stress profile builder — application 0.40.0

Application **0.40.0**; engine **0.22.0** (optional `primary_profile` basis); flaw figures **2.0.0**; primary-profile builder **1.0.0**; coverage inventory **1.26.0** (versions only). The 0.21.0 saved-study fixture is archived as `docs/fixtures/engine-0210-saved-study-response.json`. Requests without the new block keep their earlier record shape and results.

**Owner request (2026-10-17):** "are we creating primary stress profiles? Also I see all 3 images everywhere. Make sure only relevant images are added." The owner then chose:
- the **code figure only**, everywhere;
- a **profile builder** that fits from points and from pressure.

Implemented by Claude as the temporary development owner. Checks are implementation verification by the author, not independent review.

## Images: one relevant figure

Every place now shows a single drawing (`backend/figures.py` 2.0.0): the API 579-1 code-figure convention for the selected configuration, labelled with the entered values (a, 2c, t, Ri). This applies to:
- the Assessment flaw geometry card;
- the Through-wall and Infinite-crack tool tabs;
- the engineering and project reports.

| Selection | Figure |
|---|---|
| Finite surface crack, inside or outside | 9B.15 |
| Infinite length | 9B.13 |
| Longitudinal through-wall | 9B.11 |
| Circumferential through-wall | 9B.12 (ring section) |

The orientation cylinder and the separate to-scale panel from 0.38.0 are removed. The caption states that the wall and crack are drawn enlarged and that the labels are the entered values (register EDR-H07, updated).

## Primary stress profile builder

**Before:** primary stress was never created by the app. σ0–σ4 were typed in (from the source report's FEA polynomial), or a pressure template used pRi/t directly.

**Now:** the Assessment tab has a **Build primary profile…** panel for the inside-surface polynomial templates. It follows 9B.2.2.2–9B.2.2.3 (PDF 526–527):
- **Through-wall stress points.** Paste x and σ pairs, with x as x/t or as a distance from the inside surface, for example from an FEA stress-classification line. The builder fits Eq. 9B.3 by least squares over the full wall and reports:
  - rms and maximum error;
  - the coverage, with a note when part of the wall is extrapolated;
  - exact interpolation when there are only five positions.
- **Lamé hoop stress.** Generates σθ = pRi²/(Ro² − Ri²)(1 + Ro²/r²) from the current p, Ri and t, and fits it with a membrane check against pRi/t.
- **Applying the fit.** **Apply to σ0–σ4** replaces the coefficients and records the basis with the run.
- **What the engine records.** The engine re-fits the recorded basis and reports whether it reproduces the coefficients used (`matches_inputs`). Editing a coefficient by hand clears the basis.
- **In the report.** STEP 2 gains a **Primary Stress Profile Fit, 9B.2.2.3** table: the Lamé equation with values substituted or the point summary, the coefficients, the fit error, the membrane check and the reproduction check.
- **Recorded choice:** EDR-E12 — least squares over the full wall is a project choice; the standard prescribes no method.

**Accuracy.**
- Lamé fit: relative error 5×10⁻¹¹ for the demo shell (t/Ri = 0.022) and 0.3 % for t/Ri = 1.2.
- Exact quartic points (the Demethanizer CD1-1 polynomial) are recovered to 10⁻⁶.

## Checks (implementation verification)

- **Python:** a new `tests/test_primary_profile.py` with 6 tests:
  - exact recovery, interpolation and extrapolation notes;
  - the distance basis, noise and validation;
  - Lamé accuracy and the membrane check;
  - engine re-derivation, the mismatch flag and hash change, the template rule, and the API and report.
- **Figure tests:** updated to the single labelled figure.
- **Browser:** a new `tests/browser/primary-profile.spec.cjs` builds the Lamé profile, applies it and runs; then fits from points and runs; then shows that a hand edit clears the basis and that bad input returns an error. The figure tests in `figures-report.spec.cjs` still pass.
- **Full counts:** 405 Python tests passed, 59 JavaScript tests passed, contracts passed, and **91/91** browser tests passed (start 2026-10-17T01:59:44Z). Frozen as `docs/evidence/profile-figure-0400.json`.

## Known limits

- **Templates:** the builder fits the hoop stress profile for the inside-surface polynomial templates. Outside templates keep their fixed source polynomial, and the pressure templates do not use σ0–σ4.
- **Fit range:** the fit covers the full wall. A crack-face-only fit, which may represent the local stress better, is not offered.
- **Lamé assumptions:** linear-elastic, pressure only, away from discontinuities. Supplemental loads and local stress concentrations need a stress analysis supplied as points.

## 0.40.1 — figure review across all templates

The owner asked whether the images are correct in every example template, so every template was rendered and checked: all nine templates, plus infinite-length, through-wall and SI selections, and both tool tabs, including circumferential and outside-surface infinite cracks.

**Correct everywhere:**
- the figure number and solution (9B.15 KCSCLE1/KCSCLE2; 9B.13 KCSCLL1/KCSCLL2; 9B.11 KCTCL; 9B.12 KCTCC1);
- the inside or outside surface, which matches the source report for all eight Demethanizer flaws;
- every labelled value, which matches the report's a, 2c, t and inside diameter (corroded radius).

**Three layout defects fixed (figures 2.0.1):**
- On the four outside-surface templates the "2c = …" label overlapped its dimension line at the outer wall.
- On the circumferential ring the "Ri = …" label crossed the wall.
- On the outside-surface infinite crack the "a = …" label sat on the crack band.

`tests/test_engineering_report.py` now checks the corrected positions. Checks: 406 Python, 59 JS, contracts and 91/91 browser (start 2026-10-17T02:10:34Z); frozen as `docs/evidence/figure-review-0401.json`. The drawings remain convention sketches: the wall and crack proportions are enlarged, and the labels carry the true values.
