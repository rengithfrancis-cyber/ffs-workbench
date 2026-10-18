# Embedded cracks — application 0.49.0

Application **0.49.0**; embedded crack calculator **1.0.0** (`backend/ffs/embedded.py`); flaw figures **2.3.0**; coverage inventory **1.35.0**. Engine 0.26.0 and the saved-record formats are unchanged.

**Owner request (2026-10-17):** "go ahead with embedded cracks", item 4 of [the gap analysis](PART9_GAP_ANALYSIS.md).

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. Scope

There is a new tool tab, **Embedded crack**, which calls `POST /api/embedded-crack`. One calculator covers the plate solutions, and through them the cylinder and sphere identifiers that the code refers to them: 9B.5.16–9B.5.19 and 9B.6.8/9B.6.9, with fw = 1 for Ri/t ≥ 5.

| Crack | Plate | Cylinder | Sphere | K | Reference stress |
|---|---|---|---|---|---|
| Infinite length | KPECL | KCECLL / KCECCL | KSECCL | Eq. 9B.71, Table 9B.4, points A and B | Eq. 9C.35, α = 2a/t |
| Elliptical, membrane and bending | KPECE1 | — | — | Eqs. 9B.72–9B.89 at A, B and C | Eq. 9C.35, α from Eqs. 9C.39/9C.40 |
| Elliptical, polynomial | KPECE2 | KCECLE / KCECCE | KSECCE | Eq. 9B.90, Table 9B.5 at A, B and C | Eq. 9C.35 |

**Geometry (Figures 9B.3–9B.6):**
- 2a is the crack height and d1 the depth of its centre from the reference surface (x = 0); d2 = t − d1.
- Point A is the tip nearer x = 0, point B the tip nearer x = t, and point C the end of the crack length.
- σb is positive in tension at x = t.

**Reversed field:** for d1/t > 0.5, G is taken at 1 − d1/t with the stress field reversed, as 9B.3.7.2(d) and 9B.3.9.2(e) require; A and B keep their physical sides.

**Output:** the FAD for every point, and Figure 9B.3(a) or 9B.3(b) drawn with the entered dimensions. US and SI units.

**Disposition:** stays **not evaluated**.

## 2. A source inconsistency found (EDR-A19)

The printed KPECE1 bending factor, Eq. 9B.86, carries a leading minus sign. That makes positive σb (tension at x = t, by Eq. 9B.73 and Figure 9B.6) **lower** K at the tip nearer x = t.

KPECE2 (Table 9B.5) under the same linear stress gives the physically expected opposite sign:
- **With the printed sign:** the two solutions differ by up to 99 %.
- **With the sign reversed:** they agree within 15 % over the whole table grid, typically a few percent.

The implementation uses the consistent sign. A reviewer should confirm this against errata or the source reference.

## 3. Other decisions recorded

- **EDR-B16:** transcription of Tables 9B.4/9B.5; 7 column cross-checks; Table 9B.4 is exactly symmetric at d1/t = 0.5.
- **EDR-C48:** cylinders and spheres via the plate solution, with Ri/t ≥ 5 and the Figure 9B.3 convention.
- **EDR-C49:** the points, the reversed field, the Taylor-expansion reading of the stress terms, and residual stress for KPECE1 through Table 9B.5.
- **EDR-C50:** the 9C.35 ligament to the nearer surface (conservative compared with the printed d1 − a for d1/t > 0.5), and the Pb sign.
- **EDR-C51:** the limits.

## Checks (implementation verification)

- **No published worked example.** The checks are symmetry and independent cross-checks.
- **Python:** `tests/test_embedded.py`, 7 tests.
  - **Datasets:** SHA-256 pins; counts and printed spot values (including 5.857E-05); Table 9B.4 A/B mirror symmetry at d1/t = 0.5; Table 9B.5 symmetry within 6 %.
  - **Mirror symmetry:** a crack at d1/t = 0.7 under σ(x) equals the crack at d1/t = 0.3 under the reversed field, with A and B swapped, exactly, for both shapes.
  - **KPECE1 vs KPECE2:** agreement within 15 % over the grid. Positive σb raises K at B in both solutions.
  - **Eq. 9C.35 by hand:** with the nearer-surface ligament and α from Eqs. 9C.37/9C.39/9C.40.
  - **Shell identifiers:** the six identifiers and their paired R-solutions; Ri/t refusal.
  - **Refusals:** d1/t; crack inside the wall; KPECE1 ligament; KPECE2 a/c.
  - **Other:** US/SI equivalence and the API (figures and FAD).
- **Browser:** `tests/browser/embedded.spec.cjs` runs KPECE1 (A/B/C, Figure 9B.3(a)), KPECE2, a cylinder (KCECCE) and the infinite length (KCECCL, Figure 9B.3(b)). It also checks the Ri/t refusal message, the SI switch (same Kr) and the 390 px layout.
- **Updated test:** a browser test that used a newly implemented solution as its "not implemented" example now uses RPHTC1.
- **Full counts and freeze:** see `docs/evidence/embedded-0490.json`.

## Known limits

- **Not in the engine yet:** embedded cracks are a stateless tool. They are not yet part of saved assessments, reports or studies.
- **No published worked example.**
- **Not implemented:** the weight-function forms and embedded cracks in other components.
- **Branch:** only the tensile interaction branch is implemented (all K ≥ 0).
