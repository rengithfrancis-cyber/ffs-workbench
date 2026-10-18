# Cracks at fillet welds — application 0.57.0

Application **0.57.0**; fillet crack calculator **1.0.0** (`backend/ffs/fillet.py`); flaw figures **2.7.0**; coverage inventory **1.43.0**. Engine 0.30.0, applicability register 0.19.0 and the saved-record formats are unchanged.

**Owner request (2026-10-17):** "finish the gap first" — fillet welds are the next named item in [the gap analysis](PART9_GAP_ANALYSIS.md).

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. Scope

There is a new tool tab, **Fillet weld crack**, which calls `POST /api/fillet-crack`. It covers **KFWSCE1/RFWSCE1**: a semi-elliptical surface crack at the weld toe of a fillet-welded tee joint under through-wall membrane and bending stress (Figure 9B.33).

**K (Eq. 9B.250):** K = (Mkm·Mm·(σm + pc) + Mkb·Mb·σb)·√(πa/Q)
- **Mm, Mb:** the 9B.3.4.1 plate factors (Newman–Raju), with fw by Eq. 9B.19 when a half-width W is entered.
- **Mkm, Mkb:** the weld-toe magnification factors of Eqs. 9B.251–9B.260 with the **Table 9B.22** parameters (a new dataset, SHA-256-pinned), evaluated at the deepest point (the source's point B) and the surface point (point A), each floored at 1.0 as printed.

**Inputs:** t, a, c, optional W, the weld-toe radius rw, the weld angle α in degrees (30–60), the attachment footprint length L, σm, σb, pc, an optional uniform residual stress, and the 9C.3.4 restraint option. US and SI units.

**Reference stress:** 9C.3.4.1 with the entered σm and σb (9C.12.1.1); the toe concentration is not applied to σref (EDR-C68).

**Limits (9B.12.1.2(b)):** a/t ≤ 0.8 (tightened from the printed < 1.0 to match the paired plate solution, EDR-C69), a/c ≤ 1, 0.01 ≤ rw/t ≤ 0.07, 30° ≤ α ≤ 60°, 0.16 ≤ L/t ≤ 4.

**Disposition:** stays **not evaluated**.

## 2. Decisions recorded

- **EDR-B18:** transcription of Table 9B.22 (P1–P38 × 4 columns), row-by-row with an independent column read and printed spot values.
- **EDR-C67:** a uniform residual (or secondary) stress is applied through Mkm·Mm — the notch amplifies any stress normal to the crack plane.
- **EDR-C68:** the reference stress takes the entered σm/σb without the toe concentration.
- **EDR-C69:** the limits, and the Mk ≥ 1 floor.

## Checks (implementation verification)

- **No published worked example.** The checks are hand calculations and the reduction to the plate solution.
- **Python:** `tests/test_fillet.py`, 6 tests.
  - **Dataset:** SHA-256, 38 × 4 values, printed spot values, the surface-only P33–P38.
  - **Mk by hand:** F1–F4 (deepest) and R with the 9B.259 form (surface), recomputed independently.
  - **K by hand** at both points with pc.
  - **Physics:**
    - Mk ≥ 1 everywhere.
    - For a deep crack the deepest-point floor engages and **K equals the plate KPSCE1 exactly** (cross-check against the independent plate implementation).
    - A shallow toe crack is amplified at both points; the surface point stays amplified.
    - A sharper toe (smaller rw) raises the surface Mk.
    - σref equals the plate 9C.3.4.1 value.
  - **Limits:** all five, plus compressive-Pm and negative-residual refusals.
  - **US/SI equivalence** with W.
  - **API:** Figure 9B.33, the FAD, the disposition, a 422 refusal.
- **Browser:** `tests/browser/fillet.spec.cjs` checks the shallow-crack amplification, Figure 9B.33, the stale-result withdrawal on edit, the α refusal, the SI switch and the 390 px layout.
- **Full counts and freeze:** see `docs/evidence/fillet-0570.json`.

## Known limits

- **Not in the engine yet:** fillet-weld cracks are a stateless tool.
- **Not implemented:** the 9B.12.2 / 9C.12.1.3 general tee-junction guidance (stress-analysis-based use of the plate/cylinder solutions) beyond this closed-form case.
- **No published worked example.**
- **Branch:** tensile branch only.
