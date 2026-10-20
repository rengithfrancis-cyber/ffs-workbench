# Annex 9F part I: Charpy V-notch data and fracture toughness parameters (9F.1–9F.3) — application 0.98.15

Application **0.98.15**, engine 0.44.0, coverage inventory **1.94.0**. Thirteenth increment of the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md).
Implementation verification by the implementing author; independent review and engineering qualification remain open. Every result keeps
`not_evaluated`, and nothing in the new tool sets the toughness used in an assessment (that remains the Material & stress choice).

## What changed

- **New stateless tool "Charpy & toughness · 9F.2/9F.3"** (`backend/ffs/charpy_9f.py`, `POST /api/charpy-toughness`, saved like the other
  tool runs). Any combination of blocks:
  - sub-size Charpy corrections for plates (9F.2.2(b), Eqs. 9F.1–9F.4, as printed with the EDR-D13 sign question stated) and the pipeline
    procedure (9F.2.2(c), Eqs. 9F.5–9F.13 in ft·lb, in and °F, with the STEP 1 table and the derivation of missing quantities);
  - the hyperbolic-tangent transition curve fitted to entered CVN data (9F.2.3, Eqs. 9F.14–9F.18) with the inverse temperatures (9F.19–9F.21)
    and a Figure 9F.1-style plot of the fit;
  - the exemption-curve transition (9F.22–9F.28), T_ref (9F.29) and the Level 1 and Part 12 reference temperatures (9F.30–9F.35) as printed,
    shown beside the Part 9 Table 9.2 value and the combination that reproduces it (EDR-C126);
  - the J / CTOD / K relationships (9F.3.2, Eqs. 9F.36–9F.39) and the ASME VIII dynamic and static toughness (9F.3.5, Eqs. 9F.40–9F.43);
  - the Table 9F.1 "equivalent to the minimum of three tests" selection with the note 2 scatter check, and the Table 9F.3/9F.3M J-R data listing.
  - The 9F.1, 9F.2.1, 9F.2.2(a), 9F.2.4.1, 9F.3.1, 9F.3.3.x and 9F.3.4 statements are recorded with every result.
- **Coverage:** 9F.1–9F.3 clauses, Eqs. 9F.1–9F.43, Tables 9F.1, 9F.3 and 9F.3M and Figure 9F.1 are declared in the map with hand
  re-evaluations in `tests/test_annex9f1_coverage.py`; inventory 1.94.0; access matrix regenerated for the new route.
- **Finding recorded (EDR-C126):** the printed Level 1 forms with the shelves the clause cites do not reproduce Part 9 Table 9.2; the forms with the
  exemption-curve lower shelf and the 73.8 ft·lb (100 J) upper shelf do. Both are reported; independent review is requested.

## Verification

Manifest `docs/evidence/annex9f1-09815.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite (new `tests/browser/charpy.spec.cjs`, tool tab count 19). Inventory regenerated with its hash; gap analysis and access matrix regenerated.

## Next

0.98.16: Annex 9F part II — toughness estimation (9F.4, Eqs. 9F.44–9F.133, Tables 9F.2/9F.4+, Figures 9F.2–9F.3).
