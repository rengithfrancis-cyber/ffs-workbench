# Assessment options the tools already have — application 0.99.6

Application **0.99.6**, engine **0.46.0**, schema 13, coverage inventory **2.0.4**; engineering report template 2.27.0. Third increment of
[COVERAGE_INTEGRATION_PLAN.md](COVERAGE_INTEGRATION_PLAN.md) (Codex coverage audit gaps 3 and 4). Implementation verification by the
implementing author, not independent review.

## What changed

- **Plate options in saved assessments (EDR-H45).** `PlateOptions` gains the plate tool's three options of 0.98.5: `coefficients`
  (`note_h_table_9b_12` or `table_9b_3`: the Table 9B.3 fits of Eqs. 9B.44/9B.45 for 0.2 ≤ a/c ≤ 1, Eqs. 9B.46/9B.47 below, EDR-C109),
  `width_correction` (`eq_9b_19` or `eq_9b_41`: the Eq. 9B.41/9B.42 finite-width factor on the KPSCE1 membrane term, EDR-C110) and `shell`
  (`none`, `cylinder_longitudinal`, `cylinder_circumferential`, `sphere`: the 9B.3.4.2(d) modification with Ms by 9C.18 on the membrane
  term and on Pm, fw = 1, EDR-C111). The shell modification takes the **assessment's inside radius** as the shell radius (Ri/t > 10), which
  the relevance rules now mark as used for that case; the pressure stays unused. The engine passes the options to the plate calculator
  (`backend/ffs/plate_engine.py`), records the route, the G source and the shell correction in `plate_solution`, prints Ms in the trace
  and names the route in the coefficient provenance. Records made without the options keep their shape: a model serializer drops the
  three keys at their defaults, so earlier saved runs and their hashes are unchanged.
- **Reports.** The engineering report (2.27.0) re-derives the Table 9B.3 fits (and the Eq. 9B.46/9B.47 route), the Eq. 9B.41/9B.42
  membrane factor and the shell Ms from the record and checks each against the stored values; a tampered Ms fails the check.
- **Stress-analysis form.** The Eq. 9B.6 net-section terms (σ5, σ6, Ri, x/t, xg, yg) and the Eq. 9C.21 area correction (A, A0) that the
  API already accepted (0.98.4) now have inputs in the form and are sent with the request; the result view already printed them.
- **Form.** The plate options appear in the assessment's plate block with the tool's labels; the note names the shell radius when the
  modification is selected.

## Verification

`tests/test_plate_options.py` (3 tests): six option combinations reproduce the plate calculator to the last digit in K at both crack-front
points and in Lr (Table 9B.3 with and without the a/c < 0.2 fallback, Eq. 9B.41, the three shells with membrane/polynomial loading); the
worked equations re-derive every one; records without options keep their earlier key set; relevance, model refusals and the Ri/t > 10
refusal; saved runs and both reports; the stress-analysis API with the net-section and area inputs (13.7 and Eq. 9C.21).
`tests/browser/plate-options.spec.cjs`: the three options in the assessment form (shell Ms in the result, inside radius marked used),
the Eq. 9B.41 and Table 9B.3 runs, and the stress-analysis inputs. Engine 0.46.0: the current study fixtures regenerated in a disposable
database. Inventory 2.0.4 texts, gap analysis, matrix (36 / 14 / 18 unchanged) and validation records regenerated.

Manifest `docs/evidence/plateoptions-0996.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full
browser suite. Register row EDR-H45.

## Next

0.99.7: circumferential through-wall cracks (KCTCC1/KCTCC2) in the assessment workflow.
