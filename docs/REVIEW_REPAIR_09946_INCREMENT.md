# 0.99.46 — Repair from Codex's closure review of 0.99.45 (EDR-H87)

[Codex's closure review](CODEX_REVIEW_09945.md) of `f919e26` closed R-67 and R-69 and accepted the pending-manifest release check. It
reported one P2 finding, R-70, which kept R-68 and R-60 partial. This increment repairs it. Its tests fail on 0.99.45 (1,301 failures). This is the author's
own implementation verification, not independent review ([CODEX_REVIEW_REQUEST_09946.md](CODEX_REVIEW_REQUEST_09946.md)). No calculation
changed: engine 0.68.1, inventory 2.0.42 (versions only).

## R-70: null or omitted required structures were saved as consistent templates that failed at Start

**Checked.** Confirmed. `structure_error` accepted every null before reading the annotation, and it read only the members that were present.
Codex's four templates (a null load case, missing or null `cases`, null `declarations`) were stored with `consistent: true` and failed at
Start.

**Rule (`backend/ffs/partial.py`).** Blank is a number's state, not every field's.

| Member | Null | Missing from a present block |
|---|---|---|
| Number (or a list of numbers) | Blank: incomplete template | Blank |
| Optional block or value (the model allows null) | Not used | Not used |
| Required text | Malformed | Empty text, editable and visibly incomplete (as a cleared template has) |
| Collection or block with a model default (review set, applicability declarations, stress profiles) | Malformed | Filled with its model default, which never contains a number |
| Required list, block or choice with no default, or a list member that is a block | Malformed | Malformed: no value is invented |
| A block that is one of several methods (`coefficients`, `material`, `residual`, `secondary`) | Malformed | Its `mode` must be stated, and only the method it names is checked. Every method defaults its own `mode`, so a missing one previously passed as any of them |

The same rules apply wherever a template is read. `structure_error` refuses with a 422 before a library revision is created. `with_defaults` fills the
missing members for the stored template and for `route_check.calculation`, which the editor applies. An old stored template that breaks
the rules is listed as unusable with the reason and cannot be started. Its stored revision is not rewritten. Consequence: an empty
`arbitrary: {}` block is now refused, because its family is a required choice with no default.

## Tests

New `tests/test_review_repair_09946.py`:

- **Codex's matrix:** the six malformed cases answer 422 with their reason. The blank-depth and empty-route positive controls are still accepted.
- **Sweeps:** null and omission at every member path of one sample per route. The null sweep tries 1,704 cases and accepts 473; the omission sweep tries 2,775 and accepts 2,499.
  The model itself (`CalculationRequest`) judges each accepted case, not the checker that accepted it. The only errors allowed are a blank
  number or text, or a completeness rule stated at Run ("Enter the …", "Select …").
- **Defaults and optional blocks:** the defaults filled equal the model's own, an empty route block gets an empty required text, and every optional block may be null on every sample.
- **Legacy templates:** Codex's four, stored as 0.99.45 kept them, are now listed as unusable and unchanged.

New browser `tests/browser/repair-09946.spec.cjs`:

- **Codex's four probes, inverted:** they are refused and never listed.
- **Independent usability check:** the server accepts 84 of the 128 null or omitted members of Codex's base template and refuses 44. Each of the 84 gives a template that starts from Home and opens the Method step without an error.

`tests/test_review_repair_09945.py`: an empty `arbitrary` block is refused. `tests/browser/repair-09945.spec.cjs`: its R-68 request now states the inputs' unit system, so it still reaches the `coefficients` refusal. `tests/test_own_workflow.py`: templates 1.0.9.

## Versions

Application 0.99.46; engine 0.68.1 (unchanged); templates 1.0.9; inventory 2.0.42 (statuses unchanged: 4 partial, 1,598 implemented
pending review, 50 reference only). No schema change (14).
