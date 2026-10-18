# Source review and benchmark map

Reviewed 14 October 2026. Page numbers below distinguish physical PDF pages from printed report pages. Original files are unchanged. Text extraction outputs and selected rendered pages are in ignored `.work/` for local development use.

## 15 October 2026 source addition

The owner supplied the 1,478-page December 2021-labelled standard. It is registered in [source-manifest.json](source-manifest.json). Its committee-use footer and owner-confirmed unknown publication status keep source qualification open. Table 9.3, selected geometry limits and indexed toughness truncation were implemented in 0.13.0. Version 0.14.0 adds [automatic Tables 9B.12/13](CYLINDER_TABLES_INCREMENT.md) and the [complete A–F source inventory](COVERAGE_INVENTORY.md). See [the current source map and reconciliation findings](GOVERNING_SOURCE_INCREMENT.md). The original review below is historical where it describes the standard as unavailable.

## Source roles and edition baseline

| Source | Extent | Role |
|---|---|---|
| API 579-ASME-FFS-1_2021.pdf | 1,478 PDF pages | Supplied December 2021 source; publication status unverified; controlled partial mapping and datasets |
| API_579-2_ASME_PTB-14_2023.pdf | 664 PDF pages | Worked examples; foreword on PDF page 3 explicitly identifies the December 2021 governing standard |
| Demethanizer_Model-low-bound-indexing-method.pdf | 101 PDF pages: contents plus 100 report pages | Application benchmarks and report requirements |
| FFSpro User’s Manual.pdf | 156 PDF pages | Interface and workflow reference; version 3.7.0.0 on PDF page 4 |
| Sample.pptx | 6 slides | Image-based Example 9.5 calculation walkthrough and implementation notes |

The full API 579-1 / ASME FFS-1:2021 governing standard is not among the four supplied files. The [official ASME contents](https://www.asme.org/getmedia/5726e673-eb65-456e-913d-3d0dce0359ff/asme-ffs-1_2021_toc.pdf) confirms the annex organization. It supplies the scope map, not the missing formula tables or applicability clauses.

The chosen calculation basis is the 2021 edition. The Demethanizer report’s pressure-vessel design basis is ASME VIII-2:2023, while its crack-like flaw assessments explicitly use API 579-1:2021. Preserve both fields in the eventual asset model.

## Sample presentation and Example 9.5

The presentation’s principal content is embedded screenshots. Slide XML text alone omits most inputs and equations; the source images were extracted and inspected.

| Slides | Observed content | Requirement |
|---|---|---|
| 1–2 | SA-516 Grade 70; 275 psig at 700°F; 120 in inside diameter; 1 in thickness; a = 0.2 in; 2c = 3.2 in; no PWHT; operating transition at 50°F | Separate design and assessment conditions; separate length and half-length |
| 3–4 | KCSCLE1 / RCSCLE1 selection; pressure stresses; crack positions at 0° and 90° | Explicit solution routing and both crack-front positions |
| 5 | Table 9B.12 coefficients; worksheet TB9.12; three nested interpolations on t/Ri, a/c, a/t | Reviewed multidimensional data and interpolation trace |
| 6 | Primary SIF; dimensional conversion; note that the workbook evaluates all Gi terms | Preserve all terms for polynomial loads; distinguish pressure-only simplification |

These values match PTB-14 Example 9.5, printed pages 9-13–9-22, PDF pages 369–378. They differ from the older example used in the FFSpro tutorial. The supplied coefficient workbook is missing.

### First benchmark targets

| Quantity | Published target | Location |
|---|---:|---|
| t/Ri | 1/60 | PTB-14 p. 9-18; Sample slide 5 |
| a/c | 0.125 | Same |
| a/t | 0.2 | Same |
| G0 base | 1.191824 | PTB-14 p. 9-18 |
| G0 edge | 0.414198 | PTB-14 p. 9-19 |
| Primary SIF base | 15.613141 ksi√in | PTB-14 p. 9-19; Sample slide 6 |
| Primary SIF edge | 5.426083 ksi√in | PTB-14 p. 9-19 |
| Secondary/residual SIF base | 27.250197 ksi√in | PTB-14 p. 9-19 |
| Secondary/residual SIF edge | 9.470345 ksi√in | PTB-14 p. 9-19 |
| Load ratio | 0.4455 | PTB-14 p. 9-18 |
| Toughness ratio, base / edge | 0.8894 / 0.2963 | PTB-14 p. 9-21 |

Engine 0.2.0 computes SIFs and load ratio using published example vectors or manual A0/A1 vectors bound to geometry ratios. It now computes effective dimensions, Φ0, KJ, X, Φ and Kr using supplied or original-example ξ values, and compares current points to Eq. 9.22 with a cut-off no greater than 1.0. It does not interpolate Table 9B.12/Table 9.3, derive general residual-stress profiles, select toughness or establish complete method applicability. The UI plots calculated current points, not copied source Kr values.

## Demethanizer cases

PDF page = printed report page + 1. All listed flaw lengths are measured full lengths, 2cm. The main report uses polynomial primary stresses and crack-face pressure in the SIF expressions; source stress coordinates require review before supporting the outside-surface cases.

| Flaw | Component | Surface | a, in | 2c, in | T, °F | Input PDF page | Source Lr | Source Kr base / edge |
|---|---|---|---:|---:|---:|---:|---:|---|
| CD1-1 | Cylinder #1 | Inside | 0.075 | 0.7962 | -200 | 16 | 0.7374 | 0.8414 / 0.3884 |
| CD1-2 | Cylinder #1 | Outside | 0.075 | 0.7962 | -200 | 27 | 0.7374 | 0.8336 / 0.3844 |
| CD2-1 | Cylinder #1 | Inside | 0.070 | 0.7962 | -150 | 38 | 0.7607 | 0.8394 / 0.3714 |
| CD2-2 | Cylinder #1 | Outside | 0.065 | 0.7962 | -200 | 49 | 0.7607 | 0.8323 / 0.3515 |
| AB1-1 | Nozzle N9 barrel | Inside | 0.075 | 0.7962 | -200 | 63 | 0.7899 | 0.7824 / 0.3714 |
| AB1-2 | Nozzle N9 barrel | Outside | 0.045 | 0.7962 | -150 | 73 | 0.7883 | 0.7854 / 0.2657 |
| AB2-1 | Nozzle N9 barrel | Inside | 0.070 | 0.7000 | -200 | 83 | 0.7675 | 0.7503 / 0.3698 |
| AB2-2 | Nozzle N9 barrel | Outside | 0.045 | 0.7962 | -200 | 92 | 0.7670 | 0.8073 / 0.2732 |

The source reports acceptance for the shown cases. These are reference outcomes, not independent engineering conclusions by this prototype. Final targets are on PDF pages 24, 35, 46, 57, 69–70, 80, 89 and 99 respectively. Each case still needs reviewed intermediate targets before becoming a complete automated fixture.

### Current Demethanizer reproduction subset

- **CD1-1:** PDF 16–24. Effective Ri = 120.0625 in, t = 2.6175 in, pressure = 500 psi; primary polynomial `[32712, -14551, 31285, -65013, 42991]` psi; residual stress = 10,000 psi. Report targets primary SIF = 17,032.89 / 7,909.54 psi√in and residual SIF = 5,166.68 / 2,384.63 psi√in. Formula and coefficient-table layout visually inspected on PDF pages 19 and 22.
- **AB1-1:** PDF 63–70. Effective Ri = 4.0625 in, displayed t = 2.2188 in, pressure = 500 psi; primary polynomial `[42929, -62877, 64011, -50901, 20563]` psi; no residual stress. Report targets primary SIF = 21,615.71 / 10,259.69 psi√in.
- The source’s nominal AB1-1 thickness minus FCA is 2.21875 in, while printed equations display 2.2188 in. The initial fixture uses the displayed value and records the resulting small tolerance difference.

### Engineering questions to close

1. The cylinder flaws report zero distance to a major structural discontinuity. Resolve Part 9 applicability and the role of local FEA-derived stresses before a general engine accepts these cases.
2. Confirm the x/t origin and stress transformation for each outside-surface flaw. Identical displayed polynomial vectors do not prove identical crack-side loading.
3. Confirm the basis for KIR dynamic-initiation/crack-arrest toughness, reference temperature and the supplied user-defined materials. Do not silently substitute a static KIC curve.
4. Confirm whether crack-face pressure is appropriate for each surface and whether any stress import has already included it.
5. Reconcile displayed precision with original model values. Store full source precision where available and round only for display.
6. Depth studies need new coefficients at each geometry. Each study point needs coefficients bound to its geometry. Manual coefficient entry now permits individual changed-geometry runs; an automated depth sweep cannot reuse one fixed coefficient vector.

## FFSpro interface reference

PDF page 89 (printed page 88) shows the main application: menu/toolbar, input information, output information, central FAD chart and chart controls. PDF page 14 shows geometry selection and the flaw schematic; PDF page 22 shows run output and FAD results. These pages were rendered and visually inspected.

Preserve the workflow sequence: project information → setup → dimensions → material → primary loads → residual stresses → FAD options → run → report. Adapt it to browser forms and a persistent project explorer. Keep geometry and numerical results visible while editing; show source context alongside computed values.

The manual’s first tutorial uses a 2009 example with 200 psi, 750°F design conditions and a 40°F operating transition. The 2023 example uses 275 psi, 700°F and 50°F. PDF pages 36 and 51 discuss changes between older and 2021 reference-stress solutions. Therefore the UI manual is a workflow reference, not the numerical authority for the 2023 benchmark.

## Wider Part 9 example coverage

The source manual’s example catalogue is on PDF pages 20–21; Part 9 begins on PDF page 357.

| Example | Main verification purpose | Planned treatment |
|---|---|---|
| 9.1 | Level 1 cylinder, shallow flaw parallel to weld | Level 1 screening |
| 9.2 | Level 1 sphere, deeper flaw perpendicular to weld | SI and spherical geometry |
| 9.3 | Flaw inclined from principal direction | Flaw characterization |
| 9.4 | Flaw inclined along weld bevel | Flaw depth characterization |
| 9.5 | Longitudinal surface crack, pressure and weld residual stress | First complete Level 2 assessment |
| 9.6 | Circumferential 360° crack with global bending | Additional 9B/9C family and polynomial residual stress |
| 9.7 | Circumferential semi-elliptical crack and weight functions | Weight-function and solution expansion |
| 9.8 | Subcritical fatigue crack growth and remaining life | Separate crack-growth work package |
| 9.9 | FAD using actual material properties | Advanced material/FAD method |
| 9.10 | Lower-bound toughness from CVN results | 9F material-method validation |
| 9.11 | Nozzle with elastic-plastic FEA | Requires 9G/FEA scope beyond A–F |
| 9.12 | Constraint-modified toughness using T-stress | Requires 9H scope beyond A–F |

The supplied examples do not by themselves validate every 9B/9C solution family or 9E crack-opening-area procedure. Add independent cases for uncovered methods before claiming complete A–F coverage.


## Interaction implementation sources — engine 0.2.0

PTB-14:2023 printed pp. 9-20–9-21 (physical PDF 376–377) provide the effective-dimension correction, Φ0, KJ, X, ξ lookups, Φ, Kr and numerical FAD curve. The formula layout on PDF 376 was visually checked. Example 9.5 uses plane strain at the base and plane stress at the edge, with published ξ = 1.101218 / 1.098344. Those constants are available only for the original coefficients, geometry, loading, yield strength and constraint choices; they are not a general interpolation table.

The Demethanizer report printed p. 22 (PDF 23) uses plane stress at both points for CD1-1 and published ξ = 1.1826 / 1.1827. AB1-1 has zero residual driving force, so the interaction contribution is zero and Kr follows from primary K and supplied Kmat. No missing table data was inferred from the final Kr targets.

Pressure membrane and bending values P·Ri/t and P/2 are shown on PTB-14 printed p. 9-16 (PDF 372). The example explicitly neglects bending because it is less than 1% of membrane stress. General manual geometry no longer inherits that omission automatically; the reference-stress loading choice is recorded and displayed.

## Material/profile source mapping — application 0.4

The current implementation adds these selected branches, with equations and restrictions detailed in [MATERIAL_STRESS_METHODS.md](MATERIAL_STRESS_METHODS.md):

| Source location | Implemented use |
|---|---|
| PTB-14 physical PDF 372–373 / printed 9-16–9-17 | Example 9.5 residual yield +10 ksi, uniform 1.230 maximum, attenuation over distance/w from 1 to 2 |
| PTB-14 physical PDF 373 / printed 9-17 | KIC indexed curve and Tref = 51°F benchmark |
| PTB-14 physical PDF 441 / printed 9-85 | Eq. 9F.45 identification and T = 40°F, Tref = 51.1°F benchmark |
| Demethanizer physical PDF 18 / printed 17 | CD1-1 KIR Eq. 9F.47, Tref = −13.3°F |
| Demethanizer physical PDF 40 / printed 39 | KIR benchmark at −150°F |
| Demethanizer physical PDF 64 / printed 63 | AB1-1 KIR; printed Tref/Kmat precision discrepancy retained |
| Demethanizer printed 18–22 | Inside-origin stress polynomial, secondary/residual SIF using the same influence functions with zero added pressure |

Tref and any upper-shelf cap are still supplied with evidence. The general Table 9.2 derivation, material eligibility checks, upper-shelf correlations and broader weld conditions are not established from these examples. No new governing-standard or coefficient dataset was acquired for this increment.


## CD2-1 / AB2-1 source review added for 0.8.0

The input, coefficient and intermediate-result pages for CD2-1 (physical PDF 38, 40–46) and AB2-1 (83–89) were checked visually against the extracted text. Both are inside-surface KCSCLE2 cases and now have numerical benchmarks in `tests/test_demethanizer.py`. The governing standard remains unavailable; source-case agreement is not method applicability.

The exact transcribed inputs, page map, source checksum, precision tolerances and source inconsistencies are recorded in [DEMETHANIZER_INCREMENT.md](DEMETHANIZER_INCREMENT.md). In particular, retain AB2-1's 0.7000 in full length / 0.3500 in half-length, 37,500 psi yield strength and displayed 2.2188 in thickness. CD2-1's printed ξ produces edge Kr 0.371349592; do not fit the input to the report's rounded 0.3714. Four outside-surface cases remain pending and are listed without selectable calculation templates.
