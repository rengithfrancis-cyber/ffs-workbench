# Annex 9F part II: fracture toughness estimation (9F.4) — application 0.98.16

Application **0.98.16**, engine 0.44.0, coverage inventory **1.95.0**. Fourteenth increment of the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md).
Implementation verification by the implementing author; independent review and engineering qualification remain open. Every result keeps
`not_evaluated`, and nothing in the new tool sets the toughness used in an assessment (that remains the Material & stress choice).

## What changed

- **New stateless tool "Toughness estimation · 9F.4"** (`backend/ffs/toughness_9f4.py`, `POST /api/toughness-estimation`, saved like the other
  tool runs). Any combination of blocks at an assessment temperature:
  - ASME Section XI lower-bound curves K_IC and K_IR (9F.4.2, Eqs. 9F.44–9F.47) from RT_NDT or the exemption-curve reference temperature, with
    the 9F.4.2.1(e) truncation, drawn in the Figure 9F.3 convention;
  - the Master Curve (9F.4.3): T0 by Options A–D through the existing `master_curve.py` functions, the Weibull and median forms (9F.48–9F.53) as a
    consistency check, K_Jc at the chosen cumulative probability with L (9F.83–9F.85) drawn in the Figure 9F.4 convention, the 9F.4.5–9F.4.7
    index-temperature adjustments through `t0_shifts.py` (Figure 9F.5 convention for dynamic and arrest loading) and the 9F.4.3.4 API 934 statement;
  - upper-shelf toughness Options A and B (9F.4.4, Eqs. 9F.86–9F.92) and the 9F.4.9 cap K_mat = min[K_mat-TR, K_mat-US] (9F.126);
  - electroslag welds in 2.25Cr-1Mo (9F.4.8, Eqs. 9F.122–9F.125); warm pre-stress (9F.4.10, Eqs. 9F.127–9F.129) with the 9F.4.10.4 conditions;
    the Charpy-based J-R curve (9F.4.13, Eqs. 9F.130–9F.133); Table 9F.2/9F.2M with the dJ/da columns and the note 3 interpolation (9F.4.12).
  - The overview, degradation, embrittlement and brittle-fracture statements (9F.4.1, 9F.4.2.1, 9F.4.3.1, 9F.4.4.1, 9F.4.5.1, 9F.4.6, 9F.4.7.1,
    9F.4.9, 9F.4.10.1/2/4, 9F.4.11–9F.4.13) are recorded with every result.
- **Coverage:** every 9F.4 clause, Eqs. 9F.44–9F.133, Tables 9F.2/9F.2M and Figures 9F.2–9F.6 are declared in the map; the assessment engine's
  own routes are unchanged. `MasterCurveToughness` gained an optional `modern_cr_mo` flag (dropped from records when false).
- **Findings recorded (EDR-C127):** the 9F.84/9F.85 scale and the median-derived K0 agree within about 0.3 %; the Option B chemistry limits
  (X̄ ≤ 15, J ≤ 150) differ from the 9F.4.2.1(e) limits (X̄ ≤ 12, J ≤ 120) for the same bound; both are recorded.

## Verification

Manifest `docs/evidence/annex9f2-09816.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite (new `tests/browser/estimation.spec.cjs`, tool tab count 20). Inventory regenerated with its hash; gap analysis and access matrix regenerated.

## Next

0.98.17: Annex 9F part III — material data for crack growth (9F.5, Eqs. 9F.134 onward, Tables 9F.4–9F.10, Figures 9F.7–9F.9).
