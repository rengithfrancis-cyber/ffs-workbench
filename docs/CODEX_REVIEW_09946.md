# Independent closure review — 0.99.46

Reviewed 25 October 2026 against immutable **`6f71fbc1ec569a52512d8854ab27bc02d9208fd8`** (application 0.99.46, engine 0.68.1). `29e4225` changes only the review request's revision and verification statement. Claude remains the implementation owner; this review changes no application implementation.

**R-70 is closed. R-68 and R-60 remain partial because of R-71 (P2), a separate fixed-length-list defect.** The null/missing structure repair fixes the original failures. A numeric vector's length is still unchecked, allowing templates the normal coefficient editor cannot complete.

## R-71 — P2: invalid coefficient-vector lengths are saved as usable, with missing editor controls

**Locations:** `backend/ffs/partial.py:62–63,83–90`; field constraint `backend/ffs/models.py:607`; consumer `web/app.js:1075`; application `web/app.js:2499–2506`.

The partial checker reads `info.annotation` and checks list member types, but never checks the field's `min_length`/`max_length` metadata. `Inputs.primary_stress` requires exactly five numbers. An empty list, four numbers, and six numbers all pass template creation (**201**) and read/reconciliation (**`consistent: true`**). The required five-element shape is not restored.

Independent reproduction, using the otherwise valid `sample-21` polynomial-loading template and keeping geometry, loads, material and residual:

1. Replace only `calculation.inputs.primary_stress` with `[]` and POST `/api/templates`.
2. Read the template: it is advertised as consistent, with the empty list unchanged.
3. Start it from Home. Assessment renders **zero** polynomial coefficient controls: its form maps over the supplied list instead of rendering the required five positions.
4. Run reports “Enter the 1 missing input listed at the top of Assessment, then run again.” `/api/request-check` identifies “Primary stress coefficients” with “List should have at least 5 items after validation, not 0.” There are no coefficient fields there to fill.

The four-number and six-number variants similarly return model `too_short`/`too_long` errors while remaining consistent library entries. The five-blank-number control remains accepted, which is appropriate: blank numeric values and a missing vector shape are different conditions.

This is not a calculation-result error or another null-object Start exception. The malformed template opens, but the normal coefficient form cannot repair its length; the user needs a workaround such as rebuilding the stress profile or starting again. The browser probe deliberately asserts the defect, so its passing result confirms the problem rather than the repair.

**Expected repair:** validate fixed collection lengths independently of numeric completeness, or normalize omitted numeric positions to explicit blanks where that is unambiguous. Refuse overlong vectors rather than silently discarding coefficients. Apply the rule during legacy reconciliation too; preserve stored revisions. Retain `[null, null, null, null, null]` as an editable incomplete vector. Check the other fixed coefficient rows and point/tuple shapes, rather than special-casing only `primary_stress`.

**Test gap:** the omission sweep explicitly skips deleting list members; nulling a number preserves length. Add empty, one-short and one-long vectors, plus a browser assertion that every required numeric position can actually be edited. These length errors are `too_short`/`too_long`, so they are a separate gap from the broad `value_error` allowance.

Ready-to-post request, HTTP matrix and browser reproduction: [review evidence](evidence/codex-review-09946-20261025/README.md).

## Closure decisions and answers

| Finding | Decision | Basis |
|---|---|---|
| R-70 — null and missing structures | Closed | Original six malformed HTTP cases are refused, positive controls preserved, legacy entries remain unchanged and unusable, and null/omission browser checks pass. |
| R-68 — malformed template structures | Partial | Nullability and missing required members are repaired; R-71 still admits malformed fixed vectors as usable. |
| R-60 — broader template workflow | Partial | R-71 leaves a consistent template whose normal input form cannot complete the required vector. Prior route/default/declaration repairs remain passing in the Python suite. |

**Null/missing rules.** Checking field kind before accepting null, checking absent required structural fields, filling required text with an empty editable string, and supplying non-numeric collection defaults are appropriate. Requiring an explicit discriminator for present multi-method blocks avoids selecting a method merely because each branch has its own default. No additional null/missing failure was found in the independent sweep.

**Completeness oracle.** `tests/test_review_repair_09946.py:58–65` accepts every `value_error`, not just “Enter …”/“Select …” completeness messages. For example, clearing a girth-weld residual direction also permits “The heat input and mean radius apply to the girth-weld distribution perpendicular to the weld … only.” This is a compatibility error, although the editor can still open and let the user correct it. An explicit classification or allowlist would make the test's claim more accurate and prevent a new structural validator from being silently exempted. This is a test-hardening recommendation, not a second confirmed product finding.

**Browser scope.** The independent sweep checks every depth and every list member of one sample per route: 4,608 null/omission mutations, 3,091 accepted and 1,517 refused across 29 routes. It records all model validation errors rather than skipping numeric mutations. The browser selection takes one case per route/error location/message for accepted `value_error`s, plus one unmodified baseline per route: 167 templates, covering 14 distinct error messages. Each starts from Home and opens Assessment, Material & stress, Method & coefficients, Applicability, and Basis & revisions. No sampled `value_error` prevented those steps from opening. This is not a proof for every possible block combination or every future model validator.

## Verification and limits

- **Python:** 1,190 tests run with `FFS_PENDING_MANIFEST` unset; eight skipped. Three PDF-dependent failures occurred under the sandbox (two 503 responses and one absent PDF hash). Rerunning the three affected modules outside the sandbox passed all 13 tests, resolving all observed failures. This is a full run plus targeted environment-corrected reruns, not a claim that the initial full command was green.
- **JavaScript:** 69 passed. **API contracts:** passed.
- **Browser:** all 167 independent accepted-error/baseline templates opened all five steps; both author R-70 tests passed. The separate R-71 browser probe passed its assertions confirming the defect. Four test containers in total, no final unexpected failures or retries. Initial browser execution inside the sandbox could not bind a local server; the authorized rerun completed.
- **Manifest:** all 1,023 listed source hashes match the frozen source. The author's PostgreSQL log hash matches; its recorded run has 1,190 tests and ten skips. The author's browser report records 230 successes and no unexpected failures. PostgreSQL and the whole 230-test browser suite were not independently repeated.
- **Scope:** single-field null/omission mutations of one sample per route, selected model errors, fixed-vector counterexamples, the full Python regression suite and focused browser checks. No numerical engine implementation changed in this release; this review does not claim a new exhaustive numerical audit.


The deployment archives and PostgreSQL upgrade rehearsal were not independently rerun. No AWS operation or deployment was performed. This software review does not establish engineering qualification.
