# Access review fixes — application 0.97.2

Application **0.97.2**, engine 0.44.0, schema 10 (unchanged), access control 1.1.0, identity 1.1.0, coverage inventory 1.77.0
(version only). No change to calculations, stored records or reports. Implementation verification by the implementing author; the
fixes answer Codex's independent review [CODEX_REVIEW_0961_0971.md](CODEX_REVIEW_0961_0971.md) and need its confirmation.

| Finding | Fix | Regression check |
|---|---|---|
| **R-01** (Medium) — a networked SQLite launch could run anonymously open | Two layers. (1) `access_mode()` treats any `FFS_ALLOWED_HOSTS` entry other than a loopback name (`*` included) as a deployment: accounts mode, and `FFS_ACCESS=local` refuses to start. (2) While the local mode is in force, the application answers only a loopback client address whose request carries no `Forwarded`, `X-Forwarded-For` or `X-Real-IP` header; anything else gets 403 and no content, static files included. A non-loopback `Host` was already refused (400) by the trusted-host check, whose list is loopback-only in the local mode. | `NetworkedLocalModeTests`: the reviewed configuration (SQLite, `FFS_MODE` unset, `FFS_ALLOWED_HOSTS=demo.example.com`) starts in accounts mode and refuses anonymous read and write; the local mode refuses LAN/internet clients and forwarded requests on every route checked and still serves `127.0.0.1` and `::1`. |
| **R-02** (Medium) — no limit on password attempts | Five failures for one account name (case-insensitive) within 15 minutes refuse that name with 429 and `Retry-After` until the oldest failure is 15 minutes old, known or unknown name alike, without checking the password. Twenty failures from one client address within 15 minutes refuse that address. A successful sign-in clears the name's count. The name count is read from the audit log (indexed `record_type='sign_in'`, `record_id=<name>`), so every worker and task shares it, and each worker adds the guesses it is still checking, so simultaneous guesses cannot all pass the count. The address is the last `X-Forwarded-For` entry (written by the proxy next to the application, not the caller); the address count is per worker with bounded memory. Failures and successes are audited, and the first refusal of each lockout (`login_throttled`), so retries cannot flood the append-only log. | `SignInLimitTests`: limit and identical replies for a known and an unknown name, refusal of the right password once locked, case variants, one audit entry per lockout, success clearing the count, recovery after the window, 16 simultaneous guesses (at most 5 checked), the address limit across names, a forged first `X-Forwarded-For` entry neither evading the address limit nor locking out another address, bounded limiter memory. |
| **R-03** (Low) — AWS example put the first password in a task override | `deploy/aws/admin_bootstrap.tf` (off by default, `admin_bootstrap = true` to use): an empty Secrets Manager secret (no value in Terraform state, no recovery window), read access for the execution role only, and a one-off task definition that injects `FFS_ADMIN_PASSWORD` by `valueFrom`. The guide generates the value straight into the secret, runs the task with no overrides, has the administrator change the password at first sign-in, then turns the switch off, which deletes the secret. | `test_the_aws_first_administrator_password_is_a_secret_reference`; Terraform validate runs in CI (Terraform is not installed on the development machine). |
| **R-04** (Low) — a failed session check did not stop the browser bootstrap | A failed `/api/auth/session` stops the bootstrap: an error banner says nothing has been loaded and offers Retry (reload). | `access.spec.cjs` "a failed session check loads nothing and offers a retry": no other API request before or after the failure; Retry then shows the sign-in dialog. |
| **R-05** (Low) — the 0.97.1 local PostgreSQL count had no retained log | The 0.97.1 manifest stays as frozen. Its `python_postgres_local` count (737 run, 731 passed, 6 skipped) is **uncorroborated**: the run's output was not kept. This increment keeps the local PostgreSQL log in its verification folder and records its hash in the manifest. | `docs/evidence/accessfixes-0972.json` → `python_postgres_local.log`. |

## Known limits (unchanged by this increment or introduced by it)

- A reverse proxy on the same computer that forwards no client header and rewrites the host to a loopback name cannot be told apart
  from a local browser. A server must set `FFS_MODE=production`; docs/DEPLOYMENT.md says so.
- The address limit assumes exactly one proxy in front (the AWS load balancer or Caddy). The simultaneous-guess bound is per worker,
  so a deployment with N workers in all can check up to 5 × N guesses at once on one name. Anyone can make a name wait 15 minutes by
  failing on it; there is no early unlock (an owner decision for the pilot). In the local mode a server with no client address
  (for example a Unix socket) refuses every request; the shipped scripts use TCP on loopback.
- No MFA in the application (the hosted PE preview has Cognito with MFA in front); SSO remains an owner decision. E-02 and E-04 open.

## Verification

Manifest `docs/evidence/accessfixes-0972.json`, every count read from a log kept under `.work/verification/accessfixes-0972/`:

- Python (SQLite), Python against a local PostgreSQL server (log and hash in the manifest), JavaScript units, API contracts and the
  full browser suite: counts in the manifest.
- Review item 1 against a **real uvicorn server** (Codex's sandbox could not bind one): in the accounts mode, 13 path variants
  (`//`, upper case, trailing slash, `%2F`/`%2f`, `.`, `..`, `%2e%2e`, query, `%00`, `%20`) × GET/HEAD/OPTIONS/POST plus forged and
  empty cookies all answered 401, 404 or 405 without the probe record; a signed-in control read it
  (`uvicorn-bypass-probe.log`).
- Before committing, Claude's own `/code-review` pass on the uncommitted change found: the address limit keyed on an address the
  caller could forge through uvicorn's `--forwarded-allow-ips '*'`; unbounded limiter memory; an audit row for every refused retry;
  simultaneous guesses passing the count; middleware order (the 403/401 replies lacked the security headers, and identity ran before
  the trusted-host check); a duplicated loopback host list; the freezer misreading `OK (skipped=n, …)` and `Ran 1 test`. All fixed
  above. Two of its points were not changed: the text comparison of audit times orders correctly (a time without a fraction sorts
  before one with a fraction in the same second), and refusing requests with no client address is the intended fail-closed choice.
- The freezer gained `extra_logs`: any further claimed check is copied into the verification folder with its hash, and unittest
  counts are read from the log.
