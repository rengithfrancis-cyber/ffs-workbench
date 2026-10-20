# Annex 9A–9F coverage plan — owner decision of 19 October 2026

**Decision.** The owner asked on 19 October 2026 to "cover all Annexes 9A–9F first". From 0.98.3 the increments close the
annex inventory before the platform sequence (PE decisions and study/tool-run flags, administrator role, project membership,
single sign-in, issuance) resumes at 0.99.0. Unambiguous defects and Codex review findings are still fixed as they arrive.
Engineering qualification is not claimed by any of this work: every item stays "pending independent review" and every result
stays `not_evaluated`.

**What the inventory said at 1.81.0 (application 0.98.2).** 1,495 of the 1,652 inventoried items belong to Annexes 9A–9F.

| Annex | Items | Implemented, review pending | Partial | Mapping pending | Not implemented | Reference only |
|---|---|---|---|---|---|---|
| 9A | 2 | 0 | 0 | 0 | 0 | 2 |
| 9B | 600 | 20 | 164 | 263 | 150 | 3 |
| 9C | 379 | 2 | 151 | 93 | 131 | 2 |
| 9D | 153 | 0 | 80 | 27 | 35 | 11 |
| 9E | 60 | 6 | 43 | 0 | 9 | 2 |
| 9F | 301 | 4 | 76 | 134 | 85 | 2 |

## What "covered" means (EDR-H38)

An inventory item is covered when its status is **implemented, review pending** (or **reference only** for nomenclature,
references and the 9A technical basis) and it carries a **coverage mode** that says how the code reproduces it:

| Mode | Used for | What the product does |
|---|---|---|
| `calculation` | procedures and equations | computes the item with tests against the printed form, hand calculations and the source examples |
| `rule_check` | notes, limits and applicability statements | checks the stated condition from the inputs and refuses or reports it with the clause |
| `guidance` | general, scope, overview, data-requirement and alternative-source clauses | states the requirement at the point of use, records the engineer's declaration where one is called for, and prints it in the report |
| `data` | tables | transcribed, hashed and checked data with its interpolation rule recorded |
| `verification` | limit and check equations | used as a test of the transcribed data or of another equation, with the test named |
| `figure` | figures | drawn by the product for the solution or workflow it describes, keyed to the figure number |

A "partial" status stays only where part of a clause is deliberately out of scope by a recorded decision (for example Level 3
Method C, Annex 9G); its "remaining" text names the decision. "Not implemented" and "mapping pending" are what this plan
removes from Annexes 9A–9F. The modes are declared in `backend/ffs/coverage_map.py`, applied by
`scripts/build_coverage_inventory.py`, and `tests/test_coverage_map.py` checks that every declared file and test exists.

## Increments

Each increment is bounded, adds its register entries, regenerates the inventory and gap analysis, freezes a manifest and
republishes the register page. Counts are the 1.81.0 items the increment closes (clauses + equations + tables + figures).

| Version | Increment | Closes | Scope |
|---|---|---|---|
| 0.98.3 | **Annex 9E complete; coverage framework** | 9E: 9 clauses, 32 equations | Coverage modes and the coverage map; 9E.1 applicability as recorded conditions on every COA result (declarations for 9E.1.2.1/9E.1.2.2, the taper and closure check of 9E.1.2.3, the residual-rotation statement of 9E.1.2.4, the moment-orientation check of 9E.1.2.5); the Eqs. 9E.4/9E.13/9E.25 linear form and the Annex 9B fourth-order equivalence (Eqs. 9B.4/9B.5); the through-wall load ratio from the Part 9 reference stress (9E.2.4) when a yield strength is given; the limit equations recorded as data checks. |
| 0.98.4 | Stress analysis and surface correction (9B.1–9B.2, 9C.1–9C.2) | 9B: 18 clauses, 7 eq.; 9C: 29 clauses, 26 eq.; Figure 9C.1; Table 9B.1 | A stress-distribution module: Eqs. 9B.1/9B.2 and 9C.1/9C.2 (membrane and bending from a general distribution by integration), 9B.3–9B.6 and 9C.3–9C.6 (fourth-order polynomial, equivalents, net-section bending), 9B.7 (misalignment bending); surface correction factors 9C.7–9C.26 (longitudinal, circumferential and sphere through-wall fits; surface-crack methods (a)–(c)); the FAD-regions figure; the solution identifier scheme (9B.1.4/9C.1.5, Table 9B.1) and the alternate-source, approximation and "not included" clauses as guidance in the solution guide; 9B.2.1.3 multiple operating conditions tied to load cases. |
| 0.98.5 | Plates (9B.3, 9C.3) | 9B.3: 19 clauses, 89 eq., Table 9B.3, Figures 9B.1–9B.6; 9C.3: 19 clauses, 13 eq. | Table 9B.3 fits for KPSCE2; KPSCE1 finite-width forms 9B.41/9B.42 and the note (d) shell modifications; every note's dimensional limit as a rule check; equations 9B.8–9B.96 and 9C.27–9C.40 mapped to functions and tests; the plate figures keyed. |
| 0.98.6 | Plates with holes (9B.4, 9C.4) | 9B.4: 9 clauses, 60 eq., Figures 9B.7–9B.10; 9C.4: 9 clauses, 6 eq. | Equations 9B.97–9B.156 and 9C.41–9C.46 mapped; notes as rule checks; figures keyed. |
| 0.98.7 | Cylinders I: through-wall and infinite-length (9B.5.1–9B.5.6, 9C.5.1–9C.5.6) | 9B.5 part; 9C.5 part | Eqs. 9B.157–9B.178 and 9C.47–9C.66 fully mapped (external-crack Pb sign of Eq. 9C.50 included); the remaining notes as rule checks; Figures 9B.11–9B.13. |
| 0.98.8 | Cylinders II-a: circumferential cracks and the heavy-wall circumferential tables (9B.5.7–9B.5.9, 9B.5.13–9B.5.15, 9C.5.7–9C.5.9, 9C.5.13–9C.5.15, Tables 9C.3/9C.4) | 9B.5 part, 9C.5 part, Tables 9C.3/9C.4 | Delivered: the KCSCCE2 long-crack interpolation (e), Tables 9C.3/9C.4 for pressure, the 1 < Ri/t < 2 interpolation, limits, Eqs. 9B.179–9B.202 and 9C.67–9C.106 mapped (split from the original 0.98.8 on 20 October 2026; later rows shift by one). |
| 0.98.9 | Cylinders II-b: the longitudinal semi-elliptical tool, embedded cylinders, 9C.14 completion (9B.5.10–9B.5.12, 9B.5.16–9B.5.19, 9C.5.10–9C.5.12, 9C.5.16–9C.5.19, 9C.14) | 9B.5 rest, 9C.5 rest | Delivered: a dedicated Longitudinal crack tool (KCSCLE1 inside Eq. 9B.187 / outside Eq. 9B.188, KCSCLE2 Eq. 9B.193, the long-crack interpolation, Tables 9B.12/9B.13, Eq. 9C.85 with both Ms forms, Table 9C.2 inside and outside columns) instead of widening the engine's fixed outside report templates (EDR-C118/C119); KCSCLL3/KCSCLE3 on the outside surface in the weight-function tool (EDR-C120); embedded cylinders with Figures 9B.17–9B.20; Eqs. 9B.187–9B.193, 9C.85/9C.86/9C.107/9C.108/9C.124 mapped. |
| 0.98.10 | Spheres (9B.6, 9C.6) | 9B.6: 19 clauses, 13 eq.; 9C.6: 19 clauses, 2 eq. | Delivered: the printed notes listed with every sphere result, the 9B.6.5.2(e) long-crack interpolation with Table 9B.18 (EDR-C121), Figures 9B.24/9B.25 for embedded spheres; Eqs. 9B.203–9B.215 and 9C.109/9C.110 mapped with hand re-evaluations of the pressure forms. |
| 0.98.11 | Nozzles, rings, bars and bolts, fillet welds, elbows, sleeves, clad (9B.7–9B.13, 9C.7–9C.13) | 9B: 22 clauses, 45 eq.; 9C: 24 clauses, 13 eq. | Delivered: the printed notes listed with every nozzle, ring, bar/bolt and fillet-weld result; the general-solution clauses (elbows, nozzle/sleeve/tee-junction general solutions, clad) stated in the solution guide and with the tool results with every listed identifier checked against Table 9B.1 (EDR-C122); Eqs. 9B.216–9B.260 and 9C.111–9C.123 mapped to the existing by-hand tests. |
| 0.98.12 | Weight functions (9B.14) | 2 clauses, 26 eq. | Delivered: Eqs. 9B.261–9B.280 mapped with the identities and closed forms checked; 9B.14.4 / 9B.14.5(c) (Eqs. 9B.281–9B.300) transcribed as printed and offered as a diagnostic outside the FAD because they do not reproduce their reference loads in this transcription (EDR-C123, partial pending source review); 9B.14.6 as guidance. |
| 0.98.13 | Annex 9D I: applicability, data, heat input, modifying factors, girth and seam welds | 9D.1–9D.6: 19 clauses, 12 eq., Table 9D.1 complete | Delivered: 9D.1–9D.3 as guidance stated with the record; heat input (Eqs. 9D.5/9D.6, Table 9D.1/9D.1M asserted against the printed values), PWHT (9D.3/9D.4), the pressure-test reduction (9D.4.2), the girth (9D.7–9D.21) and seam (9D.22–9D.27) distributions and attenuations mapped with named tests; the 9D.2.7/9D.2.8 alternative and simulation routes recorded on the polynomial residual profile (EDR-C124). |
| 0.98.14 | Annex 9D II: spheres and heads, storage tanks, corner joints, tee joints, repair welds, simulation, figures | 9D.7–9D.13: 3+ clauses, 38 eq.; Figures 9D.1–9D.16 | Delivered: Eqs. 9D.28–9D.65 mapped with hand re-evaluations (Ls, attenuation ends, tee values and β, repair 9D.64/9D.65); spheres, heads and tanks labelled with their cylinder sources; the 9D.13 conditions stated with simulation-based profiles (EDR-C125); distribution figures covered as the resolved profile chart, location and attenuation figures as guidance. |
| 0.98.15 | Annex 9F I: Charpy and fracture toughness (9F.2, 9F.3) | 14 clauses, 43 eq., Tables 9F.1 and 9F.3 | Delivered: Charpy & toughness tool — sub-size plate and pipeline procedures (9F.1–9F.13), tanh transition fit with inverse temperatures and the Figure 9F.1 plot (9F.14–9F.21), exemption-curve T_ref and the Level 1/Part 12 forms as printed beside Table 9.2 and the reproducing combination (9F.22–9F.35, EDR-C126), J/CTOD/K and VIII toughness (9F.36–9F.43), Table 9F.1 selection with the scatter check, Table 9F.3 listing; 9F.1, 9F.2.1, 9F.2.4.1, 9F.3.1, 9F.3.3, 9F.3.4 as recorded statements; the sub-size convention kept as printed (EDR-D13 open). |
| 0.98.16 | Annex 9F II: toughness estimation (9F.4) | 19 clauses, 58 eq., Tables and figures | Delivered: Toughness estimation tool — ASME XI K_IC/K_IR with truncation (Figure 9F.3 drawn), Master Curve T0 Options A–D with the Weibull consistency check, K_Jc at P_f (Figure 9F.4 drawn) and the 9F.4.5–9F.4.7 shifts (Figure 9F.5 drawn), upper shelf and the 9F.126 cap, electroslag (9F.122–9F.125), warm pre-stress (9F.127–9F.129), Charpy J-R (9F.130–9F.133), Table 9F.2 with dJ/da; overviews as recorded statements (EDR-C127). |
| 0.98.17 | Annex 9F III: crack growth laws and data (9F.5) | 26 clauses, 33 eq., Tables 9F.6 onward | Delivered: Crack growth laws tool — Paris family with temperature ratio and welded forms (9F.134–9F.143), Walker with the three ΔK_eff forms (9F.144–9F.148), bilinear/trilinear (9F.149–9F.151), Modified Forman, NASGRO, Collipriest (9F.152–9F.155), pipeline crude oil (9F.156–9F.169), B31.12 hydrogen (9F.170, Table 9F.10), SCC/HAC (9F.171–9F.174), unit conversion (9F.175–9F.178); Tables 9F.6–9F.10 transcribed; Figure 9F.7 drawn, 9F.8/9F.9 stated; VIII-3, XI, RSE-M and NASGRO data sets stated (EDR-C128). |
| 0.98.18 | Annex 9A validation records; closure | 9A; Tables/Figures headings | Delivered: `scripts/build_validation_records.py` → `docs/ANNEX9A_VALIDATION_RECORDS.md` (9A.1 technical basis; per work package: items by kind/status/mode, files, test evidence, source benchmarks, register decisions, manifests, open review items; staleness test); 9B.17/9B.18, 9C.17/9C.18, 9F.8/9F.9 as reference entries; inventory 2.0.0 with no not_implemented or mapping_pending item in 9A–9F; gap analysis and register regenerated (EDR-C129). Plan closed; platform work resumes at 0.99.0. |

Eighteen increments are planned (seventeen at first; cylinders II was split on 20 October 2026) because the families differ in size; an increment may split when it exceeds a day's
work, as 0.33.0–0.36.0 did, without changing the exit criteria.

## Exit criteria

1. Every Annex 9A–9F entry is implemented pending review, reference only, or partial by a recorded decision.
2. Every equation carries a coverage mode, a file and a named test.
3. `docs/PART9_GAP_ANALYSIS.md` shows the annex totals with zero "not implemented" and zero "mapping pending".
4. The engineering decisions register names every interpretation the program introduced, and the owner's open decisions
   (sub-size Charpy EDR-D14, outside-surface datum, Figure 9.19 note 3) are either taken or carried as partial by decision.
5. Nothing claims qualification: reports keep the qualification block, results keep `not_evaluated`.

## Interaction with the enterprise gates

The E0–E6 gates ([ENTERPRISE_SAAS_OBJECTIVES.md](ENTERPRISE_SAAS_OBJECTIVES.md)) stand. E-01 and E-03 are delivered pending
review; E-04 has its first increment; the remaining platform increments are deferred, not cancelled. The hosted evaluation
stays at 0.97.1 until the owner adds a second approver (see [REVIEW_FIXES_0981_INCREMENT.md](REVIEW_FIXES_0981_INCREMENT.md)).
