# Complete Part 9 and Annex A–F source inventory

The delivery target is every in-scope Part 9/Annex 9A–9F procedure and the dependencies required to apply it. This inventory enumerates **1,652 source identifiers** across PDF pages 455–936 and assigns delivery packages, current implementation status, source locations, remaining work and validation requirements. It is a backlog, not a claim that all methods execute today.

The complete machine-readable record is [coverage_2021.json](../backend/ffs/data/coverage_2021.json). It is also available in **Reference library → Download complete coverage inventory JSON**. Source publication status is unverified; no complete assessment method is qualified.

## Source enumeration

| Area | PDF pages | Clauses | Equations | Tables | Figures | Solution IDs |
|---|---|---:|---:|---:|---:|---:|
| 9 | 455–520 | 100 | 23 | 4 | 30 | 0 |
| 9A | 521–524 | 2 | 0 | 0 | 0 | 0 |
| 9B | 525–772 | 194 | 300 | 22 | 33 | 51 |
| 9C | 773–818 | 200 | 124 | 4 | 1 | 50 |
| 9D | 819–858 | 70 | 65 | 2 | 16 | 0 |
| 9E | 859–870 | 22 | 32 | 6 | 0 | 0 |
| 9F | 871–936 | 94 | 178 | 19 | 10 | 0 |

Totals: **682 clauses, 722 equations, 57 tables, 90 figures and 101 solution identifiers**. The named solution index contains 50 SIF/reference-stress pairs plus the source’s KNCC/KNCC2 naming discrepancy. Families without a named code remain represented by their clauses and packages. Annex 9A supplies technical basis rather than a separate calculation family.

The inventory reconciles 254 contents headings against body headings with no contents-only omissions, and checks every continuous equation sequence: 9.1–23, 9B.1–300, 9C.1–124, 9D.1–65, 9E.1–32 and 9F.1–178. It retains lettered table/figure identifiers. The source copy names 9B.8.2 as KNCC in the body but KNCC2 in Table 9B.1; both are retained for review.

Clauses include their unnumbered subparagraphs. Individual prose-rule decomposition, mandatory/optional dependency classification, transitive dependencies and equation-to-code qualification remain open. An equation marked `mapping_pending` may already be partly calculated by the engine; its individual evidence mapping has not been completed. Source occurrences are listed in `pdf_pages`; `definition_pdf_page` is supplied only where a standalone equation label was identified. Source descriptions may be first-line excerpts. Claude independently reconciled the equation labels and named-method inventory in the 0.14.0 review. Inventory **1.0.1** fixes the reported subclause statuses and heading locations. Claude’s §10 follow-up independently verified the 41 status changes, five heading locations, ten equation parent links and two package assignments; F2/F3 are closed. Engineering qualification remains open.

## Status and location corrections — inventory 1.0.1

A partial parent no longer marks its children partial. Each partial clause now has an explicit executable mapping and remaining-work note. Eligibility, Annex 9H constraint, limiting-flaw-size, branched/multiple-flaw, recharacterization, remediation and monitoring procedures remain `not_implemented`. Capturing supplied dimensions does not implement sizing rules. Formula headings that cite “References” are no longer mistaken for reference-only sections.

The parser now rejects line-wrapped cross-references and sentence-ending clause references. Corrected heading locations are 9B.14.3 → PDF 567, 9B.5 → 545, 9F.4.7.2 → 893, 9.10 → 483 and 9F.3 → 878. This also corrects ten equation parent links and two corresponding delivery-package assignments. All 1,652 identifiers, 722 equation labels and 101 named solution IDs remain present.

Inventory 1.0.1 status counts: 871 `not_implemented`, 32 `partial` (28 clauses plus four method IDs), 722 `mapping_pending`, 24 `reference_only` and three `implemented_pending_review`. These counts are not an engineering completion percentage. Interpolation approval and full applicability remain open after independent software/numerical review.

## Engine through-wall and LBB — inventory 1.22.0

Application 0.36.0 / engine 0.20.0 records engine use in the 9B.5.1, KCTCL/RCTCL and 9.5.2 notes. Status counts are unchanged from 1.21.0.

## Circumferential through-wall — inventory 1.21.0

Application 0.35.0 maps 9B.5.2, 9B.5.3, 9C.5.2, 9C.5.3 and their subclauses, KCTCC1/2 and RCTCC1/2 (partial), equations 9B.162–9B.175 (except 9B.163), 9C.51–9C.63, 9C.99 and 9C.100 (partial) and Tables 9B.8/9B.9 (implemented pending review). Current counts: **772 not implemented, 280 partial, 556 mapping pending, 24 reference only and twenty implemented pending review**.

## Leak-before-break — inventory 1.20.0

Application 0.34.0 maps 9.5.2, 9.5.2.1–9.5.2.5 and 9.5.2.7 (partial) and Eq. 9.21 (partial); 9.5.2.6 (leak rate) remains not implemented. Counts at 1.20.0: **789 not implemented, 237 partial, 584 mapping pending, 24 reference only and eighteen implemented pending review**.

## Through-wall longitudinal crack — inventory 1.19.0

Application 0.33.0 maps 9B.5.1, 9B.5.1.1, 9B.5.1.2, 9C.5.1, 9C.5.1.1, 9C.5.1.2 and KCTCL/RCTCL (partial), equations 9B.157, 9B.159–9B.161 and 9C.47 (partial) and Tables 9B.6/9B.7 (implemented pending review). Counts at 1.19.0: **796 not implemented, 229 partial, 585 mapping pending, 24 reference only and eighteen implemented pending review**.

## Repair basis — inventory 1.18.0

Application 0.32.0 / engine 0.18.0 updates the 9D.12 and 9D.12.1 notes for the original-modified basis. Status counts are unchanged from 1.17.0.

## Repair-weld residual stress — inventory 1.17.0

Application 0.31.0 / engine 0.17.0 maps 9D.12, 9D.12.1 and 9D.12.2 (partial) and equations 9D.64/9D.65 (partial). Counts at 1.17.0: **806 not implemented, 216 partial, 590 mapping pending, 24 reference only and sixteen implemented pending review**.

## Variable-amplitude growth — inventory 1.16.0

Application 0.30.0 maps 9.5.1.1 (partial, item (e)) and extends the 9.5.1.2 note. Counts at 1.16.0: **809 not implemented, 211 partial, 592 mapping pending, 24 reference only and sixteen implemented pending review**.

## Infinite-length engine selection — inventory 1.15.0

Application 0.29.0 / engine 0.16.0 records engine selection of KCSCLL1/KCSCLL2 in the 9B.5.4, 9B.5.5 and solution-row notes. Status counts are unchanged from 1.14.0.

## Infinite-length crack polynomial mapping — inventory 1.14.0

Application 0.28.0 maps 9B.5.5, 9B.5.5.1, 9B.5.5.2, 9C.5.5, 9C.5.5.1, 9C.5.5.2 and KCSCLL2/RCSCLL2 (partial) and equations 9C.4/9C.5 (partial). Current counts: **810 not implemented, 210 partial, 592 mapping pending, 24 reference only and sixteen implemented pending review**.

## Infinite-length crack mapping — inventory 1.13.0

Application 0.27.0 maps 9B.5.4, 9B.5.4.1, 9B.5.4.2, 9C.5.4, 9C.5.4.1, 9C.5.4.2 and KCSCLL1/RCSCLL1 (partial), equations 9B.176–9B.178, 9C.50 and 9C.64–9C.66 (partial) and Tables 9B.10/9C.1 (implemented pending review). Counts at 1.13.0: **818 not implemented, 200 partial, 594 mapping pending, 24 reference only and sixteen implemented pending review**.

## Sphere COA mapping — inventory 1.12.0

Application 0.26.0 maps 9E.2.3, 9E.2.3.1 and 9E.2.3.2 (partial), equations 9E.22–9E.30 (partial) and Tables 9E.5/9E.6 (implemented pending review). Counts at 1.12.0: **828 not implemented, 185 partial, 601 mapping pending, 24 reference only and fourteen implemented pending review**.

## Remaining-life and circumferential COA mapping — inventory 1.11.0

Application 0.25.0 maps 9.5.1.2, 9E.2.2 and 9E.2.2.1–9E.2.2.3 (partial), equations 9E.10–9E.21 (partial) and Tables 9E.3/9E.4 (implemented pending review). Current counts: **833 not implemented, 173 partial, 610 mapping pending, 24 reference only and twelve implemented pending review**.

## Crack growth mapping — inventory 1.10.0

Application 0.24.0 maps 9F.5.2.2–9F.5.2.4 and 9F.5.3.5–9F.5.3.6 (partial), equations 9F.134–9F.136, 9F.140/9F.141 and 9F.144–9F.146 (partial) and Tables 9F.4/9F.4M/9F.5/9F.5M (implemented pending review). Current counts: **840 not implemented, 156 partial, 622 mapping pending, 24 reference only and ten implemented pending review**.

## Multiple-flaw mapping — inventory 1.9.0

Application 0.23.0 maps 9.3.6.5 (partial) to `backend/ffs/multiple_flaws.py`. Current counts: **849 not implemented, 143 partial, 630 mapping pending, 24 reference only and six implemented pending review**.

## Master Curve T0 mapping — inventory 1.8.0

Application 0.22.0 extends 9F.4.3.2 to Options A–D and maps equations 9F.54–9F.85 (partial). Current counts: **850 not implemented, 142 partial, 630 mapping pending, 24 reference only and six implemented pending review**.

## Master Curve mapping — inventory 1.7.0

Application 0.21.0 maps 9F.4.3, 9F.4.3.2, 9F.4.3.3 and 9F.4.4.2 (partial) and equations 9F.54–9F.59 and 9F.83–9F.85 (partial). Current counts: **850 not implemented, 119 partial, 653 mapping pending, 24 reference only and six implemented pending review**.

## Annex 9E mapping — inventory 1.6.0

Application 0.20.0 maps 9E.2.1, 9E.2.1.1, 9E.2.1.2 and 9E.2.4 (partial), equations 9E.1–9E.9, 9E.31 and 9E.32 (partial) and Tables 9E.1/9E.2 (implemented pending review) to `backend/ffs/coa.py`. Current counts: **854 not implemented, 106 partial, 662 mapping pending, 24 reference only and six implemented pending review**.

## Annex 9D mapping — inventory 1.5.0

Application 0.19.0 maps 9D.2.6, 9D.3.3, 9D.4.1, 9D.5.2 and 9D.6.1 (partial) and equations 9D.1–9D.4 and 9D.14–9D.24 (partial) to `backend/ffs/residual_9d.py`. Current counts: **860 not implemented, 91 partial, 673 mapping pending, 24 reference only and four implemented pending review**.

## Characterization mapping — inventory 1.4.0

Application 0.18.0 maps 9.3.6, 9.3.6.2, 9.3.6.3 and 9.3.6.6 (partial) and equations 9.1–9.7 and 9.10 (partial) to `backend/ffs/characterization.py`. Current counts: **863 not implemented, 73 partial, 688 mapping pending, 24 reference only and four implemented pending review**.

## Heavy-wall mapping — inventory 1.3.0

Application 0.17.0 maps 9C.14 and 9C.14.1 (partial), Eq. 9C.124 (partial) and Table 9C.2 (implemented pending review) to `backend/ffs/heavy_wall.py`. Current counts: **866 not implemented, 62 partial, 696 mapping pending, 24 reference only and four implemented pending review**. See [the heavy-wall increment](HEAVY_WALL_INCREMENT.md).

## Eligibility mapping — inventory 1.2.0

Application 0.16.0 maps clauses 9.2.2 and 9.4.3.1 to their own eligibility checks in `backend/ffs/applicability.py`, and equations 9B.267–9B.280 (endpoint weight-function coefficients and G2–G4) to `engine.py` with independent integration evidence. Current counts: **869 not implemented, 59 partial, 697 mapping pending, 24 reference only and three implemented pending review**. All 1,652 identifiers, 722 equations and 101 named methods are retained. See [the eligibility increment](ELIGIBILITY_INCREMENT.md).

## Pressure-equation mapping — inventory 1.1.0

Application 0.15.0 adds the full selected inside-pressure expression and paired reference-stress path. Eleven equation records (9B.187/189/190 and 9C.8/18/19/32/48/49/85/86) now have explicit partial code/test mappings. Current counts are **871 not implemented, 43 partial, 711 mapping pending, 24 reference only and three implemented pending review**. All 1,652 identifiers, 722 equations and 101 named methods are retained. No new family is qualified or removed from the backlog. Full-domain coverage, heavy-wall alternatives and independent engineering acceptance remain open. See [the selected branch and source choices](PRESSURE_SOLUTION_INCREMENT.md).

## Delivery packages and acceptance

| Package | Work and completion requirement |
|---|---|
| SOURCE-QUALIFICATION | Establish issued text/corrections and resolve source ambiguities; preserve revision/hash evidence. |
| P9-ELIGIBILITY / CHARACTERIZATION | Complete assessment-level eligibility, flaw sizing/interaction/recharacterization, load classification, material and discontinuity checks. Validate allowed and rejected branches. |
| P9-FAD | Complete all applicable FAD procedures and conclusion rules; selected positive-driving-force calculations are partial today. |
| P9-GROWTH / RECORDS | Crack growth, remaining life, leak-before-break, remediation/monitoring and complete engineering records. Saved runs/studies are partial infrastructure. |
| 9A-VALIDATION | Link technical basis and independent validation to each supported method and domain. |
| 9B/9C paired geometry families | Plates, holes, cylinders, spheres, elbows, nozzles, ring-stiffened and sleeve-reinforced cylinders, bars/bolts, fillet welds and clad components. Implement paired SIF/reference-stress branches and their complete domains. |
| 9B-GENERAL / WEIGHT-FUNCTIONS | Stress conventions, crack-front positions, weight functions, numerical integration and all loading/sign branches. |
| 9C-GENERAL / HEAVY-WALL | Collapse/reference-stress conventions, general branches and heavy-wall solutions. |
| 9D-PROFILES | Every weld family, orientation, residual profile, modification, repair and simulation rule. Only the selected example branch is currently implemented. |
| 9E-COA | Cylinder/sphere crack-opening area, plasticity and required dependencies. No COA solver is currently implemented. |
| 9F-MATERIALS / GROWTH-DATA | Charpy conversion, toughness estimates/master curve, upper shelf/tearing/degradation, fatigue, SCC/HAC models and material data. Selected indexed curves are partial. |

Every executable package must have independently checked source interpretation, numerical benchmarks, boundary/invalid-input checks, US/SI equivalence, reproducible saved traces and engineering qualification. References and technical basis require evidence linkage rather than a fabricated calculation test. Presence in the inventory never enables a method in the engine.

## Paired named methods

Four code identifiers are currently partial: KCSCLE1/KCSCLE2 and RCSCLE1/RCSCLE2. Their table provider is implemented, but complete pressure/loading/domain applicability is not. All other paired identifiers below remain unimplemented.

| SIF code / clause | Reference-stress code / clause | Geometry family | Current status |
|---|---|---|---|
| KPTC · 9B.3.1 | RPTC · 9C.3.1 | plates | not implemented |
| KPSCL1 · 9B.3.2 | RPSCL1 · 9C.3.2 | plates | not implemented |
| KPSCL2 · 9B.3.3 | RPSCL2 · 9C.3.3 | plates | not implemented |
| KPSCE1 · 9B.3.4 | RPSCE1 · 9C.3.4 | plates | not implemented |
| KPSCE2 · 9B.3.5 | RPSCE2 · 9C.3.5 | plates | not implemented |
| KPSCE3 · 9B.3.6 | RPSCE3 · 9C.3.6 | plates | not implemented |
| KPECL · 9B.3.7 | RPECL · 9C.3.7 | plates | not implemented |
| KPECE1 · 9B.3.8 | RPECE1 · 9C.3.8 | plates | not implemented |
| KPECE2 · 9B.3.9 | RPECE2 · 9C.3.9 | plates | not implemented |
| KPHTC1 · 9B.4.1 | RPHTC1 · 9C.4.1 | holes | not implemented |
| KPHTC2 · 9B.4.2 | RPHTC2 · 9C.4.2 | holes | not implemented |
| KPHSC1 · 9B.4.3 | RPHSC1 · 9C.4.3 | holes | not implemented |
| KPHSC2 · 9B.4.4 | RPHSC2 · 9C.4.4 | holes | not implemented |
| KCTCL · 9B.5.1 | RCTCL · 9C.5.1 | cylinders | not implemented |
| KCTCC1 · 9B.5.2 | RCTCC1 · 9C.5.2 | cylinders | not implemented |
| KCTCC2 · 9B.5.3 | RCTCC2 · 9C.5.3 | cylinders | not implemented |
| KCSCLL1 · 9B.5.4 | RCSCLL1 · 9C.5.4 | cylinders | not implemented |
| KCSCLL2 · 9B.5.5 | RCSCLL2 · 9C.5.5 | cylinders | not implemented |
| KCSCLL3 · 9B.5.6 | RCSCLL3 · 9C.5.6 | cylinders | not implemented |
| KCSCCL1 · 9B.5.7 | RCSCCL1 · 9C.5.7 | cylinders | not implemented |
| KCSCCL2 · 9B.5.8 | RCSCCL2 · 9C.5.8 | cylinders | not implemented |
| KCSCCL3 · 9B.5.9 | RCSCCL3 · 9C.5.9 | cylinders | not implemented |
| KCSCLE1 · 9B.5.10 | RCSCLE1 · 9C.5.10 | cylinders | partial |
| KCSCLE2 · 9B.5.11 | RCSCLE2 · 9C.5.11 | cylinders | partial |
| KCSCLE3 · 9B.5.12 | RCSCLE3 · 9C.5.12 | cylinders | not implemented |
| KCSCCE1 · 9B.5.13 | RCSCCE1 · 9C.5.13 | cylinders | not implemented |
| KCSCCE2 · 9B.5.14 | RCSCCE2 · 9C.5.14 | cylinders | not implemented |
| KCSCCE3 · 9B.5.15 | RCSCCE3 · 9C.5.15 | cylinders | not implemented |
| KCECLL · 9B.5.16 | RCECLL · 9C.5.16 | cylinders | not implemented |
| KCECCL · 9B.5.17 | RCECCL · 9C.5.17 | cylinders | not implemented |
| KCECLE · 9B.5.18 | RCECLE · 9C.5.18 | cylinders | not implemented |
| KCECCE · 9B.5.19 | RCECCE · 9C.5.19 | cylinders | not implemented |
| KSTC · 9B.6.1 | RSTC · 9C.6.1 | spheres | not implemented |
| KSSCCL1 · 9B.6.2 | RSSCCL1 · 9C.6.2 | spheres | not implemented |
| KSSCCL2 · 9B.6.3 | RSSCCL2 · 9C.6.3 | spheres | not implemented |
| KSSCCL3 · 9B.6.4 | RSSCCL3 · 9C.6.4 | spheres | not implemented |
| KSSCCE1 · 9B.6.5 | RSSCCE1 · 9C.6.5 | spheres | not implemented |
| KSSCCE2 · 9B.6.6 | RSSCCE2 · 9C.6.6 | spheres | not implemented |
| KSSCCE3 · 9B.6.7 | RSSCCE3 · 9C.6.7 | spheres | not implemented |
| KSECCL · 9B.6.8 | RSECCL · 9C.6.8 | spheres | not implemented |
| KSECCE · 9B.6.9 | RSECCE · 9C.6.9 | spheres | not implemented |
| KNCC1 · 9B.8.1 | RNCC1 · 9C.8.1 | nozzles | not implemented |
| KNCC2 · 9B.8.2 | RNCC2 · 9C.8.2 | nozzles | not implemented |
| KRCSCCL1 · 9B.9.1 | RRCSCCL1 · 9C.9.1 | ring stiffened | not implemented |
| KRCSCCL2 · 9B.9.2 | RRCSCCL2 · 9C.9.2 | ring stiffened | not implemented |
| KBSCL · 9B.11.1 | RBSCL · 9C.11.1 | bars bolts | not implemented |
| KBSCS · 9B.11.2 | RBSCS · 9C.11.2 | bars bolts | not implemented |
| KBSCC · 9B.11.3 | RBSCC · 9C.11.3 | bars bolts | not implemented |
| KBSC · 9B.11.4 | RBSC · 9C.11.4 | bars bolts | not implemented |
| KFWSCE1 · 9B.12.1 | RFWSCE1 · 9C.12.1 | fillet welds | not implemented |

KNCC is retained separately as a source alias/reference requiring reconciliation with KNCC2. This does not create a 51st SIF method. Elbows, sleeve-reinforced and clad families and general/heavy-wall/weight-function procedures must not be dropped because they lack an entry in this named-pair table. Their clauses are in the complete JSON.

## Implementation order

1. Delivered here: source inventory, automatic Tables 9B.12/13, retained manual/example modes and archived interpolation evidence. The independent numerical review and full post-fix 65/65 browser run are recorded; inventory/layout findings are closed. Engineering qualification remains open.
2. Implemented in 0.15.0: explicit full inside Eq. 9B.187 and selected 9C.5.10 paired branch, preserving example reproduction. The new pair has a conservative t/Ri < 1 project boundary pending heavy-wall methods. Local verification passes; independent source/browser review remains pending.
3. Translate full Part 9 eligibility and characterization rules, continuing equation mapping in parallel. Resolve outside FEA coordinate evidence before allowing changed outside geometry.
4. Deliver remaining 9B/9C paired families in validated packages, together with required 9D residual stresses and 9F material methods.
5. Complete 9E COA, remaining-life/growth procedures and remaining 9D/9F branches; integrate all mandatory dependencies and engineering conclusions.
6. Close the inventory only when every applicable rule has implementation, independent evidence and an accepted applicability treatment. Production identity/storage/deployment remain separate delivery requirements.

## Read-only API and maintenance

`GET /api/coverage?area=9B&kind=solution&limit=50&offset=0` returns filtered entries. Supported areas are 9 and 9A–9F; kinds are clause, equation, table, figure and solution. The maximum page size is 200. `GET /api/coverage/export` returns the complete record, including work packages and external references. Neither route creates or recalculates assessments.

`scripts/build_coverage_inventory.py` deterministically rebuilds the index from the local page-labelled source extraction after checking the PDF hash. Update the curated implementation/dependency mappings in that script, regenerate the JSON, update its integrity hash in `backend/ffs/coverage.py`, and review the diff and inventory tests. Do not edit the generated JSON alone. Each future increment must update relevant statuses and evidence without deleting still-unimplemented scope.

Principal external references include Parts 1/2/3 and other referenced parts, Annexes 2B–2E and 9G–9J, ASTM A508/E1820/E1921, ASME BPVC VIII/XI, BS 7910, R6 and API RP 1176. The export records source locations. Cited alternatives and technical basis are not automatically mandatory requirements; their precise invoked provisions and editions require review.

See [automatic coefficient implementation and verification](CYLINDER_TABLES_INCREMENT.md), [the full implementation plan](IMPLEMENTATION_PLAN.md) and [current review handoff](CLAUDE_REVIEW_0150_HANDOFF.md).
