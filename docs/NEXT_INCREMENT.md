# Scenario studies and shared implementation plan

**Active ownership:** Claude is the temporary single development owner by explicit owner request. Follow [the development handoff](CLAUDE_DEVELOPMENT_HANDOFF.md); it supersedes review-only and older split-work assignments. Codex resumes only on an explicit owner handback.

**Engineering decisions:** add each increment's interpretations and project choices to [the engineering decisions register](ENGINEERING_DECISIONS_REGISTER.md).

**Next work package:** the owner accepted the enterprise direction on 18 October 2026. Use [ENTERPRISE_START.md](ENTERPRISE_START.md) for Claude's first bounded implementation tasks and the two-PE kickoff agenda. Record closure against the enterprise review finding IDs.

**Enterprise scope update — 18 October 2026:** the owner confirmed engineering consultancies as the first SaaS customer segment and two PEs as design/validation partners. Follow [the revised objectives and packages E0–E6](ENTERPRISE_SAAS_OBJECTIVES.md) and [the readiness findings E-01–E-07](CODEX_ENTERPRISE_REVIEW_0960.md). Immediate priorities: report/evidence fidelity, protected reads and firm/project isolation, independent review semantics, and PE qualification of the pilot workflow. These gates precede confidential hosted pilots. Existing full A–F coverage, Claude implementation ownership and the GitHub-push hold remain in force.

**Commercial planning — 19 October 2026:** competitive landscape and go-to-market strategy written at the owner's request ([GTM_STRATEGY.md](GTM_STRATEGY.md)); it follows the E0–E6 gates and changes no engineering scope.

**Annex coverage first — owner decision 19 October 2026:** cover Annexes 9A–9F before the platform increments. The sequence is [ANNEX_COVERAGE_PLAN.md](ANNEX_COVERAGE_PLAN.md) (0.98.3 Annex 9E … 0.98.17 Annex 9A validation records); the platform sequence (PE decisions and study/tool-run flags, administrator role, project membership, single sign-in, issuance) resumes at 0.99.0. Defects and Codex findings are still fixed as they arrive.

**Partial-entry completion (owner request, 24 October 2026):** execute [CLAUDE_PARTIAL_COMPLETION_PLAN.md](CLAUDE_PARTIAL_COMPLETION_PLAN.md) P0–P5 and close the 26 partial entries. Owner decisions the same day (EDR-H72): adopt the 9B.14.4 M2/910 corrections as an engineering adoption after independent re-derivation; apply 9.2.2(e)(1) literally to Level 2.

**UI remediation (owner request, 24 October 2026):** fix every finding of [Codex's UI review](CODEX_UI_APPLICABILITY_REVIEW_09931.md) per [the plan](CLAUDE_UI_REMEDIATION_PLAN.md); status in [UI_REMEDIATION_STATUS.md](UI_REMEDIATION_STATUS.md).

**Review repair (owner request, 24 October 2026):** fix Codex's closure review of 0.99.33–0.99.40 (R-50–R-66) in bounded increments; status per finding in [CODEX_REVIEW_09933_09940_REPAIR_STATUS.md](CODEX_REVIEW_09933_09940_REPAIR_STATUS.md). The 0.99.33–0.99.36 review (R36-01–06) was committed unread inside 0.99.37; those findings are R-50–R-55.

**Latest frozen implementation — 0.99.77:** owner feedback round 2 items F2-5b and F2-5c (**EDR-H100**, no calculation change): the Annex 9D record names the figures its clause cites (transcribed from the source; not reproduced), the request check previews the residual distribution from the entered profile alone, and the form shows equation, clause, figures, polynomial and plot before any run; on the KCSCLE1 route the residual editor and the refused Applicability check state the route and what carries the profile and offer the switch to automatic Table 9B.12 coefficients with full Eq. 9B.187 in one click, keeping manual rows ([FEEDBACK2_09977_INCREMENT.md](FEEDBACK2_09977_INCREMENT.md)). Engine 0.68.1, inventory 2.0.73. Closure review requested ([CODEX_REVIEW_REQUEST_09977.md](CODEX_REVIEW_REQUEST_09977.md)). The feedback-2 plan has no open implementation item; next: Codex's reviews, the kit's cloud checks, the PE items (EDR-H97, H98 applicability, H91/H92/H94/H95).

**0.99.76:** repair of R-90 (P2) from Codex's closure review of 0.99.75 (which closed R-89): the profile builder's clean baseline converts with the builder through the unit switch, so the update notice keeps listing unapplied entries, an untouched builder stays clean and Apply or Close still clears the item ([REVIEW_REPAIR_09976_INCREMENT.md](REVIEW_REPAIR_09976_INCREMENT.md); no calculation change). Engine 0.68.1, inventory 2.0.72. R-90 **closed by Codex** ([CODEX_REVIEW_09976.md](CODEX_REVIEW_09976.md): fifteen independent browser checks and 71 JavaScript tests, no new actionable finding; the software hold removed). The cumulative deployment kit is built (`.work/pe-eval/deploy-09976/`, from `c1c8f19`, archive `81709dbb…`, operators `25ef4e16…`, superseding `deploy-09968`; smoke test and the 0.99.56 → 0.99.76 PostgreSQL rehearsal passed) and passed Codex's local pre-deployment check ([CODEX_PREDEPLOY_09976.md](CODEX_PREDEPLOY_09976.md)); the CloudShell steps of its `RUNBOOK-09976.md` await an operator with AWS access (Codex has none). Next: F2-5b and F2-5c.

**0.99.75:** repair of R-89 (P1) from Codex's review of 0.99.74: the shared unit transition converts the recorded membrane-and-bending basis and the profile builder's staged entries (σ; x only when a distance) and drops a fit made in the old units ([REVIEW_REPAIR_09975_INCREMENT.md](REVIEW_REPAIR_09975_INCREMENT.md); no calculation change). Codex's reviews of 0.99.72 (no finding) and 0.99.73 (Table 9.2 verified; EDR-H98 applicability with the PE) are recorded. Engine 0.68.1, inventory 2.0.71. Closure review requested ([CODEX_REVIEW_REQUEST_09975.md](CODEX_REVIEW_REQUEST_09975.md)); 0.99.74 held until R-89 closes (closed by Codex, 2 November).

**0.99.74:** membrane and bending on the longitudinal surface-crack cylinder routes as the first-order primary profile (owner decision 3 of 2 November 2026; **EDR-H99**): the guide maps the loading to KCSCLE2/KCSCLL2, the profile builder offers σm and σb (σ0 = σm + σb, σ1 = −2σb, x from the cracked surface), the run records and re-derives the basis, the report prints it; a run on the basis equals the same polynomial entered by hand ([MEMBRANE_BENDING_09974_INCREMENT.md](MEMBRANE_BENDING_09974_INCREMENT.md)). Engine 0.68.1, inventory 2.0.70. Review requested ([CODEX_REVIEW_REQUEST_09974.md](CODEX_REVIEW_REQUEST_09974.md)). **All three owner decisions of 2 November are delivered (0.99.72–0.99.74).** Next: F2-5b (9D equation, figure reference, distribution before the run) and F2-5c (the switch where the refusal happens).

**0.99.73:** the reference temperature of the indexed curves from Part 9 Table 9.2 (owner decision 2 of 2 November 2026; **EDR-H98**): a third basis resolved by the Level 1 lookup, interpolated in σmsys and refused outside the printed rows, recorded on every run with the bounding rows, printed in the report; Eq. 9F.29 and a supplied Tref unchanged ([TABLE_9_2_TREF_09973_INCREMENT.md](TABLE_9_2_TREF_09973_INCREMENT.md)). Engine 0.68.1, inventory 2.0.69. Review requested ([CODEX_REVIEW_REQUEST_09973.md](CODEX_REVIEW_REQUEST_09973.md); the source reading is put to Codex, since the PDF page render failed). **Next:** owner decision 3, membrane + bending on the cylinder routes through the first-order polynomial (register entry), then F2-5b/F2-5c.

**0.99.72:** the single material editor (owner decision of 2 November 2026): designation, yield at the assessment temperature and supplied Kmat entered once in Material & stress, the uniform residual value under its profile selector, the helpers folded, the Assessment tab a summary with Edit keeping the assessment temperature ([MATERIAL_EDITOR_09972_INCREMENT.md](MATERIAL_EDITOR_09972_INCREMENT.md); no register entry; no calculation change). Engine 0.68.1, inventory 2.0.68. Review requested ([CODEX_REVIEW_REQUEST_09972.md](CODEX_REVIEW_REQUEST_09972.md)). **Next, on the owner's decisions of 2 November:** the Table 9.2 Tref basis (Eq. 9F.30, reusing `level1.py`; register entry; the extraction confirmed against the PDF page first), then membrane + bending on the cylinder routes through the first-order polynomial (register entry), then F2-5b/F2-5c.

**0.99.71:** second repair of R-87 from Codex's review of 0.99.70: the Learn sample fill is one ordered transition (a replaced material or profile starts unlinked as the sample's own value; a filled Assessment yield passes through the shared transition) ([REVIEW_REPAIR_09971_INCREMENT.md](REVIEW_REPAIR_09971_INCREMENT.md); no new register entry; no calculation change). Codex closed R-88 and F2-3d on 0.99.70 and **R-87 on 0.99.71** ([CODEX_REVIEW_09971.md](CODEX_REVIEW_09971.md); no new actionable finding). Engine 0.68.1, inventory 2.0.67. No finding is open; 0.99.69 to 0.99.71 are ready to join the next deployment kit once the 0.99.68 kit has been through Codex's pre-deploy checks. Next, per [USER_FEEDBACK_2_ACTION_PLAN.md](USER_FEEDBACK_2_ACTION_PLAN.md): 0.99.72 (F2-5b, F2-5c), then F2-3b and F2-4 after the PE decisions; the single material editor awaits the owner.

**0.99.70:** repairs from Codex's review of 0.99.69: R-87 (every Assessment-yield change, typed or from the materials library, through one transition; linked consumers follow, entered ones stay; displays read the link flags alone) and R-88 (the SI default cap from the engine's conversion, 109.88 MPa√m), plus the Reference-example live toughness preview and completeness strip (F2-3d) ([REVIEW_REPAIR_09970_INCREMENT.md](REVIEW_REPAIR_09970_INCREMENT.md); no new register entry; no calculation change). Engine 0.68.1, inventory 2.0.66. Closure review requested ([CODEX_REVIEW_REQUEST_09970.md](CODEX_REVIEW_REQUEST_09970.md)). Next, per [USER_FEEDBACK_2_ACTION_PLAN.md](USER_FEEDBACK_2_ACTION_PLAN.md): 0.99.71 (F2-5b 9D equation and figure, F2-5c switch where refused), then F2-3b and F2-4 after the PE decisions; the single material editor awaits the owner.

**0.99.69:** owner feedback round 2, F2-1 and F2-3c: the Annex 9F specified minimum yield, the Annex 9D base-material yield and the upper-shelf cap shown as derived while linked (the 9D link an explicit flag), with "Enter a different value" and "Use the Assessment yield strength" / "Use the default cap" ([FEEDBACK2_09969_INCREMENT.md](FEEDBACK2_09969_INCREMENT.md); no new register entry; no calculation change). Engine 0.68.1, inventory 2.0.65. Review requested ([CODEX_REVIEW_REQUEST_09969.md](CODEX_REVIEW_REQUEST_09969.md)). Next, per [USER_FEEDBACK_2_ACTION_PLAN.md](USER_FEEDBACK_2_ACTION_PLAN.md): 0.99.70 (F2-3d Reference-example preview, F2-5b 9D equation and figure, F2-5c switch where refused), then F2-3b (Table 9.2 basis, PE decision) and F2-4 (membrane + bending mapping, PE decision); the single material editor awaits the owner.

**0.99.68:** seventh repair of R-85 from Codex's closure review of 0.99.67: the post-submit comment baseline built from the values the write carried (captured before the await) and applied only to the draft that started it; the comment owner's baseline its only predicate ([REVIEW_REPAIR_09968_INCREMENT.md](REVIEW_REPAIR_09968_INCREMENT.md); no new register entry). Engine 0.68.1, inventory 2.0.64. **R-85 closed by Codex** ([CODEX_REVIEW_09968.md](CODEX_REVIEW_09968.md)); the 0.99.68 kit goes to Codex's pre-deploy checks (`.work/pe-eval/deploy-09968/RUNBOOK-09968.md`). Next: the deployment record once Codex deploys; Codex's source/pairing review of 0.99.60 (EDR-H97); the remaining five UI-audit gaps; the PE items EDR-H91, H92, H94, H95; and, with the next test change, Codex's held-response test guidance (a freshly evaluated notice state before asserting, no fixed sleeps; the 0.99.68 role variant asserted on the banner before its queued refresh).

**0.99.67:** sixth repair of R-85 from Codex's closure review of 0.99.66: owner baselines taken where the clean object is created (after the prefill, before Reply, Resolve or any command), the target commands refreshing the notice at once, and a submitted comment resetting the baseline to what remains ([REVIEW_REPAIR_09967_INCREMENT.md](REVIEW_REPAIR_09967_INCREMENT.md); no new register entry). Engine 0.68.1, inventory 2.0.63. Closure review requested ([CODEX_REVIEW_REQUEST_09967.md](CODEX_REVIEW_REQUEST_09967.md)); Codex found R-85 still open (the post-submit baseline took post-await state and the open draft), repaired in 0.99.68.

**0.99.66:** fifth repair of R-85 from Codex's closure review of 0.99.65: the review, comment and issuance drafts, the profile builder and the Charpy helper compare their complete editable state with the baseline taken when their object first appears, so every field counts and a revert or a recorded submit clears the item; a staged classification suppresses nothing by itself ([REVIEW_REPAIR_09966_INCREMENT.md](REVIEW_REPAIR_09966_INCREMENT.md); no new register entry). Engine 0.68.1, inventory 2.0.62. Closure review requested ([CODEX_REVIEW_REQUEST_09966.md](CODEX_REVIEW_REQUEST_09966.md)); Codex found R-85 not fully closed (a thread chosen before the first notice taken as clean; no refresh on Reply/Resolve), repaired in 0.99.67.

**0.99.65:** fourth repair of R-85 from Codex's closure review of 0.99.64: every edited control classified by what its edit changed (carried by the draft save, held by a staging owner's state, or held only by the control), never by its tab; the profile builder, the Charpy helper and the first-order stress entries added to the staged work the notice lists; an untouched library form no longer a warning; the save button names the work it does not save ([REVIEW_REPAIR_09965_INCREMENT.md](REVIEW_REPAIR_09965_INCREMENT.md); no new register entry). Engine 0.68.1, inventory 2.0.61. Closure review requested ([CODEX_REVIEW_REQUEST_09965.md](CODEX_REVIEW_REQUEST_09965.md)); Codex found R-85 still open (staged edits the owner's predicate missed), repaired in 0.99.66.

**0.99.64:** third repair of R-85 from Codex's closure review of 0.99.63: staged helper work (measured-flaw entries, multiple-flaw rows, policy edits, a library entry) inventoried by state with its real fate, a touched tab never assumed covered by the draft save ([REVIEW_REPAIR_09964_INCREMENT.md](REVIEW_REPAIR_09964_INCREMENT.md); no new register entry). Engine 0.68.1, inventory 2.0.60. Closure review requested ([CODEX_REVIEW_REQUEST_09964.md](CODEX_REVIEW_REQUEST_09964.md)); Codex found R-85 still open (profile builder, Charpy helper, library false positive), repaired in 0.99.65.

**0.99.63:** second repair of R-85 from Codex's closure review of 0.99.62: every calculator's form state compared with the baseline recorded when it appeared, so presets, imports, resets and unit switches are inventoried by the update notice ([REVIEW_REPAIR_09963_INCREMENT.md](REVIEW_REPAIR_09963_INCREMENT.md); no new register entry). Engine 0.68.1, inventory 2.0.59. Closure review requested ([CODEX_REVIEW_REQUEST_09963.md](CODEX_REVIEW_REQUEST_09963.md)). R-86 closed by Codex.

**0.99.62:** second repair of R-86 from Codex's review of 0.99.61: every assessment change advances the edit generation and every render a monotonic navigation epoch, so a button-driven change or a leave-and-return during the save keeps the page ([REVIEW_REPAIR_09962_INCREMENT.md](REVIEW_REPAIR_09962_INCREMENT.md); no new register entry). Engine 0.68.1, inventory 2.0.58. Closure review requested ([CODEX_REVIEW_REQUEST_09962.md](CODEX_REVIEW_REQUEST_09962.md)).

**0.99.61:** repair of Codex's review of 0.99.59: R-85 the update notice lists what is unsaved and refreshes as editing goes on, R-86 a save bound to its record and edit generation and a save-and-reload to the place as well ([REVIEW_REPAIR_09961_INCREMENT.md](REVIEW_REPAIR_09961_INCREMENT.md); no new register entry). Engine 0.68.1, inventory 2.0.57. Closure review requested ([CODEX_REVIEW_REQUEST_09961.md](CODEX_REVIEW_REQUEST_09961.md)).

**0.99.60:** plan P3: the saved assessment takes the printed a/c domain of the longitudinal cylinder route, 0 < a/c ≤ 2.0 with Q by Eq. 9B.16 and the note (e) blend, paired with Eq. 9C.85 or Table 9C.2 and checked against the calculator; other routes keep a/c ≤ 1 by a route-by-route guard ([P3_CYLINDER_DOMAIN_09960_INCREMENT.md](P3_CYLINDER_DOMAIN_09960_INCREMENT.md), EDR-H97; owner request after Codex's 1 November note on the four partial entries). Engine 0.68.1, inventory 2.0.56 (no partial entry). Review requested ([CODEX_REVIEW_REQUEST_09960.md](CODEX_REVIEW_REQUEST_09960.md)). **Codex's review of 0.99.59 holds that release: R-85 and R-86 (the stale-page notice's assurance and its save-and-reload) are open and are the next increment, 0.99.61; no kit from 0.99.59 or 0.99.60 is offered; 0.99.56 stays live.**

**0.99.59:** a page left open across a deployment: every reply names the server's version, the page knows its own, a differing reply raises a notice with a reload that keeps the work, page and scripts served no-cache ([STALE_FRONTEND_09959_INCREMENT.md](STALE_FRONTEND_09959_INCREMENT.md), EDR-H96; the first gap of Codex's UI coverage audit). Engine 0.68.1, inventory 2.0.55. Review requested ([CODEX_REVIEW_REQUEST_09959.md](CODEX_REVIEW_REQUEST_09959.md)).

**0.99.58:** one bounded, recorded walk through the step guide (`walkToRun` in the browser fixtures) shared by the sample and own-workflow tests, from a local code review of 0.99.57 ([REVIEW_REPAIR_09958_INCREMENT.md](REVIEW_REPAIR_09958_INCREMENT.md); test only, no new register entry, no kit). Engine 0.68.1, inventory 2.0.54. Review requested ([CODEX_REVIEW_REQUEST_09958.md](CODEX_REVIEW_REQUEST_09958.md)).

**0.99.57:** test diagnostic from Codex's closure review of 0.99.56: each caught Next click of the sample walk-through is annotated and a walk that never reaches Run fails with that history ([REVIEW_REPAIR_09957_INCREMENT.md](REVIEW_REPAIR_09957_INCREMENT.md); test only, no new register entry, no kit). Engine 0.68.1, inventory 2.0.53. Review answered ([CODEX_REVIEW_09957.md](CODEX_REVIEW_09957.md): accepted, no finding).

**0.99.56:** test maintenance from Codex's closure review of 0.99.55: R-84 the sample walk-through's Next click bounded and re-evaluated ([REVIEW_REPAIR_09956_INCREMENT.md](REVIEW_REPAIR_09956_INCREMENT.md); test only, no new register entry). Engine 0.68.1, inventory 2.0.52. Closure review answered ([CODEX_REVIEW_09956.md](CODEX_REVIEW_09956.md): R-84 closed, no new findings); **deployed to the PE evaluation on 29 October 2026 UTC** ([AWS_DEPLOYMENT_09956.md](AWS_DEPLOYMENT_09956.md)). **No open software finding from Codex's reviews. 0.99.56 is the live PE-evaluation release since 29 October 2026 UTC ([AWS_DEPLOYMENT_09956.md](AWS_DEPLOYMENT_09956.md); 0.99.47 before it, [AWS_DEPLOYMENT_09947.md](AWS_DEPLOYMENT_09947.md)). Next: the PE items.**

**0.99.55:** repair of Codex's closure review of 0.99.54: R-83 a comment's text and thread target treated as one composition, so a reply composed during a pending save stays a reply ([REVIEW_REPAIR_09955_INCREMENT.md](REVIEW_REPAIR_09955_INCREMENT.md); no new register entry). Engine 0.68.1, inventory 2.0.51. Closure review answered ([CODEX_REVIEW_09955.md](CODEX_REVIEW_09955.md): R-83 closed, cleared for a fresh PE-evaluation deployment preflight; R-84 P3 test maintenance).

**0.99.54:** repair of Codex's closure review of 0.99.53: R-82 a completed review or issuance save resets only the fields it sent that are unchanged since ([REVIEW_REPAIR_09954_INCREMENT.md](REVIEW_REPAIR_09954_INCREMENT.md); no new register entry). Engine 0.68.1, inventory 2.0.50. Closure review answered ([CODEX_REVIEW_09954.md](CODEX_REVIEW_09954.md): R-82 closed; R-83).

**0.99.53:** repair of Codex's closure review of 0.99.52: R-81 a write's completion bound to the record, draft and card that started it ([REVIEW_REPAIR_09953_INCREMENT.md](REVIEW_REPAIR_09953_INCREMENT.md); no new register entry). Engine 0.68.1, inventory 2.0.49. Closure review answered ([CODEX_REVIEW_09953.md](CODEX_REVIEW_09953.md): R-81 closed; R-82).

**0.99.52:** repair of Codex's closure review of 0.99.51: R-79 card refreshes bound to the latest turn and the record, R-80 embedded 360° cracks read as rings in the crack plane for the Master Curve length ([REVIEW_REPAIR_09952_INCREMENT.md](REVIEW_REPAIR_09952_INCREMENT.md), EDR-H95). Engine 0.68.1, inventory 2.0.48. Closure review answered ([CODEX_REVIEW_09952.md](CODEX_REVIEW_09952.md): R-79, R-80 closed, R-72 software closure complete; R-81).

**0.99.51:** repair of Codex's closure review of 0.99.50: R-77 Eq. 9F.83 read literally with bolts and nozzle corners refused, R-78 the yield link only while recorded ([REVIEW_REPAIR_09951_INCREMENT.md](REVIEW_REPAIR_09951_INCREMENT.md), EDR-H94). Engine 0.68.1, inventory 2.0.47. Closure review answered ([CODEX_REVIEW_09951.md](CODEX_REVIEW_09951.md): R-77, R-78 and R-73 closed; R-79, R-80).

**0.99.50:** repair of Codex's review of 0.99.49: R-72 Master Curve crack-front length by geometry, R-73 yield provenance, R-74 Annex 9H preview, R-75 tool unit guard, R-76 weld note ([REVIEW_REPAIR_09950_INCREMENT.md](REVIEW_REPAIR_09950_INCREMENT.md), EDR-H93). Engine 0.68.1, inventory 2.0.46. Closure review answered ([CODEX_REVIEW_09950.md](CODEX_REVIEW_09950.md): R-74–R-76 closed; R-77, R-78).

**0.99.49:** the owner's feedback document: one place for each input, the σmsys unit guard, the toughness preview, the offered loadings, Annex 9D from the declared weld and the pressure method it needs ([OWNER_FEEDBACK_09949_INCREMENT.md](OWNER_FEEDBACK_09949_INCREMENT.md), EDR-H90–H92). Engine 0.68.1, inventory 2.0.45. Review answered ([CODEX_REVIEW_09949.md](CODEX_REVIEW_09949.md): R-72–R-76).

**0.99.48:** finder: generic words alone ("crack") use the confirmed facts or list the routes, from Codex's finder finding ([FINDER_GENERIC_09948_INCREMENT.md](FINDER_GENERIC_09948_INCREMENT.md), EDR-H89). Engine 0.68.1, inventory 2.0.44. Review requested ([CODEX_REVIEW_REQUEST_09948.md](CODEX_REVIEW_REQUEST_09948.md)).

**0.99.47:** repair of Codex's closure review of 0.99.46: R-71 list lengths in partial calculations ([REVIEW_REPAIR_09947_INCREMENT.md](REVIEW_REPAIR_09947_INCREMENT.md), EDR-H88). Engine 0.68.1, inventory 2.0.43. Closure review of 0.99.47 answered ([CODEX_REVIEW_09947.md](CODEX_REVIEW_09947.md): R-71, R-68 and R-60 closed).

**0.99.46:** repair of Codex's closure review of 0.99.45: R-70 null and missing structures in partial calculations ([REVIEW_REPAIR_09946_INCREMENT.md](REVIEW_REPAIR_09946_INCREMENT.md), EDR-H87). Engine 0.68.1, inventory 2.0.42. Closure review of 0.99.46 answered ([CODEX_REVIEW_09946.md](CODEX_REVIEW_09946.md)).

**0.99.45:** repairs of Codex's closure review of 0.99.41–0.99.44: R-67 template structural defaults, R-68 partial-calculation structure, R-69 validation-record ordering ([REVIEW_REPAIR_09945_INCREMENT.md](REVIEW_REPAIR_09945_INCREMENT.md), EDR-H86). Engine 0.68.1, inventory 2.0.41. Closure review of 0.99.45 requested ([CODEX_REVIEW_REQUEST_09945.md](CODEX_REVIEW_REQUEST_09945.md)).

**0.99.44:** repairs of the ten findings of a multi-agent code review of 0.99.43 run by the owner before deployment (repair-profile guard, derived declaration loading, malformed and multi-block templates, second-piece mapping, growth-warning scope, one through-wall rule, sample reset, focus in the guide card) ([REVIEW_REPAIR_09944_INCREMENT.md](REVIEW_REPAIR_09944_INCREMENT.md), EDR-H85). Engine 0.68.1, inventory 2.0.40. Closure review of 0.99.41–0.99.44 requested ([CODEX_REVIEW_REQUEST_09941_09944.md](CODEX_REVIEW_REQUEST_09941_09944.md)).

**0.99.43:** repairs of the issues in Codex's interrupted review of 0.99.41–0.99.42 (tie rule withdrawn, near-π/2 integration, H1 whole-wall residual fit, L1 ledger, T42-1–T42-4, C1, growth-law range warnings) ([REVIEW_REPAIR_09943_INCREMENT.md](REVIEW_REPAIR_09943_INCREMENT.md), EDR-H84). Engine 0.68.0, inventory 2.0.39. Closure review of 0.99.41–0.99.43 requested ([CODEX_REVIEW_REQUEST_09941_09943.md](CODEX_REVIEW_REQUEST_09941_09943.md)).

**0.99.42:** review repair of R-57 and R-60–R-66: component check by physical shell, template route facts without numerical completeness, extent on every guide branch, load-case fields by semantics, tee directions, defaults after route clearing, live Eq. 9.23 availability, sample detachment in the editor ([REVIEW_REPAIR_09942_INCREMENT.md](REVIEW_REPAIR_09942_INCREMENT.md), EDR-H83). Engine 0.67.0, guide 1.5.0, inventory 2.0.38. All of R-50–R-66 now have an implemented repair; independent closure review requested (now [CODEX_REVIEW_REQUEST_09941_09943.md](CODEX_REVIEW_REQUEST_09941_09943.md)). Open engineering scope: plan P3/P4 ([CRACK_FRONT_ROUTE_MATRIX.md](CRACK_FRONT_ROUTE_MATRIX.md)).

**0.99.41:** review repair of the wrong-result paths R-50–R-53, R-55, R-56, R-58 and R-59, plus the ledger correction R-54: crack-front search near both endpoints, manual coefficients on the front, one assessed-points helper for every consumer, the (e)(1)(i)/(iv) eligibility rows, stable near-endpoint integration, 9F.5 law constants in the unit contract, strict load-case polynomials and the Annex 9D clause by physical geometry ([REVIEW_REPAIR_09941_INCREMENT.md](REVIEW_REPAIR_09941_INCREMENT.md), EDR-H82). Engine 0.66.0, inventory 2.0.37 (4 partial again).

**0.99.40:** UI package U6, production navigation: Home for production work and templates, Learn / Reference / Tools as destinations with deep links, calculator tabs folded behind Tools ([UI_U6_09940_INCREMENT.md](UI_U6_09940_INCREMENT.md), EDR-H81); inventory 2.0.36. **The UI remediation plan is delivered: all 26 findings and both navigation recommendations are fixed** ([UI_REMEDIATION_STATUS.md](UI_REMEDIATION_STATUS.md)). Next: independent review of 0.99.33–0.99.40 and PE confirmation of EDR-H72–H81.

**0.99.39:** UI packages U4/U5: atomic transitions (template/sample detachment, complete example reset, unsaved-draft guard, Annex 9I conflict, server template validation) and controls equal to requests (FAD default, preset, Eq. 9.23, Walker m, outside reproduction templates, template list states) ([UI_U4_U5_09939_INCREMENT.md](UI_U4_U5_09939_INCREMENT.md), EDR-H79/H80); inventory 2.0.35. Every P1/P2 finding fixed; next: U6 navigation (IA-01/IA-02).

**0.99.38:** UI package U3, capability contract: ring, hole, nozzle/tee, circumferential force/moment, residual choices and finder objectives/search agree with the engines and the server ([UI_U3_09938_INCREMENT.md](UI_U3_09938_INCREMENT.md), EDR-H78); guide 1.4.0, engine 0.65.0, inventory 2.0.34. Next: U4 atomic transitions.

**0.99.37:** UI packages U1/U2: physical quantities preserved across unit changes (every provider and nested block), samples locked to their units, explicit library E mapping, load cases bound to the route's own loads or refused, the cylinder component check only on a cylinder, busy state no longer re-enables locked controls ([UI_U1_U2_09937_INCREMENT.md](UI_U1_U2_09937_INCREMENT.md), EDR-H76/H77); engine 0.64.0, inventory 2.0.33. Next: U3 capability mapping.

**0.99.36:** whole crack-front FAD for the longitudinal cylinder table routes: interior points by the adopted kernel, the governing complete FAD result over endpoints and interior ([CRACK_FRONT_FAD_09936_INCREMENT.md](CRACK_FRONT_FAD_09936_INCREMENT.md), EDR-H75); engine 0.63.0, inventory 2.0.32. **The partial-completion plan is delivered: no partial inventory entry remains** (ledger and remaining scope in the increment note). Next: independent review of 0.99.33–0.99.36 and PE confirmation of EDR-H72–H75; then the UI remediation plan ([CLAUDE_UI_REMEDIATION_PLAN.md](CLAUDE_UI_REMEDIATION_PLAN.md)).

**0.99.35:** the adopted 9B.14.4 interior crack-front kernel (owner decision; M2 = (3 − M1)/3, 910 in Eq. 9B.288), independently derived, cancellation-free and checked against PTB-14 Example 9.7 ([CRACK_FRONT_KERNEL_09935_INCREMENT.md](CRACK_FRONT_KERNEL_09935_INCREMENT.md), EDR-H74); weight-function calculator 1.5.0, inventory 2.0.31 (4 partial entries remain: KCSCLE1/2, RCSCLE1/2). Next: P3/P4, the full-front FAD for the longitudinal cylinder routes.

**0.99.34:** literal Level 2 eligibility (9.4.3.1 → 9.2.2(e)(1), owner policy): eligible / not eligible (Level 3 required) / indeterminate, in the checks, level outcome, report and UI; calculation not blocked ([LEVEL2_POLICY_09934_INCREMENT.md](LEVEL2_POLICY_09934_INCREMENT.md), EDR-H73); applicability register 0.22.0, inventory 2.0.30 (25 partial entries remain). Next: P2, the 9B.14.4 interior crack-front kernel.

**0.99.33:** official 2023 errata (record 23-879) applied: Eqs. 9B.56/9B.69, the 9F.3/9F.4 sign, the 9F.4.2.1(e) reference and post-1990 J = 100; every other item dispositioned ([ERRATA_09933_INCREMENT.md](ERRATA_09933_INCREMENT.md), EDR-H72); engine 0.62.0, inventory 2.0.29, schema unchanged. Next: P1 (9.4.3.1 literal Level 2 policy), then P2–P5.

**0.99.32:** project membership and visibility (firm access design §3, E-02 inside a firm): restricted projects visible to their members only, project roles lead / engineer / reviewer / reader, a project check on every record route and list, append-only membership history in the audit log and the project report, and **Members & access…** on the project card ([PROJECT_MEMBERSHIP_09932_INCREMENT.md](PROJECT_MEMBERSHIP_09932_INCREMENT.md), EDR-H71); schema 14, engine and coverage inventory unchanged (2.0.28 from 0.99.31; no coverage changed). Review requested ([CODEX_REVIEW_REQUEST_09932.md](CODEX_REVIEW_REQUEST_09932.md)); the 0.99.30 closure review is still outstanding. Next: the PEs' M-1/M-2, then single sign-in (design §5) when the owner resumes the platform work; owner items for the finder are unchanged.
**0.99.31:** the PE comments of 24 October 2026 (Comments.pptx, C-1–C-6): single step numbers in Getting started; the inaccurate “nothing is saved” sentence removed; the deepest (a, φ = 90°) and surface (c, φ = 0°) points named and a live Solution limits check of a/t, a/c and t/Ri for cylinder surface cracks; weld joints offered by component with the 9.3.6.2 note for inclined welds; “Failed to fetch” replaced by a plain message and the reason force and moment has no longitudinal-crack solution; the flaw figure cites the printed page ([PE_COMMENTS_09931_INCREMENT.md](PE_COMMENTS_09931_INCREMENT.md), EDR-H70); inventory 2.0.28, flaw figures 2.15.0, engine and schema unchanged. Open for the owner and PEs: a project-wide switch from PDF to printed pages, the joint lists per component, and a/c up to 2.0 with long cracks in the assessment. The 0.99.30 closure review is still requested.

**0.99.30:** fixes for Codex's 0.99.27–0.99.29 review: R-42 (only protected `keep-*` images reach a stage and the pipeline never deletes them; no ECR lifecycle policy), R-45 (worked cases never match contradicting facts), R-46 (blank calculator sessions), R-47 (stale finder answers), R-48 (every model attempt audited and limited), R-49 (`?` refused in model ARNs) ([REVIEW_FIXES_09930_INCREMENT.md](REVIEW_FIXES_09930_INCREMENT.md), EDR-H69); inventory 2.0.27, engine and schema unchanged. Closure review requested ([CODEX_REVIEW_REQUEST_09930.md](CODEX_REVIEW_REQUEST_09930.md)). Next (owner and PEs) is unchanged: model access, price and quotas in the AWS account, the cost approval and the model evaluation; the PE trial needs beta, whose stand-up is tabled.

**0.99.29:** assessment finder step 2: guided interpretation with a Bedrock adapter that is off by default, proposals confirmed one by one, limits and search fallback, the stage permission and the draft 40-prompt evaluation set ([ASSESSMENT_FINDER_09929_INCREMENT.md](ASSESSMENT_FINDER_09929_INCREMENT.md), EDR-H68); inventory 2.0.26, engine and schema unchanged. No model has been called. Review requested ([CODEX_REVIEW_REQUEST_09929.md](CODEX_REVIEW_REQUEST_09929.md)). Next (owner and PEs): confirm model access, price and quotas in the AWS account and approve the cost; run the evaluation set with the model; the PE trial (step 3) needs beta, whose stand-up is tabled.

**0.99.28:** fixes for Codex's 0.99.26 pipeline review R-40–R-44: Terraform 1.10 for the locking backend, rollback tooling from the pipeline revision, deployed images never expire, exact Cognito identity and service binding in the smoke check, and a quiesced, single-transaction cutover restore with fingerprint verification ([PIPELINE_FIXES_09928_INCREMENT.md](PIPELINE_FIXES_09928_INCREMENT.md), EDR-H67); inventory 2.0.25, engine unchanged. Closure review requested ([CODEX_REVIEW_REQUEST_09928.md](CODEX_REVIEW_REQUEST_09928.md)); the 0.99.27 finder review is still requested. The beta stand-up stays tabled (owner, 23 October 2026).

**0.99.27:** assessment finder, step 1 of the [Bedrock finder handoff](ASSESSMENT_FINDER_BEDROCK_HANDOFF.md): versioned catalog, deterministic search and prototype, no model call ([ASSESSMENT_FINDER_09927_INCREMENT.md](ASSESSMENT_FINDER_09927_INCREMENT.md), EDR-H66); inventory 2.0.24, engine unchanged. Review requested ([CODEX_REVIEW_REQUEST_09927.md](CODEX_REVIEW_REQUEST_09927.md), R-45 onward). Next for the finder: step 2 (partial interpretation, Bedrock adapter, limits and fallback) once model access is confirmed, then the 40-prompt evaluation with the PEs. R-40–R-44 fixed in 0.99.28.

**0.99.26:** staged deployment pipeline ([STAGED_DEPLOYMENT_09926_INCREMENT.md](STAGED_DEPLOYMENT_09926_INCREMENT.md), EDR-H65); inventory 2.0.23, engine unchanged. Next: the owner's stand-up prerequisites (domain, state bucket, GitHub settings), then beta replaces `ffs-pe-eval` ([DEPLOYMENT.md](DEPLOYMENT.md#replacing-ffs-pe-eval)); Codex review ([CODEX_REVIEW_REQUEST_09926.md](CODEX_REVIEW_REQUEST_09926.md)).

**0.99.25:** fixes for Codex closure follow-ups R-37–R-39 ([REVIEW_FIXES_09925_INCREMENT.md](REVIEW_FIXES_09925_INCREMENT.md), EDR-H64); engine 0.61.0, inventory 2.0.22. R-37–R-39 closed by Codex against 1794939 ([CODEX_REVIEW_09925.md](CODEX_REVIEW_09925.md)): **all findings R-29–R-39 are closed**, no new findings. Open: PE qualification and decisions (EDR-H53–H64, 9.4.3.1, EDR-C123).

**0.99.24:** fixes for Codex review findings R-29–R-36 ([REVIEW_FIXES_09924_INCREMENT.md](REVIEW_FIXES_09924_INCREMENT.md), EDR-H63); engine 0.60.0, inventory 2.0.21. Codex closure ([CODEX_REVIEW_09924.md](CODEX_REVIEW_09924.md)): six closed; R-30/R-33 partially resolved, follow-ups R-37–R-39 fixed in 0.99.25.

**0.99.23:** STEPs 8/9 and the solution families ([PART9_PARTIAL_SOLUTIONS_09923_INCREMENT.md](PART9_PARTIAL_SOLUTIONS_09923_INCREMENT.md), EDR-H62); engine 0.59.0, inventory 2.0.20. **The Part 9 completion plan is delivered:** 0 not implemented, 26 partial for stated reasons. Reviewed by Codex ([CODEX_REVIEW_09923.md](CODEX_REVIEW_09923.md), R-29–R-36 fixed in 0.99.24).

**0.99.22:** Level 3 Methods C and E ([PART9_LEVEL3_CE_09922_INCREMENT.md](PART9_LEVEL3_CE_09922_INCREMENT.md), EDR-H61); engine 0.58.0, inventory 2.0.19; Part 9 has one partial entry left (9.4.3.1, a PE decision).

**0.99.21:** remediation, monitoring and documentation ([PART9_REMEDIATION_09921_INCREMENT.md](PART9_REMEDIATION_09921_INCREMENT.md), EDR-H60); inventory 2.0.18; no Part 9 item remains not implemented.

**0.99.20:** remaining life and leak-before-break ([PART9_LBB_LIFE_09920_INCREMENT.md](PART9_LBB_LIFE_09920_INCREMENT.md), EDR-H59); engine 0.57.0, inventory 2.0.17.

**0.99.19:** Annex 9I crack-front averaged K ([PART9_ANNEX9I_09919_INCREMENT.md](PART9_ANNEX9I_09919_INCREMENT.md), EDR-H58); engine 0.56.0, inventory 2.0.16.

**0.99.18:** assessment levels, actions and the limiting flaw size ([PART9_LEVELS_09918_INCREMENT.md](PART9_LEVELS_09918_INCREMENT.md), EDR-H57); engine 0.55.0, inventory 2.0.15.

**0.99.17:** characterization and inspection ([PART9_CHARACTERIZATION_09917_INCREMENT.md](PART9_CHARACTERIZATION_09917_INCREMENT.md), EDR-H56); engine 0.54.0, inventory 2.0.14.

**0.99.16:** data requirements and the Table 9.1 datasheet ([PART9_DATASHEET_09916_INCREMENT.md](PART9_DATASHEET_09916_INCREMENT.md), EDR-H55); inventory 2.0.13.

**0.99.15:** Part 9 scope and applicability ([PART9_SCOPE_09915_INCREMENT.md](PART9_SCOPE_09915_INCREMENT.md), EDR-H54); engine 0.53.0, inventory 2.0.12.

**0.99.14:** Part 9 reconciliation, first increment of [PART9_COMPLETION_PLAN.md](PART9_COMPLETION_PLAN.md) ([PART9_RECONCILIATION_09914_INCREMENT.md](PART9_RECONCILIATION_09914_INCREMENT.md), EDR-H53); engine 0.52.0, inventory 2.0.11.

**0.99.13:** fix for Codex review finding R-28, Level 3 material data in templates ([REVIEW_FIXES_09913_INCREMENT.md](REVIEW_FIXES_09913_INCREMENT.md), EDR-H52); inventory 2.0.10. R-28 closed by Codex 2026-10-21 ([CODEX_REVIEW_09913.md](CODEX_REVIEW_09913.md)); every reported Codex finding through R-28 has a recorded closure. Open: PE review of the 32 starter cases and of EDR-C132/H43–H52.

**0.99.12:** fixes for Codex review findings R-20–R-27 ([REVIEW_FIXES_09912_INCREMENT.md](REVIEW_FIXES_09912_INCREMENT.md), EDR-H51); engine 0.51.0, inventory 2.0.9. R-20–R-27 closed by Codex ([CODEX_REVIEW_09912.md](CODEX_REVIEW_09912.md)).

**0.99.11:** any printed 9F.5 cyclic law in the growth and remaining-life forms ([GROWTH_LAWS_09911_INCREMENT.md](GROWTH_LAWS_09911_INCREMENT.md), EDR-H50); engine 0.50.0, inventory 2.0.8. **The coverage integration plan is complete.** R-19 (with the residual R-12 issue) was closed by Codex on 2026-10-21 ([CODEX_REVIEW_0994.md](CODEX_REVIEW_0994.md)). Open: PE review of the 32 starter cases and of EDR-C132/H43–H50; then the platform increments of docs/REVIEW_ISSUANCE_DESIGN.md §8 / docs/FIRM_ACCESS_DESIGN.md §9 resume.

**0.99.10:** starter cases for every assessment route ([STARTER_CASES_09910_INCREMENT.md](STARTER_CASES_09910_INCREMENT.md), EDR-H49); matrix 50 / 0 / 50; the 32 cases and their expected results await PE review.

**0.99.9:** the eight 9B.14 arbitrary-stress solutions as an assessment route ([ARBITRARY_ROUTE_0999_INCREMENT.md](ARBITRARY_ROUTE_0999_INCREMENT.md), EDR-H48); engine 0.49.0, inventory 2.0.7, matrix 50 routes / 0 tool-only / 18 sampled.

**0.99.8:** cracks at a hole in a plate (KPHTC1/KPHTC2, KPHSC1/KPHSC2) as an assessment route ([HOLE_ROUTE_0998_INCREMENT.md](HOLE_ROUTE_0998_INCREMENT.md), EDR-H47); engine 0.48.0, inventory 2.0.6, matrix 42 / 8 / 18.

**0.99.7:** circumferential through-wall cracks KCTCC1/KCTCC2 as an assessment route ([CIRC_THROUGH_WALL_0997_INCREMENT.md](CIRC_THROUGH_WALL_0997_INCREMENT.md), EDR-H46); engine 0.47.0, inventory 2.0.5, matrix 38 / 12 / 18.

**0.99.6:** plate tool options (Table 9B.3, Eq. 9B.41/9B.42, 9B.3.4.2(d) shell) in saved assessments and the stress-analysis net-section/area inputs ([PLATE_OPTIONS_0996_INCREMENT.md](PLATE_OPTIONS_0996_INCREMENT.md), EDR-H45); engine 0.46.0, inventory 2.0.4.

**0.99.5:** outside-surface longitudinal cylinder families ([OUTSIDE_FAMILY_0995_INCREMENT.md](OUTSIDE_FAMILY_0995_INCREMENT.md), EDR-C132/H44): the outside surface is a normal start-dialog route, saved assessment, report, study and template, checked against the longitudinal and infinite-crack calculators; inventory 2.0.3, engine 0.45.0.

**0.99.4:** Codex closure finding R-19 fixed ([REVIEW_FIXES_0994_INCREMENT.md](REVIEW_FIXES_0994_INCREMENT.md), EDR-H43): the review, comment, policy and library writers take the issuance's writer lock, so on PostgreSQL an issuance cannot commit against a record changed after its checks and concurrent writers no longer collide on sequence; closure requested in [CODEX_REVIEW_REQUEST_0994.md](CODEX_REVIEW_REQUEST_0994.md).

**0.99.3:** coverage integration matrix and plan ([INTEGRATION_MATRIX_0993_INCREMENT.md](INTEGRATION_MATRIX_0993_INCREMENT.md), [COVERAGE_INTEGRATION_PLAN.md](COVERAGE_INTEGRATION_PLAN.md), EDR-H42). Codex's closure review of 0.99.2 ([CODEX_REVIEW_0992.md](CODEX_REVIEW_0992.md)) closes R-09–R-18 and raises R-19 (PostgreSQL review, comment and policy writers bypass the issuance lock).

**0.99.2:** Codex review fixes R-09–R-18 ([REVIEW_FIXES_0992_INCREMENT.md](REVIEW_FIXES_0992_INCREMENT.md), EDR-C130/C131/H41); independent closure requested in [CODEX_REVIEW_REQUEST_0992.md](CODEX_REVIEW_REQUEST_0992.md). Next: project membership (firm-access design §3) and the PEs' decisions.

**0.99.1:** administrator role separate from engineering approval (firm-access design §4): accounts and policy are the administrator's, acceptance and issuance the approver's, both may be held, legacy approvers keep both on upgrade ([ADMIN_ROLE_0991_INCREMENT.md](ADMIN_ROLE_0991_INCREMENT.md), EDR-H40). Next: project membership and visibility (design §3) and the PEs' decisions D-1–D-8, M-1/M-2.

**Independent review requested (owner, 20 October 2026):** [CODEX_REVIEW_REQUEST_0982_0991.md](CODEX_REVIEW_REQUEST_0982_0991.md) asks Codex to review every change since its last review, 0.98.2 through 0.99.1 (the annex coverage plan and the first two platform increments). Claude remains the implementation owner and will fix confirmed findings.

**0.99.0:** issuance of reviewed records (design §6): append-only issuances with stored package bytes and hashes, ISSUED / RENDITION / SUPERSEDED marks, review-card issuance, project report count ([ISSUANCE_0990_INCREMENT.md](ISSUANCE_0990_INCREMENT.md), EDR-H39). Next: the PEs' decisions D-1–D-8, then study/tool-run flags, the administrator role and project membership per the two designs.

**0.98.18:** Annex 9A validation records (generated per work package from the inventory and the register) and closure of the Annex 9A–9F coverage plan; inventory 2.0.0 with no open annex item ([ANNEX9A_09818_INCREMENT.md](ANNEX9A_09818_INCREMENT.md), EDR-C129). Next: platform increments resume at 0.99.0 per [PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md); the Part 9 open items stay in the gap analysis.

**0.98.17:** Annex 9F part III (9F.5): the Crack growth laws tool — every printed cyclic law, the pipeline and B31.12 hydrogen laws, the SCC/HAC laws, unit conversion and Tables 9F.6–9F.10 ([ANNEX9F3_09817_INCREMENT.md](ANNEX9F3_09817_INCREMENT.md), EDR-C128); Annex 9F complete. Next: 0.98.18 Annex 9A validation records and closure of the annex plan.

**0.98.16:** Annex 9F part II (9F.4): the Toughness estimation tool — ASME XI curves, the Master Curve with its T0 options, consistency check and shifts, the upper-shelf cap, electroslag, warm pre-stress, the Charpy J-R curve and Table 9F.2 ([ANNEX9F2_09816_INCREMENT.md](ANNEX9F2_09816_INCREMENT.md), EDR-C127). Next: 0.98.17 Annex 9F part III (crack-growth material data, 9F.5).

**0.98.15:** Annex 9F part I (9F.1–9F.3): the Charpy & toughness tool — sub-size corrections, the tanh transition-curve fit, the exemption-curve and Level 1/Part 12 reference temperatures with the Table 9.2 comparison (EDR-C126), J/CTOD/K and ASME VIII toughness, Tables 9F.1 and 9F.3 ([ANNEX9F1_09815_INCREMENT.md](ANNEX9F1_09815_INCREMENT.md)). Next: 0.98.16 Annex 9F part II (toughness estimation, 9F.4).

**0.98.14:** Annex 9D part II (9D.7–9D.13 and Figures 9D.1–9D.16): corner, branch, tee and repair equations mapped with hand checks, the 9D.13 simulation conditions recorded with simulation-based profiles ([ANNEX9D2_09814_INCREMENT.md](ANNEX9D2_09814_INCREMENT.md), EDR-C125); Annex 9D complete. Next: 0.98.15 Annex 9F part I (Charpy and fracture toughness, 9F.2/9F.3).

**0.98.13:** Annex 9D part I (9D.1–9D.6): guidance, heat input and Table 9D.1, PWHT and pressure test, girth and seam distributions mapped; the 9D.2.7/9D.2.8 routes recorded on the polynomial residual profile ([ANNEX9D1_09813_INCREMENT.md](ANNEX9D1_09813_INCREMENT.md), EDR-C124). Next: 0.98.14 Annex 9D part II (9D.7–9D.13 and Figures 9D.1–9D.16).

**0.98.12:** weight functions (9B.14): the identities and closed forms checked, the 9B.14.4 crack-front forms as a diagnostic outside the FAD with the discrepancy recorded for source review ([WEIGHTFN_09812_INCREMENT.md](WEIGHTFN_09812_INCREMENT.md), EDR-C123). Next: 0.98.13 Annex 9D I (applicability, data, heat input, modifying factors, girth and seam welds).

**0.98.11:** nozzles, rings, bars and bolts, fillet welds, elbows, sleeves and clad (9B.7–9B.13, 9C.7–9C.13): limits with every attachment result, the general-solution clauses stated and checked ([ATTACHMENTS_09811_INCREMENT.md](ATTACHMENTS_09811_INCREMENT.md), EDR-C122). Next: 0.98.12 weight functions (9B.14 completion: 9B.14.4, 9B.14.6).

**0.98.10:** spheres (9B.6, 9C.6): limits with every sphere result, the long-crack interpolation with Table 9B.18, Figures 9B.24/9B.25 ([SPHERES_09810_INCREMENT.md](SPHERES_09810_INCREMENT.md), EDR-C121). Next: 0.98.11 nozzles, rings, bars, fillet welds, elbows, sleeves and clad (9B.7–9B.13, 9C.7–9C.13).

**0.98.9:** cylinders II-b, the Longitudinal crack tool (KCSCLE1/KCSCLE2 on both surfaces, the long-crack interpolation, Eq. 9C.85 with both Ms forms, Table 9C.2 inside and outside), the weight-function outside route and Figures 9B.17–9B.20 ([CYLINDERS2B_0989_INCREMENT.md](CYLINDERS2B_0989_INCREMENT.md), EDR-C118–C120). Next: 0.98.10 spheres (9B.6, 9C.6).

**0.98.8:** cylinders II-a, circumferential cracks with the heavy-wall Tables 9C.3/9C.4 and the long-crack interpolation ([CYLINDERS2A_0988_INCREMENT.md](CYLINDERS2A_0988_INCREMENT.md), EDR-C116/C117). Next: 0.98.9 cylinders II-b (longitudinal semi-elliptical in the engine, embedded cylinders, 9C.14 completion).

**0.98.7:** cylinders I, through-wall and infinite-length (9B.5.1–9B.5.6, 9C.5.1–9C.5.6; [CYLINDERS1_0987_INCREMENT.md](CYLINDERS1_0987_INCREMENT.md), EDR-C115): limits with every result; the family covered in the inventory. Next: 0.98.8 cylinders II — surface, embedded and heavy wall (9B.5.7–9B.5.19, 9C.5.7–9C.5.19, 9C.14).

**0.98.6:** Annex 9B.4/9C.4 plates with holes ([HOLES_0986_INCREMENT.md](HOLES_0986_INCREMENT.md), EDR-C114): limits with every hole result; the family covered in the inventory. Next: 0.98.7 cylinders I (through-wall and infinite-length, 9B.5.1–9B.5.6, 9C.5.1–9C.5.6).

**0.98.5:** Annex 9B.3/9C.3 plates ([PLATES_0985_INCREMENT.md](PLATES_0985_INCREMENT.md), EDR-C109–C113): Table 9B.3, the 9B.41/9B.42 and shell options, the 9B.3.6 closed-form weight function, limits with every plate/embedded result, Figures 9B.4–9B.6. Next: 0.98.6 plates with holes (9B.4, 9C.4).

**0.98.4:** Annex 9B.1–9B.2 and 9C.1–9C.2 stress analysis and surface correction ([STRESS_ANALYSIS_0984_INCREMENT.md](STRESS_ANALYSIS_0984_INCREMENT.md), EDR-C106–C108): the stress-analysis tool (distributions, surface correction factors, load ratio and Figure 9C.1 zones), Table 9B.1 as data, the 9B.1/9C.1 guidance. Next: 0.98.5 plates (9B.3, 9C.3).

**0.98.3:** Annex 9E complete coverage and the coverage framework ([ANNEX9E_COVERAGE_0983_INCREMENT.md](ANNEX9E_COVERAGE_0983_INCREMENT.md), EDR-H38/C104/C105): coverage modes in the inventory, the 9E.1 conditions on every COA result, Annex 9B stress forms and the computed through-wall Lr. Next: 0.98.4, the 9B.1–9B.2 and 9C.1–9C.2 stress analysis and surface-correction clauses.

**0.98.2:** Home templates card refresh — GitHub CI on 0.98.1 caught a 0.95.0 race where Home rendered before a template reload answered ([TEMPLATES_REFRESH_0982_INCREMENT.md](TEMPLATES_REFRESH_0982_INCREMENT.md)). The planned sequence shifts by one: 0.98.3 PE decisions and study/tool-run flags, 0.98.4 administrator role, 0.98.5 project membership, 0.98.6 single sign-in, 0.99.0 issuance.

**0.98.1:** Codex review fixes R-06 (author attribution written in the save's transaction; unattributed records saved after accounts existed fail closed) and R-07 (single sign-in design verifies the ALB-signed header with the ALB key; three-layer logout) ([REVIEW_FIXES_0981_INCREMENT.md](REVIEW_FIXES_0981_INCREMENT.md)). Owner action before upgrading the hosted evaluation: add a second approver (the owner cannot self-accept and the PEs are reviewers). Next: 0.98.2 PE decisions D-1–D-4 and study/tool-run flags, 0.98.3 administrator role, 0.98.4 project membership, 0.98.5 single sign-in, 0.99.0 issuance.

**0.98.0:** review independence and evidence flags (E-04, first increment) — the policy's independence rule (author–approver by default, author–checker–approver, or none) is enforced on every review event and recorded in it; evidence flags cannot be accepted as is ([REVIEW_INDEPENDENCE_0980_INCREMENT.md](REVIEW_INDEPENDENCE_0980_INCREMENT.md), EDR-H37). The E-04 [review and issuance design](REVIEW_ISSUANCE_DESIGN.md) (decisions D-1–D-8) and the E-02 [firm access design](FIRM_ACCESS_DESIGN.md) (decisions P-1–P-4, M-1–M-2) are ready for the PE and platform review ([ENTERPRISE_START.md](ENTERPRISE_START.md) task 3). Next: the PEs' decisions applied (0.98.1 study/tool flags and flag kinds), the administrator role separate from approver (0.98.2), then project membership (0.98.3) and issuance (0.99.0) per the two designs; Codex review of 0.98.0 requested.

**0.97.3:** sign-in limit race found by GitHub CI on 0.97.2 — the recorded failures are now read under the limiter's lock ([SIGNIN_RACE_0973_INCREMENT.md](SIGNIN_RACE_0973_INCREMENT.md)).

**0.97.2:** access review fixes — Codex review R-01–R-05 of 0.96.1–0.97.1: loopback-only local mode, sign-in attempt limits, secret-referenced AWS bootstrap, browser stop on a failed session check, retained PostgreSQL log ([ACCESS_REVIEW_FIXES_0972_INCREMENT.md](ACCESS_REVIEW_FIXES_0972_INCREMENT.md), EDR-H36). Codex to confirm closure. Next: the E-04 review/issuance and E-02 firm-access designs for the PE and platform review ([ENTERPRISE_START.md](ENTERPRISE_START.md)).

**0.97.1:** deployment checks — the GitHub run of 0.97.0 found that the PostgreSQL copy test and the image smoke test read anonymously, and that the image lacked `scripts/create_admin.py`; all fixed ([DEPLOYMENT_CHECKS_0971_INCREMENT.md](DEPLOYMENT_CHECKS_0971_INCREMENT.md)).

**0.97.0:** access control — sign-in for every customer-data route in every deployment, server-side first administrator, generated access matrix (addresses E-01 pending independent review; [ACCESS_CONTROL_0970_INCREMENT.md](ACCESS_CONTROL_0970_INCREMENT.md), EDR-H35). Next: the E-04 review/issuance and E-02 firm-access designs for the PE and platform review ([ENTERPRISE_START.md](ENTERPRISE_START.md) task 3), and unambiguous defects meanwhile.

**Earlier — 0.96.1:** report integrity — recorded text prints verbatim and every report states the source and method qualification; the 0.96.0 display rules are removed (closes E-03 pending independent review; [REPORT_INTEGRITY_0961_INCREMENT.md](REPORT_INTEGRITY_0961_INCREMENT.md), EDR-H34). Next: E-01, authentication for every customer-data and report route with controlled first-administrator provisioning ([ENTERPRISE_START.md](ENTERPRISE_START.md) task 1).

**Earlier — 0.96.0:** enterprise language — the screens and reports worded for engineering-firm users, with shared display rules and the Verification & administration area ([ENTERPRISE_LANGUAGE_0960_INCREMENT.md](ENTERPRISE_LANGUAGE_0960_INCREMENT.md), EDR-H33). GitHub pushes remain frozen by the owner (local commits only). AWS deployment, queued studies and single sign-on remain planned work; sequence them under the enterprise access, engineering-qualification and operations gates above. Infrastructure creation still requires the previously recorded account, region, domain and cost decisions.

**Previous — 0.95.0:** your own workflow — own assessment templates and the company checklist ([OWN_WORKFLOW_0950_INCREMENT.md](OWN_WORKFLOW_0950_INCREMENT.md), EDR-H32); GitHub pushes are frozen by the owner (local commits only). Next: the AWS deployment once the owner provides account, region, domain and cost approval; then queued studies and single sign-on (0.96.0).

**Earlier — 0.94.0:** the first-time user journey — new assessments from scratch (method families, blank unused inputs, start dialog, missing-input list, step guide) and the 23 sample projects recreated from a blank start ([FIRST_USER_JOURNEY_0940_INCREMENT.md](FIRST_USER_JOURNEY_0940_INCREMENT.md), EDR-H31). Next: the AWS deployment (waiting on the owner's account, region, domain and cost approval) and a Git release; then queued studies and single sign-on (0.95.0).

**Previous — 0.93.1:** AWS deployment (owner decision): Terraform for ECS Fargate, RDS PostgreSQL, ALB/ACM, Secrets Manager, CloudWatch, and the GitHub OIDC deployment on version tags ([AWS_0931_INCREMENT.md](AWS_0931_INCREMENT.md), EDR-H29/H30). Repository: private rengithfrancis-cyber/ffs-workbench. Waiting on the owner: AWS account, region, domain and cost approval before the first apply. Next: queued studies and single sign-on.

**Previous — 0.93.0:** PostgreSQL workspace beside SQLite with a verified copy, the production container and Compose stack with HTTPS and backups, and GitHub Actions CI ([DATA_DEPLOYMENT_0930_INCREMENT.md](DATA_DEPLOYMENT_0930_INCREMENT.md), [DEPLOYMENT.md](DEPLOYMENT.md), EDR-H28–H30).

**Previous — 0.92.1:** inputs the selected route cannot use are greyed out with the reason, proven by perturbation on every route ([INPUT_RELEVANCE_0921_INCREMENT.md](INPUT_RELEVANCE_0921_INCREMENT.md), EDR-H27); the sub-size Charpy convention is an open owner decision (EDR-D14).

**Previous — 0.92.0:** the owner's three workbooks — every option mapped to a product route, with the missing Annex 9F toughness routes, the first-order-polynomial loading, the nozzle positions and tee routes in the guide, and the sub-size and design-temperature helpers ([WORKBOOK_OPTIONS_0920_INCREMENT.md](WORKBOOK_OPTIONS_0920_INCREMENT.md), [WORKBOOK_OPTION_COVERAGE.md](WORKBOOK_OPTION_COVERAGE.md), EDR-C103/D13/H26). Next: 0.93.0 data and deployment (owner decisions on PostgreSQL, target, SSO and queued studies pending).

**Previous — 0.91.0:** server-side PDF for every report (headless Chromium, same engine as Print) and the record re-run with a difference table ([PDF_RERUN_0910_INCREMENT.md](PDF_RERUN_0910_INCREMENT.md), EDR-H24/H25). Next: 0.92.0 data and deployment (PostgreSQL option, backup and restore, deployment recipe, queued studies, SSO).

**Previous — 0.90.1:** Annex 9H constraint-modified Master Curve toughness for surface flaws (engine 0.42.0) ([CONSTRAINT_9H_0901_INCREMENT.md](CONSTRAINT_9H_0901_INCREMENT.md), EDR-B21/C102). Phase D of the product-levers plan is complete. Next: phase E platform — 0.91.0 server-side PDF and record re-run with a difference table, then 0.92.0 data and deployment — per [PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md).

**Previous — 0.90.0:** Level 3 — Method D ductile tearing with Table 9F.3 J-R curves and the Level 3 record (method, 9.4.4.2 uncertainty, 9.4.4.3 documentation; C and E out of scope) ([LEVEL3_0900_INCREMENT.md](LEVEL3_0900_INCREMENT.md), EDR-B20/C101/F05). Next: 0.90.1 Annex 9H constraint-modified toughness.

**Previous — 0.89.0:** remaining Annex 9F/9D levers (engine 0.40.0) — Master Curve T0 shifts for dynamic, arrest, hydrogen and temper embrittlement; the 9D.4.2 pressure-test factor; the Figure 9.19 note 3 cut-off ([LEVERS_0890_INCREMENT.md](LEVERS_0890_INCREMENT.md), EDR-D12/E05/C100). Next: 0.90.0 Level 3 (phase D of [PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md)).

**Previous — 0.88.0:** guided solution selection (engine 0.39.0) — declaration → Annex 9B/9C candidates and the Annex 9D clause, KFWSCE1 and 9B.12.2 side by side, the choice and its alternatives recorded on the run ([SOLUTION_GUIDE_0880_INCREMENT.md](SOLUTION_GUIDE_0880_INCREMENT.md), EDR-C99). Next: 0.89.0 remaining Annex 9F/9D levers (phase D of [PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md)).

**Previous — 0.87.0:** multiple load cases (engine 0.38.0) — each case re-runs the solution, the governing case is reported with a table of all cases and per-case LBB ([LOAD_CASES_0870_INCREMENT.md](LOAD_CASES_0870_INCREMENT.md), EDR-C98). Next: 0.88.0 guided solution selection (phase D of [PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md)).

**Previous — 0.86.0:** materials library (schema 10, engine 0.37.0) — materials with Table 2E.7 strength curves and specification minimums, weld procedures, provenance, append-only revisions, the material reference recorded on a run ([MATERIALS_0860_INCREMENT.md](MATERIALS_0860_INCREMENT.md), EDR-B19/D11/H23). Next: 0.87.0 multiple load cases per assessment (phase D of [PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md)).

**Previous — 0.85.0:** organisation policy layer (schema 9) — a per-workspace policy with an append-only history that gates saving, accepting and printing and may require sign-in ([POLICY_0850_INCREMENT.md](POLICY_0850_INCREMENT.md), EDR-H22). Next: phase D of [PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md), 0.86.0 materials library.

**Previous — 0.84.0:** local identity and audit log (schema 8) — accounts with roles, password sign-in, every change stamped and logged, role rules for reviews ([IDENTITY_0840_INCREMENT.md](IDENTITY_0840_INCREMENT.md), EDR-H21). Next: 0.85.0 organisation policy layer (phase C of [PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md)).

**Previous — 0.83.0:** comments on records (schema 7) — threaded, anchored to a STEP or section, printed as a report appendix ([REVIEW_COMMENTS_0830_INCREMENT.md](REVIEW_COMMENTS_0830_INCREMENT.md), EDR-H20). Next: 0.84.0 local identity with roles, login and an audit log; then phase C of the plan.

**Previous — 0.82.0:** engineering review events and sign-off (schema 6) with report marks, and the register triage ([REVIEW_WORKFLOW_0820_INCREMENT.md](REVIEW_WORKFLOW_0820_INCREMENT.md), [EDR_TRIAGE.md](EDR_TRIAGE.md), EDR-H19). Next: 0.83.0 comments on records, 0.84.0 local identity and audit log.

**Previous — 0.81.0:** first increment of the product-levers plan ([PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md)) — review flags on every record, the demo exemplar rule and the clause-completeness matrix ([REVIEW_FLAGS_0810_INCREMENT.md](REVIEW_FLAGS_0810_INCREMENT.md), EDR-C97/H18). Next: 0.81.x register triage, then 0.82.0 review states and sign-off.

**Previous — 0.80.0:** the PE's annotated review of the fillet-weld report — 9B.12.2 general solution route for tee-junction fillet welds, 9F.4.4.2 Option A and Table 9F.2 toughness estimates, explicit STEP 9 K<sub>I</sub><sup>SR</sup> and STEP 10 constraint statements ([PE_REVIEW_0800_INCREMENT.md](PE_REVIEW_0800_INCREMENT.md), EDR-C94–C96, H17).

**Previous — 0.79.0:** the open demo-readiness items closed — tool result summaries (P1-4), the per-crack-type report audit (P1-5), dark theme, shortcuts, onboarding card, What's new, About (P2-1 to P2-5) — plus Table 9D.1 heat input by process ([POLISH_0790_INCREMENT.md](POLISH_0790_INCREMENT.md), EDR-C93/H16). Open by decision only: outside-surface templates with Annex 9D (datum to be stated), Figure 9.19 note 3, the product name, the Codex review of 0.74.0–0.79.0.

**Previous — 0.78.0:** the report walks 9.4.3.2 in order (STEP 1 → 12, with STEP 5 flaw dimensions and STEP 3 tensile strength), the Lr cut-off basis of Figure 9.19 note 2 (material class or flow stress), heat input from welding parameters for 9D.5.1, and typical modulus defaults in the COA/LBB tools ([CUTOFF_STEPS_0780_INCREMENT.md](CUTOFF_STEPS_0780_INCREMENT.md), EDR-C91/C92/H15). Open: tool result summary sentences, per-crack-type report audit, P2.

**Previous — 0.77.0:** Annex 9D residual stress for every crack geometry (tee joints 9D.11, girth ⊥ 9D.5.1, seam ∥ 9D.6.2, spheres 9D.7/9D.8, tanks 9D.9) with per-geometry clause selection, the fillet-weld membrane/bending reduction and the ring G0–G4 path, and report provenance for residual stress (STEP 2) and toughness (STEP 4) — triggered by a PE's review of the fillet-weld report ([REVIEW_RESIDUAL_TOUGHNESS_BASIS.md](REVIEW_RESIDUAL_TOUGHNESS_BASIS.md), [RESIDUAL_BASIS_0770_INCREMENT.md](RESIDUAL_BASIS_0770_INCREMENT.md), EDR-C87–C90, H14). Open: outside-surface templates still uniform-only; STEP 3 tensile strength; heat input as a class.

**Previous — 0.76.0:** the web application adopts the report palette and typography (owner: "sure" to matching the UI) — colour-token remap of the stylesheet, charts and favicon; presentation only (see [UI_THEME_0760_INCREMENT.md](UI_THEME_0760_INCREMENT.md)).

**Previous — 0.75.0:** report visual redesign at the owner's request — system-font typography, near-black/grey palette with one blue accent, ruled table titles, matching chart palette across the engineering, project, tool-run and run/study reports; presentation only (see [REPORT_DESIGN_0750_INCREMENT.md](REPORT_DESIGN_0750_INCREMENT.md), EDR-H13). Open items unchanged: P1-4 follow-ups, remaining P1-5 polish, P2, EDR review backlog (179 entries).

**Previous — 0.74.0:** fixes for [the Codex review of 0.68.0–0.73.0](CODEX_REVIEW_0680_0730.md): F1 — Method B records print their own FAD (archived Eq. 9.19/9.20 ordinates, Eq. 9.19 attribution, recorded-basis table; study figures follow the cases' curves) and F2 — tool-run reports print the complete stored request and result with unrounded values (see [REPORT_FIX_0740_INCREMENT.md](REPORT_FIX_0740_INCREMENT.md), EDR-C86/H12). **Method B is now end to end through engineering reporting.** Open: P1-4 follow-ups (tool defaults, summary sentences), remaining P1-5 report polish, P2 items, and the independent-review backlog (178 EDR entries).

**Previous — 0.73.1:** fix for the relayed [Codex review of 0.55.1](CODEX_REVIEW_0551.md) finding N1 — growth block-source text preserved by input type (see [REVIEW_FIX_0731_INCREMENT.md](REVIEW_FIX_0731_INCREMENT.md)).

**Previous — 0.73.0:** the Method B editor UI and archived-ordinate FAD plotting (engine 0.32.1 SI fix; see [METHODB_UI_INCREMENT.md](METHODB_UI_INCREMENT.md)). **All three owner-decided streams of 2026-10-17 are delivered** (P1-1 formatting/disclosures, P1-4 tool-run records, Level 3 Method B). Open: Method B in the printed report (queued with P1-5), small P1-4 follow-ups (tool defaults, summary sentences), P2 items, and the independent-review backlog (176 EDR entries with Codex's triage priorities).

**Previous — 0.72.0:** Level 3 Method B material-specific FAD as a per-calculation backend option (Eqs. 9.19/9.20, engine 0.32.0; see [LEVEL3B_INCREMENT.md](LEVEL3B_INCREMENT.md), EDR-C85). **Next: the Method B editor UI** (Method & coefficients curve editor, FAD chart from archived ordinates, report/studies surfacing), then the small P1-4 follow-ups (tool defaults, summary sentences). The independent-review backlog stands at 176 EDR entries.

**Previous — 0.71.0:** P1-4 per the owner's decision: immutable, versioned tool-run records with project linkage, server-verified saves (same-endpoint recalculation + fingerprint check), idempotent retries, a Records › Tool runs tab, printable report and exact-JSON export; reopening never recalculates (see [TOOLRUNS_INCREMENT.md](TOOLRUNS_INCREMENT.md), EDR-H11, SQLite schema 5). **Next, by owner order: Level 3 Method B** (material-specific FAD option; the existing curve stays the default). The independent-review backlog stands at 175 EDR entries.

**Previous — 0.70.0:** P1-1 part 2 per decision D3: the long method introductions collapse behind keyboard-accessible "Method notes & limitations" disclosures with a one-line summary and the applicability caveat always visible (see [DISCLOSURE_INCREMENT.md](DISCLOSURE_INCREMENT.md), EDR-C84). **P1-1 is complete.** Remaining, in the owner's order: P1-4 immutable tool-run records, then Level 3 Method B. The independent-review backlog stands at 174 EDR entries.

**Previous — 0.69.0:** P1-1 part 1 per the owner's 2026-10-17 decision: display-only number formatting (four significant figures with exact-value titles; no padded zeros) and K/Kmat unit consistency (US pages display ksi√in everywhere; the Kmat editors accept ksi√in and convert to the stored/API psi√in by an exact decimal shift). See [FORMATTING_INCREMENT.md](FORMATTING_INCREMENT.md) and EDR-C83. **Remaining, in the owner's order:** P1-1 part 2 (D3 long-paragraph disclosures), P1-4 immutable tool-run records, Level 3 Method B material-specific FAD. 

**Previous — 0.68.0:** fixes for [the Codex review of 0.60.0–0.67.0](CODEX_REVIEW_0600_0670.md): F1 (hole reference-section ligament refusal, was HTTP 500), F2 (vacuum-ring reference stress takes σmc = 0 per Eq. 9C.83) and Q1 (one-crack fw uses n = 1 per the Eq. 9B.117 instruction). See [REVIEWFIX_0680_INCREMENT.md](REVIEWFIX_0680_INCREMENT.md) and EDR-C77/C81/C82.

**Previous — 0.67.0:** P1-2, the applicability layout (see [APPLICABILITY_LAYOUT_INCREMENT.md](APPLICABILITY_LAYOUT_INCREMENT.md)). Also: 0.66.0 sidebar drawer, 0.65.0 header/status, 0.64.0 grouped tool tabs; the Level 3 (9.4.4) scope assessment — see [LEVEL3_SCOPE.md](LEVEL3_SCOPE.md) and EDR-C80. **The "finish the gap first" plan is complete** (a planning milestone, not full Annex A–F coverage).

**Previous — 0.58.0:** fillet-weld cracks in saved assessments and reports. See [the fillet engine increment](FILLET_ENGINE_INCREMENT.md).

**Previous — 0.57.0:** cracks at fillet welds as a tool (KFWSCE1). See [the fillet increment](FILLET_INCREMENT.md).

**Previous — 0.56.1:** user-perspective demo walkthrough and UI fixes (header method, wording, ring defaults, sidebar label). See [the walkthrough](UX_REVIEW_0561_INCREMENT.md).

**Previous — 0.56.0:** ring-stiffened cylinders in saved assessments and reports. See [the ring engine increment](RING_ENGINE_INCREMENT.md).

**Previous — 0.55.1:** follow-up R1 from [the Codex review of 0.54.1](CODEX_REVIEW_0541.md): typed growth and multiple-flaw fields invalidate while typing. See [the fix](REVIEW_FIX_0551_INCREMENT.md).

**Previous — 0.55.0:** ring-stiffened cylinders as a tool. See [the ring increment](RING_INCREMENT.md).

**Previous — 0.54.1:** fixes for the Codex status review of 0.53.0 (tensile branch for secondary stress; stale tool results; release metadata). See [the fix increment](REVIEW_FIX_0541_INCREMENT.md) and [the review](CODEX_STATUS_REVIEW_0530.md). Increments 0.38.0–0.54.0 (reports, figures, Level 1, circumferential, remaining life, sphere, plate, embedded, nozzle and bar/bolt cracks) are listed in the [README](../README.md); the order of remaining work is in [the gap analysis](PART9_GAP_ANALYSIS.md). P1 items remain in [DEMO_READINESS_TODO.md](DEMO_READINESS_TODO.md).

**Previous — 0.37.0:** demo-ready product shell. See [the demo-ready increment](DEMO_READY_INCREMENT.md) and [the demo script](DEMO_SCRIPT.md).

**Previous — 0.36.0:** through-wall crack and leak-before-break in the main assessment (engine 0.20.0). See [the engine through-wall/LBB increment](THROUGH_WALL_ENGINE_INCREMENT.md).

**Previous — 0.35.0:** circumferential through-wall cracks and circumferential LBB. See [the circumferential through-wall increment](CIRC_THROUGH_WALL_INCREMENT.md).

**Previous — 0.34.0:** leak-before-break numerical steps (9.5.2). See [the LBB increment](LBB_INCREMENT.md).

**Previous — 0.33.0:** longitudinal through-wall crack calculator (KCTCL/RCTCL). See [the through-wall increment](THROUGH_WALL_INCREMENT.md).

**Previous — 0.32.0:** shallow repairs and flaws opposite a repair (9D.12.1(a), engine 0.18.0). See [the repair basis increment](REPAIR_BASIS_INCREMENT.md).

**Previous — 0.31.0:** Annex 9D.12 repair-weld residual profiles (engine 0.17.0). See [the repair weld increment](REPAIR_WELD_INCREMENT.md).

**Previous — 0.30.0:** variable-amplitude fatigue growth with Annex 14C rainflow counting. See [the load spectrum increment](LOAD_SPECTRUM_INCREMENT.md).

**Previous — 0.29.0:** infinite-length crack selectable in the assessment engine (engine 0.16.0). See [the engine integration increment](INFINITE_ENGINE_INCREMENT.md).

**Previous — 0.28.0:** KCSCLL2/RCSCLL2 polynomial stress for the infinite-length crack. See [the polynomial increment](INFINITE_CRACK_POLYNOMIAL_INCREMENT.md).

**Previous — 0.27.0:** infinite-length longitudinal crack calculator (KCSCLL1/RCSCLL1). See [the infinite crack increment](INFINITE_CRACK_INCREMENT.md).

**Previous — 0.24.0:** fatigue crack growth calculator (9F.5.2). See [the crack growth increment](CRACK_GROWTH_INCREMENT.md).

**Previous — 0.23.0:** multiple surface flaws (9.3.6.5). See [the multiple-flaw increment](MULTIPLE_FLAWS_INCREMENT.md).

**Previous — 0.22.0:** Master Curve T0 Options B–D. See [the T0 increment](MASTER_CURVE_T0_INCREMENT.md).

**Previous — 0.21.0:** Master Curve toughness (9F.4.3). See [the Master Curve increment](MASTER_CURVE_INCREMENT.md).

**Previous — 0.20.0:** Annex 9E crack opening area calculator. See [the 9E increment](COA_9E_INCREMENT.md).

**Previous — 0.19.0:** Annex 9D cylinder weld residual profiles. See [the 9D increment](RESIDUAL_9D_INCREMENT.md).

**Previous — 0.18.0:** single surface-flaw characterization (9.3.6). See [the characterization increment](CHARACTERIZATION_INCREMENT.md).

**Previous — 0.17.0:** heavy-wall reference stress (Eq. 9C.124 / Table 9C.2) for full inside pressure, 1 ≤ t/Ri ≤ 3. See [the heavy-wall increment](HEAVY_WALL_INCREMENT.md). Next: flaw characterization (9.3.6).

**Previous — 0.16.0:** Part 9 eligibility screening (9.2.2(a)–(d), literal 9.4.3.1 limits with Lmsd). See [the eligibility increment](ELIGIBILITY_INCREMENT.md). Next: flaw characterization (9.3.6) and the heavy-wall 9C.14 / Table 9C.2 reference method.

**Previous — 0.15.1:** full selected inside-pressure Eq. 9B.187 and paired reference stress (0.15.0) passed independent review; Claude fixed its three low-severity UI findings in 0.15.1. **234 Python, 56 JavaScript, nine frontend/API checks and 70/70 browser tests pass.** See [the increment](PRESSURE_SOLUTION_INCREMENT.md), [review handoff](CLAUDE_REVIEW_0150_HANDOFF.md) and [full A–F plan](IMPLEMENTATION_PLAN.md#source-driven-execution--application-0130-onward). Next: controlled eligibility/characterization rules and wider paired 9B/9C methods, including heavy-wall alternatives. The historical study plan below is retained as evidence.

**Historical plan:** This document records the completed 0.6.0 preview increment. Its split-work ownership table is historical. The current and future working agreement is **Codex implementation with Claude independent review**, as recorded in [AGENTS.md](../AGENTS.md).

The next increment adds bounded studies for the existing 2021 Part 9 cylinder methods. An engineer can compare explicitly entered operating conditions or flaw dimensions, see which cases need new coefficients or interaction inputs, and export the exact study inputs and results. Each case uses the existing calculation engine. A study does not interpolate missing engineering data, locate a maximum acceptable flaw, predict remaining life, or establish equipment acceptance.

## Verified starting point

The initial nine-test baseline and Claude's subsequent 16-test study run both passed with zero skipped, flaky or unexpected results. Their archived evidence is indexed in `docs/evidence/browser-20261015.json` and `docs/evidence/browser-studies-20261015.json`. The numerical engine remains 0.4.0. Governing-source applicability is still unresolved; browser success does not close that engineering gate.

## Work ownership in the shared folder

| Package | Owner | Files | Completion evidence |
|---|---|---|---|
| Study calculation contract and service | Codex | `backend/studies.py`, `backend/app.py`, `tests/test_studies.py`, `docs/STUDY_API.md`, `docs/fixtures/study-preview-*.json` | Bounded requests, independent case execution, complete/incomplete/blocked outcomes, deterministic provenance, no database writes; tests pass |
| Printed report readability | Codex | `backend/reports.py` | Keep numbers on one line; split wide coefficient/interaction tables; preserve archived content and escaping; inspect newly generated PDF at integration |
| Study interface | Claude | `web/app.js`, `web/index.html`, `web/styles.css`, new `web/studies.mjs`, new `tests/test_study_options.mjs`, new `tests/browser/studies.spec.cjs`, `docs/CLAUDE_COMPLETION.md` | Named case editor, current-input capture, explicit single-variable cases, results, manual-data recovery, JSON export, stale-result handling, responsive controls |
| Integration and release record | Codex after Claude finishes | Shared docs, version metadata, regression fixes agreed with Claude | Existing Python/JS/browser checks plus study-specific checks; review evidence; versioned release note |

Claude's start instructions are in [CLAUDE_HANDOFF.md](CLAUDE_HANDOFF.md). The contract is in [STUDY_API.md](STUDY_API.md). Neither contributor edits the other's owned files while that package is active. Propose any needed contract change in the completion note before changing it. Do not reformat unrelated files, replace the package lock, reset the workspace, or touch engineering records in `data/`.

## Delivery sequence

1. Freeze the preview contract and implement the backend with meaningful numerical/API tests. Keep each scenario's coefficient geometry and manual ξ bindings intact so the engine can reject stale data.
2. Implement the Studies view against that contract. Capture cases as independent full input snapshots; changes in the normal editor must not silently rewrite them.
3. Integrate and inspect study results in Chromium. Confirm existing assessment, project, revision, report, export and comparison workflows still pass. A changed pressure may need new ξ; changed depth may need new geometry coefficients. Show these as case-specific work to complete.
4. Add immutable saved studies and project linkage as a separate increment after preview behavior is reviewed. Preview and JSON export are the persistence boundary for this increment; a preview must not appear as a saved engineering record.
5. Expand the Demethanizer source/case inventory, then implement additional reviewed method branches. Source extraction can proceed independently, but equations, stress coordinates and applicability require source evidence before enabling new calculations.
6. Add the production organization/access model, PostgreSQL migrations and deployment verification after the method and data contracts stabilize. Cloud resources are not part of this local increment.

## Acceptance criteria

- Two to 25 explicitly named cases, unique IDs, one example/method family per study; every case carries a complete `CalculationRequest`.
- No automatic rebinding of coefficients, ξ or engineering reviews when generating cases. No substituted or invented table values.
- A valid case matches a standalone `/api/calculate` result exactly. One blocked case does not hide valid cases.
- Missing ξ or an omitted FAD request is incomplete. A known numerical envelope failure stays visible even if another input is missing. All blocked/incomplete cases prevent an overall within-envelope summary.
- Highest observed Lr and Kr are described separately. Neither is described as the governing engineering case or a safe operating limit.
- Reproducible inputs, per-case engine fingerprints, study fingerprint and original units are included in export. Input edits invalidate the displayed study result.
- Calculations remain `disposition: not_evaluated`, with the existing applicability evidence retained.

## Current status

Codex backend and Claude interface packages are integrated as application 0.6.0. The full suite passes 121 Python tests and 17 JavaScript tests. Study contract remains 0.1.0 and numerical engine remains 0.4.0. No numerical-engine equations or stored records changed.

Claude's 16-test Chromium run passed and included the revised report tables. After the final inline-temperature and client-validation fixes, both affected browser scenarios passed again and Codex visually verified the updated report pages. The application 0.6.0 integration follow-up is complete, as recorded in [INTEGRATION_REVIEW.md](INTEGRATION_REVIEW.md). Full governing applicability remains open. The original ownership table records contributions to the completed packages; Codex now owns all implementation and the integration record.

The saved-study package is integrated in application 0.7.0 development preview under [SAVED_STUDIES_PLAN.md](SAVED_STUDIES_PLAN.md). Codex reviewed Claude's earlier contribution and added integration fixes with passing Python/JavaScript regressions. The corrected official browser run passed all 27 scenarios; the 0.7.0 release browser check is closed with archived evidence in [SAVED_STUDIES_INTEGRATION_REVIEW.md](SAVED_STUDIES_INTEGRATION_REVIEW.md). Claude's future role is independent review. This preview-increment document remains the record of the completed 0.6.0 work.


## Subsequent engineering increment — 0.8.0

Delivery step 5 has started: CD2-1 and AB2-1 are implemented in the existing inside-surface branch, bringing Demethanizer numerical coverage to four of eight cases. See [DEMETHANIZER_INCREMENT.md](DEMETHANIZER_INCREMENT.md) for checked source pages, intermediate targets, rounding issues and remaining outside-surface work. Codex owns implementation; Claude reviews completed work. The official 0.8.0 desktop run passed 32/32 and its browser check is closed for the tested implementation. Claude completed independent review; the documentation correction, unchanged conservative ξ behavior and post-run cosmetic sidebar cleanup are recorded in [the resolution](DEMETHANIZER_INCREMENT.md#review-findings-resolved). The earlier 0.7.0 evidence remains archived.


## Outside report increment — application 0.9.0 / engine 0.6.0

All eight Demethanizer original cases now have numerical reproductions. The four outside cases use separate Table 9B.13 rows, zero crack-face pressure and source-specific ξ; the nozzle outside cases include 9500 psi uniform residual stress. Their physical stress-coordinate origin remains unverified, so geometry and primary polynomial stay fixed even with manual coefficients, and arbitrary secondary/residual profiles are blocked. The new source gate cannot be closed by declarations or review notes. This bounded contract is documented in [OUTSIDE_SURFACE_INCREMENT.md](OUTSIDE_SURFACE_INCREMENT.md); it does not complete DEM-01 or general Part 9 applicability.

Application 0.9.0, engine 0.6.0 and applicability register 0.2.0 identify the new dataset, loading basis and source gate. Manual rows explicitly bind their surface; old unspecified rows default to inside. Study/archive contracts and SQLite schema 3 are unchanged. Current fixtures were regenerated in an isolated database, and 0.4.0/0.5.0 archives remain unchanged on reopening.

The reviewed build passed **162 Python tests, 33 JavaScript tests and 42/42 desktop browser scenarios**. Claude completed source/code review and all-page inspection of both printed reports without finding confirmed numerical, integration or scope-limit defects. Codex verified and archived the full run, with 42 empty browser-error logs; the browser check is closed for the tested implementation. After the presentation fixes, six report/archive checks and JavaScript syntax passed, followed by a **3/3 focused browser run** with clean error logs and verified print/390px layouts. Only the outside diagram at 1440px remains visually unchecked; inspect it during the next normal full run. The focused result is not a full post-fix 42-test run. Its [separate evidence index](evidence/browser-090-focused-20261015.json) preserves that distinction. See [the review resolution](OUTSIDE_SURFACE_INCREMENT.md#review-findings-resolved) and [browser evidence](evidence/browser-090-20261015.json). All original 72 source hashes and the PDF matched before follow-up edits. Earlier browser archives are preserved. Codex owns implementation and Claude reviews; Codex used isolated in-process checks without launching a browser/server or accessing the normal engineering database.

Next: resolve outside physical coordinate/bending conventions and governing solution domains, then support changed outside geometry/profiles and depth studies with valid coefficients/ξ at every point. General tables, engineering applicability, remaining 9A–9F methods and cloud production work remain open.


## Saved-study report increment — application 0.10.0

Saved studies now have a read-only printable report with archived provenance, summary, per-case inputs/results and manual-data evidence. Blocked and incomplete cases remain explicit. The report endpoint matches cases by ID, preserves original units and older engine archives, and never recalculates or writes records. Existing assessment-report HTML remains byte-for-byte identical across all nine current templates after shared rendering code was extracted. Outside study-help wording now correctly describes context-only pressure and fixed geometry; the engine restrictions were already enforced and are unchanged.

Engine 0.6.0, applicability register 0.2.0, study/archive contracts, SQLite schema 3 and existing fixtures are unchanged. **174 Python and 34 JavaScript tests pass**, syntax checks pass, and **45 browser scenarios collect**. Live 0.10.0 execution and new-report print review remain pending; earlier 0.9.0 browser records are preserved. The new outside scenario captures the still-unreviewed desktop diagram using the normal test route.

See [STUDY_REPORTS_INCREMENT.md](STUDY_REPORTS_INCREMENT.md), [the evidence manifest](evidence/study-reports-0100.json) and [Claude's review handoff](CLAUDE_REVIEW_0100_HANDOFF.md). This is a REP-01 reporting increment, not new engineering-method coverage. Outside FEA coordinates, reference-temperature basis, discontinuity applicability, governing tables/domains, DEM-01/02 completion and broader Annexes 9A–9F remain open. Codex implements end to end; Claude reviews completed work.

## Automatic coefficients and complete source inventory — application 0.14.0

The [A–F coverage inventory](COVERAGE_INVENTORY.md) now enumerates 1,652 source identifiers and tracks remaining work across all required areas. [Automatic Tables 9B.12/9B.13](CYLINDER_TABLES_INCREMENT.md) support changing inside geometry within implemented limits, with saved corner/source provenance. Existing example numbers and older archives are unchanged. The reviewed build passed 65/65 browser tests and independent all-cell coefficient checks. The inventory/layout fixes passed 222 Python and 55 JavaScript tests and a full post-fix 65/65 browser run, closing F1–F3 and lookup spacing. The [review handoff](CLAUDE_REVIEW_0140_HANDOFF.md) records that closure and a later print-only heading adjustment to inspect at the next normal report run. Both full browser runs are preserved; engineering approval remains open.

Next implementation: full Eq. 9B.187 pressure loading as an explicit method, preserving the original approximation; pair it with complete selected 9C branch/domain review. Continue equation and applicability mapping against the inventory, followed by additional 9B/9C families, 9D, 9E and 9F packages. Outside FEA coordinates remain an independent blocker for changed outside geometry. No full A–F engineering completion is claimed.
