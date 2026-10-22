# Independent closure review: 0.99.25

Reviewed commit: **17949398e604ac0c3a9acf02f9adb1b2d35b3cc1**, application 0.99.25, engine 0.61.0, schema 13. Request: `CODEX_REVIEW_REQUEST_09925.md`. Baseline: `649a153`, follow-ups R-37–R-39. Claude remains the implementation owner.

**R-37, R-38 and R-39 are closed. The remaining partial closures R-30 and R-33 are consequently closed as well. No new actionable findings were found in this patch.** No R-29–R-39 findings remain open in this review chain. This is independent software-fix verification; it does not establish engineering acceptance, approve the PE interpretation decisions, or establish completion of the still-running GitHub CI run.

## Closure evidence

### R-37 — Closed: excluded residual stress clears Method C K_SR and its source

Reviewed `backend/ffs/journey.py` and template clearing in `backend/templates.py`. Method C `k_sr` and `k_sr_source` now belong to the residual step. The existing whole-block FE dependency rule remains in force.

Independently tested all **16** combinations of geometry/load/material/residual retention. Excluding residual clears K_SR and its source even when geometry, loads and material are kept. Excluding an FE dependency still clears the whole Method C block; keeping every dependency reproduces the original block exactly.

Replayed the original stale-residual scenario through the API: template creation returns 201; replacing the ordinary residual scalar with zero still leaves the request incomplete, with a missing item at `method_c.k_sr`. Calculation is refused with 422. Supplying a replacement K_SR of 1,000 psi√in and a replacement source then calculates successfully and uses that replacement value/source. No old residual K is silently reused. This completes the remaining R-33 template-clearing requirement.

### R-38 — Closed: a blocked continuation cannot turn an inside prefix into a passing series

Reviewed the new `incomplete_series` classification in `backend/ffs/tearing.py` and its mapping to an incomplete level outcome.

Replayed the exact prior request: 5 psi, zero residual stress, supplied J-R C_R = 150, n_R = 0.3, E = 27e6 psi, requested extension 0.65 in over ten points. Nine points are inside; the final point is blocked by the a/t domain. It now gives **`incomplete_series` / criterion `incomplete`**, with no stable-extension claim. The saved record and engineering report retain this result, and the report does not say the numerical criterion is met.

Additional independent cases:

- A wholly blocked series remains `blocked` / criterion `incomplete`.
- A short fully evaluated passing series remains `no_instability` / criterion `met`.
- A real case demonstrating instability before a later domain block remains `ductile_instability` / criterion `not_met`.
- Controlled callback probes separately check a stable outside-to-inside prefix followed by a block (`incomplete_series`) and an inside-to-outside instability prefix followed by a block (`instability_after_tearing`). These callback probes test classification branches; they are not claimed as engineering calculations.

All four real cases were calculated, saved through the API, fetched again and rendered as engineering HTML successfully. These checks complete the Method D portion left open under R-30.

### R-39 — Closed: the comparison plot identifies its governing method and verdict

Executed the checked-in `referenceChart()` renderer against seven real calculation results: failing Method C, documented Method E, ordinary assessment, and the four Method D cases above.

For C/D/E, the heading explicitly identifies the Part 9 FAD as comparison-only and names the governing Level 3 method. The card separately identifies the governing criterion and comparison status and carries a corresponding accessible container label. Failing C shows **CRITERION NOT MET**; incomplete D and documented E show **NOT EVALUATED**. The ordinary assessment retains **Current failure assessment diagram**. Generated card HTML is retained as evidence.

This was independent execution of the actual renderer in Node VM, not a new browser session. The author's two browser regressions were source-reviewed; full browser execution remains an environment limitation. This completes the UI distinction left open under R-30. The original Method C saved result still says `not_met`; the ordinary comparison pass no longer substitutes for that verdict.

## Regression and evidence checks

A fresh git archive pinned the reviewed source. The original earlier review probes were copied into this review's own folder before execution, with only disposable source/database paths adjusted. No implementation, existing review evidence or user database was edited.

- **Independent Python:** 998 run, **990 passed, 5 skipped, 2 failures and 1 error**. The three nonpasses are the previously observed PDF-dependent checks: two endpoints return 503/no generated PDF and an issuance check receives a null PDF hash. This is not an all-pass local run. No other test failed, including the four new author regression tests.
- **Independent JavaScript:** 62 passed. **API contracts:** all nine listed checks passed.
- The original Method C numerical reproductions were also replayed: US/SI agreement, through-wall unused-depth invariance, repaired curve boundary and corrected Method C level outcome remain intact. The extended closure probes all passed.
- Audited `docs/evidence/reviewfixes-09925.json`: **805 source hashes** match its frozen snapshot; pinned backend/web/tests/scripts hashes also match. Retained author logs corroborate 998 SQLite tests (993 passed, 5 skipped), 998 PostgreSQL tests (991 passed, 7 skipped), 62 JavaScript tests, passed contracts and 174 browser passes. The retained PostgreSQL-log hash matches. These remain author-generated verification, distinguished from the independent execution above.
- PostgreSQL and full browser tests were not independently rerun because of the established local shared-memory/browser/server execution restrictions. PDF byte production remains unverified independently here. No restriction was bypassed.

GitHub status was fetched for the exact commit. [Run 39699432716](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/39699432716) was **in progress** at capture; JavaScript/contracts and Terraform had succeeded, with the other four jobs still running. The earlier same-commit run 39699429419 was cancelled. No all-pass CI claim is made for 0.99.25 in this note. Final CI completion remains separate from the fix-closure decisions above.

Evidence index: [docs/evidence/codex-review-09925.json](evidence/codex-review-09925.json). Own scripts, complete outputs, saved engineering HTML, rendered comparison cards, manifest audit and logs are in `.work/codex-review-09925/`. The index records artifact hashes; `workspace.json` identifies the disposable archive. If the temporary source directory is removed, reconstruct the pinned archive and adjust probe paths before running, always using disposable data.

The launch-plan file's pre-review hash is unchanged. No implementation edit, commit, push, tag, release or AWS deployment was performed. PE acceptance of the outstanding interpretation/dependency decisions remains separate.
