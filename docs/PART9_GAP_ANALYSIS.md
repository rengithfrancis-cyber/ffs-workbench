# API 579-1/ASME FFS-1:2021 Part 9 – coverage and gap analysis

Generated from coverage inventory **2.0.34** (application 0.99.38, engine 0.65.0) by `scripts/build_gap_analysis.py`. Regenerate it after each increment; the inventory, not this page, is the record.

**Short answer: the workbench does not cover all of Part 9.** Annex 9E (crack opening areas) is covered completely pending review (0.98.3); the other annexes follow the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md). It implements a source-checked Level 2 path for longitudinal cracks in cylinders, circumferential surface cracks in cylinders (KCSCCE1/2, KCSCCL1/2, as a tool and in saved assessments), the 9.5.1 remaining-life steps, cracks in spheres (tool and saved assessments), cracks in flat plates (tool and saved assessments), embedded cracks in plates, cylinders and spheres (tool and saved assessments), nozzle corner cracks (tool and saved assessments), round bars and bolts (tool and saved assessments), ring-stiffened cylinders (tool and saved assessments), fillet-weld tee-joint cracks (tool and saved assessments), the eight 9B.14 weight-function arbitrary-stress solutions (tool), cracks at holes in plates (tool), the external ring under vacuum and the sleeve/clad/tee pointer-clause guides, the Level 1 screening procedure, and selected Annex 9D/9E/9F methods. No assessment method is qualified: every implemented item is pending independent review, and the disposition is always "not evaluated".

## Status meanings

| Status | Meaning |
|---|---|
| Implemented, review pending | Code reproduces the source item and its tests; independent review not done. |
| Partial | Part of the item is implemented; the remainder is listed. |
| Mapping pending | Usually an equation inside an implemented method whose individual code/evidence link has not been recorded; not a confirmed gap, not a confirmed implementation. |
| Not implemented | No implementation. |
| Reference only | Nomenclature, references or technical basis; nothing to implement. |

## Coverage modes (0.98.3, [ANNEX_COVERAGE_PLAN.md](ANNEX_COVERAGE_PLAN.md))

A covered item also carries a **coverage mode** saying how the code reproduces it: `calculation` (computed, with tests), `rule_check` (a note or limit checked from the inputs), `guidance` (a general or scope clause stated at the point of use with the engineer's declaration recorded), `data` (a transcribed table), `verification` (a limit equation used as a test of data), `figure` (drawn by the product) or `reference`. The map is `backend/ffs/coverage_map.py`.

| Area | calculation | rule_check | guidance | data | verification | figure | reference |
|---|---|---|---|---|---|---|---|
| Part 9 body | 54 | 38 | 25 | 4 | 0 | 16 | 20 |
| Annex 9A – Technical basis and validation | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| Annex 9B – Stress intensity factor solutions | 464 | 45 | 33 | 22 | 0 | 31 | 5 |
| Annex 9C – Reference stress solutions | 299 | 38 | 33 | 4 | 0 | 1 | 4 |
| Annex 9D – Weld residual stress | 106 | 0 | 25 | 2 | 0 | 7 | 13 |
| Annex 9E – Crack opening areas | 23 | 2 | 6 | 7 | 20 | 0 | 2 |
| Annex 9F – Material properties and crack growth | 221 | 1 | 47 | 22 | 0 | 6 | 4 |

## Summary by area

| Area | PDF pages | Items | Implemented, review pending | Partial | Mapping pending | Not implemented | Reference only |
|---|---|---|---|---|---|---|---|
| Part 9 body | 455–520 | 157 | 137 | 0 | 0 | 0 | 20 |
| Annex 9A – Technical basis and validation | 521–524 | 2 | 0 | 0 | 0 | 0 | 2 |
| Annex 9B – Stress intensity factor solutions | 525–772 | 600 | 595 | 0 | 0 | 0 | 5 |
| Annex 9C – Reference stress solutions | 773–818 | 379 | 375 | 0 | 0 | 0 | 4 |
| Annex 9D – Weld residual stress | 819–858 | 153 | 140 | 0 | 0 | 0 | 13 |
| Annex 9E – Crack opening areas | 859–870 | 60 | 58 | 0 | 0 | 0 | 2 |
| Annex 9F – Material properties and crack growth | 871–936 | 301 | 297 | 0 | 0 | 0 | 4 |
| **All** | | **1652** | **1602** | **0** | **0** | **0** | **50** |

## Part 9 body: procedures

| Clause | Title | Status | What is implemented / what remains |
|---|---|---|---|
| 9.1 | General | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.2 | Applicability and Limitations of the Procedure | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.2.1 | Overview | Implemented, review pending | A component not designed to a recognized code (9.2.1) and a notch at the base of a groove-like flaw (9.2.4, Part 12) are declared exclusions that block calculation. Independent review and engineering qualification remain. |
| 9.2.2 | Applicability of the Level 1 and Level 2 Assessment Procedures | Implemented, review pending | (a)–(d) are blocking declarations, (d) satisfied for a growing flaw only with the 9.5.1 remaining-life evaluation and the Level 3 record; (e)(1) is checked literally (9.4.3.1 cross-reference, applied by owner policy EDR-H73); the Level 1 tool checks (e)(1)–(3) numerically where its inputs allow. Independent review and engineering qualification remain. |
| 9.2.3 | Applicability of the Level 3 Assessment Procedure | Implemented, review pending | Level 3 is indicated by growth or a remaining-life evaluation (b), declared gradients (c) or a failed 9.2.2(a)–(c) condition, and is satisfied by the Level 3 record; (a) advanced stress analysis is the engineer's judgement. Independent review and engineering qualification remain. |
| 9.2.4 | Assessment Procedures for Notches in Groove-Like Flaws | Implemented, review pending | A component not designed to a recognized code (9.2.1) and a notch at the base of a groove-like flaw (9.2.4, Part 12) are declared exclusions that block calculation. Independent review and engineering qualification remain. |
| 9.3 | Data Requirements | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.3.1 | General | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.3.1.1 | The information required for a Level 1 Assessment is shown below: | Implemented, review pending | Completeness of the Level 1 data and of the Level 2/3 data with the uncertainty treatment of 9.3.1.2 (sensitivity, partial safety factors or probabilistic) recorded; 9.3.1.3 printed "Table 9.2" read as the Table 9.1 datasheet (EDR-H55). Documentation check, never blocking. Independent review and engineering qualification remain. |
| 9.3.1.2 | The information required to perform a Level 2 or Level 3 Assessment is covered in paragraphs 9.3.2 | Implemented, review pending | Completeness of the Level 1 data and of the Level 2/3 data with the uncertainty treatment of 9.3.1.2 (sensitivity, partial safety factors or probabilistic) recorded; 9.3.1.3 printed "Table 9.2" read as the Table 9.1 datasheet (EDR-H55). Documentation check, never blocking. Independent review and engineering qualification remain. |
| 9.3.1.3 | The datasheet shown in Table 9.2 should be completed before the 𝐹𝐹𝐹𝐹𝐹𝐹 Assessment is started. This | Implemented, review pending | Completeness of the Level 1 data and of the Level 2/3 data with the uncertainty treatment of 9.3.1.2 (sensitivity, partial safety factors or probabilistic) recorded; 9.3.1.3 printed "Table 9.2" read as the Table 9.1 datasheet (EDR-H55). Documentation check, never blocking. Independent review and engineering qualification remain. |
| 9.3.2 | Original Equipment Design Data | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.3.2.1 | An overview of the original equipment data required for an assessment is provided in Part 2, paragraph | Implemented, review pending | Design data (code, material specifications, MAWP, design conditions; geometry from the calculation and the solution route) and the five history determinations of 9.3.3.2(a)–(e) recorded; Part 2 (2.3.1, 2.3.2) itself is not reproduced. Independent review and engineering qualification remain. |
| 9.3.2.2 | Equipment data is required to compute the stress intensity factor and reference stress solution based | Implemented, review pending | Design data (code, material specifications, MAWP, design conditions; geometry from the calculation and the solution route) and the five history determinations of 9.3.3.2(a)–(e) recorded; Part 2 (2.3.1, 2.3.2) itself is not reproduced. Independent review and engineering qualification remain. |
| 9.3.3 | Maintenance and Operating History | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.3.3.1 | An overview of the maintenance and operating history required for an assessment is provided in Part 2, | Implemented, review pending | Design data (code, material specifications, MAWP, design conditions; geometry from the calculation and the solution route) and the five history determinations of 9.3.3.2(a)–(e) recorded; Part 2 (2.3.1, 2.3.2) itself is not reproduced. Independent review and engineering qualification remain. |
| 9.3.3.2 | Maintenance and operational input should be provided by personnel familiar with the operational and | Implemented, review pending | Design data (code, material specifications, MAWP, design conditions; geometry from the calculation and the solution route) and the five history determinations of 9.3.3.2(a)–(e) recorded; Part 2 (2.3.1, 2.3.2) itself is not reproduced. Independent review and engineering qualification remain. |
| 9.3.4 | Required Data/Measurements for an FFS Assessment – Loads and Stresses | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.3.4.1 | Load Cases | Implemented, review pending | Load cases with pressure and temperature run in the engine (load cases, 0.87.0); the stress computation method, linearization per VIII-2 Part 5, elastic-plastic use only for a flaw after loading and joint efficiency 1.0 (9.3.4.2(b)–(e)) and the classification of secondary stresses (9.3.4.3(b)) are recorded, with notes when a choice departs from the clause. Primary, secondary and residual inputs remain separate in the engine. Independent review and engineering qualification remain. |
| 9.3.4.2 | Stress Computation | Implemented, review pending | Load cases with pressure and temperature run in the engine (load cases, 0.87.0); the stress computation method, linearization per VIII-2 Part 5, elastic-plastic use only for a flaw after loading and joint efficiency 1.0 (9.3.4.2(b)–(e)) and the classification of secondary stresses (9.3.4.3(b)) are recorded, with notes when a choice departs from the clause. Primary, secondary and residual inputs remain separate in the engine. Independent review and engineering qualification remain. |
| 9.3.4.3 | Stress Classification | Implemented, review pending | Load cases with pressure and temperature run in the engine (load cases, 0.87.0); the stress computation method, linearization per VIII-2 Part 5, elastic-plastic use only for a flaw after loading and joint efficiency 1.0 (9.3.4.2(b)–(e)) and the classification of secondary stresses (9.3.4.3(b)) are recorded, with notes when a choice departs from the clause. Primary, secondary and residual inputs remain separate in the engine. Independent review and engineering qualification remain. |
| 9.3.5 | Required Data/Measurements for an FFS Assessment – Material Properties | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.3.5.1 | Material Yield and Tensile Strength | Implemented, review pending | Strength basis with the residual-stress yield basis of 9.3.5.1(b) checked, strength adjustments, toughness basis and degradation, the growth model required when remaining life is evaluated, and the source of physical constants. Annex 2E is not reproduced. Independent review and engineering qualification remain. |
| 9.3.5.2 | Material Fracture Toughness | Implemented, review pending | Strength basis with the residual-stress yield basis of 9.3.5.1(b) checked, strength adjustments, toughness basis and degradation, the growth model required when remaining life is evaluated, and the source of physical constants. Annex 2E is not reproduced. Independent review and engineering qualification remain. |
| 9.3.5.3 | Crack Growth Model | Implemented, review pending | Strength basis with the residual-stress yield basis of 9.3.5.1(b) checked, strength adjustments, toughness basis and degradation, the growth model required when remaining life is evaluated, and the source of physical constants. Annex 2E is not reproduced. Independent review and engineering qualification remain. |
| 9.3.5.4 | Material Physical Constants | Implemented, review pending | Strength basis with the residual-stress yield basis of 9.3.5.1(b) checked, strength adjustments, toughness basis and degradation, the growth model required when remaining life is evaluated, and the source of physical constants. Annex 2E is not reproduced. Independent review and engineering qualification remain. |
| 9.3.6 | Required Data/Measurements for an FFS Assessment – Flaw Characterization | Implemented, review pending | The idealization rules are applied as listed below; the 9.3.6.1 statement (Level 3 may model flaws explicitly by FEA) is recorded with every characterization. Independent review and engineering qualification remain. |
| 9.3.6.1 | Overview | Implemented, review pending | The idealization rules are applied as listed below; the 9.3.6.1 statement (Level 3 may model flaws explicitly by FEA) is recorded with every characterization. Independent review and engineering qualification remain. |
| 9.3.6.2 | Characterization of Flaw Length | Implemented, review pending | Length: principal plane, Option 1, Option 2 (Eqs. 9.1–9.4). Depth: measured, oblique (Eqs. 9.6/9.7), default surface depth (Eq. 9.5) and the through-wall default with its note. Independent review and engineering qualification remain. |
| 9.3.6.3 | Characterization of Flaw Depth | Implemented, review pending | Length: principal plane, Option 1, Option 2 (Eqs. 9.1–9.4). Depth: measured, oblique (Eqs. 9.6/9.7), default surface depth (Eq. 9.5) and the through-wall default with its note. Independent review and engineering qualification remain. |
| 9.3.6.4 | Characterization of Branched Cracks | Implemented, review pending | Branched network: the rectangle length with the 9.3.6.2 length methods and a = 1.2·a0 (Figure 9.6(d)). Drawing the rectangle is the engineer's. Independent review and engineering qualification remain. |
| 9.3.6.5 | Characterization of Multiple Flaws | Implemented, review pending | Surface and embedded flaws: coplanar alignment (0.5 in / 13 mm), overlap after projection, the Figure 9.8(b) aligned and 9.8(c) nonaligned combination limits, pairs tested on their own dimensions. Clad-interface surfaces are treated like the pressure-retaining surface; the 9.3.6.5(d) explicit-solution alternative is the engineer's. Independent review and engineering qualification remain. |
| 9.3.6.6 | Recategorization of Flaws | Implemented, review pending | Embedded → surface (shall when d < 0.4a, may otherwise; Eqs. 9.8/9.9) in grouping and as a check on the embedded route; surface → through-wall for a/t > 0.8 (Eq. 9.10). The 9.3.6.6(b)(2)(ii) interpolation alternative between the a/t = 0.8 surface flaw and the through-wall flaw is not implemented. Independent review and engineering qualification remain. |
| 9.3.7 | Recommendation for Inspection Technique and Sizing Requirements | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.3.7.1 | Reliable sizing of the flaws by Non-Destructive Examination (NDE) is important. Therefore, the choice | Implemented, review pending | Inspection methods for length, depth and depth below surface, sizing uncertainty and uninspectable regions recorded in the datasheet; notes when length is sized visually (9.3.7.3), depth is not sized by UT (9.3.7.4) or a region could not be inspected (9.3.7.5). NDE qualification is the engineer's. Independent review and engineering qualification remain. |
| 9.3.7.2 | As previously discussed in paragraph 9.3.6, the crack dimensions required as input for an 𝐹𝐹𝐹𝐹𝐹𝐹 analysis | Implemented, review pending | Inspection methods for length, depth and depth below surface, sizing uncertainty and uninspectable regions recorded in the datasheet; notes when length is sized visually (9.3.7.3), depth is not sized by UT (9.3.7.4) or a region could not be inspected (9.3.7.5). NDE qualification is the engineer's. Independent review and engineering qualification remain. |
| 9.3.7.3 | Accurate sizing of crack-like flaws depends on both the available technology and the skill of the | Implemented, review pending | Inspection methods for length, depth and depth below surface, sizing uncertainty and uninspectable regions recorded in the datasheet; notes when length is sized visually (9.3.7.3), depth is not sized by UT (9.3.7.4) or a region could not be inspected (9.3.7.5). NDE qualification is the engineer's. Independent review and engineering qualification remain. |
| 9.3.7.4 | Determination of the depth, orientation, and position, i.e., the location below the surface for an | Implemented, review pending | Inspection methods for length, depth and depth below surface, sizing uncertainty and uninspectable regions recorded in the datasheet; notes when length is sized visually (9.3.7.3), depth is not sized by UT (9.3.7.4) or a region could not be inspected (9.3.7.5). NDE qualification is the engineer's. Independent review and engineering qualification remain. |
| 9.3.7.5 | If part of a component is inaccessible for inspection due to the component configuration, materials used, | Implemented, review pending | Inspection methods for length, depth and depth below surface, sizing uncertainty and uninspectable regions recorded in the datasheet; notes when length is sized visually (9.3.7.3), depth is not sized by UT (9.3.7.4) or a region could not be inspected (9.3.7.5). NDE qualification is the engineer's. Independent review and engineering qualification remain. |
| 9.4 | Assessment Techniques and Acceptance Criteria | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.4.1 | Overview | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.4.1.1 | The Fitness-For-Service Assessment procedure used to evaluate crack-like flaws is shown in Figure | Implemented, review pending | Level 1 (screening tool, or the Level 2 calculation within 9.2.2(e)(1)), Level 2 (the assessment) and Level 3 (the Level 3 record, required for growth) are recorded with every run with the level outcome. Independent review and engineering qualification remain. |
| 9.4.1.2 | The assessment levels designated in this document are based on the definitions in Part 2 and are | Implemented, review pending | Stated with every assessment (applicability record and engineering report). 9.1.5: the Annex 9J Level 2 MAT procedure is not implemented; the Part 3 brittle fracture check of the component tool is separate. Independent review and engineering qualification remain. |
| 9.4.2 | Level 1 Assessment | Implemented, review pending | Level 1 screening tool (STEPs 3–7, Figures 9.12–9.18, Table 9.2) with the 9.2.2(e)(1) limits; STEPs 1–2 (load cases, temperature, characterization) through the assessment, the datasheet and the characterization step. Independent review and engineering qualification remain. |
| 9.4.2.1 | The Level 1 Assessment is applicable to components that satisfy the limitations in paragraph 9.2.2(e)(1). | Implemented, review pending | Level 1 screening tool (STEPs 3–7, Figures 9.12–9.18, Table 9.2) with the 9.2.2(e)(1) limits; STEPs 1–2 (load cases, temperature, characterization) through the assessment, the datasheet and the characterization step. Independent review and engineering qualification remain. |
| 9.4.2.2 | The following procedure can be used to determine the acceptability of a crack-like flaw using a Level 1 | Implemented, review pending | Level 1 screening tool (STEPs 3–7, Figures 9.12–9.18, Table 9.2) with the 9.2.2(e)(1) limits; STEPs 1–2 (load cases, temperature, characterization) through the assessment, the datasheet and the characterization step. Independent review and engineering qualification remain. |
| 9.4.2.3 | The Level 1 Assessment may be based on the Level 2 Assessment calculation procedure subject to the | Implemented, review pending | Level 1 by the Level 2 calculation is a declarable level, refused unless the 9.2.2(e)(1) limits are met; the (e)(2)/(e)(3) load and material limits are the engineer's statement in the assessment (checked numerically by the screening tool). Independent review and engineering qualification remain. |
| 9.4.2.4 | If the component does not meet the Level 1 Assessment requirements, then the following actions, or | Implemented, review pending | When the criterion is not met the actions are listed with the run and report; the engineer records the action taken in the basis. Independent review and engineering qualification remain. |
| 9.4.3 | Level 2 Assessment | Implemented, review pending | STEPs 1–12 run for every route; STEP 12.2 is reported as the numerical criterion at every crack-front point evaluated (the deepest and surface points or the solution's points), never as acceptance (disposition not evaluated, owner policy). STEPs 8/9 set a negative K to zero (0.99.23). Independent review and engineering qualification remain. |
| 9.4.3.1 | The Level 2 Assessment is applicable to components and loading conditions that satisfy the conditions | Implemented, review pending | The 9.2.2(e)(1) limits apply to Level 2 literally (owner policy 24 Oct 2026, EDR-H73, pending PE confirmation; not an issued interpretation): eligible, not eligible (Level 3 Assessment required, the Level 2 FAD shown for information) or indeterminate (a limit not recorded); a Level 3 record or a Level 1 declaration takes the Level 2 verdict out. Independent review and engineering qualification remain. |
| 9.4.3.2 | The following procedure can be used to determine the acceptability of a crack-like flaw using a Level 2 | Implemented, review pending | STEPs 1–12 run for every route; STEP 12.2 is reported as the numerical criterion at every crack-front point evaluated (the deepest and surface points or the solution's points), never as acceptance (disposition not evaluated, owner policy). STEPs 8/9 set a negative K to zero (0.99.23). Independent review and engineering qualification remain. |
| 9.4.3.3 | Constraint effects for surface flaws may be included in the assessment using Annex 9H by modifying | Implemented, review pending | Annex 9H constraint-modified toughness in STEP 11 (0.90.1, EDR-C102; R-20/R-21 fixes). Independent review and engineering qualification remain. |
| 9.4.3.4 | Calculation of the Mode I stress intensity factors in STEPs 8 and 9 of paragraph 9.4.3.2 may be modified | Implemented, review pending | Annex 9I.1.3.1 crack-front averaged K for the longitudinal cylinder semi-elliptical surface routes (Tables 9B.12/9B.13 β-polynomials), recorded with its own Kr beside the peak-value FAD; refused elsewhere. 9I.1.3.2 (general profiles by numerical integration over the crack front) is not implemented: K at an arbitrary crack-front position (9B.14.4/9B.14.5) is not available. Independent review and engineering qualification remain. |
| 9.4.3.5 | A limiting flaw size can be established using the following procedure. Determination of the limiting flaw | Implemented, review pending | Proportional increments by the aspect ratio (c only through-wall, a only unbounded), expansion then bisection to a bracket ≤ 0.01 %; the solution domain ending first is reported. The SIF-ratio proportioning option of 9.4.3.5(a) is not offered. Independent review and engineering qualification remain. |
| 9.4.3.6 | If the component does not meet the Level 2 Assessment requirements, then the following actions, or | Implemented, review pending | When the criterion is not met the actions are listed with the run and report; the engineer records the action taken in the basis. Independent review and engineering qualification remain. |
| 9.4.4 | Level 3 Assessment | Implemented, review pending | Methods A, B (Eqs. 9.19/9.20), C (Annex 9G.4.2 J-based FAD from the engineer's finite element J results, STEPs 4–14), D (ductile tearing) and E (another recognized procedure, recorded as documentation). The finite element analysis of Method C (9G.3) and the Method E procedure are the engineer's; the Annex 9G driving-force method (9G.5) is not offered. Independent review and engineering qualification remain. |
| 9.4.4.1 | The Level 3 Assessment procedure provides the best estimate of the structural integrity of a component | Implemented, review pending | Methods A, B (Eqs. 9.19/9.20), C (Annex 9G.4.2 J-based FAD from the engineer's finite element J results, STEPs 4–14), D (ductile tearing) and E (another recognized procedure, recorded as documentation). The finite element analysis of Method C (9G.3) and the Method E procedure are the engineer's; the Annex 9G driving-force method (9G.5) is not offered. Independent review and engineering qualification remain. |
| 9.4.4.2 | For each Method, a sensitivity analysis, partial safety factors or a probabilistic analysis shall be used in | Implemented, review pending | The uncertainty treatment (sensitivity analysis, partial safety factors or probabilistic) is required with its reference and an optional saved study; the documentation reference is required. The probabilistic analysis itself is not performed (EDR-F05). Independent review and engineering qualification remain. |
| 9.4.4.3 | It is the responsibility of the Engineer to meet all limitations and requirements imposed by the selected | Implemented, review pending | The uncertainty treatment (sensitivity analysis, partial safety factors or probabilistic) is required with its reference and an optional saved study; the documentation reference is required. The probabilistic analysis itself is not performed (EDR-F05). Independent review and engineering qualification remain. |
| 9.5 | Remaining Life Assessment | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.5.1 | Subcritical Crack Growth | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.5.1.1 | Overview | Implemented, review pending | 9.5.1.1(a)–(h) are recorded with every remaining-life evaluation ((e) is the implemented integration over load blocks with rainflow counting); 9.5.1.3 is stated: the ASME VIII-3 KD-4 / Appendix D alternative is outside the supplied standard and not implemented. Independent review and engineering qualification remain. |
| 9.5.1.2 | Evaluation and Analysis Procedures for Components with Growing Cracks | Implemented, review pending | STEPs 1–7 as a saved-assessment workflow: STEP 1 with the Level 3 record, STEP 2 data and environment, STEPs 4–5 integration with the FAD at every size and the through-wall stop, STEP 6 life against the required period with margin and the declared conditions (2)–(5), STEP 7 plan. Independent review and engineering qualification remain. |
| 9.5.1.3 | Alternative Analysis Procedure for Components with Growing Fatigue Cracks | Implemented, review pending | 9.5.1.1(a)–(h) are recorded with every remaining-life evaluation ((e) is the implemented integration over load blocks with rainflow counting); 9.5.1.3 is stated: the ASME VIII-3 KD-4 / Appendix D alternative is outside the supplied standard and not implemented. Independent review and engineering qualification remain. |
| 9.5.2 | Leak-Before-Break Analysis | Implemented, review pending | Longitudinal and circumferential cylinder surface flaws: STEP 1 this assessment's FAD, Eq. 9.21 flaw, STEP 2 critical through-wall length (KCTCL / KCTCC), STEP 3 COA (Annex 9E.2.1/9E.2.2) with plasticity, STEP 4 leak area and leak rate comparisons. Sphere, plate and embedded-flaw LBB are not offered (no sphere/plate route in the calculator). Independent review and engineering qualification remain. |
| 9.5.2.1 | Overview | Implemented, review pending | Longitudinal and circumferential cylinder surface flaws: STEP 1 this assessment's FAD, Eq. 9.21 flaw, STEP 2 critical through-wall length (KCTCL / KCTCC), STEP 3 COA (Annex 9E.2.1/9E.2.2) with plasticity, STEP 4 leak area and leak rate comparisons. Sphere, plate and embedded-flaw LBB are not offered (no sphere/plate route in the calculator). Independent review and engineering qualification remain. |
| 9.5.2.2 | Limitations of LBB | Implemented, review pending | 9.5.2.2(a)–(d) declared and reported (a non-PWHT circumferential weld named); 9.5.2.6 leak rate user-supplied with its model reference and compared with the detectable rate (the Annex 9A reference models are not implemented); 9.5.2.7 detection basis recorded. Independent review and engineering qualification remain. |
| 9.5.2.3 | LBB Procedure | Implemented, review pending | Longitudinal and circumferential cylinder surface flaws: STEP 1 this assessment's FAD, Eq. 9.21 flaw, STEP 2 critical through-wall length (KCTCL / KCTCC), STEP 3 COA (Annex 9E.2.1/9E.2.2) with plasticity, STEP 4 leak area and leak rate comparisons. Sphere, plate and embedded-flaw LBB are not offered (no sphere/plate route in the calculator). Independent review and engineering qualification remain. |
| 9.5.2.4 | Flaw Dimensions for LBB | Implemented, review pending | Longitudinal and circumferential cylinder surface flaws: STEP 1 this assessment's FAD, Eq. 9.21 flaw, STEP 2 critical through-wall length (KCTCL / KCTCC), STEP 3 COA (Annex 9E.2.1/9E.2.2) with plasticity, STEP 4 leak area and leak rate comparisons. Sphere, plate and embedded-flaw LBB are not offered (no sphere/plate route in the calculator). Independent review and engineering qualification remain. |
| 9.5.2.5 | Leak Area Calculations for LBB Analysis | Implemented, review pending | Longitudinal and circumferential cylinder surface flaws: STEP 1 this assessment's FAD, Eq. 9.21 flaw, STEP 2 critical through-wall length (KCTCL / KCTCC), STEP 3 COA (Annex 9E.2.1/9E.2.2) with plasticity, STEP 4 leak area and leak rate comparisons. Sphere, plate and embedded-flaw LBB are not offered (no sphere/plate route in the calculator). Independent review and engineering qualification remain. |
| 9.5.2.6 | Leak Rate Calculations for Through-Wall Cracks | Implemented, review pending | 9.5.2.2(a)–(d) declared and reported (a non-PWHT circumferential weld named); 9.5.2.6 leak rate user-supplied with its model reference and compared with the detectable rate (the Annex 9A reference models are not implemented); 9.5.2.7 detection basis recorded. Independent review and engineering qualification remain. |
| 9.5.2.7 | Analysis of Critical Leak Length (CLL) of Through-Wall Cracks | Implemented, review pending | 9.5.2.2(a)–(d) declared and reported (a non-PWHT circumferential weld named); 9.5.2.6 leak rate user-supplied with its model reference and compared with the detectable rate (the Annex 9A reference models are not implemented); 9.5.2.7 detection basis recorded. Independent review and engineering qualification remain. |
| 9.6 | Remediation | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.6.1 | Objectives of Remediation | Implemented, review pending | The objective and the seven methods are stated; the methods applied are recorded with their reasons and the Part 4/Part 5 references; designing the remediation is the engineer's. Independent review and engineering qualification remain. |
| 9.6.2 | Remediation Methods | Implemented, review pending | The objective and the seven methods are stated; the methods applied are recorded with their reasons and the Part 4/Part 5 references; designing the remediation is the engineer's. Independent review and engineering qualification remain. |
| 9.6.2.1 | Remediation Method 1 – Removal or repair of the crack. The crack may be removed by blend grinding. | Implemented, review pending | The objective and the seven methods are stated; the methods applied are recorded with their reasons and the Part 4/Part 5 references; designing the remediation is the engineer's. Independent review and engineering qualification remain. |
| 9.6.2.2 | Remediation Method 2 – Use of a crack arresting detail or device. For components that are not a | Implemented, review pending | The objective and the seven methods are stated; the methods applied are recorded with their reasons and the Part 4/Part 5 references; designing the remediation is the engineer's. Independent review and engineering qualification remain. |
| 9.6.2.3 | Remediation Method 3 – Performing physical changes to the process stream (see Part 4, paragraph | Implemented, review pending | The objective and the seven methods are stated; the methods applied are recorded with their reasons and the Part 4/Part 5 references; designing the remediation is the engineer's. Independent review and engineering qualification remain. |
| 9.6.2.4 | Remediation Method 4 – Application of solid barrier linings or coatings to keep the environment isolated | Implemented, review pending | The objective and the seven methods are stated; the methods applied are recorded with their reasons and the Part 4/Part 5 references; designing the remediation is the engineer's. Independent review and engineering qualification remain. |
| 9.6.2.5 | Remediation Method 5 – Injection of water and/or chemicals on a continuous basis to modify the | Implemented, review pending | The objective and the seven methods are stated; the methods applied are recorded with their reasons and the Part 4/Part 5 references; designing the remediation is the engineer's. Independent review and engineering qualification remain. |
| 9.6.2.6 | Remediation Method 6 – Application of weld overlay (see Part 4, paragraph 4.6.2.4). In this method, | Implemented, review pending | The objective and the seven methods are stated; the methods applied are recorded with their reasons and the Part 4/Part 5 references; designing the remediation is the engineer's. Independent review and engineering qualification remain. |
| 9.6.2.7 | Remediation Method 7 – Use of leak monitoring and leak-sealing devices. | Implemented, review pending | The objective and the seven methods are stated; the methods applied are recorded with their reasons and the Part 4/Part 5 references; designing the remediation is the engineer's. Independent review and engineering qualification remain. |
| 9.7 | In-Service Monitoring | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.7.1 | Monitoring of Subcritical Crack Growth | Implemented, review pending | Monitoring method, interval, validation and sizing allowance recorded; notes when growth is permitted without monitoring or a method is not validated; the limiting depth less the sizing allowance is shown when the 9.4.3.5 search ran. Independent review and engineering qualification remain. |
| 9.7.2 | Validation of Monitoring Method | Implemented, review pending | Monitoring method, interval, validation and sizing allowance recorded; notes when growth is permitted without monitoring or a method is not validated; the limiting depth less the sizing allowance is shown when the 9.4.3.5 search ran. Independent review and engineering qualification remain. |
| 9.8 | Documentation | Implemented, review pending | Immutable runs and reports; the 9.8.2(a)–(k) checklist by level from the run and the basis; 9.8.3 reasons per method; 9.8.4 documents of a monitoring or leak-detection system. Part 2, 2.8 is not reproduced (9.8.1). Independent review and engineering qualification remain. |
| 9.8.1 | General | Implemented, review pending | Immutable runs and reports; the 9.8.2(a)–(k) checklist by level from the run and the basis; 9.8.3 reasons per method; 9.8.4 documents of a monitoring or leak-detection system. Part 2, 2.8 is not reproduced (9.8.1). Independent review and engineering qualification remain. |
| 9.8.2 | Assessment Procedure | Implemented, review pending | Immutable runs and reports; the 9.8.2(a)–(k) checklist by level from the run and the basis; 9.8.3 reasons per method; 9.8.4 documents of a monitoring or leak-detection system. Part 2, 2.8 is not reproduced (9.8.1). Independent review and engineering qualification remain. |
| 9.8.3 | Remediation Methods | Implemented, review pending | Immutable runs and reports; the 9.8.2(a)–(k) checklist by level from the run and the basis; 9.8.3 reasons per method; 9.8.4 documents of a monitoring or leak-detection system. Part 2, 2.8 is not reproduced (9.8.1). Independent review and engineering qualification remain. |
| 9.8.4 | In-Service Monitoring | Implemented, review pending | Immutable runs and reports; the 9.8.2(a)–(k) checklist by level from the run and the basis; 9.8.3 reasons per method; 9.8.4 documents of a monitoring or leak-detection system. Part 2, 2.8 is not reproduced (9.8.1). Independent review and engineering qualification remain. |
| 9.9 | Nomenclature | Reference only | Link technical basis, symbols and references to the procedures that use them; validate their use. |
| 9.10 | References | Reference only | Link technical basis, symbols and references to the procedures that use them; validate their use. |
| 9.11 | Tables | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |
| 9.12 | Figures | Reference only | Heading without requirements of its own; its sub-clauses, tables and figures are mapped individually. |

## Stress intensity (9B) and reference stress (9C) solutions

Each crack geometry needs a K solution (9B) and its paired reference-stress solution (9C).

| Geometry | Solution (9B) | Title | K status | Paired 9C | 9C status |
|---|---|---|---|---|---|
| Cylinders | KCECCE | Cylinder – Embedded Crack, Circumferential Direction – Elliptical Shape, Through-Wall Fourth Order Polynomial Stress Distribution | Implemented, review pending | RCECCE | Implemented, review pending |
| Cylinders | KCECCL | Cylinder – Embedded Crack, Circumferential Direction – 360 Degrees, Through-Wall Fourth Order Polynomial Stress Distribution | Implemented, review pending | RCECCL | Implemented, review pending |
| Cylinders | KCECLE | Cylinder – Embedded Crack, Longitudinal Direction – Elliptical Shape, Through-Wall Fourth Order Polynomial Stress Distribution | Implemented, review pending | RCECLE | Implemented, review pending |
| Cylinders | KCECLL | Cylinder – Embedded Crack, Longitudinal Direction – Infinite Length, Through-Wall Fourth Order Polynomial Stress Distribution | Implemented, review pending | RCECLL | Implemented, review pending |
| Cylinders | KCSCCE1 | Cylinder – Surface Crack, Circumferential Direction – Semi-Elliptical Shape, Internal Pressure and Net-Section Axial Force | Implemented, review pending | RCSCCE1 | Implemented, review pending |
| Cylinders | KCSCCE2 | Cylinder – Surface Crack, Circumferential Direction – Semi-Elliptical Shape, Through-Wall Fourth Order Polynomial Stress Distribution with a Net Section Bending Stress | Implemented, review pending | RCSCCE2 | Implemented, review pending |
| Cylinders | KCSCCE3 | Cylinder – Surface Crack, Circumferential Direction – Semi-Elliptical Shape, Through-Wall Arbitrary Stress Distribution | Implemented, review pending | RCSCCE3 | Implemented, review pending |
| Cylinders | KCSCCL1 | Cylinder – Surface Crack, Circumferential Direction – 360 Degrees, Pressure with A Net Section Axial Force and Bending Moment | Implemented, review pending | RCSCCL1 | Implemented, review pending |
| Cylinders | KCSCCL2 | Cylinder – Surface Crack, Circumferential Direction – 360 Degrees, Through-Wall Fourth Order Polynomial Stress Distribution | Implemented, review pending | RCSCCL2 | Implemented, review pending |
| Cylinders | KCSCCL3 | Cylinder – Surface Crack, Circumferential Direction – 360 Degrees, Through-Wall Arbitrary Stress Distribution | Implemented, review pending | RCSCCL3 | Implemented, review pending |
| Cylinders | KCSCLE1 | Cylinder – Surface Crack, Longitudinal Direction – Semi-Elliptical Shape, Internal Pressure | Implemented, review pending | RCSCLE1 | Implemented, review pending |
| Cylinders | KCSCLE2 | Cylinder – Surface Crack, Longitudinal Direction – Semi-Elliptical Shape, Through-Wall Fourth Order Polynomial Stress Distribution | Implemented, review pending | RCSCLE2 | Implemented, review pending |
| Cylinders | KCSCLE3 | Cylinder – Surface Crack, Longitudinal Direction – Semi-Elliptical Shape, Through-Wall Arbitrary Stress Distribution | Implemented, review pending | RCSCLE3 | Implemented, review pending |
| Cylinders | KCSCLL1 | Cylinder – Surface Crack, Longitudinal Direction – Infinite Length, Internal Pressure | Implemented, review pending | RCSCLL1 | Implemented, review pending |
| Cylinders | KCSCLL2 | Cylinder – Surface Crack, Longitudinal Direction – Infinite Length, Through-Wall Fourth Order Polynomial Stress Distribution | Implemented, review pending | RCSCLL2 | Implemented, review pending |
| Cylinders | KCSCLL3 | Cylinder – Surface Crack, Longitudinal Direction – Infinite Length, Through-Wall Arbitrary Stress Distribution | Implemented, review pending | RCSCLL3 | Implemented, review pending |
| Cylinders | KCTCC1 | Cylinder – Through-Wall Crack, Circumferential Direction, Through-Wall Membrane and Bending Stress | Implemented, review pending | RCTCC1 | Implemented, review pending |
| Cylinders | KCTCC2 | Cylinder – Through-Wall Crack, Circumferential Direction, Pressure with Net Section Axial Force and Bending Moment | Implemented, review pending | RCTCC2 | Implemented, review pending |
| Cylinders | KCTCL | Cylinder – Through-Wall Crack, Longitudinal Direction, Through-Wall Membrane and Bending Stress | Implemented, review pending | RCTCL | Implemented, review pending |
| Plates | KPECE1 | Plate – Embedded Crack, Elliptical Shape, Through-Wall Membrane and Bending Stress | Implemented, review pending | RPECE1 | Implemented, review pending |
| Plates | KPECE2 | Plate – Embedded Crack, Elliptical Shape, Through-Wall Fourth Order Polynomial Stress Distribution | Implemented, review pending | RPECE2 | Implemented, review pending |
| Plates | KPECL | Plate – Embedded Crack, Infinite Length, Through-Wall Fourth Order Polynomial Stress Distribution | Implemented, review pending | RPECL | Implemented, review pending |
| Plates | KPSCE1 | Plate – Surface Crack, Semi-Elliptical Shape, Through-wall Membrane and Bending Stress | Implemented, review pending | RPSCE1 | Implemented, review pending |
| Plates | KPSCE2 | Plate – Surface Cracks, Semi-Elliptical Shape, Through-Wall Fourth Order Polynomial Stress Distribution | Implemented, review pending | RPSCE2 | Implemented, review pending |
| Plates | KPSCE3 | Plate – Surface Crack, Semi-Elliptical Shape, Through-Wall Arbitrary Stress Distribution | Implemented, review pending | RPSCE3 | Implemented, review pending |
| Plates | KPSCL1 | Plate – Surface Crack, Infinite Length, Through-Wall Fourth Order Polynomial Stress Distribution | Implemented, review pending | RPSCL1 | Implemented, review pending |
| Plates | KPSCL2 | Plate – Surface Crack, Infinite Length, Through-Wall Arbitrary Stress Distribution | Implemented, review pending | RPSCL2 | Implemented, review pending |
| Plates | KPTC | KPTC Plate – Through-Wall Crack, Through-Wall Membrane and Bending Stress | Implemented, review pending | RPTC | Implemented, review pending |
| Spheres | KSECCE | Sphere – Embedded Crack, Circumferential Direction – Elliptical Shape, Through-Wall Fourth Order Polynomial Stress Distribution | Implemented, review pending | RSECCE | Implemented, review pending |
| Spheres | KSECCL | Sphere – Embedded Crack, Circumferential Direction – 360 Degrees, Through-Wall Fourth Order Polynomial Stress Distribution | Implemented, review pending | RSECCL | Implemented, review pending |
| Spheres | KSSCCE1 | Sphere – Surface Crack, Circumferential Direction – Semi-Elliptical Shape, Internal Pressure | Implemented, review pending | RSSCCE1 | Implemented, review pending |
| Spheres | KSSCCE2 | Sphere – Surface Crack, Circumferential Direction – Semi-Elliptical Shape, Through-Wall Fourth Order Polynomial Stress Distribution | Implemented, review pending | RSSCCE2 | Implemented, review pending |
| Spheres | KSSCCE3 | Sphere – Surface Crack, Circumferential Direction – Semi-Elliptical Shape, Through-Wall Arbitrary Stress Distribution | Implemented, review pending | RSSCCE3 | Implemented, review pending |
| Spheres | KSSCCL1 | Sphere – Surface Crack, Circumferential Direction – 360 Degrees, Internal Pressure | Implemented, review pending | RSSCCL1 | Implemented, review pending |
| Spheres | KSSCCL2 | Sphere – Surface Crack, Circumferential Direction – 360 Degrees, Through-Wall Fourth Order Polynomial Stress Distribution | Implemented, review pending | RSSCCL2 | Implemented, review pending |
| Spheres | KSSCCL3 | Sphere – Surface Crack, Circumferential Direction – 360 Degrees, Through-Wall Arbitrary Stress Distribution | Implemented, review pending | RSSCCL3 | Implemented, review pending |
| Spheres | KSTC | Sphere – Through-Wall Crack, Through-Wall Membrane and Bending Stress | Implemented, review pending | RSTC | Implemented, review pending |
| Plates with holes | KPHSC1 | Plate with Hole – Surface Crack in Hole, Semi-Elliptical Shape, Through-Wall Membrane Stress | Implemented, review pending | RPHSC1 | Implemented, review pending |
| Plates with holes | KPHSC2 | Plate with Hole, Corner Crack, Semi-Elliptical Shape, Through-Wall Membrane and Bending | Implemented, review pending | RPHSC2 | Implemented, review pending |
| Plates with holes | KPHTC1 | Plate with Hole – Through-Wall Single Edge Crack, Through-Wall Membrane and Bending Stress | Implemented, review pending | RPHTC1 | Implemented, review pending |
| Plates with holes | KPHTC2 | Plate with Hole – Through-Wall Double Edge Crack, Through-Wall Membrane and Bending Stress | Implemented, review pending | RPHTC2 | Implemented, review pending |
| Round bars and bolts | KBSC | Bolt, Surface Crack, Semi-Circular or Straight Front Shape, Membrane and Bending Stress | Implemented, review pending | RBSC | Implemented, review pending |
| Round bars and bolts | KBSCC | Round Bar, Surface Crack, Semi-Circular, Through-Wall Membrane and Bending Stress | Implemented, review pending | RBSCC | Implemented, review pending |
| Round bars and bolts | KBSCL | Round Bar, Surface Crack – 360 Degrees, Through-Wall Membrane and Bending Stress | Implemented, review pending | RBSCL | Implemented, review pending |
| Round bars and bolts | KBSCS | Round Bar – Surface Crack, Straight Front, Through-Wall Membrane and Bending Stress | Implemented, review pending | RBSCS | Implemented, review pending |
| Nozzles and branch connections | KNCC | Nozzle – Corner Crack, Radial Direction, Quarter-Circular Shape, Cubic Polynomial Stress at the Corner | Reference only | — | — |
| Nozzles and branch connections | KNCC1 | Nozzle – Corner Crack, Radial Direction, Quarter-Circular Shape, Membrane Stress at the Corner | Implemented, review pending | RNCC1 | Implemented, review pending |
| Nozzles and branch connections | KNCC2 | Nozzle – Corner Crack, Radial Direction, Quarter-Circular Shape, Cubic Polynomial Stress at the Corner | Implemented, review pending | RNCC2 | Implemented, review pending |
| Ring-stiffened cylinders | KRCSCCL1 | Ring-Stiffened Cylinder – Surface Crack at the Toe of One Fillet Weld, Circumferential Direction – 360 Degrees, Pressure Loading | Implemented, review pending | RRCSCCL1 | Implemented, review pending |
| Ring-stiffened cylinders | KRCSCCL2 | Ring-Stiffened Cylinder – Surface Crack at the Toe of Both Fillet Welds, Circumferential Direction – 360 Degrees, Pressure Loading | Implemented, review pending | RRCSCCL2 | Implemented, review pending |
| Fillet welds | KFWSCE1 | Cracks at Fillet Welds – Surface Crack at a Tee Joint, Semi-Elliptical Shape, Through-Wall Membrane and Bending Stress | Implemented, review pending | RFWSCE1 | Implemented, review pending |

51 of 51 K solutions are implemented in part; all others are not implemented.

## Tables and figures

| Area | Item | Title | Status |
|---|---|---|---|
| 9 | Figure 9.19 | . | Implemented, review pending |
| 9 | Table 9.1 | Data Required for the Assessment of a Crack-Like Flaw | Implemented, review pending |
| 9 | Table 9.2 | Reference Temperature for Use in a Level 1 Assessment | Implemented, review pending |
| 9 | Table 9.2M | Reference Temperature for Use in a Level 1 Assessment | Implemented, review pending |
| 9 | Table 9.3 | Plasticity Interaction Factor – Parameter 𝛏𝛏 as a Function of 𝐋𝐋𝐫𝐫 | Implemented, review pending |
| 9 | Figure 9.2 | Procedure for Defining an Effective Flaw Length on a Principal Stress Plane | Implemented, review pending |
| 9 | Figure 9.3 | Equivalent Mode I Crack Length as a Function of 𝜶𝜶 and the Stress Biaxiality Ratio | Implemented, review pending |
| 9 | Figure 9.4 | Procedure for Defining the Effective Depth of a Flaw that is Oriented at an Oblique Angle | Implemented, review pending |
| 9 | Figure 9.5 | Equivalent Mode I Crack Depth as a Function of the θ Angle. | Implemented, review pending |
| 9 | Figure 9.6 | Procedure for Treating Branched Cracking | Implemented, review pending |
| 9 | Figure 9.7 | Treatment of Multiple Crack-Like Flaws | Implemented, review pending |
| 9 | Figure 9.8 | (a) – Flaw Alignment and Combination Criteria – Alignment Criteria for Parallel Planar Flaws | Implemented, review pending |
| 9 | Figure 9.9 | Flaw Dimensions after Recategorization | Implemented, review pending |
| 9 | Figure 9.10 | Overview of the Assessment Procedures to Evaluate a Component | Implemented, review pending |
| 9 | Figure 9.11 | Overview of the Level 2 Assessment Procedure for a Non-Growing Crack-Like Flaw | Implemented, review pending |
| 9 | Figure 9.12 | Level 1 Assessment – Flat Plate | Implemented, review pending |
| 9 | Figure 9.12M | Level 1 Assessment – Flat Plate | Implemented, review pending |
| 9 | Figure 9.13 | Level 1 Assessment – Cylinder, Longitudinal Joint, Crack-Like Flaw Parallel to the Joint | Implemented, review pending |
| 9 | Figure 9.13M | Level 1 Assessment – Cylinder, Longitudinal Joint, Crack-Like Flaw Parallel to the Joint | Implemented, review pending |
| 9 | Figure 9.14 | Level 1 Assessment – Cylinder, Longitudinal Joint, Crack-Like Flaw | Implemented, review pending |
| 9 | Figure 9.14M | Level 1 Assessment – Cylinder, Longitudinal Joint, Crack-Like Flaw | Implemented, review pending |
| 9 | Figure 9.15 | Level 1 Assessment – Cylinder, Circumferential Joint, Crack-Like Flaw Parallel to the Joint | Implemented, review pending |
| 9 | Figure 9.15M | Level 1 Assessment – Cylinder, Circumferential Joint, Crack-Like Flaw | Implemented, review pending |
| 9 | Figure 9.16 | Level 1 Assessment – Cylinder, Circumferential Joint, Crack-Like Flaw | Implemented, review pending |
| 9 | Figure 9.16M | Level 1 Assessment – Cylinder, Circumferential Joint, Crack-Like Flaw | Implemented, review pending |
| 9 | Figure 9.17 | Level 1 Assessment – Sphere, Circumferential Joint, Crack-Like Flaw Parallel to the Joint | Implemented, review pending |
| 9 | Figure 9.17M | Level 1 Assessment – Sphere, Circumferential Joint, Crack-Like Flaw Parallel to the Joint | Implemented, review pending |
| 9 | Figure 9.18 | Level 1 Assessment – Sphere, Circumferential Joint, Crack-Like Flaw | Implemented, review pending |
| 9 | Figure 9.18M | Level 1 Assessment – Sphere, Circumferential Joint, Crack-Like Flaw | Implemented, review pending |
| 9 | Figure 9.20 | Ductile Tearing Analysis | Implemented, review pending |
| 9 | Figure 9.21 | Overview of the Assessment Procedures to Evaluate Growing Crack-Like Flaws | Implemented, review pending |
| 9 | Figure 9.22 | Methodology for Crack Growth Analysis | Implemented, review pending |
| 9 | Figure 9.23 | Leak-Before-Break for Flaws at or Near a Stress Concentration | Implemented, review pending |
| 9B | Table 9B.1 | Summary of Stress Intensity Factor Solutions | Implemented, review pending |
| 9B | Table 9B.2 | Influence Coefficients for an Infinite Length Surface Crack in a Plate (1) | Implemented, review pending |
| 9B | Table 9B.3 | Influence Coefficients for a Finite Length Surface Crack in a Plate | Implemented, review pending |
| 9B | Table 9B.4 | Influence Coefficients for an Embedded Crack of Infinite Length in a Plate | Implemented, review pending |
| 9B | Table 9B.5 | Influence Coefficients for an Embedded Crack of Finite Length in a Plate | Implemented, review pending |
| 9B | Table 9B.6 | Influence Coefficients for a Longitudinal Through-Wall Crack | Implemented, review pending |
| 9B | Table 9B.7 | Influence Coefficients for a Longitudinal Through-Wall Crack | Implemented, review pending |
| 9B | Table 9B.8 | Influence Coefficients for a Circumferential Through Wall Crack | Implemented, review pending |
| 9B | Table 9B.9 | Influence Coefficients for a Circumferential Through Wall Crack | Implemented, review pending |
| 9B | Table 9B.10 | Influence Coefficients for a Longitudinal Infinite Length Surface Crack | Implemented, review pending |
| 9B | Table 9B.11 | Influence Coefficients for a Circumferential 360° Surface Crack in a Cylindrical Shell | Implemented, review pending |
| 9B | Table 9B.12 | Influence Coefficients for a Longitudinal Semi-Elliptical Surface Crack | Implemented, review pending |
| 9B | Table 9B.13 | Influence Coefficients for a Longitudinal Semi-Elliptical Surface Crack | Implemented, review pending |
| 9B | Table 9B.14 | Influence Coefficients for a Circumferential Semi-Elliptical Surface Crack | Implemented, review pending |
| 9B | Table 9B.15 | Influence Coefficients for a Circumferential Semi-Elliptical Surface Crack | Implemented, review pending |
| 9B | Table 9B.16 | Influence Coefficients for a Circumferential Through Wall Crack | Implemented, review pending |
| 9B | Table 9B.17 | Influence Coefficients for a Circumferential Through Wall Crack | Implemented, review pending |
| 9B | Table 9B.18 | Influence Coefficients for a Circumferential 360° Surface Crack in a Spherical Shell | Implemented, review pending |
| 9B | Table 9B.19 | Influence Coefficients for a Circumferential Semi-Elliptical Surface Crack | Implemented, review pending |
| 9B | Table 9B.20 | Influence Coefficients for a Circumferential Semi-Elliptical Surface Crack | Implemented, review pending |
| 9B | Table 9B.21 | Coefficients for One and Two Cracks at the Toe of a Fillet Weld of a Ring | Implemented, review pending |
| 9B | Table 9B.22 | Parameters for Mk-Factors – Surface Crack at Tee Joint, Semi-Elliptical Shape, | Implemented, review pending |
| 9B | Figure 9B.1 | Plate – Through Wall Crack | Implemented, review pending |
| 9B | Figure 9B.2 | Plate – Surface Crack, Semi-Elliptical Shape | Implemented, review pending |
| 9B | Figure 9B.3 | Plate – Embedded Crack, Elliptical Shape | Implemented, review pending |
| 9B | Figure 9B.4 | Plate – Embedded Crack Re-Characterization | Implemented, review pending |
| 9B | Figure 9B.5 | Plate – Embedded Crack, Definition of Membrane and Bending Stress | Implemented, review pending |
| 9B | Figure 9B.6 | Plate – Embedded Cracks, Sign Convention for Bending Stress Distribution | Implemented, review pending |
| 9B | Figure 9B.7 | Plate With Hole – Through-wall Single Edge Crack | Implemented, review pending |
| 9B | Figure 9B.8 | Plate With Hole – Through-wall Double Edge Crack | Implemented, review pending |
| 9B | Figure 9B.10 | Plate With Hole – Corner Crack, Semi-Elliptical Shape | Implemented, review pending |
| 9B | Figure 9B.9 | Plate With Hole – Surface Crack, Semi-Elliptical Shape | Implemented, review pending |
| 9B | Figure 9B.11 | Cylinder – Through-wall Crack, Longitudinal Direction | Implemented, review pending |
| 9B | Figure 9B.12 | Cylinder – Through-wall Crack, Circumferential Direction | Implemented, review pending |
| 9B | Figure 9B.13 | Cylinder – Surface Crack, Longitudinal Direction, Infinite Length | Implemented, review pending |
| 9B | Figure 9B.14 | Cylinder – Surface Crack, Circumferential Direction, 360 Degrees | Implemented, review pending |
| 9B | Figure 9B.15 | Cylinder – Surface Crack, Longitudinal Direction – Semi-Elliptical Shape | Implemented, review pending |
| 9B | Figure 9B.16 | Cylinder – Surface Crack, Circumferential Direction, Semi-Elliptical Shape | Implemented, review pending |
| 9B | Figure 9B.17 | Cylinder – Embedded Crack, Longitudinal Direction, Infinite Length | Implemented, review pending |
| 9B | Figure 9B.18 | Cylinder – Embedded Crack, Circumferential Direction – 360 Degrees | Implemented, review pending |
| 9B | Figure 9B.19 | Cylinder – Embedded Crack, Longitudinal Direction, Elliptical Shape | Implemented, review pending |
| 9B | Figure 9B.20 | Cylinder – Embedded Crack, Circumferential Direction, Elliptical Shape | Implemented, review pending |
| 9B | Figure 9B.21 | Sphere – Through-wall Crack | Implemented, review pending |
| 9B | Figure 9B.22 | Sphere – Surface Crack, Circumferential Direction, 360 Degrees | Implemented, review pending |
| 9B | Figure 9B.23 | Sphere – Surface Crack, Circumferential Direction, Semi-Elliptical Shape | Implemented, review pending |
| 9B | Figure 9B.24 | Sphere – Embedded Crack, Circumferential Direction, 360 Degrees | Implemented, review pending |
| 9B | Figure 9B.25 | Sphere – Embedded Crack, Circumferential Direction, Elliptical Shape | Implemented, review pending |
| 9B | Figure 9B.26 | Cracks At Nozzles And Piping Branch Connections | Implemented, review pending |
| 9B | Figure 9B.27 | Nozzle Corner Cracks | Implemented, review pending |
| 9B | Figure 9B.28 | Ring Stiffened Cylinders – Edge Cracks At Fillet Welds | Implemented, review pending |
| 9B | Figure 9B.29 | Cracks At Sleeve Reinforced Cylinders | Implemented, review pending |
| 9B | Figure 9B.30 | Round Bar – Surface Crack, 360 Degrees | Implemented, review pending |
| 9B | Figure 9B.31 | Round Bar – Surface Crack | Implemented, review pending |
| 9B | Figure 9B.32 | Bolt – Surface Crack | Implemented, review pending |
| 9B | Figure 9B.33 | Crack At Fillet Weld – Surface Crack, Semi-Elliptical Shape | Implemented, review pending |
| 9C | Table 9C.1 | Reference Stress Geometry Factor – Infinite Length Axial Crack in a Cylinder | Implemented, review pending |
| 9C | Table 9C.2 | Reference Stress Geometry Factor – Semi-Elliptical Axial Surface Crack in a Cylinder | Implemented, review pending |
| 9C | Table 9C.3 | Reference Stress Geometry Factor – 360° Circumferential Surface Crack in a Cylinder | Implemented, review pending |
| 9C | Table 9C.4 | Reference Stress Geometry Factor – Semi-Elliptical Circumferential Surface Crack | Implemented, review pending |
| 9C | Figure 9C.1 | Failure Regions on the Failure Assessment Diagram | Implemented, review pending |
| 9D | Figure 9D.10 | ): | Implemented, review pending |
| 9D | Table 9D.1 | Heat Input Based on Welding Process | Implemented, review pending |
| 9D | Table 9D.1M | Heat Input Based on Welding Process | Implemented, review pending |
| 9D | Figure 9D.1 | Weld Locations and Stress Directions in a Cylindrical Shell | Implemented, review pending |
| 9D | Figure 9D.2 | Residual Stress Through-Wall Distributions for Full Penetration Circumferential Welds in | Implemented, review pending |
| 9D | Figure 9D.3 | Residual Stress Variation for Full Penetration Circumferential Welds in Piping and | Implemented, review pending |
| 9D | Figure 9D.4 | Residual Stress Through-Wall Distributions for Full Penetration Longitudinal Welds | Implemented, review pending |
| 9D | Figure 9D.5 | Residual Stress Variation for Full Penetration Longitudinal Welds in Piping | Implemented, review pending |
| 9D | Figure 9D.6 | Weld Locations and Stress Directions in a Spherical Shell or Formed Head | Implemented, review pending |
| 9D | Figure 9D.7 | Corner Joint (Nozzle Attachment) Illustration and Stress Direction Definitions | Implemented, review pending |
| 9D | Figure 9D.8 | Corner Joint (Nozzle Attachment) Weld Locations | Implemented, review pending |
| 9D | Figure 9D.9 | Residual Stress Through-Wall Distributions for Corner Joint Weld Locations | Implemented, review pending |
| 9D | Figure 9D.11 | Residual Stress Through-Wall Distributions for Piping Branch Connections | Implemented, review pending |
| 9D | Figure 9D.12 | Weld Locations and Stress Directions in a Tee Joint | Implemented, review pending |
| 9D | Figure 9D.13 | Residual Stress Through-Wall Distributions for Fillet Welds at a Tee Joint – Main Plate | Implemented, review pending |
| 9D | Figure 9D.14 | Residual Stress Through-Wall Distributions for Fillet Welds at a Tee Joint – Stay Plate | Implemented, review pending |
| 9D | Figure 9D.15 | Residual Stress Variation for Fillet Welds at a Tee Joint with Distance from Weld | Implemented, review pending |
| 9D | Figure 9D.16 | Residual Stress Through-Wall Distributions for Repair Welds | Implemented, review pending |
| 9E | Table 9E.1 | Fitting Coefficients for Non-Dimensional COA for a Through-Wall Axial Crack | Implemented, review pending |
| 9E | Table 9E.2 | Fitting Coefficients for Non-Dimensional COA for a Through-Wall Axial Crack | Implemented, review pending |
| 9E | Table 9E.3 | Fitting Coefficients for Non-Dimensional COA for a Through-Wall Circumferential | Implemented, review pending |
| 9E | Table 9E.4 | Fitting Coefficients for Non-Dimensional COA for a Through-Wall Circumferential Crack | Implemented, review pending |
| 9E | Table 9E.5 | Fitting Coefficients for Non-Dimensional COA for a Through-Wall Meridional Crack | Implemented, review pending |
| 9E | Table 9E.6 | Fitting Coefficients for Non-Dimensional COA for a Through-Wall Meridional Crack | Implemented, review pending |
| 9F | Table 9F.1 | Equivalent to the Minimum of Three Tests | Implemented, review pending |
| 9F | Table 9F.2 | 𝑱𝑱𝒄𝒄 (1) and 𝒅𝒅𝑱𝑱 𝒅𝒅𝒅𝒅 | Implemented, review pending |
| 9F | Table 9F.2M | 𝑱𝑱𝒄𝒄 (1) and 𝒅𝒅𝑱𝑱 𝒅𝒅𝒅𝒅 | Implemented, review pending |
| 9F | Table 9F.3 | JR Tearing Resistance Curve Data (see reference [17]) | Implemented, review pending |
| 9F | Table 9F.3M | JR Tearing Resistance Curve Data (see reference [17]) | Implemented, review pending |
| 9F | Table 9F.4 | Constants for Paris Crack Growth Equations from Barsom – Upper Bound Data | Implemented, review pending |
| 9F | Table 9F.4M | Constants for Paris Crack Growth Equations from Barsom – Upper Bound Data | Implemented, review pending |
| 9F | Table 9F.5 | Constants for Crack Growth Equations for Welded Joints (see reference [24]) | Implemented, review pending |
| 9F | Table 9F.5M | Constants for Crack Growth Equations for Welded Joints (see reference [24]) | Implemented, review pending |
| 9F | Table 9F.6 | Constants for Paris Crack Growth Equations from BS 7910 for Screening – Upper | Implemented, review pending |
| 9F | Table 9F.6M | Constants for Paris Crack Growth Equations from BS 7910for Screening– Upper | Implemented, review pending |
| 9F | Table 9F.7 | Two Stage Paris Crack Growth Constants from BS 7910 – Upper Bound Data | Implemented, review pending |
| 9F | Table 9F.7M | Two Stage Paris Crack Growth Constants from BS 7910 – Upper Bound Data | Implemented, review pending |
| 9F | Table 9F.8 | Threshold Values for Use with Crack Growth Constants in Table 9F.7 (see reference [4]) | Implemented, review pending |
| 9F | Table 9F.8M | Threshold Values for Use with Crack Growth Constants in Table 9F.7M | Implemented, review pending |
| 9F | Table 9F.9 | Sampling of Line Pipe Fatigue Crack Growth Parameter from API RP 1176 – Upper | Implemented, review pending |
| 9F | Table 9F.9M | Sampling of Line Pipe Fatigue Crack Growth Parameter from API RP 1176 – Upper | Implemented, review pending |
| 9F | Table 9F.10 | Hydrogen Assisted Crack Growth Data – Upper Bound Data (see references [26]-[27]) | Implemented, review pending |
| 9F | Table 9F.10M | Hydrogen Assisted Crack Growth Data – Upper Bound Data (see references [26]-[27]) | Implemented, review pending |
| 9F | Figure 9F.1 | Curve Fitting of Charpy Data | Implemented, review pending |
| 9F | Figure 9F.2 | Fracture Toughness Indexing Approach | Implemented, review pending |
| 9F | Figure 9F.3 | Lower-Bound Fracture Toughness Curves for Ferritic Steels | Implemented, review pending |
| 9F | Figure 9F.3M | Lower-Bound Fracture Toughness Curves for Ferritic Steels | Implemented, review pending |
| 9F | Figure 9F.4 | The Fracture Toughness Master Curve | Implemented, review pending |
| 9F | Figure 9F.5 | The Fracture Toughness Master Curve (KJc) Dynamic Curve (K1d) and Arrest Curve (K1a) | Implemented, review pending |
| 9F | Figure 9F.6 | The Principal and Possible Transients of the Warm Prestress (𝑾𝑾𝑴𝑴𝑾𝑾) Effect | Implemented, review pending |
| 9F | Figure 9F.7 | Crack Growth Behavior – Fatigue | Implemented, review pending |
| 9F | Figure 9F.8 | Crack Growth Behavior – Stress Corrosion Cracking and HAC | Implemented, review pending |
| 9F | Figure 9F.9 | Crack Growth Behavior – Corrosion Fatigue | Implemented, review pending |

Annex tables and figures not listed above: .

## Annexes 9D, 9E and 9F by clause

| Clause | Title | Status | Remaining |
|---|---|---|---|
| 9D.1 | General | Implemented, review pending (guidance) | Scope stated at the point of use: the Annex 9D distribution is the residual-stress input of the Part 9 assessment and feeds the plasticity interaction factor Φ through the residual K (9.4.3.2). Independent review of the implementation remains. |
| 9D.2 | Applicability and Limitations | Implemented, review pending (guidance) | The six joint configurations of 9D.2.1 (cylinder, sphere/head, storage tank, corner, tee, repair) are the selectable welds of the Annex 9D profile (9D.5–9D.12), for in-service and new joints alike. Independent review of the implementation remains. |
| 9D.3 | Data Requirements and Definition of Variables | Implemented, review pending (guidance) | Required data (material, yield, thickness, weld type and joint configuration) are the inputs of the Annex 9D profile; the optional data (heat input, PWHT, pressure test) refine it when entered. Independent review of the implementation remains. |
| 9D.4 | Residual Stress Distribution Modifying Factors | Implemented, review pending (calculation) | Uniform PWHT values 0.2σys_r (perpendicular, 9D.3) and 0.3σys_r (parallel, 9D.4) for every joint; as-welded unless PWHT is established; PWHT and pressure test never combined. Independent review of the implementation remains. |
| 9D.5 | Full Penetration Circumferential Welds in Piping & Pressure Vessel Cylindrical Shells | Implemented, review pending (calculation) | Girth weld, stress perpendicular to the seam: the heat-input class from q = I·V/u (9D.5/9D.6), q entered or Table 9D.1, the three distributions (9D.7–9D.9) and the attenuation of 9D.5.1(c) with the thin-wall reversal (9D.10–9D.13). Independent review of the implementation remains. |
| 9D.6 | Full Penetration Longitudinal Welds in Piping & Pressure Vessel Cylindrical Shells | Implemented, review pending (calculation) | Longitudinal seam: Eq. 9D.22 perpendicular with the 9D.23/9D.24 attenuation, Eq. 9D.25 parallel with 9D.26/9D.27. Independent review of the implementation remains. |
| 9D.7 | Full Penetration Circumferential Welds in Spheres and Pressure Vessel Heads | Implemented, review pending (calculation) | Spheres and heads: the girth equations (9D.5.1/9D.5.2) for circumferential welds with the chord radius rc in the 9D.5.1(c) attenuation, the seam equations (9D.6.1/9D.6.2) for meridional welds, each clause labelled with its cylinder source. Independent review of the implementation remains. |
| 9D.10 | Full Penetration Welds at Corner Joints (Nozzles or Piping Branch Connections) | Implemented, review pending (calculation) | Corner joints at nozzles: Eq. 9D.28 (perpendicular) and 9D.36 (parallel) with the set-in, set-on and reinforcing-pad attenuations (9D.29–9D.44, Ls by 9D.31–9D.33); the pad sum rule of 9D.10.3.1(b) stated; the 9D.11 alternative for thick shells not applied (EDR-C53 family). Independent review of the implementation remains. |
| 9D.8 | Full Penetration Meridional (Seam) Welds in Spheres and Pressure Vessel Heads | Implemented, review pending (calculation) | Spheres and heads: the girth equations (9D.5.1/9D.5.2) for circumferential welds with the chord radius rc in the 9D.5.1(c) attenuation, the seam equations (9D.6.1/9D.6.2) for meridional welds, each clause labelled with its cylinder source. Independent review of the implementation remains. |
| 9D.9 | Full Penetration Welds in Storage Tanks | Implemented, review pending (calculation) | Storage tanks: the 9D.6 seam distributions for every course weld, vertical and horizontal. Independent review of the implementation remains. |
| 9D.11 | Full Penetration and Fillet Welds at a Tee Joint | Implemented, review pending (calculation) | Tee joints: main plate Eqs. 9D.49–9D.57 (two-piece, fitted over the thickness or the crack face) and stay plate 9D.60–9D.63 by thickness, the same distribution parallel to the weld, attenuation 9D.58/9D.59. Independent review of the implementation remains. |
| 9D.12 | Repair Welds | Implemented, review pending (calculation) | Repair welds: Eqs. 9D.64/9D.65 from the last repair pass for a dominant repair, the original distribution modified by yield over the repair depth otherwise, attenuation of the original joint; the same distribution parallel to the weld. Independent review of the implementation remains. |
| 9D.13 | Welding Simulation-Based Stress Distributions | Implemented, review pending (guidance) | The verification, validation and simplified-method conditions of 9D.13 are stated with every simulation-based residual profile (basis welding_simulation) and printed in the report; the product performs no simulation (EDR-C125). Independent review of the implementation remains. |
| 9D.14 | Nomenclature | Reference only (reference) | Link technical basis, symbols and references to the procedures that use them; validate their use. |
| 9D.15 | References | Reference only (reference) | Link technical basis, symbols and references to the procedures that use them; validate their use. |
| 9D.16 | Tables | Reference only (reference) | Section headings for the Annex tables and figures (covered under their own identifiers). |
| 9D.17 | Figures | Reference only (reference) | Section headings for the Annex tables and figures (covered under their own identifiers). |
| 9E.1 | Introduction | Implemented, review pending (guidance) | Scope (elastic and plastic COA for cylinders and spheres under membrane, bending and pressure, reference [1]) and the overview are stated on every result; the alternative methods of references [2]–[6] are not implemented. Independent review of the implementation and of the Ri/t interpolation (EDR-B06–B08) remains. |
| 9F.1 | General | Implemented, review pending (guidance) | Statements recorded with every Charpy & toughness result; the Master Curve fit of more than ten results is Annex 9F.4 (0.98.16). |
| 9F.2 | Charpy V-Notch Impact Energy | Implemented, review pending (guidance) | Section heading; the 9F.2.1–9F.2.4 items are declared separately. |
| 9F.3 | Fracture Toughness | Implemented, review pending (calculation) | Independent review of the printed forms against the rendered pages; nothing here evaluates acceptance. |
| 9F.4 | Fracture Toughness Estimation for an FFS Assessment | Implemented, review pending (guidance) | Statements recorded with every toughness-estimation result; the 9F.4.10.4 conditions are confirmed by the engineer. |
| 9F.5 | Material Data for Crack Growth Calculations | Implemented, review pending (guidance) | Statements recorded with every crack-growth-law result; the VIII-3, XI, RSE-M and NASGRO data sets are stated, not reproduced. |
| 9F.6 | Nomenclature | Reference only (reference) | Link technical basis, symbols and references to the procedures that use them; validate their use. |
| 9F.7 | References | Reference only (reference) | Link technical basis, symbols and references to the procedures that use them; validate their use. |
| 9F.8 | Tables | Reference only (reference) | "Tables" index heading: every table of the annex is declared individually (data mode); the heading itself carries no procedure. |
| 9F.9 | Figures | Reference only (reference) | "Figures" index heading: every figure of the annex is declared individually (figure or guidance mode); the heading itself carries no procedure. |

## Largest gaps and recommended order

**From 0.98.3 the order is the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md)** (owner decision of 19 October 2026): 9E (done), stress analysis and surface correction (9B.1–9B.2, 9C.1–9C.2), plates, holes, cylinders, spheres, the remaining 9B/9C families, weight functions, Annex 9D, Annex 9F in three parts, then the Annex 9A validation records. The earlier order below is kept as history.

1. **Cylinder circumferential surface cracks**: KCSCCE1/2 and KCSCCL1/2 are in the tool (0.42.0) and saved assessments/reports (0.43.0); KCSCCE3/KCSCCL3 are in the 9B.14 tool since 0.59.0; remaining are the 9C.14 heavy-wall reference stress and the girth-weld residual profile for a circumferential flaw.
2. **Remaining-life workflow (9.5.1)**: STEPs 1–7 are in saved assessments since 0.44.0 (fatigue, corrosion fatigue, SCC, HAC); remaining are the Level 3 assessment, 9.5.1.3 (VIII-3 KD-4) and the other 9F.5.2 laws.
3. **Spheres**: KSTC, KSSCCL1/2 and KSSCCE1/2 are in the tool (0.45.0) and saved assessments/reports (0.46.0); KSSCCL3/KSSCCE3 are in the 9B.14 tool since 0.59.0; remaining are the 9D.7/9D.8 residual profiles. **Flat plates**: KPTC, KPSCL1 and KPSCE1/2 are in the tool (0.47.0) and saved assessments/reports (0.48.0); KPSCL2/KPSCE3 are in the 9B.14 tool since 0.59.0; remaining are the Table 9B.3 fits.
4. **Embedded cracks**: KPECL, KPECE1/2 and the cylinder/sphere embedded identifiers are in the tool (0.49.0) and saved assessments/reports (0.50.0); remaining are remaining-life growth with surface recategorization (9.3.6.6) and a source check of the Eq. 9B.86 sign (EDR-A19).
5. **Nozzles**: KNCC1/KNCC2 with RNCC1/RNCC2 (corner crack G) are in the tool (0.51.0) and saved assessments/reports (0.52.0), with a 9B.8.3 guide mapping cracks A–F to the implemented cylinder/plate solutions. **Round bars and bolts**: KBSCL, KBSCS, KBSCC and KBSC with RBSCL/RBSCS/RBSCC/RBSC are in the tool (0.53.0) and saved assessments/reports (0.54.0). **Ring-stiffened cylinders**: KRCSCCL1/2 with Table 9B.21 are in the tool (0.55.0) and saved assessments/reports (0.56.0) (internal ring, internal pressure). **Fillet welds**: KFWSCE1/RFWSCE1 (Table 9B.22) are in the tool (0.57.0) and saved assessments/reports (0.58.0). **Plates with holes**: KPHTC1/2 and KPHSC1/2 with the 9C.4 reference stresses are in the tool (0.60.0). The external ring under vacuum (9B.9.1.2(f)) is a ring-tool configuration and the pointer clauses (sleeves 9B.10/9C.10, clad 9B.13/9C.13, general tees 9B.12.2/9C.12.1.3) are served by guide tables mapping them to the implemented tabs (0.61.0, EDR-C77/C78). The Annex 9D.10 corner-joint and branch-connection residual profiles are Annex 9D options in saved assessments (0.62.0, EDR-C79). The Level 3 scope is assessed and recorded in docs/LEVEL3_SCOPE.md (0.63.0, EDR-C80): Method B (material-specific FAD) is the recommended next Level 3 increment if wanted; C/D/E are out of scope or deferred.
6. **Level 3** (9.4.4): scoped in docs/LEVEL3_SCOPE.md (EDR-C80). Method B material-specific FAD is closed-form and implementable; Method D tearing follows it; C (Annex 9G) and E (external procedures) are out of scope.
7. **Annex 9D** residual stress for the remaining joint types (circumferential and fillet welds in the tee sense of 9D.11, spheres 9D.7/9D.8 profiles in assessments, repairs beyond 9D.12); the 9D.10 corner joints and branch connections are in (0.62.0).
8. **Remediation (9.6), in-service monitoring (9.7)** and the data requirements of 9.3 as guided workflows and report sections.
9. **Leak rate and leak detection** for leak-before-break (needs Annex 9A references not in the source set).

## Known inventory reconciliation items

- The inventory does not roll parent clauses up (for example 9.5.1 and 9F.5 are "not implemented" while their sub-clauses are partial); this page shows such parents as "Partial (in sub-items)" and names the implemented sub-items.
- "Mapping pending" equations inside implemented methods (for example 9B.5.11 and 9C.5.11) are implemented by the engine but not individually linked; they are counted separately from confirmed gaps.
- Part 3 (brittle fracture) and Annex 2C used by the component pages are outside this Part 9 inventory.

