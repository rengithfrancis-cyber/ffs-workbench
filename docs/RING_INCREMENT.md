# Ring-stiffened cylinders — application 0.55.0

Application **0.55.0**; ring crack calculator **1.0.0** (`backend/ffs/ring.py`); flaw figures **2.6.0**; coverage inventory **1.41.0**. Engine 0.29.1, applicability register 0.18.0 and the saved-record formats are unchanged.

**Owner request (2026-10-17):** "go ahead", continuing item 5 of [the gap analysis](PART9_GAP_ANALYSIS.md) after the 0.54.1 review fixes.

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. Scope

There is a new tool tab, **Ring-stiffened crack**, which calls `POST /api/ring-crack`. It covers a 360° circumferential surface crack at the toe of a fillet weld of an **internal ring** under **internal pressure** (Figure 9B.28(a)).

| Crack | K | Reference stress |
|---|---|---|
| At one toe (KRCSCCL1) | K = pMp<sup>1c</sup>(πa)<sup>1/2</sup>, Eq. 9B.226 | RRCSCCL1 |
| At both toes (KRCSCCL2) | K = pMp<sup>2c</sup>(πa)<sup>1/2</sup>, Eq. 9B.227 | RRCSCCL2 |

**Mp:** from **Table 9B.21**. It is a new dataset, `backend/ffs/data/table_9b_21_2021.json`, pinned by SHA-256 and trilinear in Ri/t, Ar/t² and a/t. The fillet-weld effect is included (9B.9.1.2(d)).

**Reference stress:** RCSCCL2 (9C.5.8.1, Eqs. 9C.77–9C.84) with:
- Pm = (σs,ID + σs,OD)/2 and Pb = |σs,ID − σs,OD|/2 (Eqs. 9C.114/9C.115), from the axial surface stresses at the ring in the uncracked cylinder;
- σmc = pRi/t.

**Inputs:**
- Ri, t, a, the ring area Ar, p, σs,ID and σs,OD.
- An optional uniform residual stress.
- The crack-tip condition.
- US and SI units; Ar in in² or mm².

**Output:** one point (the 360° front), the FAD and the figure.

**Disposition:** stays **not evaluated**.

## 2. Decisions recorded

- **EDR-B17: transcription of Table 9B.21.**
  - 210 rows from PDF word positions, each page read by rows and again by columns (14 column checks), plus printed spot values.
  - Every node satisfies Mp<sup>2c</sup> ≤ Mp<sup>1c</sup> and 0.73 ≤ Mp·t/Ri ≤ 3.8.
- **EDR-C63: the ring-area parameter.** The printed Ar/t is dimensional (Ar is an area). The workbench uses the dimensionless Ar/t², which equals the printed value when t = 1 in.
- **EDR-C64: reference and residual stress.**
  - The reference stress is built as described in §1.
  - Mp covers internal pressure only, so a residual (or secondary) stress uses G0 of the 360° circumferential crack (Table 9B.11, inside surface). That G0 does not include the fillet-weld geometry effect.
- **EDR-C65: scope and limits.**
  - 0.2 ≤ a/t ≤ 0.8. The table's a/t = 0.1 rows are not used.
  - 1 ≤ Ar/t² ≤ 32.
  - Ri/t is clamped to 10–300, as the note directs, with a note.
  - The external ring under vacuum (9B.9.1.2(f)) is not implemented.

## Checks (implementation verification)

- **No published worked example.** The checks are the transcription, interpolation and hand calculations.
- **Python:** `tests/test_ring.py`, 6 tests.
  - **Dataset:** SHA-256; the 210 nodes; printed values from PDF 741 and 747; Mp<sup>2c</sup> ≤ Mp<sup>1c</sup> and the Mp·t/Ri range at every node.
  - **Interpolation:**
    - A grid node is reproduced exactly.
    - A cell midpoint equals the mean of its 8 corners.
    - Ri/t is clamped below 10 and above 300.
    - The a/t and Ar/t² limits refuse.
  - **K by hand:** for one and two cracks, and the residual K through G0.
  - **Reference stress by hand:** Eq. 9C.77 with Eqs. 9C.114/9C.115 and |σs,ID − σs,OD|.
  - **Refusals:** depth, a/t, Ar, compressive Pm and a negative residual stress; the Ri/t clamp note.
  - **US/SI equivalence,** with Ar converted at 645.16 mm²/in².
  - **API:** Figure 9B.28(a), the FAD, the disposition and a 422 refusal.
- **Browser:** `tests/browser/ring.spec.cjs` checks:
  - one crack, then two (a smaller Mp);
  - the stale-result notice on editing, and the a/t refusal;
  - the SI switch (same Kr) and the 390 px layout.
- **Full counts and freeze:** see `docs/evidence/ring-0550.json`.

## Known limits

- **Not in the engine yet:** ring-stiffened cracks are a stateless tool. They are not yet part of saved assessments, reports or studies.
- **Not implemented:** the external ring under vacuum.
- **Open interpretations:** the Ar/t parameter (EDR-C63) and the residual-stress treatment (EDR-C64) need confirmation against Reference [29].
- **No published worked example.**
- **Branch:** tensile branch only.
