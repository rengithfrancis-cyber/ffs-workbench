# Deployment checks after access control — application 0.97.1

Application **0.97.1**, engine 0.44.0, schema 10, coverage inventory 1.76.0 (version only). No change to calculations, records or the
access rules of 0.97.0. Implementation verification by the implementing author.

## What the first GitHub run of 0.97.0 found

The push of 0.97.0 ran the checks that cannot run on the development machine, and two of them failed. Both came from 0.97.0
(EDR-H35):

- **Python tests (PostgreSQL).** `test_postgres` compared the SQLite and PostgreSQL copies of the demo workspace by reading both
  anonymously. A hosted database is a deployment, so 0.97.0 correctly answered 401: 162 subtests failed. The PostgreSQL side is now
  built explicitly in the local mode for the comparison, and the test also asserts that the same database opened as a deployment
  refuses an anonymous read.
- **Production image smoke test.** The CI script created a project anonymously. It now follows the real deployment sequence:
  1. anonymous reads, PDF status and a report PDF get 401;
  2. `scripts/create_admin.py` runs inside the container;
  3. the administrator signs in;
  4. the project is saved and its PDF is printed with the session.

Rerunning the smoke test exposed a **deployment defect**: the image did not contain `scripts/create_admin.py`, which the deployment
guide runs inside the container. Without it, a new deployment could not provision its first administrator. The Dockerfile and
`.dockerignore` now include the script, and `tests/test_access.py` checks both, so the omission is caught locally.

The browser suite on GitHub passed 0.97.0, including the two solution-guide checks that had failed on 0.94.0 (fixed by the stale
response guard in an earlier local commit).

## Verification

- Whole suite against a local PostgreSQL server (`scripts/run_tests_postgres.py`): 737 run, 731 passed, 6 skipped (SQLite-only
  file checks). The five PostgreSQL-only tests pass, including the copy comparison.
- The smoke sequence above was run against a local production-mode server (`FFS_MODE=production`, SQLite). Docker is not installed
  on the development machine, so the image itself is checked by CI on the next push.
- SQLite Python suite, JavaScript units, API contracts and the full browser suite: `docs/evidence/deploychecks-0971.json`.
