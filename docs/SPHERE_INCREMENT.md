# Cracks in spheres — application 0.45.0

Application **0.45.0**; sphere crack calculator **1.0.0** (`backend/ffs/sphere.py`); flaw figures **2.1.0**; coverage inventory **1.31.0**. Engine 0.24.0 and the saved-record formats are unchanged.

**Owner request (2026-10-17):** "go ahead with spheres", item 3 of [the gap analysis](PART9_GAP_ANALYSIS.md).

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. Scope

There is a new tool tab, **Sphere crack**, which calls `POST /api/sphere-crack`.

| Crack | K solution (9B.6) | Reference stress (9C.6) | Data |
|---|---|---|---|
| Through-wall | KSTC: Eq. 9B.205 (pressure, Gp) or 9B.203 (membrane, bending and crack-face pressure), at the inside and outside surfaces | RSTC → 9C.5.1.1 (Eq. 9C.47), Mt from Eq. 9C.15 | Tables 9B.16/9B.17, G = Σ Aj λ^j (Eq. 9B.206) |
| 360° surface, inside or outside | KSSCCL1 (Eqs. 9B.208/9B.209) or KSSCCL2 (Eq. 9B.210) | RSSCCL1/2 → 9C.5.4.1 (Eq. 9C.64) | Table 9B.18, G0–G4 |
| Semi-elliptical surface, inside or outside | KSSCCE1 (Eqs. 9B.211/9B.212) or KSSCCE2 (Eq. 9B.215), at the deepest and surface points | RSSCCE1/2 → 9C.5.10.1 (Eq. 9C.85 with g, Eq. 9C.32), Ms from Eqs. 9C.18/9C.19 with sphere Mt | Tables 9B.19/9B.20, A0–A6 for G0/G1; G2–G4 from 9B.14.3 |

**Loads and inputs:**
- Pressure forms use Pm and Pb from Eqs. 9C.109/9C.110, and include crack-face pressure for an inside crack.
- Stress forms take the polynomial σ0–σ4 (surface cracks) or σm, σb and pc (through-wall crack).
- The residual stress is optional, as a polynomial.

**Output:**
- The FAD per point, with automatic Table 9.3 ξ.
- The matching code figure, Figure 9B.21, 9B.22 or 9B.23, drawn with the entered dimensions.
- US and SI units.

**Disposition:** stays **not evaluated**.

## 2. Tables 9B.16–9B.20

The tables were transcribed from the PDF word positions (`.work/verification/sphere-0450/`):

| Dataset | Content |
|---|---|
| `table_9b_16_17_2021.json` | KSTC A0–A8 for G0, G1 and Gp, 6 t/Ri rows (1/100 to 1/3), inside and outside, with per-row λ limits |
| `table_9b_18_2021.json` | 360° crack G0–G4, inside and outside, 9 t/Ri × 7 a/t |
| `table_9b_19_2021.json`, `table_9b_20_2021.json` | Semi-elliptical crack A0–A6 for G0/G1, 230 nodes each (t/Ri 0 to 1/3, a/c 0.03125 to 2, a/t 0 to 0.8) |

**Checks:**
- **Column cross-checks:** all 26 full-column reads agree with the row reads.
- **Cylinder identities:** the t/Ri = 0 and a/t = 0 nodes of Tables 9B.19/9B.20 (74 per table) equal Tables 9B.12/9B.13.
- **Flat-plate rows:** every a/t = 0 row of Table 9B.18 is the flat-plate set.
- **Unprinted blocks:** blocks that are not printed (a/c 0.03125 at t/Ri 0.2 and 1/3; a/c 0.0625 at t/Ri 1/3) are refused, not extrapolated.

## 3. Decisions recorded

- **EDR-B14:** the transcription and interpolation.
- **EDR-C36:** the KSTC fit range. No λ range is printed, so a per-row project limit applies: λ ≤ 3.75–5.03, set where any fit stops increasing.
- **EDR-C37:** Ms = 1/(1 − α) for the 360° crack (Eq. 9C.65, as in the referenced 9C.5.4.1).
- **EDR-C38:** sphere Mt from Eq. 9C.15, limited to λ ≤ 40 (pole at 46.9).
- **EDR-C39:** Eqs. 9C.109/9C.110 for all pressure forms.

## Checks (implementation verification)

- **No published worked example.** PTB-14 has no Level 2 sphere example, so the checks are independent derivations.
- **Python:** `tests/test_sphere.py`, 8 tests.
  - **Transcription:** counts, printed spot values and the cylinder and flat-plate identities.
  - **Dataset integrity:** the SHA-256 pins.
  - **Lamé check:** the pressure equations (9B.208/9B.209/9B.211/9B.212) against the polynomial forms with a least-squares fit of the exact thick-sphere Lamé hoop stress. They agree within 2·10⁻⁵ for inside and outside, 360° and semi-elliptical, at t/Ri 0.01 to 0.2. This confirms the printed signs and prefactors (inside 1.5G0 − 1.5G1(a/Ri) + 3G2… with pRo³; outside all positive with pRi³).
  - **Hand calculations:** RSTC with Mt (9C.15), and the linear t/Ri interpolation of Gp; RSSCCE (9C.85 with g, Ms, λa) and RSSCCL (9C.64).
  - **Other:** US/SI equivalence; the domain refusals (unprinted blocks, t/Ri > 1/3, a/t > 0.8, KSTC λ limit, inconsistent loading); and the API (figure ids and FAD).
- **Browser:** `tests/browser/sphere.spec.cjs` runs KSSCCE1, KSSCCL1 and KSTC with Figures 9B.23/9B.22/9B.21, checks the λ refusal message and the SI switch (same Kr), and the 390 px layout.
- **Full counts and freeze:** see `docs/evidence/sphere-0450.json`.

## Known limits

- **Not in the engine yet:** spheres are a stateless tool. They are not yet part of saved assessments, reports or studies.
- **Not implemented:**
  - KSSCCL3/KSSCCE3 (weight function);
  - embedded cracks (KSECCL/KSECCE);
  - long cracks with a/c < 0.03125 (9B.6.5.2(e));
  - meridional cracks, which have no 9B.6 solution;
  - the sphere joints of Annex 9D (9D.7/9D.8).
- **Branch:** only the tensile interaction branch is implemented.
