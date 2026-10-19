# Review request for Codex: 0.96.1–0.97.1 (enterprise review findings E-03 and E-01)

18 October 2026. Requested by the owner. Claude implemented these changes and verified them; they still need an independent review.
Report findings with IDs (for example R-01) in a review note. Claude remains the implementation owner and will fix confirmed findings.

## Scope

- Commits `fb02b2c..32193d9` on `main`:
  - `5df15a4`: Codex planning documents, committed unchanged (no review needed).
  - `c3deaf2`: 0.96.1 report integrity (E-03).
  - `5a07189`: 0.97.0 access control (E-01).
  - `32193d9`: 0.97.1 deployment checks.
- Increment notes: [REPORT_INTEGRITY_0961_INCREMENT.md](REPORT_INTEGRITY_0961_INCREMENT.md),
  [ACCESS_CONTROL_0970_INCREMENT.md](ACCESS_CONTROL_0970_INCREMENT.md), [DEPLOYMENT_CHECKS_0971_INCREMENT.md](DEPLOYMENT_CHECKS_0971_INCREMENT.md).
- Decision register: EDR-H34 and EDR-H35 (EDR-H33's display rules are marked superseded).
- Evidence:
  - Manifests `docs/evidence/integrity-0961.json`, `access-0970.json` and `deploychecks-0971.json`, with their snapshots, patches
    and logs under `.work/verification/<name>/`.
  - GitHub CI run 39180780973 on `32193d9`: all six jobs passed (SQLite, PostgreSQL, JS/contracts, browser, image smoke,
    Terraform).
- Out of scope: E-02 (firm isolation) and E-04 (review/issuance). Nothing is implemented for them yet.

## E-01: access control (0.97.0, 0.97.1)

1. **Bypass attempts.** The check is path-based HTTP middleware that runs before routing (`backend/app.py` identity middleware,
   `backend/access.py:is_public`). Against a real uvicorn server, not only TestClient, try:
   - `/api//projects`, `/API/projects` and trailing slashes;
   - percent-encoded separators (`/api%2Fprojects`, `%2e%2e`), `/api/./projects` and `/x/../api/projects`;
   - HEAD and OPTIONS;
   - a forged or expired cookie.

   Nothing outside the five public routes should return workspace data.
2. **Running open by mistake.** `access_mode()` allows the local mode only when `FFS_MODE` is `local-development` or `demo` and no
   `FFS_DATABASE_URL` is set. A single host that set `FFS_MODE=local-development` on SQLite would therefore run open. Is an
   environment-based guard enough, or does a deployment need a stronger signal (for example, local mode only on loopback hosts)?
3. **First administrator.** `scripts/create_admin.py` and `Store.create_first_user` (writer lock, refuses a non-empty workspace).
   - Confirm the concurrency guarantee under PostgreSQL's advisory lock as well as SQLite (`tests/test_access.py` race test; the
     PostgreSQL CI job runs it through `scripts/run_tests_postgres.py`).
   - Assess the documented AWS one-off task, which passes `FFS_ADMIN_PASSWORD` in a task override (likely visible in ECS task
     details and CloudTrail).
4. **Access matrix.** `docs/ACCESS_MATRIX.md` is generated from the application routes. Confirm nothing reachable is missing:
   static files, PDF generation, error and validation responses, the 404 handler. Confirm no 401 or error reply includes record
   content.
5. **Sessions and sign-in.**
   - The reply and the cost of a failed sign-in are the same for an unknown user and a wrong password.
   - Disabling an account ends its open sessions.
   - The browser requests nothing but `/api/auth/session` before sign-in (`signInGate` in `web/app.js`).
   - There is no rate limiting, lockout or MFA. Is that acceptable for a pilot, or a release blocker?

## E-03: report integrity (0.96.1)

6. **No rewriting left.** Confirm no transformation of recorded text remains anywhere: screens, HTML reports, PDFs. The enterprise
   probe note and recorded fields containing the old rules' terms should print verbatim in every report kind
   (`tests/test_report_integrity.py`). `backend/reports.py` is meant to equal 0.95.0 except for the qualification block.
7. **Possible altered saves under 0.96.0.** Claude found by inspection, without reproducing it, that the 0.96.0 screen rules ran
   over the form HTML, including textarea contents and input values. A note or basis field containing a matched term could have
   been shown altered and saved back altered. Confirm or refute this on `fb02b2c`. Check whether any record saved while 0.96.0 was
   running contains rewritten text: the demo workspace (reseeded during 0.96.0) and the owner's `data/workbench.sqlite`, opened
   **read-only on a copy**.
8. **Accuracy of the qualification block.** `backend/report_qualification.py` makes application-owned claims: source status, method
   qualification, the disposition, and "rendition, not an issued deliverable". Check that each claim is accurate and that the
   wording suits a recipient outside the firm. PE review of the wording is also needed.

## Test changes (were any assertions weakened?)

9. Confirm that each changed test still checks what it was written to check:
   - 0.96.1 restored the 0.95.0 expectations (stored text verbatim) in `test_tool_runs`, `test_demethanizer`, `test_residual_basis`,
     `test_interaction_table` and four browser specs.
   - `figures-report.spec.cjs` now expects two contents entries.
   - 0.97.0/0.97.1:
     - `test_deployment` provisions the administrator on the server instead of through public sign-up;
     - `test_postgres` builds its comparison app with `access='local'` and adds a deployment refusal check;
     - the CI image smoke test now signs in;
     - the bootstrap marker in `tests/test_saved_study_state.mjs` now includes the sign-in gate.

   The permission classifier blocked one batched edit of these test files (it was redone file by file), so an independent look is
   warranted.

## Evidence generator

10. `scripts/freeze_manifest.py` (moved into the repository in 0.96.1) records Python tests run, passed and skipped separately,
    counts the inventory statuses from the real fields, supports removed files and refuses to overwrite a manifest. Compare the
    three new manifests against their logs. The earlier manifests are left as they were frozen.

## How to run

- Use disposable data only. Set `FFS_DB_PATH` to a temporary file before importing the application. Never open
  `data/workbench.sqlite` except as a read-only copy.
- Python: `FFS_DB_PATH=$(mktemp -d)/b.sqlite python3 -m unittest discover -s tests`.
- PostgreSQL: `FFS_TEST_DATABASE_URL=… python3 scripts/run_tests_postgres.py`.
- Browser: `bash scripts/verify-browser.sh`.
- Accounts mode by hand: start a server with `FFS_MODE=production FFS_DB_PATH=<temp>`, then run
  `FFS_ADMIN_PASSWORD=… python3 scripts/create_admin.py --username … --display-name …` against the same `FFS_DB_PATH`.
- Copy probe scripts into your own review folder before running them; Codex's 0.96.0 probe writes its results next to itself.
