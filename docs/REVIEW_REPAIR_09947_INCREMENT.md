# 0.99.47 — Repair from Codex's closure review of 0.99.46 (EDR-H88)

[Codex's closure review](CODEX_REVIEW_09946.md) of `6f71fbc` closed R-70. It reported one P2 finding, R-71, which kept R-68 and R-60
partial. This increment repairs it and adopts the review's oracle note. Its tests fail on 0.99.46 (172 failures, 2 errors). This is the
author's own implementation verification, not independent review ([CODEX_REVIEW_REQUEST_09947.md](CODEX_REVIEW_REQUEST_09947.md)). No
calculation changed: engine 0.68.1, inventory 2.0.43 (versions only).

## R-71: lists with the wrong number of members were saved as consistent templates

**Checked.** Confirmed. `structure_error` checked each list member's type but never the field's `min_length`/`max_length`. A template whose
`inputs.primary_stress` was `[]`, four or six numbers was stored as consistent. The Assessment form renders one field per member given, so
an empty row showed no coefficient fields, and Run then asked for coefficients the form could not take.

**Rule (`backend/ffs/partial.py`).** A list's length is its structure, not its completeness.

| List | Result |
|---|---|
| Within the model's bounds, members blank or not (`[null, null, null, null, null]`) | Accepted: an editable incomplete row |
| Fewer members than the model allows (`[]`, four of five, an [x, σ] point with one member, an empty load-case set) | Malformed: refused with "… has N members but must have exactly 5" (or "M to K", "at least M") |
| More members than the model allows (six of five) | Malformed: refused. Nothing is cut off |
| A fixed tuple | One member per position |

The bounds are read from the model itself: the field's `Field(min_length, max_length)` and any `Annotated` layer, including a list inside a
list (each [x, σ] point). No bound is added and nothing is padded or truncated. The rule applies wherever a template is read, as R-70's do:
saving refuses with a 422 before a library revision is created, and a stored template that breaks it is listed as unusable with the reason.
Its stored revision is not rewritten.

## Oracle (Codex's note on the 0.99.46 sweeps)

`tests/test_review_repair_09946.py` accepted every model `value_error` in an accepted template. It now accepts only named rules, each
stated at Run and corrected on the step its field is on: completeness ("Enter the …", "Select the …") and three 9D residual-stress
compatibility rules (Material & stress). Any other model rule fails the sweep, so a new validator is not silently exempted.

## Tests

New `tests/test_review_repair_09947.py`:

- **Codex's matrix:** empty, short and long rows answer 422 with the reason. Five blank numbers are accepted, consistent and unchanged.
- **Every bound:** every length-bounded list reachable from `CalculationRequest` (at least 20, including the a0/a1 rows, load cases,
  the nozzle stress and the arbitrary-stress points) is refused one short and one over and accepted at its bounds.
- **Length sweep:** every list of one sample per route, at any depth, is emptied, shortened by one and lengthened by one: 177 cases, 166
  refused for their length. Each accepted case has no `too_short` or `too_long` error when the model validates it.
- **Legacy:** a template stored as 0.99.46 kept it, with an empty row, is listed as unusable and unchanged.

New browser `tests/browser/repair-09947.spec.cjs`:

- **Codex's probe, inverted:** the empty, short and long rows are refused and never listed.
- **Every position editable:** the five-blank row starts from Home with five editable coefficient fields, and runs once they are entered.

`tests/browser/repair-09945.spec.cjs`: its R-68 request now gives the coefficient row its five (blank) positions, so it still reaches the
`coefficients` refusal. `tests/browser/repair-09943.spec.cjs`: T42-3 failed once in the first full browser run (Start stayed disabled), and passed
alone and in 15 repeats. Its start dialog is now filled after it has loaded, choosing a new project explicitly, as the 0.99.46 helper does.
`tests/test_own_workflow.py`: templates 1.1.0.

## Versions

Application 0.99.47; engine 0.68.1 (unchanged); templates 1.1.0; inventory 2.0.43 (statuses unchanged: 4 partial, 1,598 implemented
pending review, 50 reference only). No schema change (14).
