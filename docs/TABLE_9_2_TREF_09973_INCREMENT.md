# 0.99.73 — Reference temperature from Part 9 Table 9.2 (owner decision of 2 November 2026, EDR-H98)

The owner's second decision of 2 November 2026 (feedback round 2, item F2-3b of [USER_FEEDBACK_2_ACTION_PLAN.md](USER_FEEDBACK_2_ACTION_PLAN.md)):
the indexed ferritic-material curves take their reference temperature from **Part 9 Table 9.2**, the Level 1 reference temperature, rather
than only from Eq. 9F.29. This increment adds that basis. It is the author's own implementation verification, not independent review
([CODEX_REVIEW_REQUEST_09973.md](CODEX_REVIEW_REQUEST_09973.md)). It changes what a run can calculate when the new basis is chosen; existing
records and the other two bases are unchanged. Engine 0.68.1 (the resolver changed, not a stress-intensity or reference-stress equation);
inventory 2.0.69. The engineering assumption is recorded as **EDR-H98**.

## Source

- 9F.2.4.3: Tref "may be established … using Equation (9F.29) in combination with Equations (9F.22) through (9F.28)" with Cv set at 20 J
  (15 ft·lb) for carbon steels and 27 J (20 ft·lb) for low-alloy steels; "Values of Tref are shown in Part 9, Table 9.2".
- 9F.2.4.4: "The reference temperatures required for a Part 9, Level 1 Assessment are provided in Part 9, Table 9.2. These temperatures
  are determined with the following equations", Eqs. 9F.30–9F.33, whose coefficient reads C/4 in the text extraction where 9F.29 reads C/2.
  The page render of PDF 877 failed in the PDF library (a recursion error in the page tree), so the equation form rests on the text
  extraction and on EDR-C126, which recorded that the printed Table 9.2 values are reproduced with the exemption-curve lower shelf and the
  73.8 ft·lb (100 J) upper shelf within about 1 °F to 80 ksi.
- The two bases differ: for σmsys = 36 ksi, curve A, carbon steel, Table 9.2 reads 89.4 °F and Eq. 9F.29 with the default Cv gives 73.74 °F
  (Codex's reproduction on 0.99.68 and the 0.99.49 record). The owner chose Table 9.2 for the product with that difference shown.

## Rule

- **A third basis, `table_9_2`.** `ToughnessMaterial.tref_method` takes `supplied`, `table_9_2` or `charpy_exemption`. Table 9.2 needs the
  ASME exemption curve, the steel group and σmsys (the 0.99.69 derived value from the Assessment yield unless entered; the 0.99.49 unit guard
  applies). The Charpy energy is not an input on this basis: the table fixes it (20 J / 15 ft·lb carbon, 27 J / 20 ft·lb low alloy).
- **The printed table, interpolated.** The resolver calls the Level 1 lookup (`level1.reference_temperature`, the dataset verified for the Level
  1 calculator, EDR-C126): Table 9.2 in US units (ksi, °F) or 9.2M in SI (MPa, °C), linear interpolation in σmsys between the printed rows,
  refused outside the printed range (30–50 ksi carbon, 30–80 ksi low alloy; 200–360 / 200–560 MPa) with the range named. At a printed row the
  lookup lands on the interval ending there (weight 1.0); the value is the printed one.
- **Recorded.** Every indexed-curve run records `material.tref_basis` (`supplied`, `table_9_2`, `charpy_exemption`); on Table 9.2 the
  `tref_derivation` carries the table, curve, steel group, σmsys, the two bounding rows, the weight, the Tref and the equation family; the
  engineering report prints the derivation row ("Tref from Part 9 Table 9.2 (the Level 1 reference temperature, 9F.2.4.4), curve A, carbon
  steel, σmsys = 36 ksi: rows (34, 89.7) and (36, 89.4), weight 1; Tref = 89.4 °F", reference Table 9.2, 9F.30–9F.33). The run's warning says
  Tref is the Level 1 reference temperature by the owner's decision and that material applicability and the cap still need review.
- **Eq. 9F.29 is unchanged and selectable**, with its Charpy field; a supplied Tref remains the default for a new material (no saved record
  changes basis). The basis list reads: Supplied Tref · From Part 9 Table 9.2 (Level 1 reference temperature, 9F.2.4.4) · From the ASME
  exemption curve and Charpy energy (Eq. 9F.29).
- Table 9.2 is printed for a Level 1 assessment; using it as the Tref of a Level 2 indexed curve is the owner's decision, recorded in EDR-H98
  for the PE, not a reading of the standard.

## Tests

`tests/test_table_9_2_tref_09973.py` (6): the printed row and the half-way interpolation in US units (89.4 and 89.25 °F), every curve and the
low-alloy block, the SI table and the toughness that follows, the out-of-range refusal with its range, the 9F.29 basis unchanged (73.7364 °F)
and the difference the owner decided on, and the model's requirement of the curve and the yield. `tests/browser/table-9-2-09973.spec.cjs` (2):
the three bases offered, Table 9.2 chosen on Example 9.5 (σmsys derived 38,000; no Charpy field; the note; "Tref = 89.1" in the preview; the
run's basis, rows and weight; Eq. 9F.29 restoring its Charpy field), and the refusal at 60 ksi with the interpolation at 37 ksi. Both files
fail on a clean archive of 0.99.72.

## Versions

Application 0.99.73; engine 0.68.1; templates 1.1.0; finder 1.0.1; inventory 2.0.69 (the 9F.2.4 entry names the Table 9.2 basis). No schema
change (14): the new basis is a value of an existing field. No deployment kit is built for this increment; 0.99.69 to 0.99.73 join the next kit
after Codex's review. Next: membrane + bending on the cylinder routes through the first-order polynomial (owner decision 3).
