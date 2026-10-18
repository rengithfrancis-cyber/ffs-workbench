# Level 2 step order, Lr cut-off basis and heat input — application 0.78.0

Application **0.78.0**, engine **0.34.0** (engineering report template 2.12.0, coverage inventory 1.52.0). Owner request
2026-10-17 after 0.77.0: "why is step 2 before step 1? continue with what is open".

## What changed

### Report order (backend/engineering_report.py)

- The flaw section now follows 9.4.3.2 in order: **STEP 1** operating conditions, **STEP 2** stress distributions (the band
  formerly printed with the input tables before STEP 1), **STEP 3** yield and tensile strength, **STEP 4** toughness,
  **STEP 5** crack-like flaw dimensions, then STEPs 6–12 as before. The results summary stays at the head of the section.
- **STEP 3** prints the tensile strength when recorded with the flow-stress cut-off, a class note when the cut-off follows a
  material class, or a review flag when neither is recorded (the former "not used by the selected chain" line is gone).
- **STEP 5** prints a, 2c (or the infinite / 360° form), a/c and a/t, the thickness, the characterization record when present
  and the recorded inspection evidence, or a review flag when none was recorded (9.3.6).
- The FAD evaluation table prints the cut-off basis (STEP 12.1).

### Lr cut-off basis (backend/ffs/fad.py, models.py; EDR-C91)

`FadOptions.lr_max_basis`: `entered` (default; the entered value ≤ 1.0 as before), the Figure 9.19 note 2 classes
(`yield_plateau` 1.00, `a508` 1.15, `c_mn` 1.25, `austenitic` 1.80, `unknown` 1.00) or `flow_stress`, which takes
σf/σys with σf = (σys + σuts)/2 from the new `tensile_strength` field. A class or flow-stress basis needs its evidence text
(`cutoff_source`). The resolved cut-off, its basis text and the tensile strength are recorded with the FAD result; records
made with the entered cut-off keep their earlier payload shape (a model serializer drops the keys while at their defaults).
The Method tab gains the basis select, the tensile-strength field and the evidence field; the entered cut-off field is
disabled when a basis is selected.

### Heat input from welding parameters (backend/ffs/residual_9d.py; EDR-C92)

For the 9D.5.1 girth-weld distribution the class may be computed from I, V and u (Eq. 9D.5 in J/mm with mm/s, Eq. 9D.6 in
kJ/in with in/min) or from q entered directly; q/t is compared with 120 and 50 J/mm² (77.4 and 32.3 kJ/in²), a medium
heat-input austenitic weld takes the low distribution, and a computed class overrides an entered one (both recorded). The
Annex 9D editor gains the material family, q and the three parameter fields.

### Tool defaults (web/app.js; P1-4 follow-up)

The crack-opening-area, leak-before-break and through-wall LBB forms pre-fill a typical carbon-steel modulus (29,000 ksi or
200,000 MPa) labelled "typical carbon steel, edit for your material". The Method B stress–strain editor still requires the
actual modulus.

## Checks (implementation verification — not an independent review)

- `tests/test_cutoff_basis.py` (7 tests): entered cut-off keeps the record shape and text; every class and the flow-stress
  ratio; refusals; heat-input class from US and SI parameters, the austenitic rule, q entered directly, parameter refusals;
  the report step order 1–12 for a cylinder and a fillet record with the flow-stress cut-off, STEP 3/5 text and the worked
  equations reproducing the record.
- Browser: `cutoff-basis.spec.cjs` (class and flow-stress cut-offs from the Method tab, saved record shape, report order).
- Saved-study fixtures regenerated (engine version and cut-off text; no numerical change).
- Python 620, JavaScript 62, contracts 9, browser 118 (0 flaky) on the final tree. See `docs/evidence/cutoff-0780.json`.

## Still open

- Tool result summary sentences (P1-4) and the per-crack-type report audit (P1-5) beyond the step order; P2 items.
- Outside-surface report-reproduction templates keep uniform residual stress only (the template coordinate itself is an
  engineering-review item, not a code gap).
- Figure 9.19 note 3 (redundant components) is not applied; Table 9D.1 process averages are not looked up automatically.
- Register entries C91, C92 and H15 open for engineering verification; Codex has not reviewed 0.74.0–0.78.0.
