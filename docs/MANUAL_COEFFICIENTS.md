# Manual coefficients and numerical FAD workflow

Application 0.15.0 / engine 0.9.0. Assessment basis: API 579-1 / ASME FFS-1:2021. Implemented geometry: a longitudinal semi-elliptical crack on the inside surface of a cylinder, using the selected KCSCLE1/KCSCLE2 and reference-stress branches. Four outside-surface report templates also accept manual Table 9B.13 rows at their original geometry only. Their physical stress coordinates remain unverified; see [the bounded contract](OUTSIDE_SURFACE_INCREMENT.md). Other Annex 9A–9F procedures are not implied by this coverage.

Source bounds now enforced for example, automatic and manual rows: **0 < a/t ≤ 0.8, 0.03125 ≤ a/c ≤ 1, 0 < t/Ri ≤ 3**. Long-flaw extensions, a/c>1 and deeper-flaw recharacterization remain unsupported. The original pressure mode retains the worked-example G0 approximation. Explicit full 9B.187 uses A0/A1 and additionally requires **t/Ri < 1** for its paired reference-stress branch, a project boundary pending the heavy-wall alternative. See [the pressure increment](PRESSURE_SOLUTION_INCREMENT.md) for its source, branch choices and limits.

## Automatic table alternative

Choose **Automatic Table 9B.12** for an inside template or **Automatic Table 9B.13** for an outside template in Method & coefficients. Inside dimensions become editable and each study case resolves its own rows. Source publication status and trilinear interpolation remain provisional. Outside geometry remains fixed. Select automatic Table 9.3 or reviewed manual ξ; the new coefficient mode cannot reuse published example ξ. The lookup details, source hashes and weighted corner rows are retained in saved JSON/reports. [Implementation and limits](CYLINDER_TABLES_INCREMENT.md).

## Enter A0/A1 values

1. Start from the appropriate example template: Example 9.5 for pressure loading (KCSCLE1), or a Demethanizer template for polynomial loading (KCSCLE2).
2. Create a project assessment if you want revision history and evidence notes. In **Method & coefficients**, choose **Manual A0 / A1**. Inside-template geometry then becomes editable even in the example workspace. Outside-template geometry remains fixed pending coordinate/domain verification.
3. Enter assessment dimensions in **Assessment**. These are the dimensions used by the calculation, after any required corrosion treatment, not automatically corrected inspection dimensions.
4. Enter **seven A0 coefficients**, j = 0 through 6, for that geometry. KCSCLE2 and full Eq. 9B.187 also require **seven A1 coefficients**. Paste a row of seven numbers separated by spaces, tabs, commas or semicolons, or fill the cells individually. Exponent notation is accepted.
5. Record **Entered by** and a **Source / table / calculation reference**. Select **Bind coefficients to current geometry** after reviewing the values and the displayed ratios.
6. Review the primary loading and pressure reference-stress choice, then run.

These are the interpolated A coefficient rows used to obtain G0 and G1 along the crack front. They are **not** the five already-evaluated Gi influence factors. At the base, G0/G1 are the sum of their respective seven A terms. At the edge, they are the first term. The polynomial-loading and full-pressure solutions derive G2–G4 from the weight-function expressions already reproduced from the source report.

Negative individual A terms are expected. The engine checks finite numbers, exact vector sizes and positive endpoint G0/G1. Such checks detect malformed input; they do not verify the underlying table lookup or solution applicability.

The coefficient binding records the surface (`inside` or `outside`) and dimensionless ratios t/Ri, a/c and a/t. Changing any ratio invalidates the binding. US/SI conversion preserves it. For the inside branch, geometrically similar scaling can use the same dimensionless coefficients; the resulting dimensional stress intensity still changes. Binding tolerance is relative 1e-8, absolute 1e-12, intended for floating-point conversion rather than rounded manual ratio entry. The UI records full-precision ratios and the template surface. Old manual requests without `surface` default to inside and are rejected on an outside template. Surface/table evidence must be reviewed separately from geometry.

**Copy this example's coefficients** is a convenience for reproducing its case. It is available only when all three current ratios match that example. It does not supply coefficients for a different shape. The Example 9.5 row set has no A1 and cannot populate full Eq. 9B.187; use automatic Table 9B.12 or supply both rows.

The calculation request stores the entire row, source, operator and binding. Draft revisions, saved runs, JSON exports and reports preserve those values. Incomplete A rows or missing coefficient evidence cannot be submitted as a valid calculation draft.

## Reference-stress loading

KCSCLE1 derives membrane stress from P·Ri/t. **Full Eq. 9B.187 always includes Pb = P/2** using the selected 9C.5.10 net-section branch. Both automatic and include-bending options do this; neglect-small-bending is rejected. In the original reproduction mode only, the source example neglects P/2 because it is less than 1% of membrane stress. Its choices are:

- **Automatic:** preserve that simplification at the original Example 9.5 geometry; include P/2 bending at other geometry.
- **Include pressure bending:** use P/2 explicitly.
- **Neglect small bending:** allowed only where Pb/Pm < 1%, following the example's stated approximation. This is an analyst-selected approximation, not a general applicability rule.

KCSCLE2 integrates the supplied stress polynomial for membrane and bending stress. Its primary stress coefficients are independent of the crack-face pressure input. It remains the positive-membrane/positive-bending, net-section reference-stress branch. The automatic loading choice does not establish the branch's code applicability.

## Complete the interaction and FAD calculation

Enable **Current-input FAD calculation**, choose the base/edge plane-stress or plane-strain conditions, and use a conservative Lr cut-off no greater than 1.0. The conditions affect the effective-length plasticity correction; choose them from the assessment basis.

The calculation obtains effective crack dimensions, Φ0, KJ and X. It needs ξ from Table 9.3 to finish Φ and Kr when the residual driving force is nonzero:

1. Choose **Manual ξ at base and edge** and run once. The result shows Lr and X for each position, even if ξ is still missing.
2. Find ξ for those coordinates in your reviewed source. Enter the value and its source for each position.
3. Select **Apply ξ to current Lr / X** for each point, then run again. The UI binds the value to the full-precision coordinates, not their rounded display.
4. Inspect the interaction trace and current FAD. Save the run or use **Run & save result** from a project draft.

A changed Lr/X pair makes a manual ξ entry stale. Its numerical FAD point stays incomplete until the lookup is reviewed and rebound. A change in supplied toughness alone changes Kr without changing Lr/X. Zero residual stress needs no ξ lookup. Manual/published modes retain the earlier unsupported K-primary≤0 branch. Automatic Table 9.3 handles exactly zero primary SIF using Φ=Φ0 and no lookup, as specified by supplied 2021 Step 10.3. Negative branches remain unsupported.

The **Published example lookup** option uses the rounded ξ values in Example 9.5, CD1-1, CD2-1 and the four outside report cases only for the original coefficients, geometry, loading, yield strength and crack-tip conditions. Eligibility is checked for the base/edge constraint pair together: changing either crack-tip condition invalidates both published lookups where KSR is nonzero, even if the other point’s X is unchanged. This conservative source-case restriction does not interpolate or extrapolate ξ. Full Eq. 9B.187 cannot reuse the published lookup; use automatic Table 9.3 or current manual values. Select manual ξ and review/bind each position to its displayed Lr/X when changing conditions. AB1-1 and AB2-1 have zero KSR at their original inputs and do not need a table value.

## Automatic Table 9.3 option

Select **Automatic Table 9.3 · provisional source** in Method & coefficients. This explicitly selects `interaction_mode: table_9_3`; it does not overwrite or reuse manual ξ entries. Every run computes current Lr/X and records the source/dataset hashes, corners and weights. The supplied copy is publication-unverified. Bilinear interpolation is a stated implementation choice requiring independent review; the ≥2 Lr and ≥5 X headings are terminal bins. The blank origin cell is not filled: lookups touching it remain incomplete and require manual data. The conservative FAD cut-off remains ≤1. Original archives and published-example defaults stay unchanged.

## Interpret the result

The FAD shows current calculated points, never copied published Kr targets. Editing inputs removes stale results from view until rerunning. The result has two separate meanings:

| Field | Meaning |
|---|---|
| `fad.status = within_envelope` | Both available numerical points satisfy the selected curve and cut-off; all required point calculations are complete. |
| `fad.status = outside_envelope` | At least one point exceeds the curve, or Lr exceeds the cut-off. Other point inputs may still be missing; inspect `fad.complete`. |
| `fad.status = incomplete` | Missing/stale interaction inputs or an unsupported branch prevent completion. |
| `disposition = not_evaluated` | Overall equipment fitness for service has not been established. Applicability, material selection, characterization and review remain outstanding. |

Toughness and uniform residual stress are supplied inputs. This release does not derive general weld residual profiles or material-property correlations. Outside support is restricted to the report reproductions described above. It does not implement general outside-surface coordinates, other cylinder/sphere/nozzle solution families, crack opening area, crack growth or all Part 9 applicability clauses.

## Coefficient-provider boundary

`backend/ffs/coefficients.py` is the coefficient-provider boundary. It returns A0/A1 and provenance for example, manual and automatic-table sources. The engine consumes that result without reading a workbook. The automatic provider records dataset version, source pages, interpolation coordinates, corners and weights in the same contract.

The bounded interpolation utility already exists in `backend/ffs/interpolation.py`. Connecting a real table requires verifying its domain and interpolation rules, then adding dataset-specific boundary and benchmark tests. Table 9.3 is now a separate versioned provider in `backend/ffs/interaction_table.py`; Tables 9B.12 and 9B.13 are implemented in `backend/ffs/cylinder_tables.py` with separately reviewed datasets. Saved manual runs retain their original coefficients and lookup records when automatic providers are selected for a new run.

## Material and profile integration

Material & stress now selects supplied or derived toughness, the Example 9.5 weld attenuation branch, and imported residual/secondary polynomials. The FAD interaction uses their combined KSR. Nonuniform profiles require inside-surface KCSCLE2 or explicit full Eq. 9B.187, each with A0 and A1. The original G0-only KCSCLE1 mode supports uniform residual/secondary profiles only. Changed profiles invalidate published or bound manual interaction values when their lookup coordinates change. Refer to [MATERIAL_STRESS_METHODS.md](MATERIAL_STRESS_METHODS.md) for units, sources and limits.

For outside report cases the assessment pressure is context only, and crack-face pressure remains zero. Published ξ still requires the original pressure as a conservative source-case condition; manual ξ follows the computed Lr/X binding. No automatic coordinate transformation or changed outside geometry is enabled by entering manual coefficients.


## Enter data directly in Studies (0.11.0)

On a working case, choose **Enter manual data**. Its ID, method, surface, dimensions and ratios come from the captured case, even if the main assessment editor shows another template. A0 requires seven finite numbers; KCSCLE2 and full Eq. 9B.187 also require A1. The requirement follows the captured case’s pressure mode even when the main editor uses another mode. Enter the row source and operator, check the displayed geometry, then **Apply coefficients to this case**. This binds the entered rows and invalidates the preview. It does not interpolate, verify a table source, or change applicability-review bindings.

Run the study preview and reopen the case dialog for ξ. Enter the lookup and source for each eligible tip at the displayed full-precision Lr/X. **Apply ξ to this case** changes only interaction entries and clears the preview. Preview again before saving. If one eligible tip's value and source are both blank, its manual entry is cleared and it remains pending. Zero secondary/residual driving force needs no lookup; an undefined X cannot be completed here. Stale manual ξ is shown with its old binding but is not prefilled for a new coordinate pair.

The two Apply actions are separate. Unapplied coefficient edits block applying ξ; apply the rows, preview and enter ξ afterward. Cancel discards uncommitted dialog fields. Saved archives have no manual-data button: create an editable copy first. All outside-geometry/profile restrictions remain in force. See [STUDY_DATA_INCREMENT.md](STUDY_DATA_INCREMENT.md).
