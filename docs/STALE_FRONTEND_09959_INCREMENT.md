# 0.99.59 — A page left open across a deployment

[Codex's UI coverage audit of 1 November 2026](CODEX_UI_COVERAGE_20261101.md) found no defect and proposed six coverage gaps; the owner
chose the first for this increment: a browser tab left open across a deployment keeps the old page while the server is new (the owner once
saw the old interface after a deployment until a refresh), the fixtures always start a fresh page, and version text alone must not imply
the loaded page is current. This is the author's own implementation verification, not independent review
([CODEX_REVIEW_REQUEST_09959.md](CODEX_REVIEW_REQUEST_09959.md)). Engine 0.68.1 unchanged; inventory 2.0.55 (versions only). The
decision is recorded as **EDR-H96** (a project decision, no engineering content).

## What changed

- **The server names its version on every reply** (`X-FFS-Version`, set in the security-headers middleware, so refused replies carry it
  too), and **the page and its scripts are served `Cache-Control: no-cache`**: the browser revalidates them on every load (Starlette's
  ETag answers 304 when unchanged), so a plain reload is enough to update. API replies keep their own cache policy.
- **The page knows its own version** (`FRONTEND_VERSION` in `web/app.js`); `tests/test_frontend_version.py` holds it equal to
  `APP_VERSION`, so the release bump cannot leave it behind. The status strip shows the page's version with a tooltip, and the About
  dialog shows "Application (server)" and "This page (loaded)" as two rows.
- **Detection.** The API wrapper reads the header on every reply; a tab coming back to the foreground asks `/api/health`. The first value
  that differs from the page's raises a non-blocking notice at the top of the workspace: "The workbench was updated to X while this page
  was open. This page is still running Y; reload it to use the new version", with the strip flagged "update available". No automatic
  reload.
- **The reload keeps the work.** The notice says what is open: an unsaved new assessment is already kept in this browser (`savePending`)
  and is offered again after the reload; a saved draft with unsaved edits gets a second button, "Save the draft and reload", which saves
  a revision first so the browser's leave-page prompt does not fire; otherwise "Nothing unsaved is open". "Later" hides the notice.

## Tests

- `tests/test_frontend_version.py` (3): page version equals the application version; every reply (page, scripts, health, ready, an
  unknown route) names the version and the page and scripts are `no-cache` while API replies keep theirs; a 401 in accounts mode names it.
- `tests/browser/stale-frontend-09959.spec.cjs` (3): an open tab with an unsaved new assessment learns of a newer server when it comes
  back to the foreground, the strip never claims the server's version, Reload now brings the assessment back with its typed value; a
  draft with unsaved edits is saved as revision 2 before the reload; with no newer server there is no notice and the headers are as
  stated. All three fail on a clean archive of 0.99.58 (the first two with no notice, the third on the cache header).

## Not done here

The audit's other gaps stay open: interrupted saves and uncertain outcomes, session expiry while editing, two tabs on one record,
Safari and Firefox, keyboard and accessibility journeys. The real-world check of this increment is its own deployment: a 0.99.56 tab left
open should show the notice on its next request.

## Versions

Application 0.99.59; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.55 (statuses unchanged). No schema change (14).
