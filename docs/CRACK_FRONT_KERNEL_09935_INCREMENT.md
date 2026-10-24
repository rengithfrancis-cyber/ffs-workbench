# Interior crack-front kernel (9B.14.4) — application 0.99.35

Application **0.99.35**, engine 0.62.0 (unchanged), weight-function calculator **1.5.0**, schema 14, coverage inventory **2.0.31**.
Package P2 of [the partial-completion plan](CLAUDE_PARTIAL_COMPLETION_PLAN.md). Register row EDR-H74. Closes 21 partial entries
(`clause:9B.14.4`, `equation:9B.281`–`9B.300`); the four longitudinal cylinder entries (KCSCLE1/2, RCSCLE1/2) remain for P3/P4.
Implementation verification by the implementing author, not independent review.

## Basis

The owner decided on 24 October 2026 (EDR-H72) to adopt two corrections to the printed 9B.14.4 forms (PDF 568 / printed 9B-44) as an
**engineering adoption, not an issued correction**: Eq. 9B.291 as M2 = (3 − M1)/3 (printed (M1 − 3)/3) and 910 for the ηz coefficient of
Eq. 9B.288 (printed 909). The official 2023 errata does not address either.

Independent evidence, obtained without the application's code or Codex's probe:

| Check | Result |
|---|---|
| Symbolic derivation (`docs/evidence/crack-front-derivation-20261024.*`): solve the G0/G1 moment conditions of the weight functions 9B.298/9B.299 for M1, M3 | With M2 = (3 − M1)/3 the solution **is** the printed 9B.290/9B.292 (difference ~1e-170 at 40 digits); with the printed M2 it differs by O(1). The printed M1/M3 were derived with the reversed M2 |
| Exact moments with the printed M1/M3 and the reversed M2 | G2, G3 equal the printed 9B.283/9B.286; G4 equals 9B.289 only with 910 |
| Finiteness at the deepest point | Each M3 bracket must vanish at z = 1 for G to stay finite as φ → π/2. G22 and G32 do; G42 does only with 910 (819 + 910 + 1040 + 1248 + 1664 − 5681 = 0). With 909, G4 ≈ 2·10⁷ at z = 1 − 10⁻¹² |
| PTB-14:2023 Example 9.7 at 45° (printed 9-39/9-40) | M1 −0.3327, M3 −0.7720, G2 0.3094, G3 0.1993, G4 0.1339 reproduced to the printed digits (the rounding cannot separate 909 from 910) |

## Implementation

- `crack_front_coefficients(..., form='adopted' | 'as_printed')`: the adopted M2 by default; the printed form stays available.
- `g2_g4_at_phi`: the adopted G2–G4 in an algebraically equivalent arrangement. M3·η = n/(z − 1) and each M3 bracket equals (z − 1) times a
  polynomial, so the factor cancels exactly; the printed arrangement loses all precision near φ = π/2 in double precision. Agreement with
  60-digit arithmetic: 4·10⁻¹⁶ from 0.0001° to 89.9999° (`docs/evidence/crack-front-stable-form-20261024.py`).
- The weight-function tool's crack-front block is `evaluated` with `kernel_form: adopted`, its identity ratios are 1, and the 2021 printed
  evaluation is reported beside it (`as_printed`). This tool's FAD keeps the two endpoints; the assessment routes evaluate the whole
  front in the next increment. Saved tool runs from earlier versions render unchanged.

**Recorded property.** With the same G0/G1, the interior forms do not converge to the 9B.14.3 endpoint values (for G0 = 1.0921, G1 = 0.5202,
Q = 1.5189: G2 → 0.3237 as φ → 90° against 0.3699 at the deepest point, → 0.2427 as φ → 0° against 0.3085 at the surface). The two
sets assume different weight-function shapes and share only G0/G1. The endpoints keep the dedicated 9B.14.3 forms; a full-front search
takes the governing value over both.

## Tests

`tests/test_crack_front_kernel_09935.py` (exact moments by independent polynomial integration for five coefficient sets at eleven angles;
60-digit values near both ends; 909 divergence; printed-M2 failure; PTB-14 Example 9.7; endpoint refusal) and the updated
`CrackFrontTests` and weight-function browser spec.

## Not done

PE confirmation of the adoption; a committee answer would supersede it. The endpoint/interior difference is a property of the source
forms, recorded for review.
