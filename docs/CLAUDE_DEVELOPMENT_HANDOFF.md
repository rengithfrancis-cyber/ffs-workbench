# Temporary development handoff to Claude

## Authorization and ownership

The owner explicitly asked to hand development to Claude while Codex tokens are limited. **Claude is the single implementation owner until the owner explicitly transfers it back.** The active exception in [AGENTS.md](../AGENTS.md) supersedes all older review-only and split-implementation assignments. Codex stops implementation after preparing this handoff. No acknowledgement or additional permission is needed to start authorized development and routine fixes.

Own the complete increment: source interpretation, architecture, numerical implementation, backend, frontend, persistence, tests, documentation, integration and release evidence. Keep one implementation owner; do not start parallel implementation assistants by default. Review of unchanged Codex code remains independent evidence; checks on your own changes are implementation verification. Neither establishes engineering acceptance.

## Product target and workspace

Workspace: `/Users/Jackie/Documents/ASME software`.

Build a web application implementing **all problems and valid method domains within Part 9 Annexes 9A–9F of API 579-1 / ASME FFS-1:2021**, including required Part 9 procedures and dependencies. The current cylinder cases are incremental coverage, not the final scope. Preserve the FFSpro-inspired workflow, desktop development and eventual cloud production path. The broader architecture must support additional code parts/families later.

Read these in order:

1. [Pressure increment](PRESSURE_SOLUTION_INCREMENT.md): exact delivered behavior, source choices, limits and benchmarks.
2. [0.15.0 verification checklist](CLAUDE_REVIEW_0150_HANDOFF.md): pending source, browser and print checks; its old edit prohibition is superseded.
3. [Coverage inventory](COVERAGE_INVENTORY.md) and [implementation plan](IMPLEMENTATION_PLAN.md): full scope, completion criteria, delivery order and cloud requirements.
4. [Applicability register](APPLICABILITY_REGISTER.md), [manual-data guide](MANUAL_COEFFICIENTS.md), [study API](STUDY_API.md), [saved-study API](SAVED_STUDY_API.md) and [browser verification](BROWSER_VERIFICATION.md) as relevant to the work.

## Starting build and immutable evidence

| Item | State at transfer |
|---|---|
| Application / engine | 0.15.0 / 0.9.0 |
| Applicability register / study report template | 0.5.0 / 1.0.4 |
| Coverage inventory | 1.1.0; 1,652 identifiers, 722 equations, 101 named methods |
| SQLite / study / archive versions | 3 / 0.1.0 / 1.0.0 |
| Local checks actually passed | 234 Python, 56 JavaScript, nine frontend/API contracts, syntax |
| Browser status | 69 scenarios collected; **0.15.0 live run not yet executed** |
| Last completed full browser run | 0.14.0: 65/65, 65 empty browser-error logs |

Original implementation manifest: [pressure-0150.json](evidence/pressure-0150.json), freezing 123 files. Before this handoff, all 123 hashes and the source PDF matched. Source snapshots, patch, reference renders and local verification logs are in `.work/verification/pressure-0150/`. Nine original-mode numerical records match frozen engine 0.8.0 exactly; the current fixtures were generated in disposable storage, and historical engine-040 through engine-080 archives remain available.

This transfer changes documentation only. [claude-development-transfer.json](evidence/claude-development-transfer.json) records the new ownership documents and expected hash differences from the original 123-file manifest. Verify against that combined record on takeover. Do not overwrite either manifest or pretend the original hashes still match changed ownership documents. Freeze a new manifest after implementation changes.

The last closed browser record is the final 0.14.0 run, archived at `.work/verification/browser-0140-final-20261016T023616Z/` and indexed in [browser-0140-final-20261016.json](evidence/browser-0140-final-20261016.json). **At the final handoff check, live `test-results/results.json` and `.last-run.json` were absent while other outputs were present.** Codex did not launch or alter browser outputs during this transfer; a new run may already be underway, but process inspection was unavailable. Check the current runner/output state first and avoid launching a duplicate run. Do not interpret incomplete live output as a passing record. Preserve any newer completed outputs before a run replaces them.

The supplied `API 579-ASME-FFS-1_2021.pdf` has 1,478 pages and SHA-256 `1935bc585d0e1987a73e60b54d98e26b9c1a53c28dd43de99ff5ce16f8545a66`. The owner confirmed publication status is unknown; committee-use markings remain an open qualification issue. The page-labelled extraction is `.work/references/API 579-ASME-FFS-1_2021.txt`. Check equations/tables against rendered pages, especially signs, subscripts and domain conditions. Existing datasets and source files must retain their provenance.

## First: finish verification of 0.15.0

1. Verify the takeover hashes and inspect the full pressure/reference source chain using the existing checklist. The new explicit mode requires A0/A1, includes crack-face pressure once, forces Pb = p/2 and has a conservative project boundary t/Ri < 1. The original G0 approximation remains the default. Do not widen that boundary without the required paired reference method and evidence.
2. Check whether the normal browser run has already started or finished, as noted above. Use `bash scripts/verify-browser.sh` when a new run is needed and no run is active. Expected collection is 69 tests; record actual passes, failures, skips, flaky results, timestamps and every browser-error log. If execution is restricted or the launcher fails, report the issue; do not use a different route to bypass it. Browser collection does not count as execution.
3. Inspect all pages of the new `full-pressure-study-report.pdf` against its attached saved JSON. Check the other seven PDFs for numerical/layout regressions. Confirm the carried-over coefficient-corner heading placement and the 390px pressure controls. The old chart y-axis scrolling cosmetic item is still open.
4. Record findings against the frozen Codex build in `docs/CLAUDE_REVIEW_0150.md`, then implement warranted fixes yourself. Preserve the original run/evidence, rerun checks appropriate to the changes and record which source each result qualifies. Do not label your fixes independently reviewed.
5. Close only checks actually completed. Maintain unresolved source, engineering and applicability questions explicitly. Routine defects do not require Codex approval.

## Then: continue implementation toward complete A–F coverage

Use bounded, source-backed increments with a stable result at the end of each. The next planned work is **controlled Part 9 eligibility and characterization**, alongside continued rule/equation mapping:

- Reconcile 9.4.3.1 and its 9.2.2(e)(1) cross-reference using the supplied text and any verified corrections. Identify design/load basis, creep/dynamic/growth exclusions, flaw characterization, material qualification and discontinuity requirements. Separate explicit source rules from project restrictions and unresolved interpretation.
- Implement source-supported checks through request validation, applicability results, editor guidance, studies and saved reports. Unsupported inputs must remain blocked; missing evidence must remain visible. An unresolved mandatory rule must not become satisfied merely because a reviewer checkbox is selected.
- Preserve old archives, provenance and deterministic fingerprints. Add valid/rejected boundary examples, relevant US/SI checks, API/study/archive behavior and browser scenarios. Update code mappings and remaining work in the inventory generator, regenerate the dataset and update its integrity pin. Do not mark a child clause implemented solely because its parent is partial.
- If a source ambiguity prevents one rule, document the dependency and continue other supported work. Do not invent a requirement or silently drop that scope.

Next extend paired 9B/9C method families, including the heavy-wall 9C.14 / Table 9C.2 alternative, with the corresponding 9D/9F dependencies. Complete the remaining 9D profiles, separate 9E crack-opening-area methods, 9F material/growth methods and Part 9 assessment/growth/record procedures according to the full inventory. Do not expand SIF geometry without matching reference stress and applicability treatment.

Automatic Tables 9B.12/9B.13 and 9.3 are already implemented and independently checked for transcription/numerical behavior. Manual rows/ξ remain supported. Their interpolation choices still need engineering approval. Outside Demethanizer templates remain fixed in geometry and primary polynomial with zero crack-face pressure until the FEA coordinate evidence is resolved. Keep all outcomes at `disposition: not_evaluated` until the actual engineering acceptance requirements are met.

The cloud architecture is planned; public deployment, production identity and live infrastructure are not part of this transfer. Continue the authorized local product work without resetting the architecture or reinstalling dependencies unnecessarily.

## Development and verification safeguards

- Preserve the normal `data/workbench.sqlite` and existing engineering records. Its transfer hash is recorded in the evidence index. Always set disposable `FFS_DB_PATH` **before importing `backend.app`** for checks; imports can otherwise open the normal database.
- Use the existing installed Python/Node environment and scripts. The workspace was not a Git repository during this work; the frozen source snapshots and hashes are the revision evidence. Check current state rather than assuming a commit exists.
- Preserve previous review notes and artifacts. Make subsequent records additive. Never regenerate an old saved result to make it match a changed engine. Keep source PDFs out of served web assets and production bundles.
- Version the app, engine, register, report template and datasets according to the actual changes. An ownership/documentation update alone does not change numerical versions. New checks must exercise meaningful behavior, numerical/source evidence or compatibility.
- Use only permitted execution routes. Codex did not launch a live browser/server; the established desktop runner supplies live verification when available. Do not treat missing execution permission as a test pass.

Typical local checks, from the project root:

```bash
test_workspace="$(mktemp -d)"
FFS_DB_PATH="$test_workspace/bootstrap.sqlite" python3 -m unittest discover -s tests -v
npm run test:unit
npm run test:study-data-api
node --input-type=module --check < web/app.js
bash scripts/verify-browser.sh --list --reporter=list
```

The last command preserves prior browser reports and only collects tests. Actual browser execution uses `bash scripts/verify-browser.sh` after preserving previous artifacts. Use the applicable PDF skill/rendering workflow for visual print checks. Update test counts from actual output as the suite grows.

## Progress record and eventual handback

At each completed increment, record scope and version, source clauses/pages and hashes, implementation choices/limits, changed files or immutable manifest, actual checks, failures/unrun checks, archive compatibility and the next useful task. Keep the implementation plan and inventory current. The owner should be able to see which methods execute and which remain pending without reading chat history.

When the owner asks Codex to resume, finish or clearly identify in-flight edits, stop concurrent implementation and write `docs/CODEX_RETURN_HANDOFF.md` with the latest stable manifest, commands/results, source decisions, unresolved issues and next work. Update the active exception in AGENTS.md/CLAUDE.md at that time. Token availability alone is not an automatic ownership switch.
