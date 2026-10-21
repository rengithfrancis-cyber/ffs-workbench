# Cylinders II-a: circumferential cracks and the heavy-wall circumferential tables — application 0.98.8

Application **0.98.8**, engine 0.44.0, circumferential calculator **1.1.0**, coverage inventory **1.87.0**. Sixth increment of the
[Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md) (cylinders II was split into II-a and II-b on 20 October 2026; later
increments shift by one). Implementation verification by the implementing author; independent review and engineering qualification
remain open. Every result keeps `not_evaluated`.

## What changed

- **Tables 9C.3 and 9C.4 (9C.14, heavy-wall circumferential cracks)** transcribed from the text layer of PDF 811–816 (20 and 140
  rows; the 117 "NA" entries of Table 9C.4 kept as missing, with no interpolation across them) and used for **pressure loading**:
  the 360° pressure form (KCSCCL1/RCSCCL1) for Ri/t ≤ 1 and the semi-elliptical pressure form (KCSCCE1/RCSCCE1) for Ri/t < 1 now
  compute σref = F_ref·p (Eq. 9C.124) instead of refusing. An axial force, a net-section moment or a polynomial stress at those
  ratios is still refused, with the reason (EDR-C117).
- **1 < Ri/t < 2 under pressure (360° crack):** σref interpolated between the Table 9C.3 value at t/Ri = 1 and Eq. 9C.67 at
  Ri/t = 2, as the 9C.5.7.1 bullet directs (EDR-C117). The RCSCCL1 refusal for Ri/t < 2 is removed.
- **KCSCCE1/KCSCCE2 long cracks, 9B.5.14.2(e):** for a/c < 0.03125 the G0/G1 coefficients blend linearly in a/c between the
  long-flaw values G^L·(2φ/π)^6 (Eqs. 9B.191/9B.192 with Table 9B.11) and the Table 9B.14/9B.15 values at a/c = 0.03125; the
  blend is continuous at 0.03125 and tends to the 360° solution at the deepest point (EDR-C116). A net-section moment is refused in
  that range (no G5/G6 long-flaw values).
- **Printed limits with every circumferential result** (9B.5.7.2, 9B.5.14.2, 9C.5.7.2, 9C.5.8 bullets, 9C.5.13.2, 9C.5.14.2).
- **Inventory 1.87.0:** the 9B.5.7–9B.5.9, 9B.5.13–9B.5.15, 9C.5.7–9C.5.9, 9C.5.13–9C.5.15 and 9C.14.2 clauses, Eqs. 9B.179–9B.186,
  9B.194–9B.202, 9C.67–9C.84, 9C.87–9C.98 and 9C.101–9C.106, Tables 9C.3/9C.4 and Figures 9B.14/9B.16 covered with modes and
  named tests. 9C.14 and 9C.14.1 stay partial until 0.98.9 completes the outside semi-elliptical axial route in the engine.

## Verification

Manifest `docs/evidence/cylinders2a-0988.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the
full browser suite (circumferential spec extended). Inventory regenerated with its hash; gap analysis regenerated.

## Next

0.98.9: cylinders II-b — the longitudinal semi-elliptical solutions in the engine (outside pressure, long-crack interpolation,
Table 9C.2 outside cracks), the embedded cylinder routes and Figures 9B.17–9B.20.

**Superseded in part (0.99.2, Codex R-09, EDR-C130):** the 1 < Ri/t < 2 upper endpoint described above (Eq. 9C.67 with U at Ri/t = 2 and the entered geometry) was wrong; it is now the complete reference stress of a cylinder with Ri = 2t. See [REVIEW_FIXES_0992_INCREMENT.md](REVIEW_FIXES_0992_INCREMENT.md).
