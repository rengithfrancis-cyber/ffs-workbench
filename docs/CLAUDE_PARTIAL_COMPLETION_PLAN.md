# Complete the remaining partial implementations — Claude handoff

Prepared by Codex on 24 October 2026 at the owner's request: scope all partial implementations, gather the available information, and provide Claude an implementation plan. **Claude remains the single implementation owner.** This is a planning and source-research handoff; it changes no application code and grants no engineering qualification.

The 26 inventory entries reduce to three related work packages: one Level 2 applicability interpretation, 21 entries for intermediate crack-front equations, and four paired cylinder solutions. Research also found official 2023 errata that the frozen implementation has not fully incorporated, and additional domain restrictions hidden behind otherwise implemented inventory rows. Address those explicitly rather than treating a zero partial count as complete method coverage.

Read this plan with the [source findings](PARTIAL_COMPLETION_SOURCE_FINDINGS_20261024.md), [reproducible probe results](evidence/partial-closure-20261024-probes.json), and [evidence index](evidence/partial-closure-20261024-index.json). The [development handoff](CLAUDE_DEVELOPMENT_HANDOFF.md) and [ownership agreement](../AGENTS.md) still govern implementation and records.

## Baseline and takeover

| Item | Research baseline |
|---|---|
| Frozen implementation | `57f9b86ae419eb19a9697310229fad6ef144821c`, application 0.99.30 |
| Engine / schema / inventory | 0.61.0 / 13 / 2.0.27 |
| Inventory | 1,652 entries: 1,576 implemented pending review, 26 partial, 50 reference only; zero qualified |
| Authoritative inventory field | `entries[].implementation_status` in `backend/ffs/data/coverage_2021.json` |
| Workspace during research | Claude's 0.99.31 PE-comment edits were in flight; several application, test and shared planning files changed during this work |

Before implementing, finish or freeze the current increment, then compare the latest stable inventory and numerical files against this baseline. Do not overwrite the PE-comment changes, existing reports, review evidence, or database. The current shared `NEXT_INCREMENT.md` and decision register were deliberately left untouched. Use the next available versions; this plan reserves no application version.

The outstanding 0.99.30 independent closure review is a separate work item. Claude's verification of subsequent changes is implementation verification, not independent review.

## Every partial entry

PDF pages below are one-based pages in the supplied 2021 PDF, not printed page numbers. The evidence JSON retains each complete inventory row, including its files, tests and remaining-work description.

| Inventory identifiers | Count | Source location | What is missing |
|---|---:|---|---|
| `clause:9.4.3.1` | 1 | PDF 469 / printed 9-15; compare PDF 457–458 | Resolve the Level 2 cross-reference to the additional Level 1 conditions in 9.2.2(e)(1); implement the resulting eligibility policy without treating an unresolved rule as satisfied. |
| `clause:9B.14.4` | 1 | Starts PDF 567 / 9B-43; equations on 568–569 | Source-supported, validated intermediate crack-front calculation rather than a diagnostic. |
| `equation:9B.281` through `equation:9B.289` inclusive | 9 | PDF 568 / 9B-44 | G2–G4 influence coefficients and their component expressions, consistent with the weight-function moments. |
| `equation:9B.290` through `equation:9B.297` inclusive | 8 | PDF 568–569 / 9B-44–45 | M1–M4 and auxiliary terms, with the M2 discrepancy resolved and numerical limits validated. |
| `equation:9B.298`, `equation:9B.299`, `equation:9B.300` | 3 | PDF 569 / 9B-45 | Piecewise weight functions and stress integration at an interior angle. |
| `solution:KCSCLE1`, `solution:KCSCLE2`, `solution:RCSCLE1`, `solution:RCSCLE2` | 4 | K: PDF 550–551 / 9B-26–27; R: PDF 790 / 9C-18 | Complete the paired pressure/polynomial longitudinal cylinder routes across the crack front and their supported domains. Reference stress already exists; do not invent an angle-dependent reference-stress equation. |
| **Total** | **26** | | |

## Recommended delivery order

| Package | Deliverable | Dependency and completion condition |
|---|---|---|
| P0 — issued errata | Register the official correction source, apply confirmed in-scope corrections, audit all affected consumers | Can start after the current increment is stable. Every relevant erratum is applied, already satisfied, or explicitly outside scope with evidence. This does not by itself close the 26 entries. |
| P1 — Level 2 applicability | Source decision and consistent checks/reporting for 9.4.3.1 | Research and tests can start now. Keep the entry partial until the interpretation is supported and recorded. |
| P2 — interior-angle kernel | Resolve the formula discrepancy; validate G0–G4 and arbitrary profiles independently | Candidate corrections are supplied as research, not issued errata. Production use needs a recorded source/engineering basis and independent numerical evidence. |
| P3 — complete cylinder domains | Bring saved assessments into line with supported tool/source domains, including outside surface, a/c > 1 and long cracks where the paired methods allow them | Endpoint-domain work can proceed while P2's interpretation remains open. Full-front use depends on P2. |
| P4 — full-front assessments | Evaluate complete FAD points along the front and find the governing point; integrate all dependent routes and consumers | P2, paired-domain checks, and an explicit interior-angle interaction/constraint policy. A diagnostic-only kernel is insufficient. |
| P5 — closure and honest coverage | Reports, archives, UI, dependency inventory, verification and review handoff agree on the delivered behavior | Close only entries with completed evidence; preserve unresolved items and all qualification restrictions. |

P1 and P2 contain external information dependencies. They must not stop P0 or source-supported P3 work. Do not use an unresolved decision as a reason to leave routine, authorized fixes unfinished.

## P0 — incorporate the official 2023 errata first

The ASME committee lists record **23-879**, posted **20 July 2023**, for the 2021 edition. The downloaded PDF is *Errata 1*, D.A. Osage, 19 July 2023, version 4, 108 pages. Retrieval, hashes, page references and the complete relevant-item triage are in the [source findings](PARTIAL_COMPLETION_SOURCE_FINDINGS_20261024.md). This is stronger evidence than the project's current unverified transcription notes, but it does not establish that the entire supplied committee-use base PDF matches the issued edition.

Four confirmed baseline numerical mismatches should be addressed in a bounded errata increment:

| Erratum | Frozen implementation | Required change / principal files |
|---|---|---|
| Item 7, Eq. 9B.56 | Cubic B2 coefficient `5.52318` | Correct to `5.3462`; `backend/ffs/weight_function.py::plate_closed_form_coefficients`. |
| Item 8, Eq. 9B.69 | Negative quadratic term in gamma | Use positive `+0.484875*(a/t)^2`; same function. Trace tool and assessment callers rather than assuming every plate route uses it. |
| Item 16, Eqs. 9F.3/9F.4 | Subsize temperature shift has the uncorrected sign | Apply the missing leading minus sign in `backend/ffs/toughness_9f.py::subsize_charpy`. The errata does **not** reverse the energy ratio in Eq. 9F.1. Reconcile EDR-D13/D14 accordingly. |
| Item 19, 9F.4.7.3(a)(1)(ii) | `J_VINTAGE['post_1990'] = 50` | Correct default to `100` in `backend/ffs/t0_shifts.py`; distinguish defaulted from explicitly supplied J and trace resulting T0/toughness effects. |

Also reconcile item 17's corrected upper-shelf cross-reference and chemistry criteria (`properties.py`, `toughness_9f4.py`, EDR-C127), item 18's beta condition (already numerically corrected in `master_curve.py`, EDR-A06), corrected table axes/figure dimensions, and dependency pointers. Do not infer that item 17 changes the 110/220 MPa√m or 100/200 ksi√in cap values themselves; inspect the replacement paragraph and referenced procedure.

Add an errata supplement to `backend/ffs/source_registry.py` and `docs/source-manifest.json` with the source identity, item/page and implementation disposition. Keep the base PDF and historical source records unchanged. New results must identify the effective corrected source; old saved runs retain their original source and engine identity.

Verification: independently transcribed expected values at meaningful domain points; US/SI subsize checks including full-size zero shift and valid logarithm domain; default/explicit J cases; upper-shelf chemistry boundaries; affected tool-to-assessment agreement; report and archive provenance. Existing suites include `test_weightfn_coverage.py`, `test_workbook_options.py`, `test_annex9f1_coverage.py`, and `test_annex9f2_coverage.py`. Trace additional callers before choosing the regression scope. Version numerical behavior and document which historical results could differ on a new run; never recalculate an old record in place.

## P1 — resolve Level 2 applicability without concealing the ambiguity

EDR-A02 is the relevant decision. Paragraph 9.2.2(e) introduces additional Level 1 conditions; 9.4.3.1 explicitly cross-refers to (e)(1) for Level 2. The literal conditions include the component geometries, Ri/t ≥ 5, thickness < 38 mm or 1.5 in, crack length ≤ 200 mm or 8 in, orientation/recharacterization, and distance from a major structural discontinuity. The current code reports failures as non-blocking `source_interpretation` entries that ordinary review cannot close.

The supplied PTB-14 Example 9.5 distinguishes the Level 1 restrictions, but its geometry meets them. It is not a counterexample proving that Level 2 may exceed them. Likewise, heavy-wall coefficient tables alone do not settle whether a given case is Level 2 or Level 3. The July 2023 errata does not answer this question.

Use the draft inquiry in the source findings to obtain an issued interpretation or an explicit engineering policy with its limits. No inquiry has been sent. While awaiting that evidence, prepare boundary tests and a single policy representation used by applicability, guide, API, editor and report. Do not add a checkbox that makes the source question disappear.

Affected code: `backend/ffs/applicability.py` (`level_2_eligibility` and blocking classification), `eligibility_context.py`, `models.py`, `backend/reports.py`, `backend/engineering_report.py`, and the relevant guide/UI surfaces. Existing tests: `tests/test_eligibility.py`, `tests/test_part9_scope.py`, `tests/browser/eligibility.spec.cjs`.

Completion requires tests at each threshold on both sides and exactly at the boundary, US/SI consistency, eligible/ineligible/indeterminate states, correct Level 3 routing, saved-result/report agreement, and a cited decision. Changing the software policy does not close governing-source qualification or make an assessment engineering-accepted.

## P2 — validate and resolve the general crack-front equations

The printed formulas were compared with rendered source pages. The present discrepancy is not explained by an obvious transcription error. Codex's isolated probes give two specific leads:

1. Using `M2 = (3 - M1)/3` instead of the printed `(M1 - 3)/3` restores the uniform- and linear-stress identities in the tested coefficient grid.
2. With that M2, replacing `909*eta*z` by `910*eta*z` in G42 / Eq. 9B.288 makes the closed-form fourth coefficient agree with the independently integrated fourth moment.

These are **inferred corrections**, absent from the acquired errata. The [research script](evidence/partial-closure-20261024-probes.py) compares independent exact power integration and numerical quadrature; it is not a replacement engineering solver. Annex 9B reference [34] is a 1998 private communication from T.L. Anderson to D.A. Osage, not an identifiable public paper that has been obtained.

Claude should first reproduce the supplied evidence, derive the moment constraints independently, and record the source/engineering resolution. Keep the as-printed comparison and its historical evidence. A source-confirmed correction or explicitly documented engineering adoption must be distinguishable from a software developer's hypothesis before an altered formula drives authoritative FAD results. This is a numerical-basis dependency, not a general permission gate for other work.

Then implement one shared kernel with:

- explicit angle convention, dimensions and stress coordinate; `phi=0` at the surface and `phi=pi/2` at the deepest point;
- G0/G1 from the appropriate geometry and complete beta polynomial; correct Q on both sides of a/c = 1;
- G2–G4 consistent with independent degree-2/3/4 integration, including each individual polynomial load;
- piecewise stress integration split at the weight-function singularity, including mixed-sign primary, secondary and residual profiles;
- dedicated endpoint formulas from 9B.14.3 and a validated treatment near endpoints; no arbitrary clipping or unexplained interpolation to hide cancellation;
- numerical conditioning, convergence and non-finite-input handling with explicit failure states.

Extend `tests/test_weightfn_coverage.py` with independent expected results rather than asserting the present incorrect identity ratios. Include geometry-derived coefficient/table cases, domain corners, narrow segments crossing the singularity, US/SI dimensional checks, pure polynomial and tabulated-profile equivalence, and dense comparisons near 0°/90°. The provided 243-case algebraic sweep does not cover these requirements.

PTB-14 Example 9.7 supplies a useful 45° check (PDF 392–398 / printed 9-36–42). It is a circumferential-cylinder example, so use it as a shared-kernel/FAD benchmark, not as proof of the longitudinal geometry route. Its rounded G4 cannot distinguish 909 from 910. The source findings give usable values and this limitation.

## P3 — finish the cylinder route domains, not just the angle loop

> **Delivered in 0.99.60** ([P3_CYLINDER_DOMAIN_09960_INCREMENT.md](P3_CYLINDER_DOMAIN_09960_INCREMENT.md), EDR-H97): the saved assessment takes the printed
> a/c domain of the longitudinal route to 2.0 with the long-crack blend, paired with Eq. 9C.85 or Table 9C.2, validated against the
> calculator; other routes keep a/c ≤ 1 by a route-by-route guard, not a global change. Independent review and qualification remain.

The 0.99.31 PE-comment work expressly says saved assessments retain a/c ≤ 1 and omit the long-crack blend below 0.03125 although calculator tools support more. `models.py` still contains a shared depth > half-length refusal. A complete solution-family claim must account for these differences.

Create a route/domain matrix for inside and outside surfaces, pressure and polynomial loading, a/c ≤ 1 and 1 < a/c ≤ 2, the long-crack branch, a/t boundaries, and t/Ri boundaries. For every cell identify both the K method and applicable reference-stress method. Keep cells unsupported where the paired method or required source is unavailable; do not widen a shared validator globally.

Reuse and verify `backend/ffs/longitudinal.py` and the table lookup code. In particular:

- preserve all seven A0/A1 beta coefficients; `table_9b_12_13` already has the note (e) long-crack blend and the `G_long*beta^6` behavior;
- support the appropriate Q branch above a/c = 1 and confirm all downstream geometry, growth and interaction assumptions;
- preserve the inside-pressure Eq. 9B.187 crack-face contribution exactly once and the outside-pressure Eq. 9B.188 convention; trace outside stress-coordinate transformations;
- keep Eq. 9C.85 and supported heavy-wall alternatives, including the applicable 9C.124/Table 9C.2 route, paired with their actual domains;
- reconcile tool versus engine restrictions in `engine.py`, `models.py`, `solution_guide.py`, applicability and result explanations.

Verification must compare calculator and saved-assessment outputs, test a/c = 1 and the two table/blend boundaries from both sides, exercise thin/heavy-wall pairing and both surfaces, and confirm invalid cells are refused consistently. Retain the original published-example mode as a bounded reproduction; do not silently use it for the full pressure solution.

## P4 — calculate the governing full-front FAD result

`engine.py` currently constructs only `base` and `edge` points. `fad.py::evaluate_fad` selects constraint, manual xi and published-example values by those names. Adding a third position without changing that contract will fail or use the wrong data.

Introduce an explicit point representation carrying a stable key, angle, endpoint identity when applicable, FAD length, constraint and basis, K contributions and coefficient/source trace. Preserve endpoint aliases for existing consumers and old archives. Resolve all consumers before changing their contract.

At each angle, calculate primary, secondary and residual K at that **same angle**. Combine secondary and residual before applying the STEP 9 floor; preserve raw values and the existing STEP 8/9 notes. Calculate interaction, Kr and the envelope result point by point. Choose the governing complete FAD result, not simply the maximum primary K. Do not combine maxima taken at different angles.

For interaction, PTB-14 Example 9.7 uses `l = sqrt(c^2*cos(phi)^2 + a^2*sin(phi)^2)` and plane strain at 45°, with plane stress at the surface (PDF 398). This is concrete benchmark evidence, not a universal rule for every interior point and component. Record the adopted interior constraint/length policy and its source. Automatic Table 9.3 interpolation should use each point's Lr/X. Manual xi must be bound to the corresponding point and Lr/X; endpoint-only values and published-example shortcuts must not silently populate new points.

The front search must include both endpoints and demonstrate convergence of the governing FAD result against an independent dense reference. A coarse scan with refinement around candidate maxima is a reasonable implementation approach; its tolerance and iteration cap are project choices to document and review. Report sampling policy, critical angle, convergence and any incomplete point. Do not declare a complete assessment when a required region or interaction value was not evaluated. Check the whole source-required front where loading breaks symmetry; do not assume mirroring without evidence.

Audit dependent routes beyond the four partial cylinder identifiers: 9B.14.5(c), KPSCE3, KCSCLE3, KCSCCE3, KSSCCE3, and polynomial/pressure semi-elliptical plate, sphere and circumferential-cylinder routes. Several are marked implemented while retaining endpoint-only behavior. Infinite and 360° families do not automatically acquire a semi-elliptical front requirement.

Required cases include a governing deepest point, surface point and interior point; different primary and secondary peaks; zero-primary/secondary-only behavior; compressive raw K; automatic/manual/published interaction restrictions; domain-edge and convergence failures; and repeated-run determinism. Add a physical geometry example in which the endpoints alone miss the governing result. Keep synthetic numerical cases clearly labelled.

## P5 — consumers, inventory and completion evidence

Trace the point-list change through stateless tools, API validation, solution guide, results/FAD plots, worked equations, engineering reports, saved studies, comparison/export, reruns, load-case envelopes, remaining life/limiting flaw, and Level 3 consumers. A new interior point must not be dropped by code that assumes a two-element array or indexes by `base`/`edge`. Old stored artifacts must continue to render unchanged. New runs carry the new engine/source identity and numerical decisions.

Regenerate the inventory using `scripts/build_coverage_inventory.py` and `backend/ffs/coverage_map.py`, update its integrity pin and current summaries, and examine parent/dependent claims. Do not delete historical increment notes. The fixed list of 26 is a starting ledger, not a target to achieve by relabelling diagnostics. RCSCLE1/2 may close when their paired route is complete even though their reference-stress formula itself did not change. Keep `not_qualified` unless actual independent review and engineering acceptance requirements have been satisfied.

For each bounded increment, deliver changed files and immutable revision/manifest; source equations/pages/errata; expected behavior and limits; actual focused and full regression results appropriate to the changes; browser/print checks for affected flows; archive compatibility evidence; unresolved decisions; and a specific independent-review request. Use disposable `FFS_DB_PATH` before importing the app. Preserve existing browser artifacts and check for an active runner before starting another. Do not touch `data/workbench.sqlite` for verification.

## Other incomplete branches that must remain visible

These come from the frozen inventory's own `remaining` descriptions and the in-flight PE-comment note. They are not additional entries already counted among the 26. Decide their disposition explicitly; do not imply they are implemented merely because their parent is marked implemented.

| Branch / boundary | Plan and information needed |
|---|---|
| 9.3.6.6(b)(2)(ii), interpolation between a/t = 0.8 surface and through-wall flaws | A source-described alternative remains absent. Make a separate characterization increment: inspect PDF 465, define the paired results and interpolation variables, test continuity and limits, then integrate saved assessments/growth. The implemented recategorization route can remain available. |
| 9.4.3.4 / 9I.1.3.2, averaged K for general profiles | Depends on P2/P4. Extend the existing 9I.1.3.1 average only after checking the prescribed integration measure and domains; verify against independent quadrature and preserve the distinction between average and peak FAD results. |
| 9.1.5 / Annex 9J Level 2 MAT | Procedure is not implemented. Scope separately if complete Part 9 dependencies are required; use corrected 9J references and temperatures from errata items 21/22. The existing Part 3 tool is not a substitute. |
| 9.4.4.2/.3 probabilistic option | The application records an external uncertainty analysis; it does not perform a probabilistic calculation. Retain explicit external-analysis semantics, or commission a separate solver with distribution/correlation, convergence and validation requirements. Do not infer a mandated solver from an optional method. |
| 9.5.1.3 ASME VIII-3 KD-4 / Appendix D alternative | Referenced external method, not reproduced. Obtain the applicable licensed edition and define its domain before implementation; retain the implemented 9.5.1 path meanwhile. |
| 9.5.2.6 leak-rate models; 9E.1 alternative COA methods and 9E.1.2.3 taper model | Current workflow accepts a sourced leak rate; external reference models are absent. Identify which model is actually required, obtain its source and benchmarks, and keep COA, leak rate and detection capability as separate quantities. This is a separate model-integration increment, not a front-kernel side effect. |
| Annexes 2B/2E and Part 2 data/documentation; 9A references; external VIII-3/XI/RSE-M/NASGRO growth data | Existing entries implement declarations, dependencies or supplied-standard formulas, not complete external standards/databases. Audit each claim and source obligation. Do not promise wholesale reproduction as part of closing the 26. |
| PE-comment follow-ups in 0.99.31 | Domain extension is covered by P3. Project-wide printed-page citations and component/joint choices remain recorded product/engineering decisions. Inclined-weld residual profiles need an engineering basis; no such distribution should be invented from the UI joint list. |

Separately, beta deployment, Bedrock account/model evaluation and the existing independent closure review are unfinished project work, but do not change the partial engineering inventory. Preserve their established holds and requirements; this plan neither deploys the application nor enables model calls.

## Start here, Claude

Freeze the current increment, reproduce the research probe, and open the official errata pages listed in the source findings. Deliver P0 first. Then prepare P1's unresolved interpretation record and P2's independent derivation while completing the source-supported endpoint/domain work in P3. Integrate P4 only on a documented numerical basis, and finish P5 with an explicit residual-scope ledger. Keep working on independent packages if a source answer is still outstanding.
