# Annex 9D.10 corner-joint and branch-connection residual profiles — application 0.62.0

Application **0.62.0**; coverage inventory **1.48.0**. Engine 0.31.0, applicability register 0.20.0, flaw figures 2.9.0 and the saved-record formats are unchanged (the profiles flow through the existing Annex 9D option and quartic pipeline).

**Owner request (2026-10-17):** "finish the gap first" — the last Annex 9D gap item named in the plan.

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. Scope

The **Annex 9D** residual-stress option in saved assessments gains two weld types (source PDF 827–830, read from rendered pages):

| Weld | Perpendicular to the seam | Parallel to the seam |
|---|---|---|
| **Nozzle corner joint (9D.10)** — set-in (A), set-on (B) or reinforcing-pad fillet (C) | Eq. 9D.28: σʳ = σʳys[1 − 16ξ² + 32ξ³ − 16ξ⁴] — symmetric, yield at both surfaces, zero at mid-wall | Eq. 9D.36: uniform σʳys |
| **Piping branch connection (9D.10.4)** | Ferritic Eq. 9D.45 (quartic, printed from the outside surface, re-expressed from the inside); austenitic Eq. 9D.46 (uniform) | Ferritic Eq. 9D.47; austenitic Eq. 9D.48 |

**Attenuation** with the distance y past the printed reference: shell perpendicular 1.0ts → Ls·ts with Ls from rs/ts (Eqs. 9D.29–9D.33); set-in nozzle neck 1.0ts → 1.5ts (9D.34/9D.35); set-on nozzle neck 1.0tn → 6.0tn (9D.41/9D.42); pad fillet 1.0w → 2.0w (9D.43/9D.44); parallel 1.0ts → 1.5ts everywhere (9D.37–9D.40). PWHT uses the 9D.3/9D.4 uniform factors by direction.

**Exactness:** every distribution is a quartic or uniform, so the existing σ(x) = Σσᵢ(x/t)ⁱ pipeline carries it with **no fitting error** (unlike the 9D.12 repair fits). The reference-surface flip and unit conversion reuse the existing machinery; the two new length fields (ts, rs) convert with the unit switch.

**Project readings (EDR-C79):** the 9D.28 datum is the typical inside surface unless the reference side is flipped; the branch attenuation "as appropriate" defaults to the set-in spans; a pad flaw carries one selected contribution with the printed sum requirement as a note; the 9D.11 thick-shell pad alternative is not applied; the template flaw-orientation mapping is the engineer's applicability statement.

## 2. Verification anchors

- Eq. 9D.28 values asserted at ξ = 0, ¼, ½, ¾, 1 (1, 0.4375, 0, 0.4375, 1)·σʳys; symmetry exact.
- Branch frames: the re-expressed inside-frame polynomial reproduces the printed outside-surface values exactly (f(1) = 0.97σʳys, f(0) = 0.57σʳys for 9D.45).
- All five attenuation span families checked against hand values, including Ls at rs/ts = 4, 50 and 200 (6.0, 3.867, 1.5).
- Engine K-residual identical (1e-12) to the equivalent polynomial profile; saved report lists the 9D.10 record.

## Checks (implementation verification)

- **Python:** `tests/test_residual_9d.py` gains a CornerJointTests class (5 tests: shapes, frames, attenuations, refusals/PWHT, engine + report); 562 total.
- **Browser:** `tests/browser/residual-9d.spec.cjs` gains the corner-joint scenario (Eq. 9D.28 coefficients, Ls attenuation, the branch connection, the editor fields).
- **Full counts and freeze:** see `docs/evidence/corner-0620.json`.

## Known limits

- One contribution at a time under a reinforcing pad (the code requires the sum of corner + pad contributions — noted in the record).
- The 9D.11 tee-joint alternative for pads on shells thicker than 25.4 mm is not applied.
- Flaw-orientation mapping to the assessment template is the engineer's; pressure-test reductions (9D.4.2) are not applied; independent review remains.
