# Growth laws in the integrated forms — application 0.99.11

Application **0.99.11**, engine **0.50.0**, schema 13, coverage inventory **2.0.8**. Last increment of
[COVERAGE_INTEGRATION_PLAN.md](COVERAGE_INTEGRATION_PLAN.md) (Codex coverage audit, Annex 9F gap). Implementation verification by the
implementing author, not independent review.

## What changed

- **Any printed 9F.5 cyclic law in the forms (EDR-H50).** `GrowthSettings` gains an optional `annex_law` (`AnnexGrowthLaw`): one of the 13 cyclic
  laws of the Crack growth laws tool (Paris and its threshold, temperature-adjusted and modified forms, Walker, bilinear and trilinear, Modified
  Forman, NASGRO, Collipriest, the pipeline crude-oil correlations and the B31.12 hydrogen law) with its custom constants. The fatigue-growth
  calculator and the 9.5.1 remaining-life workflow evaluate it at every growth step with the laws tool's own rate block (`rate_block`), with ΔK
  and R from the step and K_max = ΔK/(1 − R). The constants are checked by the laws tool's own rules. A law with its own constants needs the
  custom growth data (the tabulated presets remain Paris-type constants). Records without the field keep their shape.
- **Forms.** The fatigue-growth tab and the remaining-life form list the nine further laws after the four Paris-type forms, show each law's
  constant fields (C/n, thresholds, E-ratio, stage constants and transitions, K_IC, Forman and NASGRO exponents, closure, the Collipriest factor,
  crude type and H₂S), and send them as `annex_law`; a reopened record restores them.
- **Records and reports.** The growth result and the remaining-life record carry the law and its constants; the saved-run and engineering
  reports print them.

## Verification

`tests/test_annex_growth_law.py` (3 tests): the annex Paris-with-threshold law reproduces the existing path exactly (cycles, final a and c, stop
reason); eight further laws give, at two (ΔK, R) points, exactly the laws tool's rate and grow the Example 9.5 crack; the preset refusal, the
laws tool's constant checks, the unchanged record shape; a trilinear remaining-life record with worked equations and both reports; the API.
`tests/browser/annex-growth-law.spec.cjs`: a trilinear growth run in the fatigue tab and a NASGRO remaining-life run. Engine 0.50.0: study
fixtures regenerated. Inventory 2.0.8 and coverage-map texts, gap analysis, matrix and validation records regenerated.

**0.99.10 CI incident, fixed here.** The 0.99.10 CI browser job failed two sample-replay groups by timeout (locally every group passes in
about 7 s). The CI snapshots show the guide already on the Run and save step: the replay loop counted the run button before the slower
runner had rendered it, then waited for a next-step link that the run step does not have. `tests/browser/samples.spec.cjs` now waits
for either control to be visible before choosing. A test race, not an application defect.

**Evidence note.** `docs/evidence/growthlaws-09911.json` was frozen from ver69 before this spec fix. The fixed suite was then rerun into
the ver69 directory, which overwrote the browser log that manifest hashes (both runs: 162 passed). The authoritative evidence for the
committed tree is therefore `docs/evidence/growthlaws-09911-cifix.json`, frozen from a complete fresh run (ver70) on top of the first.

Manifest `docs/evidence/growthlaws-09911.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite. Register row EDR-H50.

## The coverage integration plan is complete

Every named stress-intensity solution has an assessment route and a guided sample (50/50); the plate options, the outside surface and the
growth laws reach the forms. What remains is review: the PEs' review of the 32 starter cases and of the decisions recorded in EDR-C132 and
EDR-H43 to H50, and Codex's closure of R-19.
