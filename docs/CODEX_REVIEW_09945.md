# Independent closure review — 0.99.45

Reviewed 25 October 2026 against immutable **`f919e26`** (application 0.99.45, engine 0.68.1). `bd62472` changes only the review request's commit reference. Claude remains the implementation owner; only review notes and disposable verification artifacts were written.

**R-67 and R-69 are closed. R-68 and the broader R-60 template workflow remain partial because of one P2 finding, R-70.** The original malformed-input matrix now returns 422. The remaining defect concerns null or missing non-numeric structures, which the new checker accepts as incomplete but the editor cannot open.

The `FFS_PENDING_MANIFEST` approach is acceptable as a pre-freeze check, with the final strict check run with that variable unset. Both modes and their failure boundaries were independently checked. The final release's full Python suite now passes.

## R-70 — P2: null or omitted required structures produce unusable templates

**Locations:** `backend/ffs/partial.py:45–59` and `backend/ffs/partial.py:63–70`; consumers `web/app.js:3250` (`loadOptions`) and `web/app.js:2233` (`startNewAssessment`).

`_error` returns success for every `None` before examining the field annotation. It therefore accepts null as a `LoadCase` object or a non-nullable list, not just as a blank number or an optional block. Its model branch visits only keys present in the payload, so omitting a required collection also passes. `structure_error` returns an empty error, creation returns **201**, and reconciliation returns **`consistent: true`**.

Starting those templates through the normal Home → template → Start workflow fails:

| Change to the otherwise valid circumferential template | Error displayed at Start |
|---|---|
| `load_cases: {"basis": "Independent review", "cases": [null]}` | `Cannot read properties of null (reading 'label')` |
| `load_cases: {"basis": "Independent review"}` | `Cannot read properties of undefined (reading 'map')` |
| `load_cases: {"basis": "Independent review", "cases": null}` | `Cannot read properties of null (reading 'map')` |
| `applicability: {"declarations": null, "reviews": {}}` | `Cannot convert undefined or null to object` |

All four were confirmed through isolated API creation, template read/reconciliation and a real browser Start. They prevent the user from completing the template start; this review does not claim a wrong numerical result from them.

The first case is provided as a full, ready-to-post [request](evidence/codex-review-09945-20261025/null-load-case-template.json). The [HTTP matrix](evidence/codex-review-09945-20261025/partial-probe.json) and [browser reproductions](evidence/codex-review-09945-20261025/browser-reproductions.json) preserve all four. The browser tests explicitly assert the defect; their passing assertions are evidence that it exists.

**Expected behavior:** a null member of a list of objects is malformed and should get 422 before a library revision is created. For an omitted collection or object in an incomplete template, either normalize it to a safe, editable incomplete state or refuse it with a clear reason. A stored legacy record that cannot be opened safely must be marked unusable. It must not be advertised as consistent and then fail during application.

**Repair scope for Claude:**

1. Check nullability and field kind before accepting `None`; retain blank `None`/`""` for numerical inputs and legitimate optional blocks. Do not generalize “number may be blank” to every model/list/text/switch.
2. Define how missing structural members of present blocks are represented. Preserve incomplete numerical work without leaving list/object consumers with `undefined` or `null`. Keep the structure boundary and editor application consistent.
3. Apply the same treatment when reconciling old templates, without rewriting stored revisions. A malformed library entry should remain listable with its reason and an unavailable Start action.
4. Extend the tests with null substitutions and omitted keys, including nested list members, declarations, profiles and collections. The new wrong-type sweep tries `5`, `[]`, `"x"` and `{"k": 1}`; it does not exercise these null/omission cases. Verify usability with independent browser assertions rather than only calling the same structure checker on accepted output.
5. Preserve the positive controls: intentionally blank numbers, legitimate optional `null` blocks, 55 sample route/declaration round-trips, legacy empty-route defaults, and contradictory/multiple-route refusals. Invert the four independent browser defect assertions when verifying the repair.

This is one remaining structure-boundary defect with several manifestations, not four separate findings.

## Closure decisions

| Finding | Decision | Independent evidence |
|---|---|---|
| **R-67** — defaulted route crashes Method | **Closed** | The original `circumferential: {}` fixture is stored with its structural defaults. The new browser test starts it, opens all five assessment steps and runs **KCSCCE1**. Legacy normalization is performed in `route_check.calculation`; stored revisions are preserved. |
| **R-68** — malformed template structures | **Partial** | All **18** original declared/derived HTTP cases now return 422. Wrong primitive/object/list types are repaired. R-70 shows that null and omitted structural values are still accepted and returned as usable. |
| **R-69** — stale final validation record | **Closed** | The committed record equals the strict generator output with no pending variable. The full final-source Python run passes. The new freeze guard checks the prospective record before writing the manifest. |
| **R-60** — broader template workflow | **Partial** | Route contradictions, defaulted route identity, legacy selection and derived loading/orientation repairs remain passing. R-70 still permits a stored template to be offered as usable when Start cannot apply it. |

No new calculation defect was identified in this increment. The original endpoint, near-90° integration and hole-profile counterexamples were replayed through the prior independent probe and remain repaired. The 55-sample derived-declaration check also passed.

## Answers to the review request

**Partial versus malformed.** Blank numerical inputs are appropriate for templates. Optional blocks may be absent. A present collection must remain structurally usable, and a non-nullable object member cannot be represented by null without an explicit normalization rule. An empty choice should remain visibly incomplete or be rejected if it prevents route matching; it should not acquire an unstated engineering meaning. R-70 is the concrete failure of the current universal-null rule.

**Structural defaults.** The route defaults fix the reported crash without adding numbers. The author tests cover absence of newly added numerical values and model equivalence on the worked samples; the end-to-end original fixture passes. This review found no additional route-relevant numerical default that must be filled to fix R-67. That conclusion does not establish that every possible incomplete non-route block can render; R-70 demonstrates otherwise.

**Unknown legacy keys.** Allowing an older record to remain readable is reasonable. It should not be equated with proving that every field is usable by the current editor or calculator. Preserve historical data and explicitly distinguish usable, incomplete and unusable records. No separate unknown-key defect is asserted here.

**Pending manifest.** The opt-in checks the intended final set of manifest names; it does not merely skip freshness validation. Independently verified:

- The final committed record matches `build()` with the variable unset.
- Setting the variable to the already-frozen .45 manifest causes the actual freshness test to fail with the instruction to unset it.
- In a disposable pre-freeze layout that omits only the pending manifest, the actual test passes with the correct pending name.
- The wrong pending name, or no pending name in that pre-freeze layout, fails the record comparison.
- The full suite's freeze-guard test confirms a stale record is refused before the configured work directory or manifest is written.

Keep the final strict archive check as part of release verification. Pre-freeze evidence should remain labeled as such; it does not by itself prove that the manifest was subsequently written or the committed artifact passed. The .45 final source passed that strict check in this review. See [pending-manifest evidence](evidence/codex-review-09945-20261025/pending-manifest-confirm.json).

## Verification and limits

- **Python:** 1,182 tests run against the frozen source, **1,174 passed, 8 skipped, zero failures**; `FFS_PENDING_MANIFEST` was absent. Disposable database; PDF renderer checks included.
- **JavaScript:** 69 passed. **API contract check:** passed.
- **Browser:** 20 author repair tests across .41–.45 passed, plus four independent assertions confirming R-70. The final sequential run has 24 expected results, no unexpected failures and no retries; all standard browser-error attachments are empty. R-70's errors appear in the application's error display and are captured separately.
- The first exploratory browser attempt was stopped after a start-dialog timing failure in the review harness. The final probes wait for the route lookup before filling the project fields; all four then reproduce their application errors. This timing correction is not reported as another product defect.
- **Release evidence:** all **999** manifest-listed source hashes match `f919e26`. The author's final browser report records 228 successes. Author PostgreSQL logs were audited; PostgreSQL and the entire 228-test browser suite were not independently rerun here.
- The independently generated report and evidence are read-only review outputs. No application source, shared engineering record, production database, deployment kit or AWS resource was changed. The deployment archives and upgrade rehearsal were not independently reviewed in this scope.

Evidence and repeat instructions: [review evidence](evidence/codex-review-09945-20261025/README.md).
