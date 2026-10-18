# PostgreSQL, production deployment and GitHub CI — application 0.93.0

Application **0.93.0**, engine 0.43.0 (unchanged), workspace schema 10 (unchanged; now also in PostgreSQL), coverage inventory
1.69.0 (version only). Owner request (2026-10-18): "lets do PostgreSQL and production level deployment. Can we have CI in github?"
How to deploy and operate: [DEPLOYMENT.md](DEPLOYMENT.md).

## Decisions taken with the owner's request

- **PostgreSQL now** (owner). SQLite stays the local default; nothing changes for the desktop workbench.
- **Deployment target: a container stack** (project choice, since no host was named): one image, Docker Compose with PostgreSQL 16
  and Caddy for automatic HTTPS. It runs on any Linux host or VM; a managed container service can run the same image with a
  managed PostgreSQL. Choosing a provider remains the owner's (EDR-H29).
- **CI on GitHub Actions** (owner). The repository itself is not created or pushed in this increment: that publishes code to an
  external service and waits for the owner's go-ahead on the account and visibility (EDR-H30).
- **Not in this increment:** single sign-on and queued (background) studies; they remain on the plan.

## What changed

### PostgreSQL workspace (EDR-H28)

- `backend/db.py`: a PostgreSQL connection (psycopg 3 with a connection pool) offering the subset of the sqlite3 interface the
  store uses. The store's SQL is written once: `?` placeholders are translated, SQLite's `BEGIN IMMEDIATE` writer lock becomes one
  transaction-scoped advisory lock (writers serialise exactly as before), and the count-and-page snapshot becomes a REPEATABLE
  READ transaction. The only dialect branches in the store are the schema itself, `GREATEST` for SQLite's scalar `MAX`, and
  `RETURNING id` for the audit sequence number.
- `backend/storage.py`: `Store(url, schema=None)`; PostgreSQL schema 10 with the same tables, columns, keys and indexes as SQLite
  schema 10, timestamps and payloads kept as TEXT (records, ordering and hashes identical), identity columns for SQLite's
  AUTOINCREMENT keys, and the append-only tables refusing UPDATE, DELETE and **TRUNCATE** with the same messages. Several workers
  starting together cannot race on schema creation; a newer schema is refused.
- `scripts/migrate_sqlite_to_postgres.py`: the verified one-way copy (read-only source, empty target, one transaction, row
  count and SHA-256 per table compared before commit, identity counters continued). Checked on the owner's own workspace
  file into a scratch database (source hash unchanged).

### Production settings and container (EDR-H29)

- `FFS_DATABASE_URL` / `FFS_DATABASE_SCHEMA`; a malformed URL stops the application instead of becoming a file name (found when a
  mistyped URL in a local smoke run created a stray SQLite file in the project folder — removed; the owner's workspace was not
  touched).
- `FFS_ALLOWED_HOSTS`, `FFS_COOKIE_SECURE` (Secure cookie + HSTS), `X-Content-Type-Options` and `Referrer-Policy` on every response,
  `FFS_MODE`, `GET /api/ready` (database probe; 503 when it does not answer), `/api/health` and `/api/workspace` report the
  database kind.
- `Dockerfile`: Debian bookworm slim, Chromium and fonts for server-side PDF (`FFS_PDF_NO_SANDBOX`), unprivileged user, several
  workers with proxy headers, readiness health check; only the backend, the web app, the migration script and the documents the
  Development area reads go into the image.
- `deploy/`: Compose stack, Caddyfile (HTTPS, health check with the right host name), `.env.example`, `backup.sh`.

### CI (EDR-H30)

`.github/workflows/ci.yml`: Python on SQLite; Python on PostgreSQL (`scripts/run_tests_postgres.py` runs the whole suite with each
test workspace in its own PostgreSQL schema, plus `tests/test_postgres.py`); JavaScript units and API contracts; the browser
suite; an image smoke test on PostgreSQL (readiness, production mode, a PDF, the unprivileged user); image publication to GitHub
Container Registry on version tags. `.github/dependabot.yml` for dependency updates. `.gitignore` now also excludes the owner's
workbooks.

## Tests

- `tests/test_postgres.py` (PostgreSQL only): schema parity table for table; append-only UPDATE/DELETE/TRUNCATE refused on every
  table of a copied workspace and TRUNCATE on empty ones; a future schema refused; six concurrent edits of one draft revision give
  exactly one new revision; the seeded demo workspace (plus a review, a comment and a tool run) copies exactly — source file
  unchanged, a second copy refused, and **every list, record and report (HTML) is byte-identical** between the SQLite and the
  PostgreSQL application; the audit sequence continues.
- `tests/test_deployment.py`: default settings, URL precedence and refusal of malformed URLs, allowed hosts, Secure cookie and
  HSTS only when configured, response headers, readiness 200/503.
- `tests/workspace_db.py`: the tests that inspected the SQLite file (schema version, append-only triggers, snapshots) now reach
  the same workspace on either database; six tests that build legacy SQLite files run on SQLite only.
- Locally: the whole suite on SQLite and on PostgreSQL 16.2; a two-worker production-mode server on PostgreSQL with HTTPS
  settings, host filtering and PDF output. **The Docker image and the GitHub workflow have not run here** (no Docker on this
  machine, no repository yet); they run on the first push.
