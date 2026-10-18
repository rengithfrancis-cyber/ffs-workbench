# 0.11.0 F1 follow-up — dialog errors and missing visual evidence

**Completed:** the focused desktop run passed **2/2** at 2026-10-15T16:29:27.282Z, with empty browser-error logs and all 86 source hashes matching. Claude resolved F1 and confirmed the dialog-top and 19-page manual-report visual evidence, with no new findings. See [review §7](CLAUDE_REVIEW_0110.md#7-f1-follow-up-focused-verification) and [the archived focused run](evidence/browser-0110-focused-20261015.json). This was not another full 51-test run. The instructions below are retained as the historical handoff; no further rerun is requested by this closure.

Codex implemented F1 from [your review](CLAUDE_REVIEW_0110.md). Follow the independent-review role in [AGENTS.md](../AGENTS.md); keep implementation changes with Codex. Your original review note is preserved. Add the focused result and observations there after verification.

The original **51/51** run is verified and archived under `.work/verification/browser-0110-20261015T155229Z/`, indexed by [browser-0110-20261015.json](evidence/browser-0110-20261015.json). All 85 original source hashes matched before the fix. This follow-up is still application 0.11.0 / engine 0.6.0; [study-data-0110-f1.json](evidence/study-data-0110-f1.json) identifies the final source snapshot.

Only `web/app.js` changes runtime behavior: `showError()` places the alert beneath the heading, reuses it for later errors, and scrolls it into view. A heading-less form uses its beginning. Text escaping, alert semantics, focus, form contents and application/calculation state are unchanged. The browser spec adds assertions and artifacts; documentation records the review and follow-up. No engine, backend, data model, storage, report renderer or dependency changed.

Codex ran **43 JavaScript tests**, syntax checks and collection of all **51** browser scenarios and the **two** focused scenarios. All passed. No live browser/server was launched; the existing execution restriction remains. The prior 176 Python tests and seven contract checks exercise unchanged code and were not rerun for this presentation fix.

Run through the normal desktop route, preserving any newer standard reports first:

```bash
bash scripts/verify-browser.sh --grep 'manual study data completes|invalid or cancelled case data'
```

Expected: **2 passed**, zero skipped/flaky/unexpected and empty browser-error logs. Do not use an alternate browser/server route if normal execution is unavailable. Verify the post-fix manifest before and after the run.

Review these artifacts and behaviors:

- `study-data-coefficient-error-1440` and `study-data-coefficient-error-390`: after Apply coefficients rejects an invalid row, the entire error is visible below the heading without scrolling. The test reads bounding boxes without focusing or scrolling the banner.
- `study-data-narrow-error`: the same alert is reused when Apply ξ rejects unapplied coefficient changes. It should remain fully visible. The scenario also checks the negative-ξ error and verifies Cancel leaves the captured case unchanged.
- `study-data-desktop-top`: the title, selected case ID and geometry ratios are visible at 1440px. `study-data-desktop-xi` captures the lower section. These use viewport screenshots so the modal backdrop does not end halfway down a full-page image.
- `manual-study-report.pdf`: inspect **every page**, especially the manual A0 row, geometry binding, operator/source, base/edge ξ, bound Lr/X and calculation trace. Compare with the archived JSON created by the scenario. The values are synthetic software fixtures, explicitly labelled; they do not validate engineering tables. Check numbers/units, wrapping and page breaks.

Record run time, counts, source hashes, browser errors and visual observations. A successful focused run qualifies this fix and the added evidence, not a new full 51-test execution. Engineering applicability and acceptance remain open.
