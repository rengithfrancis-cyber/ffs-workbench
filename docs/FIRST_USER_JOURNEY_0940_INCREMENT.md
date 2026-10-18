# A first-time user journey, from scratch — application 0.94.0

Application **0.94.0**, engine **0.44.0**, workspace schema 10 (unchanged), coverage inventory 1.71.0 (version only).
Owner requests (2026-10-18): "make sure that this is a very easy journey for a first time user … go through all example cases in the
demo and see how we can recreate it … assume the user to start from scratch with no example template … create a list of workflow
improvements … a good solution before AWS deployment and git release", then "create a front end user journey that is easy for a first
time user to complete all these sample projects and any new custom project … based on Part 9 annex A to annex F".
The analysis, the improvement list (W1–W13) and the walkthrough are in the user guide document shared with the owner.

## What a first-time user does now

1. **+ New assessment** (Home, any project card, or the sidebar) opens the start dialog: the project (or a new one), the title, the
   units, then *describe the flaw* — component, crack, orientation, extent, surface, loading, weld joint — and *choose the solution*:
   the Annex 9B routes the solution guide offers, the recommended one preselected, routes that cannot start marked with the reason.
   If the component does not take the declared loading (a flat plate under "pressure"), the dialog switches to the first loading it
   does take and says so. No template is involved.
2. The assessment opens with **only the inputs that solution uses**; a **step guide** across every tab shows the Part 9 steps with
   their annex — 1 Flaw and solution (9B/9C) · 2 Geometry and flaw size (9.3) · 3 Loads (9.4.3 STEP 1–2) · 4 Material and toughness
   (9F) · 5 Weld residual stress (9D) · 6 Run and save · 7 Results and next steps (9E/9F, 9.5) — each with the number of inputs still
   missing; a step takes the user to the right tab and field. The **Before you can run** list on Assessment names every missing input
   and its tab (from the same validation the calculation applies).
3. Nothing is stored until the first **Run & save result**, which creates the assessment in its project and saves the run; the work in
   progress is kept in the browser (Home offers *Resume*). The result is shown wherever Run was pressed, with an **Add to this
   assessment** panel: applicability conditions, load cases, remaining life, leak-before-break, the Annex 2C component check, a
   parametric study, the engineering report.
4. **Learn with the sample projects** (Home): every saved run of the demo workspace (23) as a sample. *Start* fills the start dialog;
   a sample panel lists the values for the current step and can fill them; after the run it says whether the result matches the sample.

## Engine (EDR-H31)

- **Method families** `new-pressure` (KCSCLE1, and every non-cylinder route) and `new-stress` (KCSCLE2, inside surface): no inputs, no
  source coefficients (refused), no published result. The family follows the route, or the declared loading (stress polynomial or
  membrane-and-bending on a longitudinal cylinder → `new-stress`). Templates stay for reproducing the published examples.
- **Blank inputs where the route does not use them**: inside radius, depth, half-length, pressure, uniform residual stress, toughness
  and temperature may be blank; a blank the route uses is refused with the input named ("Enter the crack depth: the selected route uses
  it"). The record keeps the blanks; reports print "Not entered (not used by this route)". For the calculation, neutral stand-ins fill
  the blanks; **two different stand-in sets give byte-identical results on every route**, input hash and applicability fingerprint
  included (both bind the inputs as entered) — `tests/test_new_assessment.py`.
- **Correction found by that test:** a nozzle in a cylinder or sphere uses the shell inside radius (Level 2 limit R/t ≥ 5,
  9.2.2(e)(1)(ii)); 0.92.1 greyed it out as unused. The 7 % perturbation of 0.92.1 never crossed the limit; the stand-in test did.
- `POST /api/request-check` (what is missing, by step and tab), `GET /api/journey` (steps and samples), review-flag and policy
  endpoints answer 422 instead of 500 on an incomplete request.

## Proof

- **Every demo case from scratch, by typing** (scratch driver, recorded in the manifest): all 23 distinct demo runs recreated through
  the start dialog and the form, field by field, with no template, giving the demo's Lr and Kr. Two Example 9.5 records use the
  source's own coefficients and the template's pressure-bending simplification; from scratch the user chooses Table 9B and
  "neglect pressure bending" explicitly, and the numbers are identical.
- `tests/browser/samples.spec.cjs`: all 23 samples completed through the gallery, the step guide and the sample panel; each run matches.
- `tests/browser/new-assessment.spec.cjs`: a fillet-weld assessment typed from scratch (hidden inputs, the missing list, resume after
  reload, the step guide, record blanks, prefilled declarations, the result and next steps); a route changed after the start drops the
  automatic route record instead of refusing the run.
- `tests/test_journey.py`: every sample is offered by the start dialog for its description and reproduces the demo record; the step
  map; the endpoint. `tests/test_new_assessment.py`: blanks, families, reports.

## Known limits

The sample panel fills load cases and remaining life only when the user opens that step after the run (they are optional extras).
Outside-surface longitudinal cylinder cracks remain report reproductions (Demethanizer templates). The step guide covers the main
assessment; the separate screening and tool tabs (Level 1, COA, crack growth, the component tools) keep their own forms.
