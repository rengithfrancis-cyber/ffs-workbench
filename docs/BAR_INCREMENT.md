# Round bars and bolts — application 0.53.0

Application **0.53.0**; bar crack calculator **1.0.0** (`backend/ffs/bar.py`); flaw figures **2.5.0**; coverage inventory **1.39.0**. Engine 0.28.0, applicability register 0.17.0 and the saved-record formats are unchanged.

**Owner request (2026-10-17):** "go ahead", continuing item 5 of [the gap analysis](PART9_GAP_ANALYSIS.md).

**Why this family next:**
- Round bars and bolts (9B.11 / 9C.11) are a self-contained set of four closed-form solutions.
- Ring-stiffened cylinders need Table 9B.21.
- Fillet welds (KFWSCE1) need further tables.
- Sleeve-reinforced cylinders and holes only point to existing solutions.

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. Scope

There is a new tool tab, **Bar / bolt crack**, which calls `POST /api/bar-crack`.

| Crack | K | ζ and limit | Reference stress | Figure |
|---|---|---|---|---|
| Round bar, 360° (KBSCL) | Eqs. 9B.228–9B.231 | ζ = 1 − a/Ro < 1 | RBSCL, Eqs. 9C.116–9C.118 | 9B.30 |
| Round bar, straight front (KBSCS) | Eqs. 9B.234–9B.237 | 0.0625 ≤ a/2Ro ≤ 0.625 | RBSCS, Eqs. 9C.121–9C.123 | 9B.31 |
| Round bar, semi-circular (KBSCC) | Eqs. 9B.240–9B.245 | a/2Ro ≤ 0.6 | RBSCC = 9C.11.2 for an equivalent straight front | 9B.31 |
| UNF bolt at the thread root (KBSC) | Eqs. 9B.246–9B.249 | 0.004 ≤ a/2Rth ≤ 0.5 | RBSC = 9C.11.2 with Rth | 9B.32 |

**Inputs:**
- Loading: σm and σb directly, or the axial force F and bending moment M through σm = F/πR² and σb = 4M/πR³.
- A uniform residual stress, optional.
- The crack-tip condition.
- US and SI units; forces in lbf or N, moments in lbf·in or N·mm.

**Output:** one point, the deepest point; for the 360° crack, the most highly stressed point. The FAD and the figure are drawn with the entered dimensions.

**Disposition:** stays **not evaluated**.

## 2. Decisions recorded

- **EDR-C58: the bolt radius.**
  - 9B.11.4.2(e) cites Eqs. 9B.237/9B.238 for the stresses, but 9B.237 is the definition of ζ. The intended equations are 9B.238/9B.239.
  - Figure 9B.32 labels the radius Ro, while Eq. 9B.249 and 9C.11.4.1 use Rth.
  - The workbench uses the thread-root radius Rth throughout for a bolt.
- **EDR-C59: one point; residual stress.**
  - A residual stress is uniform and enters through Mm.
  - There is no crack-face pressure term.
  - Compressive stresses are refused.
- **EDR-C60: limits and checks,** as printed.

## Checks (implementation verification)

- **No published worked example.** The checks are hand calculations and limits against known solutions.
- **Python:** `tests/test_bar.py`, 6 tests.
  - **By hand:** Mm and Mb of all four solutions and K.
  - **Small-crack limits:**
    - KBSCL tends to the edge crack (Mm 1.1215, Mb 1.1243).
    - KBSCC tends to 0.657, the semi-circular plate value.
    - KBSC without the thread term (9B.11.4.2(d)) agrees with KBSCC within 1 %.
  - **Reference-stress limits:** Pm in tension; 3πPbg/16, the fully plastic solid section, in bending (RBSCS within ω(0) = 1.0002).
  - **RBSCL and RBSCS by hand.**
  - **F and M with Rth.**
  - **All four limits** and compressive refusals.
  - **US/SI equivalence,** including force and moment.
  - **API:** the figures, FAD and disposition.
- **Browser:** `tests/browser/bar.spec.cjs` checks:
  - KBSCS with Figure 9B.31, then KBSCC and KBSCL (Figure 9B.30);
  - the bolt with F and M (Figure 9B.32) and its limit refusal;
  - the SI switch (same Kr) and the 390 px layout.
- **Full counts and freeze:** see `docs/evidence/bar-0530.json`.

## Known limits

- **Not in the engine yet:** bar and bolt cracks are a stateless tool. They are not yet part of saved assessments, reports or studies.
- **Bolts:** the thread effect on bending is not included (source).
- **No published worked example.**
- **Branch:** tensile branch only.
