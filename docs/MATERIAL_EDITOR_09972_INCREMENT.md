# 0.99.72 — The single material editor (owner decision of 2 November 2026)

The owner chose, on 2 November 2026, to build the single material editor that Codex proposed as the first increment of its
[feedback-2 plan](CODEX_FEEDBACK_2_IMPLEMENTATION_PLAN.md) and recommended in each review since (question 5 of
[USER_FEEDBACK_2_ACTION_PLAN.md](USER_FEEDBACK_2_ACTION_PLAN.md)). Every material value is now entered once, in Material & stress; the
Assessment tab shows the material as a summary with an Edit button and keeps only the assessment temperature. This is the author's own
implementation verification, not independent review ([CODEX_REVIEW_REQUEST_09972.md](CODEX_REVIEW_REQUEST_09972.md)). No calculation
changed: engine 0.68.1, inventory 2.0.68 (versions only); for unchanged inputs the request the page builds is unchanged. No engineering
assumption is added, so no register entry.

## What moved

| Value | Before (0.99.71) | Now |
|---|---|---|
| Material designation | Assessment tab, section 3 (and a second input on Basis & revisions until 0.99.69) | the **Material card** of Material & stress (editable for a new assessment or a general draft; a Reference example shows it read-only there, as the Assessment tab did) |
| Yield strength at the assessment temperature | Assessment tab, section 3 | the Material card, with the assessment temperature stated beside it and a "Change" link to the Assessment tab |
| Supplied fracture toughness Kmat | Assessment tab, section 3 (when the method was "supplied") | the **Fracture toughness · Annex 9F card**, above its method selector, when the method is "supplied" |
| Uniform residual stress | Assessment tab, section 2 (when the residual method was "uniform") | the **Stress distributions card**, under the residual profile selector, when the method is "uniform" |
| Assessment temperature | Assessment tab, section 3 | Assessment tab, section 3 ("Material and assessment temperature"): it is an assessment condition |
| Charpy and temperature helpers | a card at the top of Material & stress | folded under "Helpers: Charpy sub-size conversion and the design metal temperature" |

Material & stress now reads, top to bottom: what is still needed on the tab; **Material** (designation, yield, temperature reference); the
materials library; **Fracture toughness** (method, its inputs, the resolved Kmat and Tref); the helpers, folded; **Stress distributions**
(residual, secondary). The 0.99.69 derived fields (the 9F specified minimum yield, the 9D base yield, the upper-shelf cap) and the
0.99.70/0.99.71 link transition are unchanged and sit in the same cards.

## The Assessment summary

Section 3 of the Assessment tab shows `Material:` (designation or "not named yet"), `Yield strength used:` (value, unit, "at the assessment
temperature (T)"), the resolved toughness line (as since 0.99.49), `Residual stress:` (the uniform value or the chosen method), and either
"Material complete" or "N material inputs still needed" from the input check, with **Edit material and toughness**, which opens Material &
stress on the yield field. Section 2 states the residual stress the same way with "Edit in Material & stress". The summary follows every
edit (the shared input handler re-renders it) and every input-check refresh.

## How the inputs keep working

- The three moved inputs keep their ids (`yield_strength`, `toughness`, `residual_stress`) and the same `field()` renderer (units, the
  ksi√in display of Kmat, the relevance greying). They live in forms marked `assessment-fields` on Material & stress, bound to the same
  handler as the Assessment form (`onAssessmentInput`, the 0.99.70 yield transition included), so invalidation, the kept new assessment, draft
  dirtiness and the update notice behave as before.
- The input check tags the three as entered on Material & stress (`request_check.INPUT_TABS`), so the "Before you can run" items and the
  journey link to the right tab; the journey step "Material and toughness" already pointed there.
- The Basis & revisions designation reference now says "entered in Material & stress" and its Edit link opens that tab.
- The browser fixture `fillInputs` goes to Material & stress for the three inputs and returns to Assessment, so the specs that list them
  keep their field lists; thirteen specs that typed into the moved inputs directly, or used the Charpy helpers now folded, were updated to
  the new tab (or open the fold), as Codex said was implementation work. The first full browser run on this tree failed seven of them
  before those updates (kept as `ver139/browser-run-1-spec-updates.log`); the frozen run is the rerun on the final tree.

## Tests

New `tests/browser/material-editor-09972.spec.cjs` (5): the Assessment tab has no material input and the summary's Edit lands on the Material
card with the yield focused; the Material and toughness cards hold the designation, the yield and the supplied Kmat and the request the page
sends carries them; the uniform residual value sits under its selector, appears only for the uniform method, reaches the request, and the
Assessment summary names it with its own Edit; a new assessment lists its missing material inputs for Material & stress and the summary counts
them; the Basis reference and the summary show a designation entered in Material & stress. All five fail on a clean archive of 0.99.71. The
full browser suite passes with the fixture change and the nine updated specs.

## Versions

Application 0.99.72; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.68 (statuses unchanged). No schema change (14).
No deployment kit is built for this increment: the 0.99.68 kit is with Codex for pre-deploy checks; 0.99.69 to 0.99.72 join the next kit
after Codex's review. Next: the Table 9.2 Tref basis (owner decision 2) and membrane + bending through the first-order polynomial (decision 3).
