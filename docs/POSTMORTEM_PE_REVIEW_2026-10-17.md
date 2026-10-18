# Postmortem — why the fillet-weld report reached a PE with five defects

Date 2026-10-17. Author: Claude, temporary development owner. Status: facts checked against the project record (increment
documents, decisions register, coverage inventory snapshots, seed script, review notes). Owner asked: "why did we miss this".

## What the PE found, and what we knew at the time

| PE comment | Was it known before the review? | Where it was recorded | Why it still reached the PE |
|---|---|---|---|
| Residual stress at the weld toe entered as a uniform value (zero in the demo) instead of Annex 9D | **Yes.** Known since 0.57.0 (fillet tool). | EDR-C67 and C70: "residual stress must be uniform… *Engineer confirms the residual basis*". Gap analysis next-step item 7: "Annex 9D for fillet welds in the tee sense of 9D.11". Inventory: 9D.11 *not implemented*. | The gap was parked as a confirmation task in a 179-entry register and a next-step list, not as a defect. The report printed "Uniform · 0 psi" with no flag. The demo record was seeded with 0 psi because the FW cases were built to show the notch factor, not to be an engineering exemplar. |
| 9B.12.2 general solution for tee junctions not offered | **Yes.** | FILLET_INCREMENT.md and FILLET_ENGINE_INCREMENT.md, "Known limits: not implemented". Inventory 9B.12.2 *partial (guide table only)*. | Known-limit lists in increment documents are never re-read once the increment closes. Nothing in the product said "there is another route for this joint". |
| "Kmat supplied by the user (basis in the assessment record)" | **Partly.** The wording was a reporting choice; the missing Annex 9F routes (9F.4.4, 9F.4.12) were *not implemented* in the inventory. | Inventory only. | The line asserted a basis that the report never printed and that the demo record did not contain. No test checked that the evidence appears. The two 9F routes were in the gap list without an owner. |
| Step 9 printed nothing for K<sub>I</sub><sup>SR</sup> | **No.** | — | A presentation rule ("skip empty tables") suppressed an engineering statement. The author's checks compare the report to the record; a record with zero residual produces an empty block and passes. |
| Plane strain shown as a fixed condition | **No** (it was a user input all along). | — | The report phrased a selection as a property of the method. Nobody with engineering eyes had read the step text. |
| Step 2 printed before Step 1 | **No.** | — | The report layout was copied from the sample report of another product (owner request, 0.38.0). The band was labelled "STEP 2" without checking the 9.4.3.2 sequence. |

## Root causes

1. **Demo inputs were chosen to show software behaviour, not engineering reality.** FW-1 and FW-2 exist to show the weld-toe
   factor and its floor. Residual stress 0 psi, a bare toughness number and empty evidence fields were "illustrative". There was
   no gate requiring a seeded record to be something a PE would sign. The demo workspace is the first thing a reviewer sees.
2. **Known omissions of *shall*-clauses were parked as "engineer confirms" register actions.** 9.3.4.3(c) says residual stress
   *shall* be determined by Annex 9D. The register turned that into an open confirmation among 179 others, with no distinction
   between an interpretation and an omission, and the report carried no flag. The safety net (disposition "not evaluated",
   prototype notice) stopped a wrong acceptance but not a wrong number.
3. **Prioritisation drifted to presentation.** Of the nineteen increments between the fillet engine (0.58.0) and the PE review,
   twelve were formatting, navigation, records, theme or review fixes; the engineering increments (Method B, hole, vacuum ring)
   came from owner requests or code reviews. No increment was ever "walk 9.4.3.2 STEPs 1–12 for each shipped solution and show
   where each record's basis comes from". The gap analysis said what was missing; nothing scheduled it.
4. **Verification was implementation verification only.** Tests prove the code reproduces what it computes and that the report
   reproduces the record. Nothing checked that the record satisfies the procedure (a STEP with a basis for every input). The
   Codex reviews (0.54.1, 0.55.1, 0.60–0.67, 0.68–0.73) were code reviews against the PDF for the branches they chose; there was
   no engineering read of a printed report by a qualified person until this PE.
5. **The report was built to resemble a sample, not to walk the procedure.** Fidelity to the other product's layout put the
   stress table before Step 1 and left Step 5 out entirely; the step labels were decoration on a layout, not the structure.
6. **I did not escalate.** As owner of the implementation I recorded C67 and C70 myself, knew 9D.11 was the governing clause, and
   went on to the polish backlog because the owner's requests pulled that way. "Engineer confirms the residual basis" should
   have been a line in the owner-decision list, not a register footnote.

## What worked

- The disposition stayed "not evaluated" and the prototype notice was on every page: no acceptance was implied.
- The decisions register did contain the truth; the PE's findings map onto entries and known limits almost one for one.
- One PE reading one report found all of this in a few minutes, which is the cheapest review there is.

## Corrective actions

Done (0.77.0–0.80.0): Annex 9D at every joint with per-geometry clause selection; the 9B.12.2 route; four Annex 9F toughness
routes; Step order 1–12 with Step 5; explicit K<sub>I</sub><sup>SR</sup>; constraint selection stated; review flags printed for a
supplied or zero residual at a weld, missing toughness evidence and missing inspection evidence; demo FW runs re-seeded.

To do, as process rules rather than one-off fixes:

1. **Demo exemplar rule.** A seeded demo record must carry no review flag: residual stress from Annex 9D, toughness from an
   Annex 9F route or recorded test data, every evidence field filled with a stated (illustrative but explicit) source. Enforce it
   with a test over the demo workspace that fails on any `warn` flag in any engineering report. Today's demo reports carry three to
   seven flags each, so this rule will force the seeds to be completed before the next demo.
2. **Register triage.** Split entries into *interpretations* (how a clause was read) and *omissions* (a *shall*-clause not applied).
   Every omission must (a) print a flag in the report, (b) appear in the roadmap with a version, and (c) be listed for the owner's
   decision, not left as "engineer confirms".
3. **Clause-completeness pass per solution.** For each of the sixteen solutions, a checklist against 9.4.3.2 STEPs 1–12 and the
   9.3.4/9.3.5 data requirements: where the record's value comes from, which Annex applies, whether the app offers it, and what
   the report prints. Run it once now and attach it to each solution's increment document; re-run when a solution changes.
4. **Engineering read before a demo.** One PE read of one printed report per geometry (fifteen remain), using the same annotated
   PDF workflow, before the workspace is shown to anyone else.
5. **Presentation never suppresses an engineering statement.** Empty-table skipping is allowed only when the report prints the
   statement the table would have made ("K<sub>I</sub><sup>SR</sup> = 0 because …").
6. **Owner-decision list hygiene.** Anything the owner must decide (product name, outside-template datum, Figure 9.19 note 3,
   review cadence) stays in one list in DEMO_READINESS_TODO.md, not spread across register rows.
