# Action plan — user feedback round 2 (`FFS_Feedback-2.docx`, 1 November 2026)

Prepared by Claude on 2 November 2026 from the owner's second feedback document (copied unchanged with its eight figures to
[`docs/evidence/owner-feedback-20261101/`](evidence/owner-feedback-20261101/)). It is a plan, not a delivery: each item below names what the
workbench does today, what remains, the size, the acceptance test and the decision it needs. Nothing in it changes a calculation until the
engineering decisions are taken and recorded in the register.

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
| F2-1 | Material properties asked for in two places (Fig. 1, 2) | 0.99.49: σmsys prefilled from the Assessment yield when a method uses it; unit guard refuses 36 psi (EDR-H91); the Assessment tab shows the resolved Kmat | Verify on live (Action 0). If still felt as two places: one "Material" step that holds designation, yield, temperature and the 9F method together, with the stress profiles alone on the second tab | M (UI only) | Owner's confirmation after Action 0 |
| F2-2 | Flaw size asked for in two places (Fig. 3, 4) | 0.99.49: the 9.3.6 derivation sits folded under a and c, opens when used, states the recorded derivation above the fields | Verify on live. No further change proposed | — | Action 0 |
| F2-3a | Indexed ferritic curve: cannot run, gives an error; Kmat should be calculated and shown (Fig. 2) | 0.99.49: Kmat and Tref shown before any run on both tabs ("Kmat = 46.13 ksi√in from the indexed KIC curve (T = 0 °F, Tref = 73.74 °F)"); the two evidence texts marked "required to run"; the Material tab lists what is still needed | Verify on live. If a run still fails, capture the "Still needed on this tab" list | — | Action 0 |
| F2-3b | **New:** Table 9.2 with linear interpolation, Tref auto-populated after the selection | Tref from the exemption curve is computed by **Eq. 9F.29** with the 9F.2.4.3 default Cv (20 J / 15 ft·lb carbon, 27 J / 20 ft·lb low-alloy); Table 9.2 is not used and the record says so. **Source check (2 Nov):** 9F.2.4.4 states that Table 9.2, "the reference temperatures required for a Part 9, Level 1 Assessment", is determined with **Eq. 9F.30**, whose coefficient is C/4 where 9F.29 has C/2; for σmsys = 36 ksi, curve A, carbon steel, Table 9.2 reads 89.4 °F while 9F.29 gives 73.7 °F | Add a Tref basis "Table 9.2 (Level 1 reference temperature, Eq. 9F.30)" beside the existing 9F.29 basis: tabulated values transcribed from the source for curves A–D and both steel groups, σmsys 30–50 ksi, linear interpolation between rows (and the 9F.30 closed form as the check), auto-filled when curve, steel and σmsys are set, Tref and Kmat shown as today, the choice and both values recorded on the run; record which basis a Level 2 indexed-curve assessment should default to | M (engine + UI + tests + EDR) | **PE decision:** which equation governs Tref for the Level 2 indexed curve (9F.29 as implemented, or Table 9.2 / 9F.30), and whether the table or the closed form is the record; the source extraction of 9F.30 must be confirmed against the PDF page before any value is coded |
| F2-3c | **New:** prefill the upper-shelf value, allow override | The "Upper-shelf toughness cap override" field is blank; a blank means the unknown-chemistry cap 100 ksi√in (110 MPa√m, 9F.4.2.1(e)(1)), stated in the help text and applied in the engine | Show the cap that applies as the field's value ("100 ksi√in · unknown chemistry, 9F.4.2.1(e)(1)"), editable, with the basis the override requires; when a full-size upper-shelf Charpy is known, offer the 9F.4.4.2 Option A value as the prefill instead; record the cap basis on the run as today | S (UI + one test) | None (no calculation change: the same cap, now visible) |
| F2-4 | Loading option is in the list but "not offered" (Fig. 5) | 0.99.49: the Loading list marks the loadings no route takes; a note names the route that takes the declared loading with one-click switches ("Use pressure", "Use stress polynomial") | Verify on live. **Proposed:** accept "Membrane and bending" on the Table 9B.12 cylinder routes by mapping it to the first-order through-wall polynomial (σ0 = σm + σb, σ1 = −2σb, x from the cracked surface), the same mapping the sphere and through-wall forms already offer with "Use σ0 + σ1·x/t"; show the mapping and record it | M (guide, request model, UI, tests, EDR) | **PE decision:** that the membrane + bending pair is to be carried as a linear through-wall distribution on these routes (and the sign convention of σb at the cracked surface) |
| F2-5a | Annex 9D "does not work", asks for inputs the reviewer does not understand (Fig. 6, 7) | 0.99.49 (EDR-H92): the 9D weld follows the solution-guide declaration; optional inputs folded away; with *No weld* declared the form says why 9D does not apply | Verify on live | — | Action 0 |
| F2-5b | **New:** show the equation selected for the residual distribution and the associated figure | The 9D form names the equation in prose ("Eq. 9D.22", "Eqs. 9D.14–9D.19"); the resolved through-thickness profile is plotted only in "Resolved material & stress" after the toughness and profiles resolve | In the residual editor, under the method, show a line "Distribution: Eq. 9D.22 (Figure 9D.x), σr(x) = …" with the figure number and clause from the source, and a through-thickness plot of the selected distribution from the current inputs before any run (reuse `profileChart`); the standard's figures are not reproduced, the computed curve and the figure reference are | M (UI + tests) | Equation and figure numbers transcribed from the source for each 9D case offered (seam, girth, repair, corner, branch) |
| F2-5c | **New:** "only the uniform residual case runs; other cases do not run" (Fig. 8) | Fig. 8 is the 0.99.4x refusal "Nonuniform secondary/residual profiles require KCSCLE2 or full Eq. 9B.187 with A0 and A1" on the KCSCLE1 pressure route with the G0 approximation. 0.99.49: choosing a through-wall profile switches the pressure method to Eq. 9B.187 when the coefficients carry A0 and A1 (automatic Table 9B.12 or manual data with A1); otherwise a note states the fix | Verify on live with the reviewer's own inputs. If the manual/example-coefficient case is what they hit: offer the one-click switch to the automatic Table 9B.12 coefficients (or to the KCSCLE2 route) from the refusal itself, and say in the residual editor, at the moment 9D is chosen, which route the assessment is on and what will carry the profile | S–M (UI + tests) | The reviewer's case (Action 0); no calculation change |

Sizes: S under a day, M one to three days including tests, Codex's review and the release sequence.

## 3. Sequence

1. **Action 0** — owner asks the reviewer for the version and a re-test on live (this week). In parallel, Codex's pre-deploy checks and
   deployment of the 0.99.68 kit (R-85 closed 1 November), so the reviewer's next session runs the stale-page notice and every 0.99.49 answer.
2. **0.99.69 — feedback-2 UI, no calculation change:** F2-3c (upper-shelf cap shown), F2-5b (9D equation, figure reference, plot before
   the run), F2-5c (route and coefficient switches offered where the refusal happens). Browser tests for each; Codex closure review; kit.
3. **0.99.70 — Tref basis (F2-3b):** after the PE decision and the source check of Eq. 9F.30 against the PDF page: transcribed Table 9.2,
   interpolation, 9F.30 closed form, the recorded basis, EDR entry, unit tests on every tabulated value, browser test on the auto-fill.
4. **0.99.71 — membrane + bending on the cylinder routes (F2-4):** after the PE decision on the mapping and sign convention: guide, model,
   UI, EDR entry, tests against the first-order polynomial route.
5. **If Action 0 reopens F2-1:** the single "Material" step (UI only), planned separately once the reviewer's remaining confusion is named.

Each increment follows the standing sequence (pre-freeze suites with the pending manifest, frozen evidence, clean-archive strict run,
review request, kit baselined on the latest `AWS_DEPLOYMENT_*.md`). Nothing is deployed without Codex's pre-deploy checks and the owner.

## 4. Decisions and questions for the owner

1. Which version did the reviewer use, and do the five original points stand after a refresh on the live service? (Action 0)
2. Tref for the Level 2 indexed curve: keep Eq. 9F.29 with the default Cv (as implemented), or adopt Table 9.2 / Eq. 9F.30 (the Level 1
   reference temperature), or offer both with 9F.29 as the default? The two differ by about 16 °F at 36 ksi, curve A.
3. Membrane + bending on the cylinder routes: approve the linear through-wall mapping and its sign convention, or keep the present
   "not offered" with the switches?
4. For F2-5c, the reviewer's exact inputs (component, route, coefficient source, residual method) when the run was refused.
