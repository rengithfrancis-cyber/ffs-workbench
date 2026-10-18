# Full inside-pressure Eq. 9B.187

Application **0.15.0**, engine **0.9.0**, applicability register **0.5.0**, study report template **1.0.4**, coverage inventory **1.1.0**. SQLite schema 3 and study/archive envelope versions are unchanged. Codex implements; Claude independently reviews under [AGENTS.md](../AGENTS.md).

## Delivered behavior

For the Example 9.5 / KCSCLE1 inside-pressure template, **Method & coefficients → Pressure stress-intensity method** now offers:

- **Example reproduction · G0 approximation**: the default, retaining the existing numerical behavior and pressure reference-stress choices.
- **Full Eq. 9B.187 · inside pressure**: uses G0 through G4 at base/edge, including the pressure on the crack face exactly once. It requires automatic Table 9B.12 or both manual A0/A1 rows. The published example supplies A0 only and cannot be used for this mode.

Select automatic Table 9.3 or supply current manual ξ. The example's published ξ is unavailable in full mode. Changing the mode invalidates current results, lookup snapshots and applicability bindings. Manually entered ξ still requires the computed Lr/X binding.

Full mode always uses **Pm = pRi/t and Pb = p/2**. `automatic` and `include_bending` resolve to the same pressure reference calculation; `neglect_small_bending` is rejected. The UI removes that incompatible choice while full mode is selected. Returning to the original mode retains its existing automatic simplification at the original geometry.

Working studies retain the pressure mode in each case. Their manual-data dialog requires A1 when that case uses full pressure, independently of the main editor. Drafts, runs, saved studies, JSON exports and comparisons retain the mode. Reports show recorded pressure terms and reference-stress evidence without recalculating. Legacy records missing the new field retain the original mode when copied into an editor; viewing a saved record never upgrades it.

## Source and equations

Source: supplied `API 579-ASME-FFS-1_2021.pdf`, SHA-256 `1935bc585d0e1987a73e60b54d98e26b9c1a53c28dd43de99ff5ce16f8545a66`. Publication status remains unverified. Relevant pages were extracted and rendered locally; the pressure equation and key reference-stress/branch definitions were visually checked.

The implementation evaluates the complete **printed fourth-order expression**, not an exact integration of the full Lamé stress field:

`KI = p Ro² / (Ro² − Ri²) × [2G0 − 2G1(a/Ri) + 3G2(a/Ri)² − 4G3(a/Ri)³ + 5G4(a/Ri)⁴] × √(πa/Q)`.

`Ro = Ri+t`. The denominator is evaluated as `t(2Ri+t)` to avoid thin-wall subtraction cancellation. G0/G1 come from A0/A1 at the two endpoints; G2–G4 use the existing 9B.14.3 endpoint weight-function expressions. The existing Q approximation for a/c ≤ 1 remains in use. Crack-face pressure is already represented in the bracket and must not be added again. The stored primary polynomial is unused in this pressure mode.

| Source | PDF page(s) | Treatment |
|---|---|---|
| 9B.187, 9B.189–190, 9B.5.10.2 | 550 | Full inside expression; endpoint A rows and existing dimensional checks |
| 9B.267–280 / 9B.14.3 | 566–567 | Existing endpoint G2–G4 derivation; independently checked through integrated weight functions |
| 9C.48–49 / 9C.5.1.2(b) | 785 | Pm = pRi/t, Pb = p/2 for inside pressure |
| 9C.85–86 / 9C.5.10 | 790 | Paired reference stress and α = (a/t)/(1+t/c) |
| 9C.32 | 782 | g = 1 − 20(a/2c)^0.75 α³ |
| 9C.8, 9C.18–19 | 776–778 | Recommended cylindrical Mt fit evaluated at λa; rectangular net-section Ms |
| 9C.14 / Table 9C.2 alternative | 799–800 | Identified heavy-wall family, not implemented in this increment |

The selected 9C path uses the net-section correction of 9C.18, with rectangular area based on the full crack length and maximum depth. Local ligament 9C.17, optional equivalent-ellipse 9C.20, general area 9C.21 and other Mt/collapse alternatives are not selected. No claim is made that all 9C branches now execute. Restraint, load classification, component eligibility and the appropriate collapse model remain engineering review requirements.

## Implemented domain and explicit restrictions

**Superseded in 0.17.0:** the t/Ri < 1 boundary below now applies only to the 9C.85 shell branch. For 1 ≤ t/Ri ≤ 3, full mode pairs 9B.187 with Eq. 9C.124 / Table 9C.2; see [the heavy-wall increment](HEAVY_WALL_INCREMENT.md). The text below is the 0.15.0 record.

The new **paired** mode supports inside longitudinal semi-elliptical pressure cracks at base and edge with **0 < a/t ≤ 0.8, 0.03125 ≤ a/c ≤ 1, 0 < t/Ri < 1**. Nonnegative pressure is required. It cannot be applied to a KCSCLE2 or outside-report template.

The t/Ri < 1 restriction is a **conservative project implementation boundary**, not a claim that Table 9B.12 ends at 1 or that 9C.5.10 prints that limit. The supplied standard separately provides 9C.14 / Table 9C.2 for heavy-wall semi-elliptical axial cracks over 1 ≤ t/Ri ≤ 3. That alternative and its relationship to the shell approximation require implementation/review before this new paired mode supports that region. The original reproduction paths retain their previously declared limits and open applicability gates.

Full mode permits supplied polynomial secondary/residual profiles because both A0 and A1 are required. These use the existing polynomial superposition with no crack-face pressure. Negative resulting secondary/residual SIF remains unsupported. The original G0-only mode still rejects nonuniform profiles. Outside geometry, primary polynomials, zero crack-face pressure and coordinate restrictions are unchanged.

All outcomes remain partial, acceptance remains `not_evaluated`, and the governing-source requirement remains open. No full Level 2 eligibility, heavy-wall reference method, outside pressure Eq. 9B.188, general crack-front position, a/c > 1 or long-flaw extension is enabled here.

## Numerical and compatibility evidence

At the original sample inputs with automatic Table 9B.12, full 9B.187 and automatic Table 9.3:

| Quantity | Calculated value |
|---|---:|
| Base primary K, ksi√in | 15.582586110802982 |
| Edge primary K, ksi√in | 5.423961141403401 |
| Pm, ksi | 16.5 |
| Pb, ksi | 0.1375 |
| Reference stress, ksi | 16.98661432325712 |
| Lr | 0.44701616640150316 |
| Base Kr | 0.8891831394769751 |
| Edge Kr | 0.2963815060900135 |

These are new-mode calculation results, not the published example targets. They must not replace the original reproduction benchmarks.

`tests/test_pressure_solution.py` independently expands the pressure traction after the endpoint weight-function substitution, multiplies the resulting polynomials and integrates their monomials with 50-digit Decimal arithmetic. It does not call the engine's G2–G4 or pressure-sum implementation. Both tips agree to 12 decimal places in relative value for four geometries, including a/t = 0.8, a/c = 0.03125 and t/Ri = 0.99. A separate 50-digit reference calculation evaluates 9C.85 in an algebraically rearranged form and confirms the stored sample constants. These are implementation checks by Codex; independent review and engineering validation remain separate.

All nine original-mode results match frozen engine 0.8.0 exactly for points, Lr, trace, FAD, material, stress profiles, primary loading, resolved properties and coefficient provenance. New engine/register versions and the request default intentionally change newly calculated fingerprints. Existing saved records retain their original data and versions, including the added frozen engine-0.8.0 archive fixture.

## Verification and next work

- **234 Python tests pass**, including 12 new pressure tests covering independent integrals, the paired reference branch, A1 requirements, unsupported selections, heavy-wall rejection, zero pressure, unit/size/load scaling, stale ξ, nonuniform profiles, drafts/archives/reports and old-engine compatibility.
- **56 JavaScript tests and nine frontend/API contract checks pass**. The contract checks pass real helper-created full-pressure manual rows through in-process calculation, study save and report routes.
- Syntax checks pass for 58 files; **69 browser scenarios collect**. Four new scenarios cover mode switching/trace, units/zero pressure, case-bound A1 entry and a saved full-pressure report with a blocked heavy-wall case.
- Live browser execution and all-page inspection of the new eighth PDF remain pending. The closed 0.14.0 65/65 run remains archived; it does not qualify this increment.

[The evidence manifest](evidence/pressure-0150.json) freezes the source, patch, reference renders, numerical comparisons and logs. [Claude's handoff](CLAUDE_REVIEW_0150_HANDOFF.md) requests independent source/calculation review and the normal desktop browser run, including the earlier print-heading follow-up. No alternate live browser/server route was used.

Continue with controlled Part 9 eligibility and equation/rule mapping, then additional paired 9B/9C families, including the heavy-wall branch, and required 9D/9E/9F methods. The complete A–F delivery target is unchanged. Source publication/corrections, interpolation approval, outside FEA paths, material evidence and engineering acceptance remain open.
