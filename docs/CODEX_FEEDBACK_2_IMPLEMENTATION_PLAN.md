# Feedback 2 implementation plan and material entry consolidation

Prepared for the owner and Claude, 1 November 2026 local time. Status: proposed implementation plan, based on the independent 0.99.68 reproduction and the owner's renewed report of duplicate material entry. Claude remains the implementation owner. This plan changes no application behavior.

The first priority is a single material editor. Assessment should show the material and the effective properties used, with one action to edit them. Users should not have to decide which of two tabs owns the value. Engineering quantities that differ by temperature, material identity or test conditions must remain distinct, with those distinctions explained beside the fields.

This supplements [Claude's feedback plan](USER_FEEDBACK_2_ACTION_PLAN.md) at commit `149e193`, without replacing it. Material consolidation is now an explicit owner request and should not wait for another user interview or live-version confirmation. Deployment remains separate from this plan.

## What the field audit found

Reviewed `assessmentView`, `propertiesView`, `propertyNumber`, `defaultAnnex9d`, `assessmentModulusTargets`, material-library application, basis fields, and material/profile request models in `web/app.js` and `backend/ffs/models.py`. Behavior evidence is in [the reproduction report](CODEX_FEEDBACK_2_REPRODUCTION.txt).

| Information | Current locations or behavior | Proposed editing owner |
|---|---|---|
| Material designation | Assessment and Basis & revisions both edit `basis.material`; library selection appears on Material & stress | Material editor; other views show a summary and Edit link |
| Yield at assessment temperature | Assessment `inputs.yield_strength`; material library can populate it | Material editor, explicitly labelled with assessment temperature |
| Assessment temperature | Assessment `inputs.temperature`; toughness methods consume it | Assessment conditions; material editor displays it with Change assessment temperature link |
| Supplied Kmat | Numeric value on Assessment; method chosen on Material & stress | Toughness section of the material editor; Assessment shows effective Kmat |
| Ambient specified minimum yield | Annex 9F `material.specified_yield`, initially linked to assessment yield on some entry paths | Material editor, distinct quantity shown only when needed; sourced value or explicit reuse choice |
| Residual-stress yield basis | Annex 9D `yield_strength`, initially copied from assessment yield; separate Example 9.5 weld-yield field | Residual section: references a compatible material property or an explicit independent weld/base-metal value |
| Uniform residual stress | Numeric input on Assessment; profile method and source on Material & stress | Residual section owns method, value and source together |
| Tensile strength and elastic modulus | FAD, toughness and other method forms; library distributes assessment-temperature E to selected consumers | Shared editor for genuinely identical material/temperature quantities, with method-specific exceptions and visible references |
| Test-temperature properties | Test-data/Master Curve methods have their own E, yield or tensile inputs | Test evidence subsection, never automatically replaced by assessment-temperature properties |
| Material evidence | General basis evidence plus method-specific source/applicability notes | Reusable document/reference selection; retain the distinct rationale required by each method |

The largest problem is fragmented entry, not two identical backend yield fields. Existing automatic prefill reduces typing but does not make the meanings or ownership clear. Equal numbers do not establish that quantities are interchangeable.

## Target workflow

Keep the current Material & stress tab for the first increment, so navigation does not change unnecessarily. Organize it in this order:

1. **Material** — library/manual choice, designation, source and relevant common properties.
2. **Fracture toughness** — selected method, only its required inputs, effective Tref/T0 and Kmat.
3. **Residual and secondary stress** — selected profile, applicable weld, property references, required inputs, distribution preview and evidence.
4. **Optional helpers** — Charpy, temperature and other derivations, folded until requested beside the field they populate.

Assessment keeps geometry, loading and assessment conditions. Replace its editable material block with a compact summary, for example:

> Material: SA-516 Grade 70 · assessment temperature: 100 °F  
> Yield used: … psi at 100 °F · Kmat: … ksi√in from indexed curve  
> Material complete / 2 inputs needed · Edit material and toughness

The Edit action opens and focuses the same editor used by the material journey step. A missing material property links directly to that field. Basis & revisions shows designation and material-source references without a second designation input. A summary may appear in multiple places; an editable quantity has one owner.

For supplied toughness, a user enters designation, assessment yield and Kmat once. Ambient minimum yield, Charpy data, test E and weld yield are absent unless a selected method consumes them. Do not make advanced methods a prerequisite for a simple supplied-Kmat assessment.

## Reuse and override rules

- Identify a shared property by quantity, material identity, temperature/basis, units and provenance. A matching field label alone is insufficient.
- Prefer a library's explicitly identified ambient minimum for σmsys. Do not derive it from the temperature-dependent yield or treat the two as universally equal. If the user reuses the same value, show a recorded choice explaining the assumption; different values remain supported.
- In Annex 9D, show which yield property the chosen specified-minimum/actual basis consumes. An independent weld property remains separate. Existing copied residual values must not acquire a live link merely because they numerically match another field.
- A linked consumer displays its effective value and source, plus **Use a different value**. An override displays its own editable value and **Use shared value**. Clearing an override leaves it blank; it must not silently restore the shared value.
- Shared values update only their explicitly linked consumers. Editing a consumer, changing material, applying a preset, loading a saved record, or changing temperature must follow a documented transition rule. Never infer a link from numerical equality.
- Preserve current saved values and calculations on load. Old records without link metadata are independent snapshots. Persist any new link/provenance metadata through an explicit compatible schema/context design; document whether changes require a migration before implementation. No historical revisions are rewritten.
- Keep the current calculation request fields during the first UI consolidation. A single editor can populate existing fields. Backend representation changes belong in a separate reviewed step if required for persistent sharing.
- Show effective defaults without silently turning them into user-supplied values. An untouched upper-shelf default retains its default provenance; an override and Reset to default are distinct actions. Use the engine's actual unit conversion and precision, not separately rounded frontend constants.
- Source-document reuse should avoid retyping a report identifier. It must not invent material eligibility, weld condition or other method-specific evidence.

## Delivery sequence and acceptance

### First increment — consolidate entry and correct previews

Move designation, assessment yield and supplied Kmat into the material editor; move uniform residual value beside its profile selector. Make Assessment and Basis summaries link to the owners. Keep temperature under Assessment conditions. Expose existing distinct yield quantities in the same editor with clear labels; preserve current saved data and explicitly document existing prefill behavior during this first increment.

Fix the Reference-example preview/completeness exclusion at the same time: every editable assessment path must show the same current-input preview or an actionable reason. Show the effective upper-shelf default and its basis. This increment must not introduce new toughness equations or change recorded numerical requests merely because fields moved.

Acceptance: one editable designation, one editable assessment yield and one supplied-Kmat field in the assessment workflow; no repeated value entry during the supplied-Kmat journey; correct focus links and keyboard navigation; identical request values/results before and after relocation for unchanged inputs; Reference, new assessment and saved draft all show consistent preview behavior.

### Second increment — explicit property sharing

Introduce reusable material property sources and persisted override/link semantics for consumers established to represent the same quantity. Start with the existing library application targets and inventory all E/tensile consumers, including FAD Method B, Method C, tearing/Method D and leak-before-break. Test-temperature properties and weld-specific properties stay independent unless an explicit compatible source is selected.

Acceptance: a material property is entered once for matching consumers; an independent value is never overwritten; differing assessment/ambient/weld values survive save, reopen, unit changes and method switching. Reuse provenance is visible and recorded. Implementation must resolve the metadata compatibility design before adding links.

### Third increment — residual stress guidance

Show the actual selected equation, source figure reference, coordinate convention and a computed distribution preview before Run. A source-verified schematic can explain weld/flaw orientation; a computed curve alone should not be labelled as the standard's figure. Cover every offered joint/branch with an explicit mapping and required-input list; do not infer figure identifiers from clause numbers.

Surface the current route/coefficient prerequisite beside the selector and Run. Offer a deliberate switch to compatible automatic coefficients where valid, explaining what replaces the source/manual coefficients. Preserve manual data and require an explicit user action to replace it. A valid refusal remains a refusal when the route has no supported mapping.

Acceptance: reproduce the old Example 9.5 G0 refusal with a specific explanation; switch deliberately to a compatible setup and run; seam, girth and other supported branches show the actual resolved equation; invalid or incomplete inputs never display a stale preview as current.

### Fourth increment — Table 9.2 and any expanded loading support

Treat these as source/engineering work, separate from UI consolidation. Reuse the existing Table 9.2/9.2M dataset and interpolation where applicable rather than transcribing a second copy. Establish whether and where that Level 1 reference-temperature basis is valid for the requested indexed-curve assessment, then provide an explicitly named basis with recorded bounding rows/weight and preview. Do not silently replace Eq. 9F.29 or change the default before that decision.

For loading, first improve route compatibility messages and switching. Any proposal to accept membrane-and-bending on additional cylinder routes needs independently checked stress coordinates, sign convention and reference-stress pairing; dropdown convenience alone is not qualification.

Acceptance: table endpoints/interior values, US/SI handling, out-of-range refusal, method changes and recorded provenance; independent source review of applicability. Numerical changes require separate regression evidence and register entries as appropriate.

## Regression and usability checks

Use the feedback reproduction as a starting point, not the whole coverage claim. Add discriminating cases:

- Assessment yield 30000 psi, ambient minimum 36000 psi and independent residual/weld yield 38000 psi remain distinct through edit, library apply, save and reopen.
- Explicitly re-entering the same number, clearing it, resetting a default and switching away/back do not accidentally create or erase a link.
- Changing assessment temperature refreshes dependent library properties/previews correctly, marks unresolved properties when necessary, and leaves test-temperature data untouched.
- US/SI conversions preserve physical values and link/default provenance; wrong-unit 36 psi still receives the existing guard.
- Supplied Kmat needs no irrelevant ambient/Charpy/test fields; derived methods show only their relevant inputs and source requirements.
- Preview equals the eventual calculation for the same complete request, including Reference examples; delayed responses cannot overwrite newer input.
- Moving fields does not bypass invalidation, draft saving, pending-assessment recovery or the update notice. Late edits during Save and reload survive under R-85/R-86 rules; staged helper work stays correctly identified.
- Existing saved assessments, templates, import/export, reports and browser fixtures retain their values and relevant provenance. Historical reports remain historical.
- A user can complete the common workflow by keyboard without hunting between tabs. Conduct a short observed session with a supplied-Kmat case and a derived-toughness case; record repeated entry and backtracking rather than assuming fewer fields means less confusion.

Run focused checks after each increment and the required release suites before freeze. Numerical invariance checks are necessary for the UI-only increment. Codex's independent review remains separate from Claude's implementation verification and engineering acceptance.

## Corrections to carry into the companion action plan

The reproduced T=0 °F, curve A, 36000 psi, carbon-steel 9F.29 case gives **Tref 73.7364 °F and Kmat 37.9447 ksi√in**, not 46.13 at T=0. Table 9.2 carbon/A/36 ksi returns 89.4 °F in the existing calculator, so the bases are not interchangeable. A Charpy-derived cap proposal is not merely displaying the existing unknown-chemistry default and should not be bundled as a guaranteed calculation-neutral prefill change. Reference examples currently lack the promised live preview/check despite editable inputs. These points are demonstrated or scoped in the reproduction report; Claude's source claims still need their own independent review.

## Completion criteria

Every feedback item has an implemented outcome or a clearly stated engineering-dependent decision. Users enter each shared quantity once, can see why a distinct quantity is required, and can see which values the run will use. No active implementation, deployment, historical-record rewrite or engineering approval is implied by creating this plan.
