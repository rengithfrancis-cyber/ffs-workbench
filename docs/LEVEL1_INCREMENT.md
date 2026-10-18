# Level 1 assessment and Part 9 gap analysis — application 0.41.0

Application **0.41.0**; Level 1 screening calculator **1.0.0** with dataset `backend/ffs/data/level1_2021.json` (1.0.0, SHA-256 pinned); coverage inventory **1.27.0**. Engine 0.22.0 and the saved-record formats are unchanged.

**Owner request (2026-10-17):** "are we able to handle everything in PART 9?" Answer: no. Then: "do both", meaning the full gap list as a document and starting Level 1.

Implemented by Claude as the temporary development owner. Checks are implementation verification by the author, not independent review.

## 1. Gap analysis document

`docs/PART9_GAP_ANALYSIS.md` is generated from the coverage inventory by `scripts/build_gap_analysis.py`, so it can be rebuilt after every increment. It contains:
- **Summary:** status counts by area across all 1,652 inventory items.
- **Part 9 clauses:** each clause with its status. Parents whose sub-items are implemented are shown as "Partial (in sub-items)", because the inventory does not roll statuses up.
- **9B/9C solution matrix:** every geometry's K and paired reference-stress solution. 7 of 51 K solutions are partly implemented, all for cylinders.
- **Tables, figures and the Annex 9D/9E/9F clauses.**
- **Recommended order** for closing the gaps, and the open inventory reconciliation items.

## 2. Level 1 assessment (9.4.2)

There is a new tool tab, **Level 1 screening · 9.4.2**, which calls `POST /api/level1` (`backend/ffs/level1.py`):

| STEP | Implementation |
|---|---|
| 1–2 | Assessment temperature (consider the CET), a and 2c are inputs. **Use assessment inputs** fills them from the current assessment. |
| 3 | Figure selection from the component, joint and flaw orientation: 9.12 plate; 9.13/9.14 cylinder, longitudinal joint; 9.15/9.16 cylinder, circumferential joint; 9.17/9.18 sphere. |
| 4 | ¼-t or 1-t curve by the t and a rules of 9.4.2.2(d)(3), or 1-t when the depth is not from qualified NDE. Material curve A (base metal), B (weld with PWHT) or C (weld without PWHT, or PWHT in question). |
| 5 | Tref from Table 9.2/9.2M (carbon or low-alloy, exemption curve A–D, SMYS, linear interpolation), or supplied. |
| 6 | Permissible 2c from the selected screening curve at T − Tref + 100 °F (or + 56 °C). |
| 7 | Permissible versus measured length. The screening criterion is reported as numerical only, and the disposition stays not evaluated. |

**9.2.2 applicability.** The 9.2.2(e)(1) limits are calculated where the inputs allow: R/t ≥ 5, t < 1.5 in, 2c ≤ 8 in, Lmsd ≥ 1.8√(Dt), S ≤ 25 ksi, SMYS ≤ 40 ksi and SMTS ≤ 70 ksi. The remaining conditions of 9.2.2(a)–(d) and (e)(2)–(3) are Yes / No / Not declared, and the result lists any unmet or undeclared items.

**The screening curves.** They exist only as graphs, so they were extracted from the PDF's **vector paths**. Each is a 50-vertex polyline, calibrated on the axis ticks (`.work/verification/level1-0410/`). Three checks support the extraction:
- The A/B/C labels match the printed figure.
- The US and SI figures agree within 0.2 mm.
- **PTB-14 Example 9.1** reproduces (Figure 9.13, ¼-t Curve B, Tref 51.1 °F, x = 148.9 °F → 8.00 in), and so does **Example 9.2** (Figure 9.18M, 1-t Curve B, Tref 10.3 °C, x = 75.7 °C → 33.0 mm; Case A within, Case B exceeds).

The result card plots the selected figure's six curves, highlights the selected one, and marks the measured and permissible lengths.

Decisions recorded: EDR-B12 (curve extraction, interpolation and range handling) and EDR-H10 (the 1 % SI tolerance for material limits, as PTB-14 Example 9.2 treats 485 MPa as meeting 70 ksi).

## 3. A source question resolved (EDR-D07)

Table 9.2 Curve D interpolated at SMYS 37.5 ksi gives Tref = −12.825 °F. With that value the Demethanizer AB1-1 toughness is exactly the printed **27,626.95 psi√in**; the 0.06 psi√in difference recorded in 0.38.0 came from the rounded Tref. The demo seed now uses −12.825 °F.

## Checks (implementation verification)

- **Python:** `tests/test_level1.py`, 7 tests.
  - Dataset integrity: 50-vertex monotonic curves, A ≥ B ≥ C, US/SI within 0.25 mm.
  - Table 9.2 values and interpolation, including the Demethanizer −13.3 and −12.825 °F and the PTB values.
  - PTB-14 Examples 9.1 and 9.2 (Cases A and B).
  - Selection rules, out-of-range handling, the 9.2.2 limits, validation and the API.
- **Updated test:** the report test now expects 27,626.95 psi√in.
- **Browser:** `tests/browser/level1.spec.cjs` runs Example 9.2 in SI, checks within and exceeds, the plotted curves, "Use assessment inputs" and 390 px.
  - It found a real bug, now fixed: the Level 1 form was reset to the assessment's unit system on every redraw, so a switch to SI was lost.
- **Full counts:** 413 Python tests passed, 59 JavaScript tests passed, contracts passed, and **92/92** browser tests passed (start 2026-10-17T02:42:19Z). The first full Python run failed one inventory test because the new work package "P9-LEVEL1" was not declared; it is now declared and the test updated. Frozen as `docs/evidence/level1-0410.json`.

## Known limits

- **Not saved:** Level 1 is a stateless tool, like the other tools. Its result isn't saved to a project or included in the engineering report yet (P1-4).
- **Material class:** the Table 9.2 lookup needs the Part 3 Table 3.2 exemption curve, which the user supplies. Table 3.2 itself is not transcribed.
- **Not implemented:** 9.4.2.3 (a Level 2 calculation used as Level 1) and the 9.4.2.4 actions.
