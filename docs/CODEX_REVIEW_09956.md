# Independent closure review — FFS Workbench 0.99.56

Reviewed 28 October 2026 against application `1fb51cf4d919d63d85ca00330c195e7452db8c63`; review request `c562678967c22dc6c5f694d36be38a85518adbff`. Previous review/evidence commit: `c84837ae3526abde73d55e8666e28a8b0418c3b7`.

**R-84 is repaired and can close. No new actionable finding was identified in the reviewed change, independent fault-injection checks or regression results.** The original full browser suite passed 255/255 on its first run.

0.99.56 is cleared from this software review for a fresh PE-evaluation deployment preflight. The unchanged, previously checked 0.99.55 kit remains valid for that same purpose. Use the runbook and matching application/operators files for the chosen release. EDR-H91, H92, H94 and H95 remain PE items; nothing was deployed.

The review used an isolated archive and disposable databases. Claude remains implementation owner. No shared application implementation, owner document, production database or AWS resource was changed. Review artifacts are uncommitted.

## R-84 closure

The repair bounds the Next click at ten seconds and returns control to the existing loop. It retains the twelve-pass guard, the sample-result assertion, the draft-persistence assertion and the ordinary four-minute batch timeout. The failure previously observed was a stale branch decision: Run had become available after the test counted zero Run controls, and the unbounded Next click waited for a control that no longer existed.

I used deterministic fault injection to test that **stale observation**, without changing the app. In an isolated copy of the walker, when sample 39 reached Run, its actual Run count of one was treated as zero once. This forces the same inappropriate Next branch as the historical race. It does not reproduce the natural DOM-detachment timing itself, and is not claimed to do so.

- **Old walker control:** the unbounded Next click stalled until the probe's 40-second budget expired. This control uses the old test line against the same 0.99.56 runtime to isolate the test repair.
- **Repaired walker:** the missing Next click timed out once, the next loop pass found Run, and the original result and persistence assertions passed.
- **Persistent-blockage control:** every progression attempt was deliberately rejected and Run was hidden from the test's branch decision. The new catch swallowed those injected click errors, but the loop exhausted twelve passes and the original sample-verdict assertion **failed**. It did not report success merely because click errors were caught.

The two negative controls are **expected diagnostic failures**, not release regressions. Their copied probe batch timeout is 40 seconds to bound the experiments; the shared test and the original full-suite run retain 240 seconds. No fixed sleeps were added. The probe source and logs preserve the exact modifications.

## Answers to the review questions

**Twelve-pass guard:** adequate for the current sample set. An instrumented walk completed all 55 samples and retained the original verdict and draft-status assertions. Fifty-four samples used five loop passes. Sample 39, with the forced stale observation, used six passes and recorded one caught click timeout. All ten batches passed. This leaves six unused passes even in the injected case; it does not promise success under arbitrary repeated UI churn. Exhausting the guard remains a failure through the final assertions.

**Can the swallowed error hide a real navigation defect?** It can intentionally absorb a transient click failure when the page has already progressed, but the tested permanent blockage still fails. The visible-action check and busy-state assertions also remain. The catch is broad, so a failure may now be diagnosed at the final assertion rather than at the first click; preserving a caught-error diagnostic could be a future convenience, but is not required to close R-84. There is no evidence here that the repair allows an unfinished or unsaved sample to pass.

**Kit note:** the functional-runtime claim is correct. The application archives have identical frontend and calculation logic. Their three changed backend files contain only the application version, inventory version fields, and matching inventory hash. The source repository also updates those values in the inventory-generation script, and changes the sample test; that generator and test are not changed runtime payload files in these two application archives. The full archive difference additionally includes README changes and added review evidence/manifest, detailed below. It is more precise to describe runtime metadata changes than to say the entire archive differs by one string.

## Independent verification

| Check | Result |
|---|---|
| Immutable manifest | All 1,419 recorded hashes match |
| Python / SQLite | 1,227 run, passed; 8 skipped |
| Python / disposable PostgreSQL | 1,227 run, passed; 10 skipped |
| JavaScript | 69 passed |
| Frontend API contracts | Passed |
| Original full browser suite | 255/255 passed on the first run; 11.3 minutes, no Playwright retries or flaky results |
| Instrumented sample walk | 10/10 batches, all 55 samples passed, including one forced stale Run observation |
| Negative controls | Old walker stalls; permanently blocked repaired walker fails its verdict assertion, both as expected |
| Original starter calculations | 55/55 calculate |
| Material/route sweep | 440 cases: 431 resolved with matching previews, 6 expected missing supplied-toughness refusals, 3 expected bolt/nozzle Master Curve refusals |
| Master Curve API sweep | 52 accepted and 3 expected refusals; no unexpected results, request-check 500s, hidden-c changes or neutral-value changes |
| Public-tool yield guards | 28 expected-status checks passed |
| Embedded-ring bound | 56 checks passed |

The original full suite was collected before adding the three probe files to the isolated archive. Its result is separate from the instrumented walk and expected-failure controls. Earlier R-79–R-83 software closures are not reopened by this test-only change. This is a scoped software review, not proof of absence of all defects or engineering acceptance. EDR-H91, H92, H94 and H95 remain PE items.

## Deployment artifact comparison

| Artifact | Regular files | SHA-256 |
|---|---:|---|
| 0.99.55 application | 969 | `a21ff200a0e5a842653649d36de98ab6ce46066ed9075ff0aa45047fb480ae16` |
| 0.99.55 operators | 6 | `1ff93ec49182437f6498424f1695d74aa1c8b6fdc90d047707a26dcf4971dd39` |
| 0.99.56 application | 1,025 | `38b62b087703452e62eca3c5ee09615fbbb65e7b22aa0ba7cec0b98e39b145ed` |
| 0.99.56 operators | 6 | `876d6eb68c1c3a98c9e2d0edf5c56679b7abbf3d37f11feee6e18f2832b616a4` |

The retained 0.99.55 hashes are unchanged. For each application kit, all 148 matched runtime files agree byte-for-byte with its respective application commit.

Comparing the application archives directly: **56 added files, no removed files, four changed existing files**. The additions are 55 files under `docs/evidence/codex-review-09955-20261028/` plus `docs/evidence/review-repair-09956.json`. The four changed files are `README.md`, `backend/app.py`, `backend/ffs/coverage.py`, and `backend/ffs/data/coverage_2021.json`. The three backend changes are precisely the metadata/hash changes described above. Thus the 1,025-file count and the retained-kit statement are correct.

No filenames matched the checked database, PDF, private-key or credential patterns. This is filename screening, not a comprehensive secret-content audit. AWS preflight, image publication, migration and the claimed upgrade rehearsal were not independently rerun. Nothing was deployed.

Evidence is under [docs/evidence/codex-review-09956-20261028](evidence/codex-review-09956-20261028/). Source and probes ran in `.work/codex-review-09956/`; shared implementation and tests remain unchanged.
