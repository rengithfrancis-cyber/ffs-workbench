# Access control: sign-in for every customer-data route — application 0.97.0

Application **0.97.0**, engine 0.44.0 (unchanged), schema 10 (unchanged), coverage inventory 1.75.0 (version only), access control
**1.0.0**.

Addresses enterprise review finding **E-01** ([CODEX_ENTERPRISE_REVIEW_0960.md](CODEX_ENTERPRISE_REVIEW_0960.md)), task 1 of
[ENTERPRISE_START.md](ENTERPRISE_START.md). This is implementation verification by the implementing author; independent review is
requested from Codex. **E-02 is not addressed:** firm isolation and project membership remain open, and a login screen does not
provide them.

## What was wrong (through 0.96.1)

The identity middleware protected only changes (`is_mutation`). Once accounts existed, reading stayed deliberately open. The
review's anonymous client received HTTP 200 for the project list, user list, audit log, a complete saved assessment and its
engineering report. The first account of an empty workspace could be created by anyone who reached it first.

## What changed

### Access modes (backend/access.py, EDR-H35)

| Mode | Where | Behaviour |
|---|---|---|
| `accounts` | Every deployment. Forced when `FFS_MODE` is anything but `local-development`/`demo`, or when `FFS_DATABASE_URL` is set. The production image sets `FFS_MODE=production`. | Every API route needs a signed-in, enabled account except five public routes (health, readiness, session, sign-in, sign-out). The anonymous reply is `401 {"detail": "Sign in required."}` with `Cache-Control: no-store` and no workspace content. `/docs`, `/redoc` and `/openapi.json` are off. The static application shell stays public (it holds no records). |
| `local` | The single-user workbench on one machine (`FFS_MODE` unset or `local-development`/`demo`, no hosted database). | Unchanged from 0.84.0: open with no account; once accounts exist, changes need a signed-in user and reading stays open. Not for confidential data. |

A deployment that asks for `FFS_ACCESS=local` **refuses to start**. An unknown `FFS_ACCESS` value also refuses to start. Production
therefore cannot select the open mode by accident: leaving the variable out gives `accounts`.

The rule sits in the HTTP middleware before routing, so it covers every method (including HEAD) and every representation: JSON,
HTML reports, PDFs, exports, comparisons, re-runs, calculations, accounts and audit. [ACCESS_MATRIX.md](ACCESS_MATRIX.md) lists all
109 method/route pairs with their rule. It is generated from the application's routes by `scripts/build_access_matrix.py`, and a
test fails when it is out of date.

### First administrator

- In the accounts mode there is **no public first-account registration**. `POST /api/users` from an anonymous client gets 401, and
  with no session even the endpoint refuses (403 naming the command).
- `scripts/create_admin.py` creates the first approver on the server: Docker Compose `exec`, or an AWS one-off ECS task. The password
  is prompted twice, or read from `FFS_ADMIN_PASSWORD` for a non-interactive task, and must be 12 characters or more. The command
  refuses a workspace that already has an account and writes `administrator_provisioned` to the audit log.
- `Store.create_first_user` takes the writer lock and inserts only while no account exists, so concurrent attempts (commands or
  local-mode requests) create exactly one account. The local-mode first account now uses it too.
- An empty deployment answers nothing but the public routes. It is neither readable nor writable until the operator provisions the
  administrator.

### Sessions and messages

- A wrong password and an unknown username get the same reply, and an unknown username costs the same password check, so neither
  the reply nor its timing reveals which accounts exist.
- Disabling an account revokes its sessions (0.84.0 behaviour, now covered for reads). A forged or expired cookie is anonymous.

### Signed-out flow (web)

With accounts required, the page calls only `GET /api/auth/session` and shows the sign-in dialog. The dialog cannot be cancelled or
dismissed with Escape, and its text explains that accounts come from the workspace administrator. No workspace data is requested
before sign-in. After sign-in the page reloads into the workspace; signing out reloads to the dialog. A session that expires during
use opens the same dialog on the next refused request (existing behaviour).

## Proof

- `tests/test_access.py` (11 tests):
  - **Mode selection:** a deployment always gets accounts, `local` is refused, and the production image refuses `FFS_ACCESS=local`.
  - **Allowlist:** exactly five public API routes.
  - **Every route:** each of the 109 method/route pairs refuses an anonymous client (HEAD too), except the allowlist. `/docs` and
    `/openapi.json` are gone.
  - **Real records:** projects, assessments, tool runs and studies with their reports, PDFs, re-runs, comments, reviews, users,
    audit, workspace, policy, development, coverage export, catalog, journey, compare and calculate. A signed-in account can read
    each; the anonymous replies are 401 with no record names. A forged cookie is refused.
  - **Sessions:** sign-in, sign-out, generic failure messages, approver-only account creation, and disablement ending an open
    session and further sign-in, each with its audit entry.
  - **First administrator:** public sign-up refused, the empty deployment unreadable and unwritable, the command refusing a second
    administrator and short passwords, and 8 concurrent first-account attempts creating exactly one.
  - **Review probe:** the enterprise review's anonymous-read probe now gets 401 on every path and on the write.
  - **Local mode:** behaves as before, and the committed access matrix is current.
- `tests/browser/access.spec.cjs` runs the real browser against an accounts-mode server with a provisioned administrator: only the
  session call before sign-in, the dialog cannot be dismissed, wrong-password message, sign-in, workspace use, an anonymous request
  context refused, and sign-out back to the dialog. The browser fixture gained a `serverOptions` option, and
  `scripts/browser_test_server.py` gained `--access` and `--admin`.
- `tests/test_deployment.py`: the production-mode check now provisions the administrator on the server and asserts that public
  sign-up is refused.

Results: see `docs/evidence/access-0970.json`.

## Remaining (recorded, not done)

- **E-02 firm isolation and project membership.** Every signed-in account reads and writes the whole workspace. Until the isolation
  design is implemented and independently checked, each firm needs its own deployment and database.
- **Role separation.** The approver role administers accounts and policy as well as accepting records; E-04 covers engineering
  approval authority.
- No multi-factor authentication, password policy beyond length, account lockout or rate limiting on sign-in. Single sign-on is
  planned. Rate limiting belongs at the load balancer or in the identity design.
- Support access, onboarding and offboarding procedures are part of the platform design (ENTERPRISE_START task 3).
- The AWS one-off task passes the temporary password through a task override. Sign in and change it at once, or run the command
  interactively.
