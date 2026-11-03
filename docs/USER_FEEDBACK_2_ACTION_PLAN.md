# Action plan — user feedback round 2 (`FFS_Feedback-2.docx`, 1 November 2026)

Prepared by Claude on 2 November 2026 from the owner's second feedback document (copied unchanged with its eight figures to
[`docs/evidence/owner-feedback-20261101/`](evidence/owner-feedback-20261101/)); revised the same day after the owner asked for the duplicate
material fields to be minimised, and after Codex's independent reproduction on 0.99.68 ([CODEX_FEEDBACK_2_REPRODUCTION.txt](CODEX_FEEDBACK_2_REPRODUCTION.txt))
and its companion [implementation plan](CODEX_FEEDBACK_2_IMPLEMENTATION_PLAN.md). Each item below names what the workbench does today, what
remains, the size, the acceptance test and the decision it needs. Nothing in it changes a calculation until the engineering decisions are
taken and recorded in the register. **Delivered so far:** 0.99.69 ([FEEDBACK2_09969_INCREMENT.md](FEEDBACK2_09969_INCREMENT.md)), the derived
material fields (F2-1) and the visible upper-shelf cap (F2-3c, display only); 0.99.70 and 0.99.71, Codex's R-87/R-88 on those fields and the
Reference-example preview (F2-3d), all closed by Codex; 0.99.72 ([MATERIAL_EDITOR_09972_INCREMENT.md](MATERIAL_EDITOR_09972_INCREMENT.md)), the
single material editor on the owner's decision.

## 1. What the document contains, and what is already live

The document is the 28 October feedback (`FFS_Feedback.docx`, answered by [0.99.49](OWNER_FEEDBACK_09949_INCREMENT.md), EDR-H90–H92) with
the **same eight figures** and three added lines:

- under the indexed curve: "Prefill the upper-shelf value (allow to override); add linear interpolation for Table 9.2, the value should
  get autopopulated after selection, show me Tref and Kmat";
- under residual stress: "Show the equation selected for residual stress distribution and also associated figure";
- "The only case it seems to work is uniform residual case. Other cases it does not run."

The figures show the layout **before 0.99.49**: Figure 3 and 4 have Flaw characterization 9.3.6 as a second card beside the inputs, which
0.99.49 folded under a and c. 0.99.49 went live in 0.99.56 on 29 October UTC ([AWS_DEPLOYMENT_09956.md](AWS_DEPLOYMENT_09956.md)). Two
readings are possible and the first action is to tell them apart:

- the reviewer used the service before 29 October, or a browser tab that had kept the old page open across the deployment (the exact case
  the stale-page notice of 0.99.59–0.99.68 now covers, EDR-H96; 0.99.56 itself cannot show that notice, a refresh was needed); or
- the reviewer used 0.99.56 and the five original points still read as open to them, which would mean the 0.99.49 answers are not enough.

**Action 0 (owner, this week):** ask the reviewer which version chip the page showed (v0.99 in the status strip; 0.99.56 shows the folded
9.3.6 derivation under a and c), and ask them to repeat the five original points on the live service after a refresh. The outcome decides
whether items 1, 2, 4 and the first half of 3 and 5 below are closed or reopened.

## 2. Items

| # | Feedback | Status today (0.99.68, built; 0.99.56 live) | Remaining action | Size | Needs |
|---|---|---|---|---|---|
| F2-1 | Material properties asked for in two places (Fig. 1, 2); owner, 2 Nov: "check and optimize to minimize duplicate fields" | 0.99.49: σmsys prefilled from the Assessment yield when a method uses it; unit guard refuses 36 psi (EDR-H91); the Assessment tab shows the resolved Kmat. **0.99.69:** a value the workbench already holds is shown as derived, not asked again: the Annex 9F specified minimum yield (every method that reads it), the Annex 9D base-material yield (an explicit link, never inferred from equality) and the upper-shelf cap; each has "Enter a different value" and, once entered, "Use the Assessment yield strength" / "Use the default cap"; the inputs keep their ids, so the 0.99.49–0.99.51 follow-until-entered contracts hold | **0.99.72 (owner's decision of 2 Nov):** the single material editor: designation, yield at the assessment temperature and supplied Kmat entered in Material & stress (Material and Fracture toughness cards); the uniform residual value under its profile selector; the Assessment tab a summary with Edit, keeping the assessment temperature; the helpers folded ([MATERIAL_EDITOR_09972_INCREMENT.md](MATERIAL_EDITOR_09972_INCREMENT.md)) | 0.99.69 S, 0.99.72 M (done) | Codex's review |
| F2-2 | Flaw size asked for in two places (Fig. 3, 4) | 0.99.49: the 9.3.6 derivation sits folded under a and c, opens when used, states the recorded derivation above the fields | Verify on live. No further change proposed | — | Action 0 |
| F2-3a | Indexed ferritic curve: cannot run, gives an error; Kmat should be calculated and shown (Fig. 2) | 0.99.49: Kmat and Tref shown before any run on both tabs; the two evidence texts marked "required to run"; the Material tab lists what is still needed. Codex's reproduction of the Figure 1–3 case on 0.99.68 (36,000 psi, T = 0 °F, curve A, carbon steel): the preview and a saved run give Tref = 73.74 °F and Kmat = 37.94 ksi√in once the two texts are supplied; 36 psi is refused with the unit guidance | Verify on live. If a run still fails, capture the "Still needed on this tab" list | — | Action 0 |
| F2-3d | **Found by Codex (P2):** a Reference example (Example 9.5 and the Demethanizer cases) has editable material fields but no live toughness preview or completeness strip; the preview says "Kmat appears here once its inputs are entered" even when a run succeeds | **0.99.70:** the input check runs for every editable assessment in the workspace and the first preview is requested on render, so a Reference example shows the resolved Kmat and Tref and its "still needed" items before any run; the examples' recorded values are unchanged. **Closed by Codex** (all nine examples show numeric previews and material checks; the edited case's preview matches its run) | — | 0.99.70 S (done) | None |
| F2-3b | **New:** Table 9.2 with linear interpolation, Tref auto-populated after the selection | Tref from the exemption curve is computed by **Eq. 9F.29** with the 9F.2.4.3 default Cv (20 J / 15 ft·lb carbon, 27 J / 20 ft·lb low-alloy); Table 9.2 is not used and the record says so. **Source check (2 Nov):** 9F.2.4.4 states that Table 9.2, "the reference temperatures required for a Part 9, Level 1 Assessment", is determined with **Eq. 9F.30**, whose coefficient is C/4 where 9F.29 has C/2; for σmsys = 36 ksi, curve A, carbon steel, Table 9.2 reads 89.4 °F while 9F.29 gives 73.7 °F | **0.99.73 (done, EDR-H98):** a Tref basis "From Part 9 Table 9.2 (Level 1 reference temperature, 9F.2.4.4)" beside the existing 9F.29 basis, **reusing the Table 9.2/9.2M dataset and interpolation that `backend/ffs/level1.py` already holds for the Level 1 calculator** (Codex confirmed its bounding rows and weights at 35, 36, 37.5 and 40 ksi) rather than a second transcription; auto-filled when curve, steel and σmsys are set, Tref and Kmat shown as today, the basis, bounding rows and weight recorded on the run; out-of-range σmsys refused; record which basis a Level 2 indexed-curve assessment should default to, and do not replace 9F.29 silently | M (engine + UI + tests + EDR) | Codex verified the Table 9.2 values and interpolation against the rendered standard ([CODEX_REVIEW_09973.md](CODEX_REVIEW_09973.md)); the engineering applicability of EDR-H98 to a Level 2 indexed curve remains explicitly with the PE |
| F2-3c | **New:** prefill the upper-shelf value, allow override | The "Upper-shelf toughness cap override" field is blank; a blank means the unknown-chemistry cap 100 ksi√in (110 MPa√m, 9F.4.2.1(e)(1)), stated in the help text and applied in the engine | **0.99.69 (display):** the cap that applies is shown in place of the blank field ("Cap 100 ksi√in applies: the unknown-chemistry limit of 9F.4.2.1(e)(1)…"), with "Enter an override" and, once entered, "Use the default cap"; an untouched default keeps its default provenance, clearing an override leaves it blank, the reset is a distinct action. **Separate (engineering):** prefilling the cap from a full-size upper-shelf Charpy (9F.4.4.2 Option A) changes the toughness and is not a display change; it waits for the PE | 0.99.69 S (done); Option A prefill M | Option A prefill: PE decision |
| F2-4 | Loading option is in the list but "not offered" (Fig. 5) | 0.99.49: the Loading list marks the loadings no route takes; a note names the route that takes the declared loading with one-click switches ("Use pressure", "Use stress polynomial") | **0.99.74 (done, EDR-H99):** "Membrane and bending" accepted on the longitudinal Table 9B.12 cylinder routes through the first-order profile (σ0 = σm + σb, σ1 = −2σb, x from the cracked surface, bending tension at the cracked surface positive), the mapping the sphere and through-wall forms already use; the profile builder offers it, the run records and re-derives the basis, the report prints it; the circumferential surface route unchanged | 0.99.74 M (done); 0.99.75 and 0.99.76 repairs | Codex held 0.99.74 for R-89 (the unit switch left the basis and the builder's entries unconverted), repaired in 0.99.75; Codex closed R-89 and held 0.99.75 for R-90 (the update notice forgot the builder's unapplied entries after a switch), repaired in 0.99.76 and closed by Codex (fifteen independent checks, no new finding) |
| F2-5a | Annex 9D "does not work", asks for inputs the reviewer does not understand (Fig. 6, 7) | 0.99.49 (EDR-H92): the 9D weld follows the solution-guide declaration; optional inputs folded away; with *No weld* declared the form says why 9D does not apply | Verify on live | — | Action 0 |
| F2-5b | **New:** show the equation selected for the residual distribution and the associated figure | The 9D form names the equation in prose ("Eq. 9D.22", "Eqs. 9D.14–9D.19"); the resolved through-thickness profile is plotted only in "Resolved material & stress" after the toughness and profiles resolve | In the residual editor, under the method, show a line "Distribution: Eq. 9D.22 (Figure 9D.x), σr(x) = …" with the figure number and clause from the source, and a through-thickness plot of the selected distribution from the current inputs before any run (reuse `profileChart`); the standard's figures are not reproduced, the computed curve and the figure reference are | M (UI + tests) | Equation and figure numbers transcribed from the source for each 9D case offered (seam, girth, repair, corner, branch) |
| F2-5c | **New:** "only the uniform residual case runs; other cases do not run" (Fig. 8) | Fig. 8 is the 0.99.4x refusal "Nonuniform secondary/residual profiles require KCSCLE2 or full Eq. 9B.187 with A0 and A1" on the KCSCLE1 pressure route with the G0 approximation. 0.99.49: choosing a through-wall profile switches the pressure method to Eq. 9B.187 when the coefficients carry A0 and A1 (automatic Table 9B.12 or manual data with A1); otherwise a note states the fix | Verify on live with the reviewer's own inputs. If the manual/example-coefficient case is what they hit: offer the one-click switch to the automatic Table 9B.12 coefficients (or to the KCSCLE2 route) from the refusal itself, and say in the residual editor, at the moment 9D is chosen, which route the assessment is on and what will carry the profile | S–M (UI + tests) | The reviewer's case (Action 0); no calculation change |

Sizes: S under a day, M one to three days including tests, Codex's review and the release sequence.

## 3. Sequence

1. **Action 0** — owner asks the reviewer for the version and a re-test on live (this week). In parallel, Codex's pre-deploy checks and
   deployment of the 0.99.68 kit (R-85 closed 1 November), so the reviewer's next session runs the stale-page notice and every 0.99.49 answer.
2. **0.99.69 — delivered 2 November:** F2-1 derived material fields (the 9F specified minimum yield, the 9D base-material yield, the
   upper-shelf cap) with explicit links and overrides, and the F2-3c display. No calculation change.
3. **0.99.70 — delivered 2 November:** Codex's R-87 and R-88 on the 0.99.69 fields repaired (every Assessment-yield change through one
   transition; the SI cap from the engine's conversion) and F2-3d (the Reference examples get the live toughness preview and completeness
   strip). Codex closed R-88 and F2-3d and kept R-87 open on the Learn sample fill. **0.99.71 — delivered 2 November:** the sample fill as one
   ordered transition (replaced objects start unlinked; the filled yield propagates). Codex's closure review requested.
4. **0.99.72 — feedback-2 UI, no calculation change:** F2-5b (9D equation, figure reference and coordinate, computed distribution before the
   run), F2-5c (route and coefficient switches offered where the refusal happens, with manual data preserved until the user replaces it).
   Browser tests for each; Codex closure review; kit.
5. **0.99.73 — Tref basis (F2-3b), delivered 2 November** on the owner's decision: the level1.py Table 9.2 dataset reused, the recorded
   basis with bounding rows and weight, EDR-H98, unit tests on endpoints, interior values and US/SI, browser tests on the basis and the
   refusal. The PDF page render failed, so the 9F.30 reading is put to Codex with the register entry.
6. **0.99.74 — membrane + bending on the cylinder routes (F2-4), delivered 2 November** on the owner's decision: guide, model, builder,
   report, EDR-H99, unit tests proving a run on the recorded basis equals the same polynomial entered by hand, browser tests on the start
   dialog, the builder and the guide. The sign convention and the reference-stress pairing are put to Codex.
7. **The single material editor — delivered 2 November as 0.99.72** on the owner's decision: designation, assessment yield and supplied
   Kmat in one editor, the Assessment tab a summary with an Edit button, the uniform residual value beside its profile, the helpers folded;
   identical requests for unchanged inputs; the fixture and nine specs updated. Codex's review requested. Decisions 2 and 3 (Table 9.2;
   membrane + bending through the first-order polynomial) follow as items 5 and 6.

Each increment follows the standing sequence (pre-freeze suites with the pending manifest, frozen evidence, clean-archive strict run,
review request, kit baselined on the latest `AWS_DEPLOYMENT_*.md`). Nothing is deployed without Codex's pre-deploy checks and the owner.

## 4. Decisions and questions for the owner

**Answered by the owner on 2 November 2026:**

1. Which version did the reviewer use, and do the five original points stand after a refresh on the live service? — **Proceed without it.**
2. Tref for the Level 2 indexed curve: keep Eq. 9F.29 with the default Cv (as implemented), or adopt Table 9.2 / Eq. 9F.30 (the Level 1
   reference temperature)? The two differ by about 16 °F at 36 ksi, curve A. — **Use Table 9.2** (next increment after 0.99.72; register
   entry; the 9F.30 extraction confirmed against the PDF page first; 9F.29 stays selectable and the run records its basis).
3. Membrane + bending on the cylinder routes: approve the linear through-wall mapping and its sign convention? — **Go with the first-order
   polynomial** (σ0 = σm + σb, σ1 = −2σb, x from the cracked surface; register entry; the mapping shown and recorded).
4. For F2-5c, the reviewer's exact inputs when the run was refused. — **Proceed without them.**
5. Material entry: the 0.99.69 result, or the single material editor? — **Build the editor** (delivered as 0.99.72).
