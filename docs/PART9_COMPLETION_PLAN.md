# Part 9 completion plan — procedure and partial solutions (0.99.14 onward)

21 October 2026. Owner request: "finish 3 & 4" — the Part 9 procedure items that are not implemented or not mapped (88 + 14 inventory
entries) and the partial solutions (159 entries), as listed from coverage inventory 2.0.10. Claude implements under the ownership transfer;
Codex reviews each increment; PEs qualify. Every increment follows the usual ritual (register rows, inventory, manifest, review request).

**What "finished" means here.** Each inventory entry ends as one of: implemented (calculation, rule check or structured record with its
evidence), mapped to existing code with independent tests, or explicitly bounded where the supplied 2021 standard does not contain the
method (stated in the app and the register). Nothing becomes *qualified*: qualification stays with the PEs, and the assessment disposition
stays `not_evaluated` by owner policy. A numerical criterion "met / not met" is reported as such, never as equipment acceptance.

**Source limits found while planning.** The supplied standard points elsewhere for: leak-rate models (9.5.2.6 → Annex 9A refs [18], [32]),
the fatigue alternative (9.5.1.3 → ASME VIII-3 KD-4 and Appendix D), constraint-modified K (9.4.3.4 → Annex 9I), MAT by Level 2 (9.1.5 →
Annex 9J), the J-based FAD of Method C (9.4.4.1(c) → Annex 9G), Annex 2B/2C/2D/2E (damage mechanisms, loads, material data). Annexes 9G,
9I and 9J are in the supplied PDF but outside the 9A–9F inventory; they are read where an increment needs them. Methods only referenced
externally become structured records with the reference, a user-supplied result and its basis — no invented model.

## Increments

| Version | Scope | Inventory entries |
|---|---|---|
| 0.99.14 — **delivered** ([note](PART9_RECONCILIATION_09914_INCREMENT.md)) | **Reconciliation.** Map Eqs. 9.8–9.23 to the code with independent tests; credit what already exists (9.2.2 declarations, Level 1 tool, characterization, Level 3 record); headings and introductory clauses (9.1, 9.1.1, 9.1.2, 9.3, 9.4, 9.4.1.2, 9.5, 9.6, 9.11, 9.12) become guidance/reference entries with the statement shown in the app; the overview figures 9.10/9.11/9.21/9.22 mapped to the journey, 9.19/9.20 to the FAD and tearing plots. | 14 mapping pending; ~20 headings/figures |
| 0.99.15 — **delivered** ([note](PART9_SCOPE_09915_INCREMENT.md)) | **Applicability and scope (9.1.3–9.1.6, 9.2).** Flaw type (crack-like, volumetric treated as planar), damage mechanism and its five consequences (9.1.6(b)), predominant-crack declaration for multiple/branched environmental cracks (9.1.6(c)), Level 3 triggers 9.2.3(a)–(c) derived from the request, groove-like notches redirected to Part 12 (9.2.4), the MAT route of 9.1.5 stated as Annex 9J (bounded), full 9.2.2(e)(2)/(3) Level 1 load and material limits in the assessment. | 9.1.x, 9.2.x |
| 0.99.16 — **delivered** ([note](PART9_DATASHEET_09916_INCREMENT.md)) | **Data requirements and the Table 9.1/9.2 datasheet (9.3.1–9.3.5).** Equipment design data (9.3.2), maintenance and operating history with its five determinations (9.3.3.2), load case and temperature pairs (9.3.4.1), stress computation method and checks 9.3.4.2(a)–(e), stress classification with recategorized secondary stress (9.3.4.3), material strength basis 9.3.5.1(a)–(d), toughness basis 9.3.5.2, growth model 9.3.5.3, physical constants 9.3.5.4; completeness by level; the datasheet in the engineering report. | 9.3.1–9.3.5, Tables 9.1/9.2 |
| 0.99.17 — **delivered** ([note](PART9_CHARACTERIZATION_09917_INCREMENT.md)) | **Characterization and inspection (9.3.6, 9.3.7).** Branched networks (9.3.6.4, Figure 9.6), the embedded-flaw alignment and combination criteria (Figure 9.8), embedded recategorization and snap-through (9.3.6.6), the Level 3 explicit-modelling note (9.3.6.1), inspection technique and sizing record with uncertainty (9.3.7.1–9.3.7.4), the postulated flaw for an uninspectable region (9.3.7.5). | 9.3.6.x, 9.3.7.x, Figures 9.1–9.9 |
| 0.99.18 — **delivered** ([note](PART9_LEVELS_09918_INCREMENT.md)) | **Assessment levels, actions and the limiting flaw size (9.4).** Level outcome record per assessment (numerical criterion met / not met at every point), Level 1 by the Level 2 calculation (9.4.2.3), the 9.4.2.4 / 9.4.3.6 action record, 9.4.3.3 (Annex 9H, exists) and 9.4.3.4 (Annex 9I, bounded), the 9.4.3.5 limiting flaw size by proportional increments to the FAD curve. | 9.4.1–9.4.3.6, Figure 9.19 |
| 0.99.19 | **Annex 9I (9.4.3.4).** The crack-front averaged K_I^P and K_I^SR of Annex 9I for semi-elliptical surface flaws in carbon and low-alloy steels in the transition region (9I.1.3.1 linearized profiles, 9I.1.3.2 general profiles), as an option of STEPs 8–9 with its 9I.1.2 limits; companion of Annex 9H. Added after reading the supplied Annex 9I (it is computable, so 9.4.3.4 is not left bounded). | 9.4.3.4 |
| 0.99.20 | **Remaining life and leak-before-break (9.5).** Eq. 9.21 and the LBB steps for every geometry with a through-wall solution, the 9.5.2.2 limitations as declarations, the leak-rate record (9.5.2.6, user-supplied with its model reference), critical leak length against the leak-detection capability (9.5.2.7), 9.5.1.1 guidance items as declarations, 9.5.1.3 bounded. | 9.5.x, Eq. 9.21 |
| 0.99.21 | **Remediation, monitoring and documentation (9.6–9.8).** Remediation plan (methods 1–7 with reasons and Part 4/5 links), monitoring plan with validation and the limiting size less sizing uncertainty (9.7), monitoring-system documentation (9.8.4), the 9.8.2(a)–(k) documentation checklist driven by the record with its completeness in the report. | 9.6.x, 9.7.x, 9.8.x |
| 0.99.22 | **Level 3 Methods C and E (9.4.4).** Method C from user-supplied elastic and elastic-plastic J results per Annex 9G; Method E as a documented alternative procedure; Method D's FAD from A, B or C. | 9.4.4.x |
| 0.99.23+ | **Partial solutions (item 4).** By source research per family: the negative-K and compressive branches where the standard gives a treatment; the G0-only pressure branch kept only for the Example 9.5 reproduction with the full Eq. 9B.187 as the family default; engine integration still missing (9C.99/9C.100 and others named in the inventory); independent cross-checks between solution families (weight function vs tables, small-crack and Griffith limits) recorded as validation evidence where no published example exists. One increment per work package (cylinders, spheres, plates, holes, bars, nozzles, ring, fillet, weight functions). | 159 partial |
| last | Inventory re-evaluation, gap analysis and a PE review package of what changed. | all |

Open owner and PE items (D-1–D-8, M-1/M-2, Table 9F.2, the register decisions) are unchanged by this plan.
