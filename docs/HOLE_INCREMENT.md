# Cracks at holes in plates — application 0.60.0

Application **0.60.0**; hole crack calculator **1.0.0** (`backend/ffs/hole.py`); flaw figures **2.8.0**; coverage inventory **1.46.0**. Engine 0.31.0, applicability register 0.20.0 and the saved-record formats are unchanged.

**Owner request (2026-10-17):** "finish the gap first" — plates with holes (9B.4/9C.4) is the last named-solution family with no coverage.

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. Scope

A new tool tab, **Plate with hole**, calls `POST /api/hole-crack` and implements all four 9B.4 solutions with their paired 9C.4 reference stresses and Figures 9B.7–9B.10:

| Configuration | K solution | Reference stress |
|---|---|---|
| Through-wall single edge crack | KPHTC1 (Eqs. 9B.97–9B.102) | RPHTC1 → Eq. 9C.27, α by 9C.41 |
| Through-wall double edge crack | KPHTC2 (Eqs. 9B.103–9B.108) | RPHTC2 → Eq. 9C.27, α by 9C.42 |
| Surface crack in the hole bore | KPHSC1 (Eqs. 9B.109–9B.120, membrane only) | RPHSC1 → Eqs. 9C.43–9C.45 (needs c < t) |
| Corner crack | KPHSC2 (Eqs. 9B.121–9B.156, membrane + bending) | RPHSC2 → Eq. 9C.27, α by 9C.46 |

**Conventions (EDR-C74):** c is measured from the hole edge (through-wall) or is the surface half-length; the through-wall bending term uses √(π(R_h + c)) as printed; the biaxiality ratio B of Figures 9B.7(b)/9B.8(b) is user-entered (F2 < 0 in the printed fits, so B > 0 relieves the bore concentration); σm/σb are the engineer's strength-of-materials values for the uncracked plate. The through-wall fits are infinite-plate solutions (a half-width entry is refused); the surface/corner solutions take the two-symmetric-crack baseline with the Eq. 9B.120 single-crack factor.

**Misprints read (EDR-C75):** the surface/corner finite-width pointer "Eq. 9B.116" is implemented as **9B.117** (the sec·sec fw) and the single-crack pointer "Eq. 9B.119" as **9B.120**.

**Limits (EDR-C76):** 0 < a/t < 1 (corner bending a/t ≤ 0.8), 0.2 ≤ a/c ≤ 2, 0.5 ≤ R_h/t ≤ 2, (R_h + c)/W < 0.5 when W is entered; uniform residual/secondary stress through the membrane factor; tensile branch only. **Disposition stays not evaluated.** Not in the saved-assessment engine (the through-wall kinds use no depth, which does not fit the template input contract; recorded as a known limit).

## 2. Verification anchors (no published worked example)

- **Bore concentration:** F1(ζ→0) = 3.3583 (tc1) / 3.3633 (tc2) = **1.12·Kt≈3**; at B = 1, F1 + F2 = 2.2397 ≈ **1.12·2** (equibiaxial Kt = 2).
- **Remote asymptotes:** tc1 Mm(ζ→∞) → √½ (the hole becomes half the crack), tc2 → ≈1 (fit asymptotes 0.7154/1.0437, documented).
- **Newman–Raju pedigree:** the KPHSC2 a/c ≤ 1 constants M1–M3 equal the KPSCE1 Newman–Raju constants exactly.
- **g2 physics:** ≈ 2.8–3 for a short bore crack, → 1 remote; the Eq. 9B.120 one-crack factor < 1 with the exact closed form asserted.
- **Hand-assembled K and σref** for every kind; US/SI parity to 1e-9 in Kr and Lr.

## Checks (implementation verification)

- **Python:** `tests/test_hole.py`, 7 tests (the anchors above, hand equations, all refusals, US/SI, the API with the four figures).
- **Browser:** `tests/browser/hole.spec.cjs` — the four solutions with their figures, the per-kind field visibility (biaxiality vs depth, the hidden bending field for KPHSC1), the stale-result withdrawal, the Rh/t refusal, the SI switch and the 390 px layout.
- **Full counts and freeze:** see `docs/evidence/hole-0600.json`.

## Known limits

- Not in the saved-assessment engine; no remaining-life growth.
- The through-wall fits carry their printed asymptote error far outside the hole-dominated range (documented in the tests).
- No published worked example; tensile branch only.
