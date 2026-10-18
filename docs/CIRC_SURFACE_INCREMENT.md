# Circumferential surface cracks in cylinders — application 0.42.0

Application **0.42.0**; circumferential crack calculator **1.0.0** (`backend/ffs/circumferential.py`); coverage inventory **1.28.0**. Engine 0.22.0 and the saved-record formats are unchanged.

**Owner request (2026-10-17):** "go ahead with circumferential surface cracks". This was item 1 of the recommended order in [the gap analysis](PART9_GAP_ANALYSIS.md).

Implemented by Claude as the temporary development owner. The checks below are implementation verification by the author, not independent review.

## 1. Scope

There is a new tool tab, **Circumferential crack**, which calls `POST /api/circumferential-crack`.

| Crack | K solution (9B) | Reference stress (9C) | Tables |
|---|---|---|---|
| 360° crack, pressure, axial force and moment | KCSCCL1 (9B.5.7, Eq. 9B.110 ff.) | RCSCCL1 (9C.5.7) | 9B.11 (G0, G1) |
| 360° crack, through-wall polynomial | KCSCCL2 (9B.5.8) | RCSCCL2 (9C.5.8) | 9B.11 |
| Semi-elliptical, pressure + axial force (+ moment in the polynomial form) | KCSCCE1 (9B.5.13) | RCSCCE1 (9C.5.13) | 9B.14 (inside) / 9B.15 (outside), A0–A6 for G0, G1 |
| Semi-elliptical, polynomial σ0–σ4 plus σ5 (Mx) / σ6 (My) | KCSCCE2 (9B.5.14) | RCSCCE2 (9C.5.14) | 9B.14 / 9B.15 |

- **Inputs:** inside or outside surface; Ri, t, a and c; pressure, axial force and moments, or a polynomial σ0–σ6; crack-face pressure; an optional residual-stress polynomial; σys; Kmat; Lr,max. Every input is available in US or SI units.
- **Points:** semi-elliptical cracks are evaluated at the deepest point and at both surface tips (φ = 0 and φ = π). Each point has its own constraint selection, with defaults of plane strain at the deepest point and plane stress at the tips.
- **Results:** for each point, the result gives G0–G6, KIP, KSR, Φ0 (9.4.3.2 STEP 8 plasticity interaction), Kr, Lr and the FAD point. The governing point is identified, and the result card shows the FAD and Figure 9B.14 or 9B.16 drawn with the entered dimensions.
- **Disposition:** stays **not evaluated**. The FAD position is reported numerically only.

## 2. Tables 9B.11, 9B.14 and 9B.15

The tables were transcribed from the PDF word positions (`.work/verification/circ-surface-0420/`):

| Dataset | Content |
|---|---|
| `table_9b_11_2021.json` | G0/G1 for 360° cracks; inside and outside; 0.001 ≤ t/Ri ≤ 3.0 |
| `table_9b_14_2021.json` | Inside semi-elliptical, A0–A6 for G0 and G1; t/Ri 0–3.0, a/c 0.03125–2.0, a/t 0–0.8 |
| `table_9b_15_2021.json` | Outside semi-elliptical, same axes |

The datasets are SHA-256 pinned and checked on load.

- **Label typos:** four Table 9B.14 blocks and one Table 9B.15 block have printed ratios that contradict the table's sequence. The ratios are taken from the sequence and every discrepancy is listed in the dataset (EDR-A17).
- **">360°" nodes:** nodes printed ">360°" (the crack would wrap the circumference) have no coefficients. An interpolation that needs one is refused.
- **Cross-check:** the t/Ri = 0 rows equal Tables 9B.12/9B.13 (the flat-plate limit).

## 3. Decisions recorded

- **EDR-C24 to EDR-C28 (calculation choices):**
  - Pb = 0 in RCSCCE1 for pressure and axial force.
  - σml = Pm in the polynomial form by default.
  - The resultant moment is used in RCSCCE2.
  - Thick 360° cracks: RCSCCL2 is interpolated for 1 ≤ Ri/t < 2, and RCSCCL1 is refused below Ri/t = 2.
  - G5/G6 use symmetry beyond φ = π/2.
- **EDR-A17 and EDR-A18 (source typos):** the table label typos, and the PTB-14 Example 9.7 typos (σ3 = −3427.71 printed for −3457.71; Φ0 printed as both 1.0090 and 1.0030).
- **EDR-B13 (transcription):** the transcription and interpolation of the three tables.

## Checks (implementation verification)

- **Python:** `tests/test_circumferential.py`, 8 tests.
  - Dataset integrity, the flat-plate limit and the coefficients printed in PTB-14 Tables E9.6-1/E9.7-1.
  - **PTB-14 Example 9.6** (360° outside crack, pressure and net-section moment with a residual polynomial, KCSCCL1/RCSCCL1): σref 108.8309, Lr 0.4535, KIP 11.5326 (published 11.5327), KSR 14.4474, Φ0 1.088922, Kr 0.40245.
  - **PTB-14 Example 9.7** (semi-elliptical outside crack, KCSCCE2/RCSCCE2 with a moment and a residual polynomial): Z 1.0061, U 1.0407, β 0.9261, σref 121.924 (published 121.9209); deepest/tip KIP 8.1403/7.1117, KSR 12.3804/6.9920, Kr 0.3217/0.2154.
  - US/SI equivalence, the 360° stress split with inside crack-face pressure, the reference-stress options and limits (refusals), and the API (FAD and figure).
- **Browser:** `tests/browser/circumferential.spec.cjs` runs Examples 9.7 and 9.6 (Kr, σref, Figure 9B.16/9B.14, the FAD), switches 9.6 to US units with the same Kr, checks the a/t refusal message and the 390 px layout.
- **Full counts and freeze:** see the evidence record `docs/evidence/circ-surface-0420.json`.

## Known limits

- **Not in the engine yet:** circumferential cracks are a stateless tool. They are not yet part of saved assessments, the engineering report or parametric studies.
- **Not implemented:**
  - KCSCCE3/KCSCCL3 (9B.5.15/9B.5.9, arbitrary stress distribution).
  - The heavy-wall reference stress of 9C.14 (Ri/t < 1, and RCSCCL1 below Ri/t = 2).
  - The long-crack interpolation for a/c < 0.03125.
- **Branch:** only the tensile interaction branch is implemented. A negative KIP or KSR at a point is refused.
