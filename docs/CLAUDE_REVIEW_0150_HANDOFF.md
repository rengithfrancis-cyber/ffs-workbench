# Independent review of 0.15.0

**Ownership update after this review target was frozen:** the owner has transferred development to Claude. [The development handoff](CLAUDE_DEVELOPMENT_HANDOFF.md) and the active AGENTS.md exception override this document's review-only/edit restrictions. Its source checklist and verification requirements still apply. Review unchanged Codex code independently, then implement warranted fixes and identify your own changes as implementation verification. Use `docs/evidence/claude-development-transfer.json` for the documentation-only ownership delta; preserve the original 0.15.0 manifest.

Codex implements; Claude reviews under [AGENTS.md](../AGENTS.md). Write findings to `docs/CLAUDE_REVIEW_0150.md`. Do not edit code, tests, data, fixtures, dependencies, configuration, shared plans or engineering records. Review is advisory; engineering acceptance remains separate.

## Frozen target and local checks

Use [evidence/pressure-0150.json](evidence/pressure-0150.json) to verify root files and source PDF before and after review. Before/review snapshots, patch, source-page renders, independent calculations and logs are in `.work/verification/pressure-0150/`. The previous 0.14.0 manifests and both full browser runs remain intact. The standard `test-results/` and `playwright-report/` still contain the final 0.14.0 **65/65** run, separately archived at `.work/verification/browser-0140-final-20261016T023616Z/`.

Application **0.15.0**, engine **0.9.0**, register **0.5.0**, study report **1.0.4**, inventory **1.1.0**. Local checks: **234 Python**, **56 JavaScript**, **nine frontend/API contracts**, syntax and **69-test collection** pass. No live server/browser was launched. Use disposable `FFS_DB_PATH` **before importing backend modules** for in-process review.

## Source and calculation review

1. Check Eq. 9B.187 on PDF 550: multiplier, alternating 2/−2/3/−4/5 terms and a/Ri powers. Crack-face pressure is included once. Check endpoint Gi derivation through 9B.14.3 (566–567); A1 must be present for both manual and automatic full mode. The published example has no A1 and must be refused.
2. Independently verify the 9C.5.10 chain: Pm/Pb from 9C.48/49 (785), Mt(λa) from 9C.8/19 (776/778), rectangular net-section Ms from 9C.18 (777), g from 9C.32 (782), α/reference stress from 9C.86/85 (790). Check the choices/remaining alternatives in [the increment](PRESSURE_SOLUTION_INCREMENT.md). `automatic` full mode must include Pb = p/2 even at original geometry; explicit neglect is rejected.
3. Review the t/Ri < 1 **project restriction** against the separate heavy-wall 9C.14 / Table 9C.2 family (799–800). It is not presented as a Table 9B.12 or printed 9C.5.10 limit. Full mode rejects t/Ri ≥ 1 through calculation, saving and study routes. Original reproduction paths are unchanged. A boundary just below 1 is allowed within the other implemented bounds; no new engineering applicability is claimed.
4. Independently check the supplied new-mode benchmark, 50-digit integrated-weight-function oracle and independent 9C constants. Exercise positive/zero pressure, US/SI, geometric scaling, pressure linearity and nonuniform secondary/residual profiles. The stored primary polynomial remains unused; negative resulting driving-force branches remain refused.
5. Published ξ must be unavailable in full mode. Manual ξ must become stale if its Lr/X changes, and applicability reviews must become stale when the mode changes. Automatic Table 9.3 and zero-primary bypass retain their existing behavior. Outside report templates cannot select the new pressure method.
6. Check compatibility: all nine default-mode numerical records match engine 0.8.0 exactly. Opening/exporting/printing the engine-080 and earlier study fixtures must not recalculate, inject new pressure evidence or upgrade stored versions. New runs/drafts/studies and comparisons must preserve `pressure_sif`; older requests default to `example_g0` when calculated/copied.
7. Inspect report source/terms/reference records against saved JSON. Every number comes from archived evidence. Inventory still has 1,652 identifiers, 722 equations and 101 named methods. Eleven selected equation records now have explicit partial code/evidence mappings; full qualification remains open. Coefficient datasets have not changed.

## Browser and print review

Preserve any newer standard reports first. Use only the normal desktop route:

```bash
bash scripts/verify-browser.sh
```

Expected **69/69**, no skipped/flaky/unexpected tests and empty browser-error logs. If normal execution fails, report the error without trying a different browser/server route. A collected test is not an executed test.

Inspect `full-pressure-trace`, `full-pressure-method-narrow` and `full-pressure-manual-study`. The full selector is inside KCSCLE1 only; all five Gi values show in its trace; the 390px view must not widen the page. The study dialog must require A1 based on its captured case even when the main editor has returned to the original mode. Confirm the default example can be restored exactly.

The full suite generates **eight PDFs**. Inspect all pages of the new `full-pressure-study-report.pdf` against `full-pressure-study-archive`: pressure terms, source hash/pages, reference branch/units and the separately blocked heavy-wall case. Inspect the other seven for numeric or layout regressions from shared rendering/template changes. Old reports should retain their archived values; the report template version changes to 1.0.4.

Also close the carried-over print-heading spot-check: coefficient-corner h3 headings should accompany the start of their tables in the regenerated coefficient-study PDF (the old orphan was at page 21). The shared h2/h3 print rule landed after the final 0.14.0 run and has not yet been visually checked. The earlier plot y-axis scrolling cosmetic item is unchanged.

Return actionable severity/file/line findings with observed versus expected behavior, source evidence and reproduction steps. Record hashes, run time/counts, error logs and exactly which screenshots/PDF pages were inspected. Distinguish defects from suggestions and engineering questions. No passing run or assistant review establishes full Part 9 applicability or equipment acceptance.
