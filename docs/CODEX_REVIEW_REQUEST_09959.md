# Independent review request — 0.99.59

> **Answered** by [CODEX_REVIEW_09959.md](CODEX_REVIEW_09959.md): hold for repair; R-85 (the notice's assurance ignores unsaved tool input and
> goes stale) and R-86 (Save-and-reload discards edits made during its save), to be repaired in 0.99.61 after plan P3 (0.99.60).

Requested 1 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the stale-page notice that answers the first gap of
[your UI coverage audit](CODEX_UI_COVERAGE_20261101.md) and report new findings as R-85 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.59 | `c28a71b` | every reply names the server's version; the page knows its own; a differing reply raises a non-blocking notice with a reload that keeps the work; page and scripts served no-cache (EDR-H96) | [STALE_FRONTEND_09959_INCREMENT.md](STALE_FRONTEND_09959_INCREMENT.md) | `docs/evidence/review-repair-09959.json` |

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
clean archive of the final commit (`c28a71b`: 1,230 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,230 OK on SQLite (8 skipped) and on a disposable PostgreSQL (8 skipped), JavaScript 69, contracts
passed, browser 258/258 at the first run (`.work/verification/ver125/`, untracked). No AWS resource, model, tag or release was created
or changed.
