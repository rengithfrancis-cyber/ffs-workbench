# Annex 9B.3 and 9C.3: plates — application 0.98.5

Application **0.98.5**, engine 0.44.0, plate calculator **1.1.0**, arbitrary-stress calculator **1.1.0**, embedded calculator **1.1.0**,
flaw figures **2.12.0**, coverage inventory **1.84.0**. Third increment of the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md).
Implementation verification by the implementing author; independent review and engineering qualification remain open. Every result
keeps `not_evaluated`. The defaults of the plate tools are unchanged, so recorded results do not move; the new routes are options.

## What changed

- **Table 9B.3 and the KPSCE2 coefficient routes (EDR-C109).** Table 9B.3 (110 constants, text layer checked on the render) with
  Eqs. 9B.44/9B.45 for 0.2 ≤ a/c ≤ 1.0 and Eqs. 9B.46/9B.47 (G0, G1 from the KPSCE1 factors) below 0.2, as the `table_9b_3`
  option of the plate tool; the note (h) route (Table 9B.12 at t/Ri = 0) stays the default. The two fits are cross-checked in the
  tests (deepest G0/G1 within 10 %, surface G0 within 9 %).
- **KPSCE1 finite-width factor, Eqs. 9B.41/9B.42 (EDR-C110)** as the `eq_9b_41` option for the membrane term of a finite plate;
  the bending term keeps Eq. 9B.19 (the clause's reference to "9B.40" is read as that factor).
- **Plate solutions applied to shells, 9B.3.4.2(d) (EDR-C111):** for Ri/t > 10 the `shell` option applies the net-section Ms
  (9C.18 at λa) to the membrane term, sets fw = 1, puts the crack-face pressure in the membrane stress and uses Pm·Ms in the plate
  reference stress.
- **KPSCE3 closed-form weight function, Eqs. 9B.49–9B.70 (EDR-C112)** as the `closed_form` option of the arbitrary-stress tool,
  with the 9B.3.6.2 limits; the 9B.14.3 route with Table 9B.12 stays the default.
- **Printed limits with every result (EDR-C113):** the plate and embedded calculators list each clause's crack and geometry limits
  with the entered value and whether it holds, plus the guidance notes (end restraint, edge-crack limit, the 9C.3.4.2 restraint
  choice with its a < t/2 condition, the embedded datum and reversal).
- **Figures 9B.4, 9B.5 and 9B.6:** the embedded drawing switches to Figure 9B.4 when the field is reversed (d1/t > 0.5) and
  carries the 9B.5 stress definition and 9B.6 sign convention as an inset for KPECE1.
- **Inventory 1.84.0:** every 9B.3 and 9C.3 clause, Eqs. 9B.8–9B.96 and 9C.27–9C.40, Table 9B.3 and Figures 9B.1–9B.6 are covered
  with their modes and named tests.

## Verification

Manifest `docs/evidence/plates-0985.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full
browser suite (plate, arbitrary-stress and embedded specs extended). Inventory regenerated with its hash; gap analysis regenerated.

## Next

0.98.6 per the plan: plates with holes (9B.4, 9C.4).
