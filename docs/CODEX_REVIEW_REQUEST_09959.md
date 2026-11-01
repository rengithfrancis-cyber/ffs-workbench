# Independent review request — 0.99.59

Requested 1 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the stale-page notice that answers the first gap of
[your UI coverage audit](CODEX_UI_COVERAGE_20261101.md) and report new findings as R-85 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.59 | _recorded after the commit_ | every reply names the server's version; the page knows its own; a differing reply raises a non-blocking notice with a reload that keeps the work; page and scripts served no-cache (EDR-H96) | [STALE_FRONTEND_09959_INCREMENT.md](STALE_FRONTEND_09959_INCREMENT.md) | `docs/evidence/review-repair-09959.json` |

Points that most need an independent eye:

1. **Detection coverage.** The header is read in the API wrapper and on `visibilitychange`. Is there a request path that bypasses the
   wrapper (downloads, report links, PDFs) where a stale page would keep working unnoticed for long, and does that matter?
2. **The reload's promise.** "Save the draft and reload" saves a revision and reloads; "Reload now" relies on `savePending` for a new
   assessment. Is there an unsaved state neither covers (a study being edited, a tool form, comment or review drafts) that the notice
   should name?
3. **Cache policy.** `no-cache` on everything outside `/api/` with Starlette's ETag. Is a `304` round-trip per script on every load
   acceptable for the PE evaluation, and is any static asset missing from the revalidation?
4. **The real-world check.** Deploying 0.99.59 under an open 0.99.56 tab cannot show the notice (0.99.56 has no detection); the first
   observable case is the deployment after 0.99.59. Is there a better pre-deployment check than the browser test's injected header?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit. Author's verification is recorded in the increment note and the frozen manifest. No AWS resource,
model, tag or release was created or changed.
