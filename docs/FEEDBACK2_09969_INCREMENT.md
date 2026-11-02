# 0.99.69 — Owner feedback round 2: one owner for each material value (F2-1, F2-3c)

The owner's second feedback document ([USER_FEEDBACK_2_ACTION_PLAN.md](USER_FEEDBACK_2_ACTION_PLAN.md)) and the owner's request of 2 November
2026 ("the assessment tab has material information and then we ask for the same information in the materials tab; check and optimize to
minimize duplicate fields") are answered here for the material values the workbench already holds. Codex's independent reproduction
([CODEX_FEEDBACK_2_REPRODUCTION.txt](CODEX_FEEDBACK_2_REPRODUCTION.txt)) and plan ([CODEX_FEEDBACK_2_IMPLEMENTATION_PLAN.md](CODEX_FEEDBACK_2_IMPLEMENTATION_PLAN.md))
set the rules this increment follows: a linked consumer shows its effective value and source with "Use a different value"; an override shows
its own editable value with "Use shared value"; clearing an override leaves it blank; a link is never inferred from numerical equality; an
untouched default keeps its default provenance. This is the author's own implementation verification, not independent review
([CODEX_REVIEW_REQUEST_09969.md](CODEX_REVIEW_REQUEST_09969.md)). No calculation changed: engine 0.68.1, inventory 2.0.65 (versions only). No
engineering assumption is added, so no register entry.

## The audit

The Assessment tab's material section holds the designation (basis), the yield strength at the assessment temperature, the assessment
temperature and, for the supplied method, Kmat. The Material & stress tab asked again for:

| Field | Where | Relation to the Assessment value | 0.99.68 | 0.99.69 |
|---|---|---|---|---|
| Specified minimum yield σmsys | every 9F method that reads it (indexed curve with Tref from the exemption curve, ASME VIII, Master Curve options A–C) | a different quantity (ambient specified minimum), prefilled from the Assessment yield since 0.99.49 and following it until entered (`state.yieldLinked`) | an input, prefilled, with a note | shown as derived ("σmsys = 36,000 psi, the Assessment yield strength. The 9F method reads the specified minimum at ambient; enter it only if it differs." · Enter a different value) |
| Base-material yield | Annex 9D residual profile | copied from the Assessment yield at creation and, since 0.99.49, following it while equal to the previous value | an input, prefilled | shown as derived, with an **explicit link** (`state.residualYieldLinked`: set when the 9D profile is created from the Assessment yield, cleared by an entry, even of the same number, and on loading a saved record; the follow rule uses the flag, no longer equality) |
| Upper-shelf toughness cap | indexed curve | not an Assessment value; a blank meant the unknown-chemistry cap of 9F.4.2.1(e)(1), stated in help text | a blank "override" input | the cap that applies is shown ("Cap 100 ksi√in applies: the unknown-chemistry limit of 9F.4.2.1(e)(1)…" · Enter an override) |
| Material designation | Basis & revisions (found by Codex's audit) | the same `basis.material` the Assessment tab edits for a new assessment or a general draft | a second input | a reference ("SA-516 Grade 70 · entered on the Assessment tab · Edit on Assessment", which switches tabs and focuses the field); a Reference-example draft, whose Assessment tab shows the designation read-only, keeps the Basis input as its only editor |

Values that are genuinely different quantities (E and ν per method, test-temperature properties, the Charpy helper entries) stay as they
are; the assessment temperature was never asked twice.

## Rule

- **Derived by default, overridable in one click.** `propertyNumber` renders the three fields through `derivedField` while they are linked
  (σmsys: `yieldLinked` and equal to the Assessment yield; 9D yield: `residualYieldLinked` and equal; cap: blank and not overridden): a
  caption, the effective value and its source, and a button ("Enter a different value" / "Enter an override", `data-reveal-field`). The
  input itself stays in the DOM, hidden, with its id, so the 0.99.49–0.99.51 contracts (prefilled value follows; an explicit entry, even of
  the same number, makes it independent; a cleared field stays blank) and their tests still hold.
- **The way back is explicit.** When the input is shown and not linked it offers "Use the Assessment yield strength (36,000 psi)"
  (`data-relink-field`), which relinks and returns the derived display; the cap offers "Use the default cap", which clears the override.
  Clearing the input is not a reset: it leaves the field blank, as before.
- **The Assessment tab says so:** "The Annex 9F specified minimum yield and the Annex 9D base-material yield take this value unless another
  is entered there; the toughness method and the residual/secondary profiles are chosen in Material & stress."
- The revealed state (`state.fieldOverride`) is reset when the material resets (a new assessment, a loaded record); loaded records keep their
  saved values as independent snapshots (`yieldLinked` and `residualYieldLinked` false).

Not done here, by design: Codex's single material editor (moving the designation, the assessment yield and the supplied Kmat to Material &
stress with a summary on the Assessment tab) is the owner's decision (plan question 5); the Reference-example preview gap Codex found (F2-3d),
the 9D equation and figure display (F2-5b) and the switch-where-refused (F2-5c) are 0.99.70.

## Tests

New `tests/browser/feedback2-09969.spec.cjs` (10): σmsys derived on the indexed curve with Tref from the exemption curve, the toughness still
resolving, reveal, entry unlinks, stays an input; the ASME VIII and Master Curve methods derive the same value and a new method starts derived;
the 9D yield derived with its override; the cap shown with its clause and the override revealed, an entered cap staying an input; relink of
an entered σmsys and the same-number entry staying independent; the 9D link explicit (same number entered, the Assessment yield changed, the
value does not follow; relink follows again); "Use the default cap" distinct from clearing; and, from Codex's audit, Basis & revisions referring to the designation entered on the Assessment
tab (no second input, Edit focuses the Assessment field) and an assessment yield of 30,000 psi, an entered ambient minimum of 36,000 psi and an
entered 9D base yield of 38,000 psi staying distinct through a draft save, a page reload and reopening (shown as inputs, recorded as such);
the Assessment tab's sentence. Eight existing
specs that type into these fields now click the override first (`master-curve`, `owner-feedback-09949`, `repair-09950`, `repair-09951`,
`workbook-options`, `interaction-table`, `repair-09942`, `residual-9d`); their assertions are unchanged.

## Versions

Application 0.99.69; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.65 (statuses unchanged). No schema change (14).
No deployment kit is built for this increment: the 0.99.68 kit is with Codex for pre-deploy checks (R-85 closed); 0.99.69 goes to the next kit
after Codex's review.
