# Independent review request — 0.99.33 to 0.99.40

Requested 24 October 2026. Claude implemented these increments as the single implementation owner; every verification listed is
implementation verification by the author. Please review against the immutable commits below and report findings as R-50 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.33 | `08229c5` | Official 2023 errata (record 23-879), plan P0 | [ERRATA_09933_INCREMENT.md](ERRATA_09933_INCREMENT.md) | `docs/evidence/errata-09933.json` |
| 0.99.34 | `17aa9ed` | Literal Level 2 eligibility (9.4.3.1), plan P1 — owner policy | [LEVEL2_POLICY_09934_INCREMENT.md](LEVEL2_POLICY_09934_INCREMENT.md) | `level2policy-09934.json` |
| 0.99.35 | `7f4c433` | Adopted 9B.14.4 interior crack-front kernel, plan P2 — owner adoption | [CRACK_FRONT_KERNEL_09935_INCREMENT.md](CRACK_FRONT_KERNEL_09935_INCREMENT.md) | `kernel-09935.json`, `crack-front-derivation-20261024.*`, `crack-front-stable-form-20261024.py` |
| 0.99.36 | `fbc9008` | Whole crack-front FAD (longitudinal cylinder), plan P3–P5 | [CRACK_FRONT_FAD_09936_INCREMENT.md](CRACK_FRONT_FAD_09936_INCREMENT.md) | `crackfront-09936.json` |
| 0.99.37 | `e20bc66` | UI U1/U2: units, library E, load cases, component check | [UI_U1_U2_09937_INCREMENT.md](UI_U1_U2_09937_INCREMENT.md) | `ui-u1u2-09937.json` |
| 0.99.38 | `d80ba95` | UI U3: capability contract | [UI_U3_09938_INCREMENT.md](UI_U3_09938_INCREMENT.md) | `ui-u3-09938.json` |
| 0.99.39 | `e9e050e` | UI U4/U5: transitions and controls | [UI_U4_U5_09939_INCREMENT.md](UI_U4_U5_09939_INCREMENT.md) | `ui-u4u5-09939.json` |
| 0.99.40 | `d65bd9e` | UI U6: production navigation | [UI_U6_09940_INCREMENT.md](UI_U6_09940_INCREMENT.md) | `ui-u6-09940.json` |

Points that most need an independent eye:

1. **Owner decisions (EDR-H72–H75):** the 9B.14.4 adoption (M2 = (3 − M1)/3, 910 in Eq. 9B.288) and its derivation; the literal 9.4.3.1 policy;
   the interior constraint, FAD length and search tolerance of the whole-front FAD; the interior/endpoint mismatch of the source forms.
2. **Errata application:** the applied items 7, 8, 16, 17, 19 against the rendered errata pages and their downstream effects.
3. **UI closure:** each row of [UI_REMEDIATION_STATUS.md](UI_REMEDIATION_STATUS.md) against the original reproductions in
   `docs/evidence/ui-audit-09931-20261024/` — in particular the perturbation-based load-case check (UI-003), the nozzle/tee mapping to the
   arbitrary-stress route (UI-011), the residual-choice derivation from the server guard (UI-014) and the template route validation (UI-007).
4. **Remaining scope** stated in the 0.99.36 note: saved assessments keep a/c ≤ 1; other semi-elliptical routes keep their endpoints.

No AWS resource, model, tag or release was created or changed.
