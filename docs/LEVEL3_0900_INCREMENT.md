# Level 3: Method D and the Level 3 record — application 0.90.0

Application **0.90.0**, **engine 0.41.0**, workspace schema 10 (unchanged), coverage inventory 1.64.0. First of two parts of
the Level 3 increment of [PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md) (owner: "go ahead"); Annex 9H follows in 0.90.1.
Source: 9.4.4 (PDF 473–474), Table 9F.3/9F.3M (PDF 918, checked on the rendered page).

## What changed

### Level 3 record (backend/ffs/tearing.py; EDR-F05)

`level3` on the request records the method (A, B or D), the 9.4.4.2 uncertainty treatment (sensitivity analysis, partial
safety factors or probabilistic analysis) with its reference and optionally a saved study of the workspace, and the 9.4.4.3
documentation reference. The engine refuses a record that does not match the calculation (B without the material FAD curve, D
without the tearing analysis, a tearing analysis recorded as A or B, a material curve recorded as A). A named study must exist
in the workspace (422 otherwise). Methods C (Annex 9G finite element FAD) and E (other recognized procedures) are stated as out
of scope with the reasons.

### Method D ductile tearing (EDR-B20, EDR-C101)

`ductile_tearing` holds the J-R curve (Table 9F.3/9F.3M material or supplied C_R, n_R, J_i), E and ν, the crack extensions
(a maximum and a number of points, or a list of increments) and whether Δa is applied to the length. Each point re-runs the
selected solution at a_i + ΣΔa (and c + ΣΔa) with K_mat = (J_R·E/(1 − ν²))^½ (Eq. 9F.36) and places it on the FAD of
Method A or B. The outcome follows Figure 9.20(b): no instability, stable tearing (with the extension where the locus
re-enters the FAD), ductile instability, or instability after tearing. The series stops where the extended flaw leaves the
solution domain and says so.

### Report and web form

- Engineering report (template 2.20.0): a **Level 3 Assessment (9.4.4)** band and, for Method D, a **Ductile Tearing
  Analysis** band and the **Assessment Points (Figure 9.20)** table after the FAD.
- Method & coefficients: a *Level 3* card — method, uncertainty treatment, saved study, reference, documentation; for
  Method D the J-R curve, E, ν, extensions and basis; after a run, the tearing table with the outcome.

## Checks (implementation verification — not an independent review)

- `tests/test_level3.py` (6): Table 9F.3 US/SI agreement; increments, classification and the J-to-K conversion; a Method D
  series (J_R and K at the first point, depth and length increments, fixed length, instability with a low curve and a high
  load, the domain stop, the limitation); SI and US runs agreeing; the Level 3 consistency rules; the saved-study check and
  the report.
- Browser `level3.spec.cjs`: Method D recorded, run, saved and printed.
- Saved-study fixtures regenerated for engine 0.41.0 (hashes and engine version only).
- Python 674, JavaScript 62, contracts 9, browser 130 on the final tree. See `docs/evidence/level3-0900.json`.

## Next

0.90.1 Annex 9H: constraint-modified Master Curve toughness for surface flaws from the T-stress tables 9H.1–9H.5.
