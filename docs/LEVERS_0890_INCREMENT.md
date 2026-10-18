# Remaining Annex 9F / 9D levers — application 0.89.0

Application **0.89.0**, **engine 0.40.0**, workspace schema 10 (unchanged), coverage inventory 1.63.0. Fourth increment of
phase D of [PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md) (owner: "go ahead"). Every equation was read from the rendered
pages (PDF 515, 780, 822–823, 889–895), and each printed SI/US pair was checked against the other.

## What changed

### Master Curve T0 adjustments (backend/ffs/t0_shifts.py; EDR-D12)

The Master Curve toughness gains an optional `t0_adjustments` block, applied in the order temper embrittlement → hydrogen →
loading rate, each step recorded with its equations:

- **Temper embrittlement (9F.4.7):** 1.25Cr-0.5Mo by X̄ (tramp elements, or the conservative 35), 2.25Cr-1Mo base metal by J
  (Mn, Si, P, Sn, or the vintage defaults 50/146/230), 2.25Cr-1Mo weld metal by X̄ (or the base-metal route when unknown);
  FATT → T0; the higher T0 governs (9F.4.7.1).
- **Hydrogen (9F.4.6.2):** ≤ 1 ppm negligible; 2.25Cr-1Mo +50 °C (+90 °F) or a data-based shift with its source;
  2.25Cr-1Mo-V none; other ferritic steels the crack-arrest toughness.
- **Dynamic initiation (9F.4.5.2):** Γ (9F.93/94) and ΔTs (9F.95/96) from the event's K̇ (quasi-static default
  1 MPa√m/s, 0.91 ksi√in/s), T0D (9F.97).
- **Crack arrest (9F.4.5.3):** ΔTs by 9F.98/99, or 9F.100/101 above 1 % Ni, T0A (9F.102).

The Master Curve record carries the adjustment; STEP 4 of the engineering report prints a *Master Curve T0 Adjustments* band.

### Pressure-test reduction (9D.4.2; EDR-E05)

An Annex 9D distribution may carry `pressure_test` = {factor, basis, flaw timing}. The as-welded distribution is multiplied
by the factor. It is refused with uniform PWHT and unless the flaw formed after the test. STEP 2 prints the reduction and the
run carries the review flag `pressure_test_reduction`.

### Redundancy cut-off (Figure 9.19 note 3, 9C.2.5.2(b); EDR-C100)

The FAD options may carry `redundancy_cutoff` = {Lr,max, collapse analysis, constraint statement}. The value must exceed the
material cut-off and becomes the assessment cut-off; the STEP 12 basis text says so and the run carries the review flag
`cutoff_extended`.

### Web form

- Material & stress: *Add T0 adjustments* under the Master Curve (toughness for static, dynamic or arrest; K̇; nickel;
  hydrogen; temper embrittlement; basis).
- Annex 9D editor: *Apply a quantified pressure-test reduction* (factor, flaw timing, basis).
- Method & coefficients: *Extend the cut-off for a redundant structure* (value, analysis, constraint).

### Register

EDR-D12, E05 and C100 are new. The triage moves EDR-E04 and the EDR-C91 note 3 omission to superseded.

## Checks (implementation verification — not an independent review)

- `tests/test_levers_0890.py` (9): SI/US agreement of every new equation; the temper-embrittlement correlations and defaults;
  Master Curve adjustments lowering the toughness and their records; the hydrogen rules and refusals; SI and US runs agreeing;
  unchanged record shapes; the pressure-test factor and its refusals; the redundancy cut-off and its refusal; the report band.
- Browser `levers.spec.cjs`: an arrest shift with hydrogen and a redundancy cut-off entered, run, saved and printed.
- Saved-study fixtures regenerated for engine 0.40.0 (hashes and engine version only).
- Python 668, JavaScript 62, contracts 9, browser 129 on the final tree. See `docs/evidence/levers-0890.json`.

## Next in the plan

0.90.0 Level 3: the 9.4.4.2 sensitivity study over the existing studies, the Annex 9H constraint adjustment, Method D ductile
tearing with Table 9F.3 J-R curves scoped, and Methods C and E recorded as out of scope with reasons.
