# Material and stress methods

Application 0.15.0 / engine 0.9.0. Governing edition selected by the owner: API 579-1 / ASME FFS-1:2021. These are selected numerical methods transcribed from supplied worked examples. Full Annex 9D/9F coverage and governing applicability checks are not established.

## Workflow

1. Select a template or open an assessment draft.
2. Open **Material & stress**. Keep supplied values, choose individual methods, or use **Load this example’s property methods** to load the source curve/Tref and residual method. This button replaces both stress-profile method selections, including the secondary profile.
3. Record source and applicability evidence. Assessment temperature and yield strength remain on **Assessment**; yield strength is always supplied at assessment temperature.
4. Run. The resolved-property card shows effective Kmat, cap status, stress coefficients, a through-wall plot and residual/secondary/combined SIF at both crack-front positions.
5. If interaction lookups are missing, use **Method & coefficients** to enter and bind ξ to the current Lr/X, then rerun.
6. Save the run or use a project draft. Reports retain selected methods, effective properties, input units and evidence. Comparisons use recorded resolved Kmat and profiles; they do not rerun old calculations.

Units follow the assessment’s US/SI selector. US stress inputs are **psi**, toughness inputs are **psi√in**, dimensions are inches, and temperatures are °F. US result SIFs and the calculation-trace Kmat use **ksi√in**. The resolved-property card labels its toughness in input units. SI uses MPa, MPa√m, mm and °C. The backend converts all property equations to US units before evaluation, then converts results back. Unit switching converts Tref, caps, weld dimensions/yield and every profile coefficient as well as the main inputs.

## Indexed toughness

`material.mode = supplied` retains `inputs.toughness`. `indexed_curve` instead uses the assessment temperature T, supplied reference temperature Tref and one of these explicitly selected curves:

- KIC: `K = 1000 × [33.2 + 2.806 exp(0.02 × (T − Tref + 100))]` psi√in. Source: PTB-14:2023 physical PDF page 373 / printed 9-17, Example 9.5 Step 4; equation identified as 9F.45 on physical page 441 / printed 9-85.
- KIR: `K = 1000 × [26.8 + 1.223 exp(0.0144 × (T − Tref + 160))]` psi√in. Source: Demethanizer physical PDF pages 18 and 64 / printed 17 and 63, Step 4, Eq. 9F.47, dynamic initiation or crack arrest.

Temperatures in these equations are °F. These are ferritic-material lower-bound curve estimates; curve selection is an explicit engineering input. The application does not infer KIC/KIR from the material name, derive Tref from Table 9.2, infer an exemption curve, calculate RTNDT, or establish material eligibility.

Indexed toughness uses `Kmat = min(curve value, cap)`. With no override, engine 0.7.0 onward uses the **100 ksi√in unknown-chemistry cap** from supplied 2021 9F.4.2.1(e)(1) and 9F.4.2.2(d), PDF 882 / printed 9F-12. The US-basis value is converted consistently to SI (about 109.884 MPa√m); the source prints the rounded equivalent 110 MPa√m. The cap, basis, raw curve and applied flag are recorded. A supplied override remains supported: record its chemistry/test-data basis alongside Tref; values above 100 ksi√in carry an explicit qualification warning. Old archives retain their original uncapped results; editable copies recalculated under 0.7.0 or later use the new default. Publication qualification and engineering approval remain open; the 0.13.0 independent review checked this cap against the supplied source. No upper-shelf sulfur/CVN correlation or complete curve applicability domain is implemented. Nonfinite values and temperatures below absolute zero are rejected; numerical validation is not material eligibility screening.

The stored scalar toughness remains available when switching back to supplied mode. It is not used by the indexed provider. Reports label that scalar as inactive. The fingerprint retains both original inputs and active resolved properties.

### Source precision

| Source | T (°F) | Tref (°F) | Curve | Calculated (psi√in) | Printed (psi√in) |
|---|---:|---:|---|---:|---:|
| Example 9.5 | 50 | 51 | KIC | 53523.137 | 53523.1 |
| PTB-14 p. 9-85 | 40 | 51.1 | KIC | 49805.932 | 49805.9 |
| CD1-1 | −200 | −13.3 | KIR | 27632.624 | 27632.62 |
| Demethanizer p. 39 | −150 | −13.3 | KIR | 28510.570 | 28510.57 |
| AB1-1 | −200 | −12.82 | KIR | 27626.889 | 27626.95 |

AB1-1’s printed Tref and Kmat do not reproduce one another exactly: the difference is about 0.0613 psi√in, or 0.00022%. The engine preserves the printed Tref instead of fitting it to the target Kmat. The AB1-1 benchmark tolerance is 0.1 psi√in, explicitly allowing for this source precision discrepancy. Original supplied-value runs still use 27626.95 psi√in. Independent review should obtain the original unrounded material inputs.

## Selected weld residual stress

`stress_profiles.residual.mode = weld_9_5` implements the branch illustrated by PTB-14:2023, physical PDF pages 372–373 / printed 9-16–9-17:

- Full-penetration longitudinal weld seam, no PWHT, flaw parallel to the weld.
- Residual yield basis: supplied weld yield + 10,000 psi (9D.3.3 as used in the example).
- Uniform through-thickness maximum: `1.230 × residual yield basis` (9D.22).
- For distance d from the weld centerline and weld width w, only `1 ≤ d/w ≤ 2` is implemented. Attenuation is `2 − d/w` (the interval described for 9D.24).
- Effective uniform residual stress: maximum × attenuation.

The example’s weld yield 38,000 psi, width 1 in and distance 1.5 in yield 48,000 psi residual yield basis, 59,040 psi maximum, attenuation 0.5 and **29,520 psi** effective residual stress. Weld yield is a separate input; it is not silently updated from assessment-temperature yield.

Distances outside the implemented interval are rejected. This provider does not implement other weld orientations, PWHT, repairs, all thickness distributions, or other attenuation branches. Applicability/source notes record the user’s evidence; the software does not verify the weld configuration. `uniform` mode uses the supplied residual scalar; `polynomial` mode uses the imported profile instead.

## Imported secondary and residual profiles

Each profile has exactly five signed stress coefficients and a source note:

`σ(x) = σ0 + σ1(x/t) + σ2(x/t)² + σ3(x/t)³ + σ4(x/t)⁴`

The origin is the **inside surface**, and t is the assessment wall thickness. This is the same coordinate convention as the existing KCSCLE2 primary profile (Demethanizer report printed pp. 18–22). The application accepts coefficients; it does not perform an FEA export transformation, stress linearization or polynomial fit from raw sampled data.

At each crack-front endpoint, the selected influence coefficients give:

`Kprofile = [Σ Gi σi (a/t)^i] √(πa/Q)`

The source report uses the same stress-intensity solution for secondary and residual loading, with no crack-face pressure (Demethanizer printed pp. 20–22). Pressure is added only by the existing primary-load branch. Nonuniform inside profiles require KCSCLE2 or explicit full Eq. 9B.187, with both A0/A1 rows. The original G0-only KCSCLE1 mode supports uniform profiles only. See [the pressure increment](PRESSURE_SOLUTION_INCREMENT.md) for its paired branch and domain. Signed polynomial terms are allowed, but a negative resulting residual or secondary SIF is explicitly unsupported in the current tensile interaction branch.

`KSR = Ksecondary + Kresidual` enters effective flaw size, Φ0, KJ, X, Φ and Kr. Secondary and residual profiles do not change the primary reference stress or Lr. Original-case ξ values are reusable only when the effective residual profile is the original uniform profile and secondary loading is zero, alongside the existing geometry/loading/constraint checks. Otherwise manual ξ must match current Lr/X. Changes in Tref or Kmat alone do not change those coordinates.

## Data and extension contract

`CalculationRequest.material` and `CalculationRequest.stress_profiles` use discriminated method choices with backward-compatible supplied/uniform/none defaults. A dedicated property-provider module resolves them before SIF/FAD evaluation. Requests retain original inputs; results record material/profile provenance, effective canonical values, current-unit values and the engine version. The calculation fingerprint includes both original and resolved evidence. Future reviewed material and weld providers can extend this boundary.

No database schema change is required: the existing revision/run payloads preserve these fields. Archived runs remain immutable. Reports/comparisons fall back to supplied toughness, uniform residual and zero secondary values for earlier engine records. Full material libraries, Table 9.2 selection, additional weld families, temperature-dependent yield, outside-surface transformations and general method applicability remain separate planned work.


### 0.8.0 example presets

CD2-1 uses KIR with the supplied Tref = −13.3°F from Demethanizer printed p. 39 (PDF 40), at its −150°F assessment temperature. AB2-1 uses KIR with Tref = −12.82°F from printed p. 83 (PDF 84), at −200°F. The nozzle Tref/Kmat precision discrepancy documented for AB1-1 also applies to AB2-1. Both presets retain the uniform residual input (10,000 psi for CD2-1, zero for AB2-1) and no secondary stress. Default templates continue to use supplied Kmat until the analyst explicitly loads a property method. Unknown example IDs no longer inherit a default nozzle preset.

### 0.9.0 outside report presets and limits

CD1-2/CD2-2 use KIR with Tref −13.3°F (printed pages 28/50); AB1-2/AB2-2 use −12.82°F (printed pages 73/92). Outside cases support supplied uniform residual stress (source values 10000/9500 psi) and no secondary stress. Imported polynomial profiles and the Example 9.5 weld method are blocked on these templates pending outside-coordinate verification. Original primary polynomials are substituted as printed, not transformed or relabelled as physically verified outside-origin data.

AB1-2 at −150°F calculates KIR 28498.787662 psi√in from the displayed Tref, versus printed 28498.91. The default supplied Kmat is retained. The preset keeps its calculated value. The source-precision bound is derived from ±.005°F Tref and ±.005 psi√in Kmat; see [the precision analysis](OUTSIDE_SURFACE_INCREMENT.md#intermediate-benchmarks-and-precision).
