# Independent closure review of R-28 — application 0.99.13

21 October 2026. Reviewed **21d3248cf3f7b6e2bb6716a6b778d9800b94a053**, following
[CODEX_REVIEW_REQUEST_09913.md](CODEX_REVIEW_REQUEST_09913.md), against the reproduction in
[CODEX_REVIEW_09912.md](CODEX_REVIEW_09912.md). Claude remains the implementation owner.

**R-28 is closed. No residual or new actionable finding was identified in this closure scope.**
Together with the prior closure notes, all reported Codex findings through R-28 now have a recorded closed disposition.
This does not establish full engineering qualification, acceptance of the pending PE decisions or enterprise readiness.

## Why the fix closes the finding

`backend/ffs/journey.py` now assigns the `fad_curve` block to the material step. The template walker therefore reaches its
numeric fields and nested points when material values are unkept. It clears the strengths, modulus, every stress–strain
coordinate and source, while preserving categorical selections such as metal, data type and strain basis. Method B remains
selected and asks for replacement material data rather than silently reusing the old curve.

The added Method D handling assigns J-R constants, modulus, Poisson's ratio and the J-R basis to that same step;
`backend/templates.py` explicitly clears its basis text. The extension controls and J-R source/table selections remain
choices. These are template changes; the calculation engine, schema and existing immutable records are unchanged.

## Independent reproduction and regression checks

Using a fresh Git archive and disposable SQLite data, Codex independently exercised the real template, request-check and
calculation APIs:

1. Created and retrieved a Method B template with `keep_steps=['geometry','loads','residual']`. It retains **no curve
   strengths, modulus, source or numeric point values**; all 14 point rows are `[None,None]`. Its categorical choices remain.
2. Refilled only scalar yield strength, toughness and temperature. Request-check remains **incomplete**, identifies the
   `fad_curve` fields under the material step, and calculation returns **422**.
3. Supplied a **different numerical curve**, changing the synthetic strain exponent from 5 to 7, with the source
   `Independent replacement stress-strain data: n=7`. Request-check becomes complete; calculation returns **200**, uses
   the replacement source and has a material-curve fingerprint different from the original. This verifies replacement of
   the numerical data, not only a change to its label.
4. Keeping material values retains the original Method B curve exactly. A plain Method A template gains no curve, clears
   its unkept material scalars and retains its kept geometry and loads.
5. A supplied Method D template clears all J-R constants, modulus, Poisson's ratio and basis while retaining its extension
   settings. Refilling scalar material inputs alone remains incomplete. Entering replacement J-R data produces a calculation
   carrying the replacement basis. Keeping material values retains the original Method D block exactly.

Independently reran **12/12 focused tests**, comprising `test_review_fixes_09913`, `test_own_workflow` and `test_journey`.
The four added regressions test the actual API reproduction, retained values, Method A and Method D; the existing assertions
were not weakened. The only older test edit changes its expected template version to 1.0.2.

## Evidence binding and execution limits

- All **746** source hashes match the author's frozen snapshot. Runtime source and tests match the reviewed commit; the only
  manifest/commit difference is the subsequent documentation update to `docs/ANNEX9A_VALIDATION_RECORDS.md`.
- Independently retrieved [CI run 39610711047](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/39610711047)
  for the exact reviewed commit: **all six required jobs passed**, including SQLite, PostgreSQL, JavaScript/contracts,
  browser, production image and infrastructure. Publishing and deployment jobs were skipped.
- Inspected the author's retained browser JSON: **162 expected passes**, zero skipped/unexpected/flaky or recorded errors;
  all **162 browser-error attachments are empty**. This is evidence inspection, not a fresh Codex browser execution.
- The author's PostgreSQL log matches the manifest hash
  `e44e605f5663520aba724b93aef30bfdc88f025391bad7783d49f7e7ad361b2a`. The manifest records **945 run, 938 passed, 7 skipped**
  on PostgreSQL and **945 run, 940 passed, 5 skipped** on SQLite. These remain author-run results, supported separately by CI.
- Codex did not rerun the entire 945-test suite, PostgreSQL, a live browser or printed-PDF rendering for this small template
  fix. The fresh independent execution consists of the focused tests and additional API probes above. The previously
  established sandbox restrictions were respected.

Evidence index: [codex-review-09913.json](evidence/codex-review-09913.json). The independent probe, full results, focused test
logs, manifest audit and retrieved CI jobs are retained in `.work/codex-review-09913/`.

The PEs' starter-case qualification and decisions EDR-C132 / EDR-H43–H52 remain separate. No application implementation,
shared plan, engineering register, live workspace, AWS deployment, tag or release was changed for this review.
