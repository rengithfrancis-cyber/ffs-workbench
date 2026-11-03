# 0.99.77 — Feedback round 2, F2-5b and F2-5c: the Annex 9D distribution before the run, and the switch where the run is refused

The last two items of [the round-2 action plan](USER_FEEDBACK_2_ACTION_PLAN.md) that belong to the implementation owner. No calculation
changed: engine 0.68.1, inventory 2.0.73 (versions only). The assumptions are **EDR-H100**. This is the author's own implementation
verification, not independent review ([CODEX_REVIEW_REQUEST_09977.md](CODEX_REVIEW_REQUEST_09977.md)).

## F2-5b — "show the equation selected for the residual distribution and the associated figure"

- **Figures.** The Annex 9D record now carries `figures`: for the clause the entered weld resolves to, the figures that clause cites in the
  supplied 2021 PDF, each with its caption, its role (weld locations, through-wall distribution, attenuation) and its PDF page. The
  transcription (`residual_9d.FIGURES`, `figure_references`): 9D.5.1 → Figures 9D.1, 9D.2, 9D.3; 9D.5.2 → 9D.3 (the clause cites no
  distribution figure); 9D.6.1 → 9D.4, 9D.5; 9D.6.2 cites none beyond the weld-location figure; 9D.7 and 9D.8 → Figure 9D.6 only;
  9D.10.1–9D.10.3 → 9D.7, 9D.8 (Weld Joints A, B, C), 9D.9 and, perpendicular to the weld, 9D.10; 9D.10.4 → 9D.11; 9D.11.1 → 9D.12, 9D.13,
  9D.15; 9D.11.2 → 9D.12, 9D.14, 9D.15; 9D.12 → 9D.16; the uniform PWHT values of 9D.4.1 cite none, so only the weld-location figure is kept.
  The figures themselves are not reproduced; the form and the report name them (the report row "Figures cited by the clause").
- **The distribution before the run.** `/api/request-check` now returns `residual`, `residual_error` and `residual_note`
  (`request_check.residual_preview`): the residual profile record the entered profile gives, resolved by the same `resolve_properties` as
  the run. Only what the distribution does not read is stood in: the material (a supplied toughness), the evidence texts, a blank pressure,
  and the pressure method as full Eq. 9B.187 so the distribution is shown whether or not the route can carry it (that is checked, and said, at
  the run). The wall thickness must be entered, and the flaw depth for the 9D.11 and 9D.12 fits; a missing profile field is named in the note;
  a route that does not take the weld gives its message as the error. The run resolves everything again.
- **The form.** Under the residual method (Annex 9D, the Example 9.5 branch and an imported polynomial) a block "Through-thickness
  distribution before the run" shows: `Distribution: Eq. 9D.22 (clause 9D.6.1) · Figure 9D.1, Figure 9D.4, Figure 9D.5`, the polynomial
  σʳ(x) in the cracked-surface coordinate (zero higher terms are not printed; the reflected clause coordinate is said when the reference side is
  the far surface; an attenuation or a crack-depth fit range is said), the cited figures with captions and pages and "not reproduced", and the
  plot (`profileChart`, now usable for a single series, with its own accessible label). It refreshes with the input check as the weld,
  direction, yield, heat input or units change.

## F2-5c — "only the uniform residual case runs"

- **The route, stated.** The residual editor's note (`residualPressureNote`) names the route and what carries the profile: on KCSCLE2 the
  polynomial solution's own coefficients; on KCSCLE1 full Eq. 9B.187 with G0–G4 from the coefficient source, or the G0 approximation that
  cannot carry a through-wall profile; and, when full Eq. 9B.187 is selected without a complete A1 row, that the run will ask for it.
- **The switch, where the refusal appears.** When the coefficients carry a complete A1 row the one-click "Use full Eq. 9B.187" stays as in
  0.99.49. Otherwise (Example 9.5's coefficients, which carry no A1 row; manual rows without A1) the editor offers "Use automatic Table 9B.12
  coefficients with full Eq. 9B.187", and the same button sits on the refused Applicability check "Material/profile numerical prerequisites",
  where a run on the G0 route lands. The switch sets the automatic Table 9B.12 coefficients and full Eq. 9B.187; manual A0/A1 rows entered
  before it are kept (`state.coefficientsKept`) and come back with "Restore the manual rows" in Method & coefficients or by choosing Manual
  again; a new assessment clears them. A manual A1 row counts as available only when its seven values are entered (an empty A1 row no longer
  counts). The KCSCLE2 route itself is not switched to from here: that is a different solution and remains a deliberate choice in the start
  dialog and the solution guide.

## Tests

`tests/test_feedback2_09977.py` (11): the figure table and every case's references; the preview on the G0 route with an incomplete material;
preview equal to the run; the notes for thickness, depth and a missing profile field; a route that does not take the weld.
`tests/browser/feedback2-09977.spec.cjs` (4): the distribution, equation, clause, figures and plot before any run, following the weld and
the units; the editor's route note and the one-click switch followed by a run that carries the profile (figures in the record); the switch on
the refused Applicability check; manual rows kept and restored. `residual-9d.spec.cjs` and `owner-feedback-09949.spec.cjs` pass unchanged.
The new Python module and the browser spec fail on a clean archive of 0.99.76 (`0097a19`).

## Versions

Application 0.99.77; engine 0.68.1; templates 1.1.0; finder 1.0.1; inventory 2.0.73 (versions only). No schema change (14). 0.99.77 joins the
next deployment kit; the 0.99.76 kit (`.work/pe-eval/deploy-09976/`) stays the one awaiting Codex's CloudShell checks.
