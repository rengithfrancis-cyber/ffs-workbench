# 0.99.45 — Repairs from Codex's closure review of 0.99.41–0.99.44 (EDR-H86)

[Codex's closure review](CODEX_REVIEW_09941_09944.md) of `cce96d5` closed R-50–R-59 and R-61–R-66, and closed nine of the ten 0.99.44 items. It left R-60 partial and
reported three P2 findings, R-67–R-69. This increment repairs all three. R-67 and R-68 have tests that fail on 0.99.44. R-69 is
repaired in the release sequence, with a test for the new freeze guard. This is the author's own implementation verification; it is not independent review
([CODEX_REVIEW_REQUEST_09945.md](CODEX_REVIEW_REQUEST_09945.md)). No calculation changed: engine 0.68.1, inventory 2.0.41 (versions only).

| Finding | Checked | Repair |
|---|---|---|
| R-67: a correctly declared template with an empty route block (`circumferential: {}`) crashed the Method screen (`surface.toUpperCase()`) | Confirmed by Codex's fixture: the matcher read the block with its model defaults, while the stored template and the editor kept it empty | New `backend/ffs/partial.py`: `with_defaults` fills the non-numeric defaults (choices, texts, switches) of the route block present (and the tee junction), as the model would. It never fills a number or adds a block, and other blocks are kept exactly as entered, so a kept step round-trips unchanged. The route match (`entered_route_of`), the stored template and the template the editor applies all read the calculation through it. A template is stored with its defaults. A stored template is reconciled on reading: `route_check.calculation` is the calculation the editor applies, and the stored revision is not rewritten. The browser test saves Codex's template, starts it, opens every step and runs KCSCCE1 |
| R-68: malformed partial calculations still gave HTTP 500 (`example_id: []`, `inputs: 5`, `coefficients: 5` without inputs) or were stored (`inputs: []`, `coefficients: 5`, `fad: 5`) | Confirmed on all of Codex's HTTP matrix | `structure_error` checks the whole partial calculation against `CalculationRequest` before the family conversion, the derivation or the clearing reads it. Each block must be a set of options, each list a list, each choice one of its options, each text a text and each switch yes or no. Numbers may be blank. It does not require completeness, so incomplete templates are still kept. The matrix answers 422 and stores nothing. 10,269 wrong-type substitutions over one sample of each of the 29 routes are each refused or give a well-formed template. A malformed stored template, including a non-dict calculation or declaration, is listed as unusable with the reason, and the library request does not fail |
| R-69: the committed validation record omitted `review-repair-09944.json` (1 Python failure on the clean archive) | Confirmed: the record was regenerated before that manifest was frozen, and the manifest hashes the record | `build_validation_records.py --pending <manifest>` generates the record with the manifest about to be frozen. `freeze_manifest.py` refuses to freeze, before writing anything, when the record does not list it. The release run before the freeze sets `FFS_PENDING_MANIFEST=<manifest>`, so the freshness test compares against the record with that name, and it also requires that this manifest does not exist yet. Without the variable the comparison is unchanged. The strict test was rerun on a clean archive of the final commit |

## Tests

New `tests/test_review_repair_09945.py` (R-67, R-68, and R-69's freeze guard) and browser `tests/browser/repair-09945.spec.cjs` (R-67 end to end;
R-68 refusal with an unchanged library). Both R-67 and R-68 checks fail on 0.99.44: the Python file fails 7,042 subtests there. The browser
R-67 test fails when the build defaults and the editor's use of the reconciled calculation are both removed. `tests/test_own_workflow.py`:
templates 1.0.8. The contradiction and multiple-block refusals and the 55-sample route/declaration checks of 0.99.43/0.99.44 still pass.

## Versions

Application 0.99.45; engine 0.68.1 (unchanged); templates 1.0.8; inventory 2.0.41 (statuses unchanged: 4 partial, 1,598 implemented
pending review, 50 reference only). No schema change (14).
