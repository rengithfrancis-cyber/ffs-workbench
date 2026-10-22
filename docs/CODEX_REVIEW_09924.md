# Independent closure review: 0.99.24

Reviewed commit: **649a153a7b30e82e51960ae54e927050b3a20b2f**, application 0.99.24, engine 0.60.0, schema 13. Request: `CODEX_REVIEW_REQUEST_09924.md`. Baseline: `4e177e6`, findings R-29–R-36. Claude remains the implementation owner.

**Six findings closed. R-30 and R-33 are partially resolved and remain open.** The original numerical Method C reproductions are fixed, but the closure checks found three follow-ups, **R-37–R-39**. One is High. Recommend fixing these before promoting this revision. No implementation files or deployment were changed by this review.

## Closure decisions

| Finding | Decision | Independent evidence |
|---|---|---|
| R-29 | **Closed** | Replayed the original complete US/SI request pair under both plane-strain and plane-stress constraints. Φ0, Φ, Kr, Lr and verdict agree to numerical precision. The original plane-strain case now gives Φ0 1.2079909364903445 (US) / 1.2079909364903443 (SI); Kr 0.9511167555293825 / 0.9511167555293822; both outside. |
| R-30 | **Partially resolved; open** | Original failing Method C case now gives `criterion=not_met` in calculation, saved record and engineering HTML. The record/report identify the ordinary FAD as a comparison. Method E gives `not_evaluated`; tested Method D instability cases give `not_met`. However, the new Method D mapping can declare a truncated series met (R-38), and the UI comparison diagram remains unlabelled (R-39). |
| R-31 | **Closed** | Original through-wall cases with unused depths 0.1 and 0.9 in, plus a blank-depth case, give the same Φ0 and Kr. Hand calculation using c and the recorded constraint agrees: Φ0 1.0826891467503759, Kr 0.8781909758396227 in the replay. The implementation uses the shared through-wall-form check. |
| R-32 | **Closed** | Replayed the original fixed operating point, rather than deriving a different point from the repaired displayed curve. Its ordinate is 0.6062795449216507 and it is inside. An operating point exactly at the cut-off has an ordinate. A point below the material cut-off but beyond the supplied FE data is incomplete, with no inside/outside verdict and a request to extend the analysis. |
| R-33 | **Partially resolved; open** | The original templates excluding material/loads now clear Method C and supplied Annex 9I values and sources. Missing-input checks identify missing Method C data; refilling ordinary scalar inputs alone is insufficient. Dropping geometry clears configuration-specific FE data, and fully kept data round-trip exactly. The residual-only exclusion still retains Method C K_SR and its old source (R-37). |
| R-34 | **Closed** | Original three through-wall limiting-size probes now produce `dimension=half_length` and c_limit minus allowance. At Kmat 50,000 psi√in, c_limit 2.124755859375 in gives 2.114755859375 in after a 0.01 in allowance. A search with no limiting size found produces no operational maximum. Report dispatch uses the dimension. |
| R-35 | **Closed** | Executed the checked-in unit handler in both directions using the real conversion helper. E becomes 199,947.96150188247 MPa, Annex 9I membrane stress 186.15844691554574 MPa, allowance 0.254 mm; operating stress, K_SR and every FE stress/J pair convert. The round trip restores the physical quantities. |
| R-36 | **Closed** | Executed checked-in handlers for removing one of two cases, the last case, and all cases. Method C, Annex 9I, limiting-flaw options and the selected Level 3 method remain present and unchanged. Only the load-case list changes. |

UI execution above used Node VM with minimal DOM stubs. It exercises the actual handlers/render function; it is not a fresh browser execution. The independent scripts and outputs distinguish these checks from the author's browser suite.

## Follow-up findings

### R-37 — Medium — Excluding residual stress from a template still retains Method C's old residual K

Locations: [backend/ffs/journey.py:54](../backend/ffs/journey.py#L54), [backend/templates.py:20](../backend/templates.py#L20) and line 31. Residual of R-33.

Every Method C field other than E/ν is assigned to `loads`. The whole-block clearing rule considers geometry, loads and material only. Consequently, keeping those three while excluding **Weld residual stress** leaves `method_c.k_sr` and `method_c.k_sr_source` intact, even when that K was explicitly obtained from the excluded residual stresses.

Independent reproduction:

1. Use the original Method C request with K_SR = **50,000 psi√in**; identify its source as a previous weld residual-stress weight-function result.
2. Create a template keeping `geometry`, `loads`, `material`, excluding `residual`.
3. The ordinary residual input is blank, but Method C K_SR and its source are unchanged.
4. Enter **zero** replacement residual stress. `/api/request-check` returns **complete**, with no missing items. `/api/calculate` returns **200** and still uses the old **50,000** in Method C. The ordinary crack-front points show secondary K = 0 and residual K = 0.

The template was also created through `/api/templates` (201), so this is persisted behavior, not just a pure-helper artifact. See `closure-results.json`, `R33.residual_not_kept_refilled_with_zero` and the final entry of `R30_api`.

Expected: when the residual step is excluded, combined secondary/residual K and its basis must require a fresh value/basis, or be retained only through an explicit, accurate dependency policy. The primary-load FE stress/J data may remain if their geometry, primary loads and material remain. Do not silently retain a residual-derived K under the primary FE-data retention rule.

Closure: test residual excluded with all other steps kept, the converse relevant exclusions, API storage, missing-input behavior, and calculation after replacing scalar residual stress. Keep unchanged data reproducible when all its dependencies are deliberately kept.

### R-38 — High — A Method D series stopped by the solution domain is still declared met

Location: [backend/ffs/engine.py:181](../backend/ffs/engine.py#L181), especially lines 183–189; interacting with [backend/ffs/tearing.py:101](../backend/ffs/tearing.py#L101). Follow-up to R-30's new Method D criterion mapping.

`tearing_block` classifies only the successfully evaluated prefix. If later requested points are blocked, it appends a warning but can retain `outcome=no_instability`. The new level-outcome mapping converts that to an unqualified **met**, without checking blocked or unevaluated points. A prefix that has no predicted instability does not establish completion of the requested series.

Independent reproduction starts from `full_pressure()` with pressure **5 psi**, residual stress **0**, and Method D supplied J-R data: C_R **150**, n_R **0.3**, E **27e6 psi**, max extension **0.65 in**, **10** steps. The inspected depth is 0.2 in in a 1 in wall. The first nine extensions, through **0.585 in**, are inside; the final **0.65 in** extension gives a/t = 0.85 and is blocked by the implemented a/t ≤ 0.8 domain. It is still a part-through flaw (a = 0.85 < t).

Observed: `ductile_tearing.outcome=no_instability`, while the final point contains `blocked`; `level_outcome.criterion=met` says the Level 3 Method D numerical criterion is met and no ductile instability is predicted. The same request saves successfully (201), and its engineering report (200) prints this affirmative conclusion alongside the domain-stop warning. Evidence: `R30_method_D` final case, saved `Method-D-truncated.html`, and `R30_api`.

Expected: distinguish a complete assessed series from a partial prefix. If the requested extent cannot be assessed, the overall criterion must be incomplete/not evaluated rather than met. A demonstrated instability can remain a failure even if later points are unavailable; an inside prefix is not proof about an unassessed continuation.

Closure: add a nonconditional regression assertion for an inside prefix followed by a domain block; cover API, saved record and report. Also check a wholly blocked series and a fully evaluated passing series. The current author test for Method D uses a conditional assertion on an instability outcome and does not exercise this passing-prefix case.

### R-39 — Medium — The UI still presents the comparison FAD as the current assessment diagram

Location: [web/app.js:253](../web/app.js#L253), particularly line 276. Residual of R-30's UI closure requirement.

The corrected API and engineering report carry a comparison note, but `referenceChart()` does not read it or the selected Level 3 method. For the original failing Method C case it renders the ordinary analytic FAD as **Current failure assessment diagram**, with **WITHIN ENVELOPE**, and no comparison label. This is the main assessment results card; the selected Method C calculation is outside and its level criterion is not met.

Independent execution of the checked-in render function against the saved failing Method C result confirms: current-title present, inside status present, comparison label absent. The generated HTML is `comparison-fad-card.html`; machine-readable assertions are in `comparison-card-result.json`. The UI does display the corrected level-outcome text elsewhere; the defect is the misleading identity/status of this prominent diagram, not a claim that every UI result is wrong.

Expected: label the ordinary diagram explicitly as comparison-only for the selected method when appropriate, or display that method's governing diagram/status as the current assessment. Preserve a clear relationship between the selected method, its verdict and any comparison plot, including accessible text.

Closure: inspect the rendered card in a failing Method C/analytic-pass case and a documented Method E case. Verify both visual and accessible labels; a passing comparison must not be presented as the selected method's passing diagram.

## Verification and evidence limits

Reviewed a fresh git archive of the exact commit. All imports/API calls used disposable SQLite data with deployment/database environment overrides removed. The user's workspace database was not opened. Existing launch-plan edits were preserved. No implementation edits, commits, pushes, tags, releases or AWS deployment were performed.

- **Independent Python:** 994 run; **986 passed, 5 skipped, 2 failures, 1 error**. The three nonpasses are the same PDF-dependent checks as the previous review: two PDF requests return 503/no generated PDF; an issuance test receives a null PDF hash. This is not an all-pass local result. No other test failed, including all six author fix tests.
- **Independent JavaScript:** 62 passed after supplying the workspace's installed Node dependencies. The first isolated-archive attempt lacked `@playwright/test`; that setup result is retained separately.
- **Independent API contracts:** all nine listed checks passed.
- Independent original-probe replay, extended closure probes, template API creation, saved record/report checks, UI unit round trip, removal handlers, and comparison-card rendering completed. These revealed R-37–R-39 despite the regression-suite results.
- PostgreSQL and full browser execution were not independently rerun because of the established local shared-memory/browser/server execution restrictions; those restrictions were not bypassed. PDF byte production remains unverified independently here.
- Independently fetched exact-commit GitHub evidence: [CI run 39695469494](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/39695469494), six successful jobs; image publishing and AWS deployment skipped.
- Audited `docs/evidence/reviewfixes-09924.json`: **798 source hashes** match the frozen source snapshot; pinned backend/web/tests/scripts hashes also match. Retained logs corroborate the author's 994 SQLite tests (989 passed/5 skipped), 994 PostgreSQL tests (987 passed/7 skipped), 62 JS tests, passed contracts, and 172 browser passes. The PostgreSQL-log hash matches. These are corroborated author results, not independent reruns.

Evidence index: [docs/evidence/codex-review-09924.json](evidence/codex-review-09924.json). Own scripts, full outputs, generated HTML and logs are in `.work/codex-review-09924/`; hashes are recorded in the index. Temporary archive location is in `workspace.json`. Preserve prior review artifacts; copy/adjust these probes if their temporary source path no longer exists, and run only against disposable data.

The FE-template dependency policy and EDR-H53–H63 interpretations still need the indicated PE review. Neither CI success nor closure of a software defect establishes engineering acceptance.
