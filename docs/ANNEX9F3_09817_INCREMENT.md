# Annex 9F part III: crack growth laws and material data (9F.5) — application 0.98.17

Application **0.98.17**, engine 0.44.0, coverage inventory **1.96.0**. Fifteenth increment of the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md);
Annex 9F is now complete in the inventory. Implementation verification by the implementing author; independent review and engineering
qualification remain open. Every result keeps `not_evaluated`, and nothing in the new tool sets the growth used in a remaining-life assessment.

## What changed

- **New stateless tool "Crack growth laws · 9F.5"** (`backend/ffs/growth_laws_9f5.py`, `POST /api/growth-laws`, saved like the other tool runs):
  - every printed cyclic law evaluated at an entered ΔK, R and K_max: Paris with and without threshold and with the temperature ratio
    (9F.134–9F.139), modified Paris for welded joints (9F.140–9F.143), Walker with the three ΔK_eff forms compared (9F.144–9F.148), bilinear and
    trilinear (9F.149–9F.151), Modified Forman (9F.152/9F.153), NASGRO (9F.154), Collipriest (9F.155), pipeline steels in sour and sweet crude oil
    (9F.156–9F.169, SI as printed) and the ASME B31.12 gaseous-hydrogen law with Table 9F.10 (9F.170); the Figure 9F.7 convention drawn for the
    entered law;
  - the time-dependent SCC and HAC laws (9F.171–9F.174) and the unit conversion of constants (9F.175–9F.178), checked against the printed US/SI
    pairs of Tables 9F.4/9F.5 and 9F.9;
  - Tables 9F.6/9F.6M (BS 7910 screening), 9F.7/9F.7M (two-stage constants), 9F.8/9F.8M (thresholds), 9F.9/9F.9M (API RP 1176 sampling) and
    9F.10/9F.10M transcribed from the rendered pages and listed with their notes;
  - the 9F.5.1 mechanisms, the 9F.5.2.1/9F.5.2.9, 9F.5.3.1–9F.5.3.4, 9F.5.3.10, 9F.5.4.2, 9F.5.6 and 9F.5.7 statements recorded with every result
    (the VIII-3, XI, RSE-M and NASGRO data sets are stated, not reproduced).
- **Coverage:** every 9F.5 clause, Eqs. 9F.134–9F.178, Tables 9F.4–9F.10 and Figures 9F.7–9F.9 are declared; the assessment engine
  (`crack_growth.py`, `remaining_life.py`) is unchanged.
- **Findings recorded (EDR-C128):** the undefined factor a in the printed Collipriest equation (input, default 1); the Table 9F.6 US/SI comment
  difference; the Table 9F.9 "1.51-11" misprint read as 1.51E-11.

## Verification

Manifest `docs/evidence/annex9f3-09817.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite (new `tests/browser/laws.spec.cjs`, tool tab count 21). Inventory regenerated with its hash; gap analysis and access matrix regenerated.

## Next

0.98.18: Annex 9A validation records and closure of the annex coverage plan (inventory 2.0.0).
