# Cracks in flat plates — application 0.47.0

Application **0.47.0**; plate crack calculator **1.0.0** (`backend/ffs/plate.py`); flaw figures **2.2.0**; coverage inventory **1.33.0**. Engine 0.25.0 and the saved-record formats are unchanged.

**Owner request (2026-10-17):** "go ahead with flat plates", the next item of [the gap analysis](PART9_GAP_ANALYSIS.md).

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. Scope

There is a new tool tab, **Plate crack**, which calls `POST /api/plate-crack`.

| Crack | K solution (9B.3) | Reference stress (9C.3) | Data |
|---|---|---|---|
| Through-wall, length 2c | KPTC: Eqs. 9B.8–9B.11 (Mb fit, fw = √sec(πc/2W)) | RPTC: Eqs. 9C.27/9C.28, α = c/W | Closed form |
| Surface, infinite length | KPSCL1: Eqs. 9B.12/9B.13 | RPSCL1: Eq. 9C.31, α = a/t | Table 9B.2 equation form |
| Surface, semi-elliptical, membrane and bending | KPSCE1: Newman–Raju, Eqs. 9B.14–9B.40, at the deepest and surface points | RPSCE1: Eqs. 9C.30–9C.34 | Closed form |
| Surface, semi-elliptical, polynomial | KPSCE2: Eq. 9B.43; G0/G1 from Table 9B.12 at t/Ri = 0 (9B.3.5.2(h)), G2–G4 from 9B.14.3, × fw | RPSCE2 → 9C.3.4 | Table 9B.12 |

**Inputs:**
- The plate half-width W, measured from the crack centre line (Figures 9B.1/9B.2). A blank W is an infinite plate.
- Crack-face pressure, added to the membrane stress in K.
- An optional residual polynomial. For KPSCE1 its K uses the polynomial solution.

**Restraint (RPSCE):** pin-jointed (Eq. 9C.31, the **default**, as 9C.3.4.2(e) advises when the restraint is uncertain), bending restraint (Eq. 9C.30 with g), or normal bending restraint (g = 1).

**Output:** the FAD per point with automatic Table 9.3 ξ, and Figure 9B.1, 9B.2(a) or 9B.2(b) drawn with the entered dimensions. US and SI units.

**Disposition:** stays **not evaluated**.

## 2. Decisions recorded

- **EDR-B15:** Table 9B.2 transcription; the equation form is within 0.44 % of the tabulated values.
- **EDR-C42:** KPSCE2 via Table 9B.12 at t/Ri = 0 with fw; a/c ≤ 1.0.
- **EDR-C43:** a/t ≤ 0.8 for every surface crack, and the residual term.
- **EDR-C44:** W as the half-width, the infinite plate, Eq. 9B.19 rather than the optional Eqs. 9B.41/9B.42, and crack-face pressure in K only.
- **EDR-C45:** the restraint options and the pin-jointed default; RPSCL1 by Eq. 9C.31.

## Checks (implementation verification)

- **No published worked example.** PTB-14 has no plate Level 2 example, so the checks are classical limits, independent cross-checks and hand calculations.
- **Python:** `tests/test_plate.py`, 7 tests.
  - **KPTC limits:** in an infinite plate under membrane stress, K = σ√(πc) exactly (Griffith), and RPTC gives σref = Pm.
  - **KPTC with width and bending:** a hand calculation with W, Mb, fw and RPTC with α = c/W.
  - **KPSCL1:** the Table 9B.2 equation form against the tabulated values (≤ 0.5 %); the edge-crack limit G0 → 1.12; RPSCL1 by hand.
  - **KPSCE1 vs KPSCE2:** Newman–Raju Mm at a/c = 1, a/t → 0 equals 1.04. Newman–Raju agrees with Table 9B.12 at t/Ri = 0 within 11 %, two independent solutions. KPSCE1 and KPSCE2 under uniform membrane stress agree within 3 % at a/c = 0.25.
  - **RPSCE:** pin-jointed ≥ normal ≥ bending restraint; g by hand; the switch to Eq. 9C.34 for W < c + t; a/2c capped at 0.5 for a > c.
  - **Other:** US/SI equivalence; refusals (a/t, KPSCE2 a/c, inconsistent forms, c/W); and the API (figures and FAD).
- **Browser:** `tests/browser/plate.spec.cjs` runs KPSCE1 (Figure 9B.2(a), pin-jointed then bending restraint), KPSCE2, KPSCL1 (Figure 9B.2(b)) and KPTC (Figure 9B.1). It also checks the c/W refusal message, the SI switch (same Kr) and the 390 px layout.
- **Full counts and freeze:** see `docs/evidence/plate-0470.json`.

## Known limits

- **Not in the engine yet:** plates are a stateless tool. They are not yet part of saved assessments, reports or studies.
- **Not implemented:**
  - embedded cracks (KPECL, KPECE1/2);
  - the weight-function forms (KPSCL2, KPSCE3);
  - the Table 9B.3 fits;
  - the 9B.41/9B.42 width corrections;
  - the shell modifications of 9B.3.4.2(d).
- **Branch:** only the tensile interaction branch is implemented.
