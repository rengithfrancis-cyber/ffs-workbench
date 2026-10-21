# Part 9 reconciliation — application 0.99.14

Application **0.99.14**, engine **0.52.0**, schema 13, coverage inventory **2.0.11**, engineering report 2.32.0. First increment of
[PART9_COMPLETION_PLAN.md](PART9_COMPLETION_PLAN.md) (owner request "finish 3 & 4"). Implementation verification by the implementing author,
not independent review. Register row EDR-H53.

## What changed

- **Equations mapped (12 of the 14 unmapped).** Eqs. 9.11–9.18 (Level 2 STEPs 7–11: Lr, the effective length for plane strain and plane
  stress, Φ0, K_J^SR, X, Φ and Kr), 9.19/9.20 (Method B) and 9.22 (the general FAD) are mapped to the code they already ran in, each with a
  test that recomputes them by hand from the printed forms (PDF 470–471, 473, 515). Eqs. 9.8/9.9 (embedded-flaw recategorization) stay
  unmapped until the characterization increment (0.99.17).
- **Eq. 9.23 (new).** Figure 9.19 note 4 allows Kr = (1 − Lr^2.5)^0.20 when Lr,max = 1.0. The FAD options gain `curve: eq_9_23`, refused with
  any other cut-off and with the Method B curve; the envelope, the status, the load-case utilisation, the on-screen plot and the engineering
  report use it. Records without the field keep their shape.
- **Figure 9.20(a) (new in the report).** The Method D assessment points are drawn as a numbered locus on the FAD of the run.
- **Headings.** Fifteen clause headings without requirements of their own (9.1, 9.2, 9.3, 9.3.1–9.3.5, 9.3.7, 9.4, 9.4.1, 9.5, 9.5.1, 9.6,
  9.7) and the Tables/Figures headings 9.11/9.12 become reference entries; their sub-clauses, tables and figures carry the requirements.
- **Found while reading the source.** 9.4.3.2 STEPs 8 and 9 set a negative K_I^P or K_I^SR to zero; the engine refuses negative K. That is the
  first item of the partial-solution work (plan row 0.99.22+).

## Inventory

| Status | 2.0.10 | 2.0.11 |
|---|---|---|
| Implemented, pending review | 1,359 | 1,373 |
| Not implemented | 88 | 69 |
| Mapping pending | 14 | 2 |
| Reference only | 32 | 49 |
| Partial | 159 | 159 |

## Verification

`tests/test_part9_equations.py` (7 tests): Eqs. 9.11–9.18 by hand at both crack-front points; Eq. 9.22 printed form; Eq. 9.23 values, run,
envelope, refusals and record shape; the Eq. 9.23 report; the headings; the Figure 9.20 locus. `tests/browser/fad-curve-923.spec.cjs`: the
choice runs, saves and plots. Engine 0.52.0: study fixtures regenerated. Manifest `docs/evidence/part9recon-09914.json`.
