# Independent Codex review: application 0.96.1–0.97.1

19 October 2026. Reviewed immutable range `fb02b2c..32193d9` requested in `CODEX_REVIEW_REQUEST_0961_0971.md`. Claude remains the implementation owner; this note contains review findings for Claude to assess and fix. The current checkout was `6e47c06`; Codex did not edit implementation files, tests, or frozen manifests. `docs/PE_EVALUATION_LAUNCH_PLAN.md` was already modified by another workstream and was not touched.

## Findings

### R-01 — Medium — A networked SQLite launch can run anonymously open (confirmed)

**Location:** `backend/access.py:35–45`, `backend/app.py:120–130`; see `backend/app.py:79–90` for allowed hosts.

**Observed:** With SQLite, `FFS_MODE=local-development` (also the default), and `FFS_ALLOWED_HOSTS=demo.example.com`, a disposable ASGI app reported `access=local`, accepted anonymous `POST /api/projects` with **201**, and returned that project's name from anonymous `GET /api/projects` with **200**. The access decision does not inspect the listener address. The usual development script binds loopback, and the production image and present AWS deployment select accounts mode; those paths are protected. A separately launched SQLite server on a network interface can nevertheless be open because the environment value was omitted or left at its default.

**Expected/fix:** A networked or externally allowed host must require accounts even with SQLite. Make local mode an explicit, enforced loopback-only choice, or default to accounts and refuse an open network bind. Add a startup and anonymous read/write regression test for this configuration. This is a blocker before offering arbitrary firm-managed deployments; the current AWS PE preview is in accounts mode behind Cognito.

### R-02 — Medium — The application sign-in has no attempt limit (confirmed)

**Location:** `backend/app.py:220–230`, `backend/identity.py:26–40`; the shipped Compose proxy has no limiter in `deploy/Caddyfile`.

**Observed:** Eight wrong-password attempts against a disposable accounts-mode app each returned **401**, with no backoff or lockout. The route performs a scrypt check and audit write on each attempt. Responses for an unknown user and a wrong password match, including the hash-work path. The current AWS outer Cognito gate requires an authenticated, MFA-enrolled visitor first, but a PE who passes that gate can still attempt Workbench account passwords; a standalone Compose deployment has no such outer gate.

**Expected/fix:** Bound attempts per account and originating client, with temporary backoff and uniform replies for known/unknown users. Test the limit and recovery while preserving audit events. Decide the policy for a pilot and before commercial deployment; this review did not run a load test or attack the hosted service.

### R-03 — Low — The AWS bootstrap example exposes the first password in a task override (confirmed documentation risk)

**Location:** `docs/DEPLOYMENT.md:88–94`, `scripts/create_admin.py:22–25`.

**Observed:** The documented `aws ecs run-task --overrides` command includes a literal `FFS_ADMIN_PASSWORD` value. The script reads that environment variable. AWS advises against plaintext credential environment values and supports Secrets Manager references for ECS tasks. The command can also be retained in a shell's history. The guide asks for an immediate password change, which narrows the useful lifetime but does not remove the exposure. This review did not establish whether the current PE preview used that documented command.

**Expected/fix:** Revise the one-off task procedure to inject a short-lived secret reference, grant only the execution role access to it, and rotate the bootstrap password after first sign-in. Do not put a password in a CLI argument or the committed example. [AWS guidance on ECS secrets](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/specifying-sensitive-data.html).

### R-04 — Low — A failed session check does not stop browser bootstrap (confirmed)

**Location:** `web/app.js:3388–3405`.

**Observed:** `signInGate()` catches a failed `/api/auth/session` request and returns `false`; bootstrap then requests `/api/catalog` and potentially further workspace endpoints. This contradicts the stated browser behavior that only the session endpoint is requested until access is known. The server's accounts-mode middleware still rejects an anonymous caller, so this is not a demonstrated data leak. The browser test covers the successful anonymous response but not a failed session request.

**Expected/fix:** Treat a session-check failure as a stopped bootstrap with a clear retry state. Add a browser test that makes `/api/auth/session` fail and asserts no other workspace request is made.

### R-05 — Low — The 0.97.1 manifest's local PostgreSQL result has no retained log (evidence gap)

**Location:** `docs/evidence/deploychecks-0971.json`, `checks.python_postgres_local`; `.work/verification/deploychecks-0971/`.

**Observed:** The frozen manifest states **737 run, 731 passed, 6 skipped** for a local PostgreSQL suite, but its verification folder retains no PostgreSQL log or pointer to one. The frozen SQLite, JavaScript, browser, inventory and source-hash entries all match their retained evidence. The separate GitHub PostgreSQL job passed, but it does not substantiate the *local* counts in this manifest.

**Expected/fix:** Preserve the original manifest. Add a separately identified local PostgreSQL log or an immutable addendum pointing to it; if the log no longer exists, mark that particular local count as uncorroborated in the next evidence record. Do not retroactively rewrite the frozen manifest.

## Checks with no actionable defect found

- **E-01 bypass and route matrix:** Against a disposable accounts-mode ASGI app with a synthetic record, `/api//projects`, `/API/projects`, trailing slash, encoded slash and dot segments, `/api/./projects`, `/x/../api/projects`, `HEAD`, `OPTIONS`, forged cookie and expired cookie returned 401, 404 or 405 without the record. The generated matrix lists API routes; static shell files are public and contain no records, OpenAPI pages are disabled, and the middleware intercepts `/api` before routing, including 404 and validation paths. `tests/test_access.py`: **11 passed**. A real uvicorn socket probe was attempted but the sandbox denied binding a listening socket, so URL normalization at that transport layer remains unrun here.
- **First administrator:** `Store.create_first_user` checks emptiness under `BEGIN IMMEDIATE`; `backend/db.py` maps that to a transaction-scoped PostgreSQL advisory lock. The eight-way race test passes in SQLite, and `scripts/run_tests_postgres.py` runs that same suite against PostgreSQL schemas; GitHub's PostgreSQL job on `32193d9` passed. The public first-account route is refused in accounts mode and the bundled CLI/image check passed in CI. No independent PostgreSQL race was run on this Mac.
- **Sessions:** Unknown user and wrong password have the same reply and scrypt verification path. Disabled users' sessions are revoked by the store and refused by the middleware; forged and expired cookies were refused in disposable checks. The browser sign-in gate's successful path makes only `/api/auth/session` before sign-in. The failure path is R-04.
- **E-03 report text:** `backend/reports.py` matches the frozen 0.95.0 file except for the qualification import/version and final block. No `displayClean`, display-rule file/module or `ReportHTML` remains. `tests/test_report_integrity.py` passed its three HTML/source tests, including verbatim recorded terms in engineering, saved-run, study, tool-run, project and re-run reports. Its local PDF test returned 503 because this sandbox could not launch the PDF browser; the 0.97.1 GitHub image/browser checks and separate authenticated hosted PDF check passed. The new qualification block accurately states the registry's unverified source/errata/procedure statuses, incomplete method qualification, unevaluated disposition and non-issued rendition. It still needs PE review for outside recipients: the report cites EDR entries without carrying that register or a stable recipient-accessible link.
- **Saved data during 0.96.0:** The old `web/app.js` applied `displayClean()` to assembled form HTML before setting `innerHTML`, including basis fields; editing and saving one of those fields could persist the transformed text. This historical risk is real, but the current files alone cannot prove whether a particular word was lost. I opened **copies only** of `data/workbench.sqlite` and `data/demo-workspace.sqlite` in SQLite read-only mode. Both passed integrity checks; the owner file had two assessments, the demo file 24, and no searched malformed probe marker was found. The owner assessments date from the 0.96.0 period; the current demo database was reseeded later, so it cannot establish its earlier contents. Compare important original user-entered basis notes with their source documents before relying on those two owner records.
- **Test edits:** The 0.96.1 expectation changes restore the 0.95.0 verbatim-report behavior; the report-specific test checks the source hash across all report kinds. `figures-report.spec.cjs` now checks two contents links, including the qualification section. `test_deployment` provisions an administrator before sign-in; the CLI has separate access and image checks. `test_postgres` keeps the byte-comparison test in local mode and separately asserts deployed anonymous refusal. The browser bootstrap marker was updated to the new gate. I found no material weakening of these checks.
- **Manifest comparison:** For `integrity-0961`, `access-0970` and `deploychecks-0971`, all **1,785** copied source hashes, Python run/pass/skip counts, JavaScript pass counts, browser expected/empty-error counts and inventory status counts matched their respective snapshots and logs. `R-05` is the exception for a supplementary local PostgreSQL claim with no retained log.

**Run limitations:** The focused `test_deployment.py` suite passed **7/7**. Real uvicorn socket binding and local Chromium PDF rendering were blocked in this sandbox. No live AWS service was probed or modified during this review. The [Codex Security diff report](/Users/Jackie/.codex/state/plugins/codex-security/scans/ASME-software/32193d9fb720ff0447d992b6ebbddbd128b9870b_20261019T011536Z_4sudi76f/report.md) records the three security findings R-01–R-03 against the same immutable range.
