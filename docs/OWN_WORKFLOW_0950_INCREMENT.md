# Your own workflow — application 0.95.0

Application **0.95.0**, engine 0.44.0 (unchanged), workspace schema 10 (unchanged; templates are library revisions), coverage
inventory 1.72.0 (version only). Owner request (2026-10-18): "other than standard templates I want the user to create their own work
flow" — answered *both*: own templates for the technical set-up and a company checklist for the procedure (EDR-H32).

## Own templates

- **Save as template…** on the Basis & revisions tab of any assessment, draft or saved run: a name, a description (when to use it) and
  which steps keep their values — geometry and flaw size, loads, material and toughness, weld residual stress, basis wording
  (material, residual stress and wording are kept by default). The flaw description, the solution route, the methods and every
  choice are always kept; for the other steps the numbers and sources are cleared, so they appear in the missing-input list of every
  new assessment. The equipment tag and checklist confirmations are never kept. A template made from a published example becomes a
  method-family template (Table 9B coefficients, Table 9.3 ξ).
- **Start from a template:** *Your templates* on Home (Start · Retire), or *Start from* in the start dialog. The dialog takes the
  template's flaw description, route and units; the assessment opens with the kept values, the route recorded as "from the template".
- Stored as append-only library revisions (`/api/templates`, create, read with history, retire), audited.

## Company checklist

- Development → Policy → **Company checklist**: steps, each satisfied by a **confirmation** (who, when, an optional note) or by a
  **basis field** being recorded, and required **before saving a run** or **before acceptance**. Saved as a policy revision.
- On every new assessment the step guide shows **Company checklist** before *Run and save*; the Basis tab lists the steps with
  *Confirm*. Confirmations are part of the basis and travel with the saved run. A save-gated step refuses Run & save with the step
  named; an accept-gated step refuses an approver's acceptance.

## Also fixed in this increment

- Material & stress re-rendered the whole tab when the materials library finished loading, wiping anything typed in that moment
  (since 0.86.0; exposed by 0.94.0 timing, found by the review-flags browser test). The library card is now replaced in place.
- The solution guide could show candidates for an earlier declaration when selections changed quickly (two intermittent CI failures).
- Sample projects carry technical names for civil and mechanical engineers, with dimensions, solution codes and references.

## Proof

`tests/test_own_workflow.py` (clearing rules, template API with history and retire, a completed template reproducing the sample,
checklist gates for saving and acceptance, basis shape unchanged without confirmations); `tests/browser/own-workflow.spec.cjs` (a
checklist set in the policy refuses the run until confirmed, the confirmation is kept in the run, the run still matches the sample,
the assessment saved as a template starts the next one with only geometry and loads to enter, retire).
