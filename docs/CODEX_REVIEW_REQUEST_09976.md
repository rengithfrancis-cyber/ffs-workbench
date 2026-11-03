# Independent closure review request — 0.99.76

Requested 2 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the repair of R-90 from [your review of 0.99.75](CODEX_REVIEW_09975.md) against the
immutable commit and report new findings as R-91 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.76 | `5a605be` | R-90: the profile builder's clean baseline (the update notice's reference) converts with the builder through the unit switch, so an edited builder stays listed, an untouched one stays clean, and Apply or Close still clears the item | [REVIEW_REPAIR_09976_INCREMENT.md](REVIEW_REPAIR_09976_INCREMENT.md) | `docs/evidence/review-repair-09976.json` |

Your notice assertion is repeated in `tests/browser/repair-09976.spec.cjs` with the untouched-builder and Apply/Close controls you asked
for. Your reload-loss reproduction is not repeated as a test: the loss itself is the builder's documented fate, and the repair restores the
warning before it.

Points that most need an independent eye:

1. **The converted baseline.** The baseline is rebuilt from the recorded snapshot of the six owner fields and converted by the same call as
   the builder. Is there a sequence (a method or x-basis change after the baseline, a points text with comment lines, a switch during a
   pending edit before `settleEdits`) where the converted baseline and the converted builder disagree although nothing was edited, or agree
   although something was?
2. **Other owners replaced by the unit switch.** The switch replaces the FAD, library, load-case, tearing, LBB and primary-profile blocks as
   well; none of them is a `STAGED` owner keyed by object identity, and the toughness helper is not converted by this call. Please confirm
   that no other notice item is forgotten or newly raised by a switch.
3. **The held-response guard.** The baseline carry does not touch `result`; a fit response from the old units still cannot restore Apply.
   Please re-run your delayed-response case on 0.99.76.

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit. Author's verification (frozen in `docs/evidence/review-repair-09976.json`, verification folder
`.work/verification/ver143`): Python 1245 tests OK (8 skipped) on SQLite and on a disposable local PostgreSQL, JavaScript unit tests
71 passed, study-data contracts passed, browser suite 322 passed with 0 flaky (13.1 min, one worker); the strict suite on a clean
`git archive` of commit `5a605be` ran 1245 tests OK (9 skipped). Negative check: on a clean archive of 0.99.75 (`eb2118b`, served
`FRONTEND_VERSION` verified 0.99.75) the first, third and fourth tests of `tests/browser/repair-09976.spec.cjs` fail and the
untouched-builder control passes; the 27 neighbouring tests (the R-85 repairs, repair-09975, the unit-switch and the 0.99.74 specs)
pass on the current tree. No deployment kit is built for 0.99.76 while the 0.99.68 kit is in your pre-deploy checks. No AWS resource,
model, tag or release was created or changed.

> **Answered** by [CODEX_REVIEW_09976.md](CODEX_REVIEW_09976.md): R-90 closed, R-89 remains closed, no new actionable finding; the software hold is
> removed for 0.99.76. Deployment-kit checks and PE acceptance remain separate.
