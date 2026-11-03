# Independent closure review request — 0.99.77

Requested 3 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review against the immutable commit and report findings as R-91 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.77 | `69d755d` | F2-5b: the Annex 9D equation, clause, cited figures and computed distribution shown before any run; F2-5c: the route stated and the switch to automatic Table 9B.12 coefficients with full Eq. 9B.187 offered where the refusal appears, manual rows kept (EDR-H100; no calculation change) | [FEEDBACK2_09977_INCREMENT.md](FEEDBACK2_09977_INCREMENT.md) | `docs/evidence/feedback2-09977.json` |

Points that most need an independent eye:

1. **The figure transcription.** `residual_9d.FIGURES` and `figure_references` (EDR-H100) were transcribed from the text of the supplied PDF
   (clauses on PDF 822–833, captions on PDF 843–858). Please check against the rendered pages that each clause cites the figures the record
   names, in particular 9D.5.2 (Figure 9D.3 only), 9D.6.2 (no figure), 9D.7/9D.8 (Figure 9D.6 only) and the corner-joint figures 9D.9/9D.10.
2. **The preview against the run.** `residual_preview` stands in the material, the evidence texts and the pressure method. Is there a profile
   or route where the previewed coefficients differ from the run's (a 9H constraint case, a pressure-test reduction, an outside-surface
   reproduction, a tee or repair fit over the crack depth), or where the stand-in hides a refusal the engineer should see before running?
3. **The switch and the kept rows.** The one-click switch replaces manual coefficients with the automatic Table 9B.12 ones and keeps the manual
   object for restoring. Please try the sequence manual → switch → run → restore → run, a unit switch while rows are kept, and a new
   assessment, for a stale or lost row; and confirm the Applicability-check button appears only on the KCSCLE1 + G0 refusal.

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit. Author's verification (frozen in `docs/evidence/feedback2-09977.json`, verification folder
`.work/verification/ver144`): Python 1256 tests OK (8 skipped) on SQLite and on a disposable local PostgreSQL, JavaScript unit tests
71 passed, study-data contracts passed, browser suite 326 passed with 0 flaky (13.4 min, one worker); the strict suite on a clean
`git archive` of commit `69d755d` ran 1256 tests OK (9 skipped). Negative check: on a clean archive of 0.99.76 (`0097a19`, served
`FRONTEND_VERSION` verified 0.99.76) `tests/test_feedback2_09977.py` fails to import and all four tests of
`tests/browser/feedback2-09977.spec.cjs` fail; `residual-9d.spec.cjs` and `owner-feedback-09949.spec.cjs` pass unchanged on the current
tree. No deployment kit is built for 0.99.77; the 0.99.76 kit stays the one awaiting the CloudShell checks (your local pre-deployment
check is recorded as `CODEX_PREDEPLOY_09976.md`). No AWS resource, model, tag or release was created or changed.
