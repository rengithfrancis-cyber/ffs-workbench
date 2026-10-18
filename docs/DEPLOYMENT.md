# Deployment — PostgreSQL, production container and CI

Application 0.93.0. The application runs in two configurations from the same code:

| | Local workbench (default) | Production |
|---|---|---|
| Database | SQLite file (`FFS_DB_PATH`, default `data/workbench.sqlite`) | PostgreSQL 14 or later (`FFS_DATABASE_URL`) |
| Server | `bash scripts/dev.sh` (one process, 127.0.0.1) | Container image, several workers, behind HTTPS |
| Hosts | localhost only | `FFS_ALLOWED_HOSTS` |
| Session cookie | HttpOnly, SameSite=Strict | also `Secure`, plus HSTS (`FFS_COOKIE_SECURE=1`) |

Both databases hold identical tables, columns and stored text (EDR-H28); the same test suite runs on both.

## Settings

| Variable | Meaning |
|---|---|
| `FFS_DATABASE_URL` | `postgresql://user:password@host:5432/database`. When set it is used instead of `FFS_DB_PATH`; a value that is not a PostgreSQL URL stops the application at start (it never falls back to a file). |
| `FFS_DATABASE_SCHEMA` | Optional PostgreSQL schema for the tables (default: the database default, `public`). |
| `FFS_DB_PATH` | SQLite workspace file when no URL is set. |
| `FFS_ALLOWED_HOSTS` | Comma-separated host names the application answers (in addition to localhost). |
| `FFS_COOKIE_SECURE` | `1` behind HTTPS: Secure cookie and HSTS. |
| `FFS_MODE` | Shown by `/api/health` (`production` in the image). |
| `FFS_WORKERS`, `FFS_PORT` | Image only: server processes (default 2) and port (8787). |
| `FFS_PDF_BROWSER`, `FFS_PDF_NO_SANDBOX` | Image only: the bundled Chromium for server-side PDF, run without its own sandbox inside the container. |
| `FFS_WORKSPACE_NAME` | Workspace name shown in the app. |

`GET /api/health` reports version, mode and database kind; `GET /api/ready` answers 200 only when the database answers a query (503 otherwise) and is the probe for load balancers and orchestrators.

## Production stack (Docker Compose)

`deploy/docker-compose.yml` runs PostgreSQL 16, the application image and Caddy, which obtains and renews the HTTPS certificate
for your domain. Only Caddy publishes ports (80, 443); the database is on an internal network.

1. A Linux host with Docker Engine and the Compose plugin, and a DNS record for your domain pointing at it.
2. `cp deploy/.env.example deploy/.env` and set `FFS_DOMAIN`, `ACME_EMAIL` and a long random `POSTGRES_PASSWORD`
   (`openssl rand -base64 36`). `deploy/.env` is ignored by git.
3. `docker compose -f deploy/docker-compose.yml --env-file deploy/.env up -d --build`
4. Open `https://<your domain>`. Create the first account (it must be an approver); from then on every change needs a signed-in
   user. Set the workspace policy (Development → Policy), e.g. require sign-in.

To run a published image instead of building, set `FFS_IMAGE_TAG` and replace `build:` with
`image: ghcr.io/<owner>/<repo>:<version>` (published by CI for version tags).

**Upgrades.** Back up, then `docker compose ... up -d --build` (or a new image tag). The application creates its schema on first
start and refuses a database whose schema is newer than it supports; it never alters stored records.

## Moving an existing SQLite workspace to PostgreSQL

```bash
python3 scripts/migrate_sqlite_to_postgres.py --source data/workbench.sqlite --target postgresql://ffs:<password>@<host>:5432/ffs
```

Inside the stack: copy the file into the app container and run the script there, e.g.
`docker compose ... cp data/workbench.sqlite app:/tmp/w.sqlite` then
`docker compose ... exec app python scripts/migrate_sqlite_to_postgres.py --source /tmp/w.sqlite --target "$FFS_DATABASE_URL"`
(the variable is set inside the container).

The source is opened read-only and is never changed. The target must be empty. Every row of every table — record payloads, ids,
timestamps, audit sequence numbers — is copied unchanged in one transaction and compared table by table (row count and SHA-256)
before it commits; any difference commits nothing. The source must be at the current workspace schema (10); an older file is
migrated by opening it once with this release (back it up first).

## Backup and restore

- **Backup:** `deploy/backup.sh` writes `deploy/backups/ffs-<UTC time>.dump` (`pg_dump` custom format) and keeps 30 days locally.
  Schedule it (cron, systemd timer) and copy the dumps off the host. A managed PostgreSQL service's own backups also work.
- **Restore** into an empty database:
  ```bash
  docker compose -f deploy/docker-compose.yml --env-file deploy/.env stop app
  docker compose -f deploy/docker-compose.yml --env-file deploy/.env exec -T db \
    pg_restore -U ffs -d ffs --clean --if-exists --no-owner < deploy/backups/ffs-<time>.dump
  docker compose -f deploy/docker-compose.yml --env-file deploy/.env start app
  ```
  `--clean` drops and recreates the tables, including the append-only triggers, so a restore is the one sanctioned way to replace
  records. Test a restore after the first backup.
- **SQLite workspace:** stop the server and copy the file, or use `sqlite3 data/workbench.sqlite ".backup backup.sqlite"`.

## Security notes

- The image runs as an unprivileged user (uid 10001) and contains no reference PDFs, workbooks, tests or local records.
- Append-only tables (studies, tool runs, reviews, comments, audit log, policies, library, project events) refuse UPDATE,
  DELETE and TRUNCATE in the database itself, in PostgreSQL as in SQLite.
- Writers take one transaction-scoped advisory lock, so concurrent saves serialise exactly as in SQLite (revision checks and
  retry keys behave the same with several workers).
- Server-side PDF runs Chromium without its own sandbox inside the container, which is the isolation boundary; it renders only
  the application's own report HTML.
- Accounts are local (0.84.0). Single sign-on and organisation-level access are not in this release.

## Continuous integration

`.github/workflows/ci.yml` runs on every push to `main`, every pull request and on demand:

| Job | Runs |
|---|---|
| Python tests (SQLite) | the whole Python suite |
| Python tests (PostgreSQL) | the whole suite again on a PostgreSQL 16 service (`scripts/run_tests_postgres.py`), plus `tests/test_postgres.py` (schema parity, append-only enforcement, writer serialisation, the verified copy of a seeded workspace with byte-identical API responses and reports) |
| JavaScript units and API contracts | `npm run test:unit`, `npm run test:study-data-api` |
| Browser tests | the Playwright suite (`scripts/verify-browser.sh`); the report is uploaded when it fails |
| Production image smoke test | builds the image, starts it on PostgreSQL, checks readiness, production mode, PDF output and the unprivileged user |
| Publish image | on a version tag `v*` after every other job passes: pushes `ghcr.io/<owner>/<repo>:<version>` and `latest` |

Dependabot (`.github/dependabot.yml`) proposes weekly updates for pip, npm, the actions and the base image.

Locally, the PostgreSQL run is `FFS_TEST_DATABASE_URL=postgresql://... python3 scripts/run_tests_postgres.py`; it creates and drops
one schema per test workspace in that database.

**What stays out of the repository** (`.gitignore`): the reference PDFs and the owner's workbooks (licensed or owner material;
`docs/workbook_option_map.json` records what the app takes from the workbooks), workspace databases, `.env` files and local
verification output. No test needs them.
