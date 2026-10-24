# Project membership and visibility — application 0.99.32

Application **0.99.32**, engine 0.61.0 (unchanged), workspace schema **14**, coverage inventory 2.0.28 (unchanged; see "Not done"). Follows 0.99.31 (the PE comments, [PE_COMMENTS_09931_INCREMENT.md](PE_COMMENTS_09931_INCREMENT.md)), which was committed on another machine while this increment was in progress; it was first numbered 0.99.31 / EDR-H70 and renumbered before it reached `main`.
Implements §3 of the [firm access design](FIRM_ACCESS_DESIGN.md), the in-firm half of enterprise review finding E-02: a project can be
restricted to named members, and every route that names a project, a draft or a saved record checks the record's project on the
server. Register row EDR-H71. Implementation verification by the implementing author, not independent review; review is requested
in [CODEX_REVIEW_REQUEST_09932.md](CODEX_REVIEW_REQUEST_09932.md). No calculation, saved record or record report changed; the project
report gains a Project Access section.

Why this increment: [HANDOFF.md](../HANDOFF.md) named the finder's document questions or the open P1 items of
[DEMO_READINESS_TODO.md](DEMO_READINESS_TODO.md) as candidates. No P1 item is open, and the document questions need ingestion rights and
approved firm documents the owner has not supplied. Project membership is the next undone platform item (firm access design §9,
NEXT_INCREMENT.md), and the owner asked for it on 24 October 2026.

## What it does

| Part | Behaviour |
|---|---|
| Visibility | A project is **firm**-visible (the default; every project saved before schema 14 has no visibility row and is firm-visible, so nothing disappears on upgrade) or **restricted**. To an account that is not a member, a restricted project and everything in it answer **404** as if they did not exist, and every list leaves them out. |
| Project roles | **lead** (everything, plus members and visibility), **engineer** (drafts, saved runs, tool runs and studies, comments, submission), **reviewer** (read, comment, review, return), **reader** (records and reports only). A member lacking a need gets **403**. Account roles still apply: only an approver accepts or issues, and the independence rule is unchanged. |
| Firm-visible projects | Unchanged for every account: read, write, comment, review, rename/archive/delete. Managing members and visibility needs a lead of the project or an administrator. |
| Leads | A signed-in account that creates a project becomes its first lead. A restricted project must keep a lead: removing or demoting the last lead, or restricting a project without one, is refused (409). |
| Administrators | Manage every project and see restricted projects in the project list so they can, but read a restricted project's records only as members. Adding oneself is an audited membership change with an optional reason. |
| Standalone records | Saved without a project, they behave as a firm-visible project (see EDR-H71 for why the design's administrator-only "Unfiled" project is not applied). |
| Lists and the audit log | Projects, saved runs, drafts, studies, tool runs and the audit log leave out restricted projects the account is not in; audit entries about such a project or one of its drafts and records are left out, account, policy, library and sign-in entries stay. |
| History | Membership and visibility are append-only histories (`project_members`, `project_visibility`; triggers refuse UPDATE, DELETE and, on PostgreSQL, TRUNCATE). Each change writes an audit entry in the same transaction and a project event. Once a project has such a history, its project report prints a Project Access section: the visibility, the members and every change with who made it and the reason (a project in an open workspace without accounts has none, and its report is unchanged). |
| Interface | Each project card's menu has **Members & access…**: the visibility, the members with their project roles, adding and removing members, a recorded reason and the change history. Cards show RESTRICTED and the account's project role; Rename, Archive, Delete and New assessment are offered only when the role allows them (the server checks every request regardless). |
| Local mode | Anonymous requests (local single-user mode only) keep the 0.84.0 behaviour on firm-visible projects and standalone records and never see a restricted project. |

Every checked route is listed in `backend/access.py` `PROJECT_CHECKS` and printed in the "Project check" column of
[ACCESS_MATRIX.md](ACCESS_MATRIX.md) (51 routes). `tests/test_project_membership.py` fails when a route that takes a project, draft,
record or issuance identifier has no entry, sends one concrete request per entry as an outsider (404, no project name in the reply)
and the same request as the lead (never 404, so the refusals are the check and not wrong URLs).

## Files

- `backend/membership.py` (new): project roles, needs and the rules.
- `backend/storage.py`: schema 14 for SQLite and PostgreSQL (additive), membership and visibility writers with the lead rule, record →
  project resolution, list and audit filters.
- `backend/app.py`: the guards on every record route, the four membership routes, project rows with visibility, role and needs.
- `backend/access.py`: `PROJECT_CHECKS`; `scripts/build_access_matrix.py` and `docs/ACCESS_MATRIX.md`: the new column.
- `backend/engineering_report.py`: the Project Access section of the project report.
- `backend/workspace_models.py`: the two request models.
- `scripts/migrate_sqlite_to_postgres.py`: the two tables are copied and verified.
- `web/app.js`, `web/index.html`, `web/styles.css`: the members dialog and the card chips.
- `scripts/browser_test_server.py`, `tests/browser/fixtures.cjs`: an optional role set for the browser test administrator.
- Tests: `tests/test_project_membership.py` (new), `tests/browser/members.spec.cjs` (new), `tests/test_postgres.py` (the copy test
  carries a visibility change; the append-only check knows the new tables).

## Verification (implementation verification, not independent review)

Frozen as [docs/evidence/membership-09932.json](evidence/membership-09932.json).

- **GitHub Actions CI run [40120276573](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/40120276573)** on `6860833`
  (this increment on top of 0.99.31; Python 3.11, the pinned requirements): **every job succeeded**: Python on SQLite, the whole
  suite against PostgreSQL, JavaScript units and frontend/API contracts, the Playwright browser suite, the production image smoke test
  and the Terraform checks. The job logs could not be downloaded from the cloud session (the log storage host is refused by its
  proxy); the manifest records the job and step conclusions from the GitHub API. The same suite also passed on the pre-merge code
  (run [40118543625](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/40118543625)).
- **Local runs in the cloud session**, where PyPI and npm are not reachable (FastAPI 0.115.12, Starlette 0.46.2, httpx 0.28.1, httpcore
  1.0.9 and the psycopg 3.2.9 pure-Python driver from their GitHub tags; the image's Python 3.13; a throwaway PostgreSQL 16): Python
  on SQLite 1072 run, 10 skipped, 1 failure; against PostgreSQL 1072 run, 12 skipped, the same failure; the contracts check passed.
  The failure is a last-digit floating-point difference under Python 3.13 against the frozen study fixture; it fails identically on
  the unchanged 0.99.30 baseline in the same image and passes on CI. A local browser run on the pre-merge code (the image's
  Playwright 1.63.0) had 180 passed and 7 failed: six `saved-studies.spec.cjs` tests from the same Python 3.13 study hash, and
  `figures-report.spec.cjs`, which found that the Project Access section changed an open workspace's report (fixed: the section is
  printed only once a project has a membership history).

## Not done

- The coverage inventory is not rebuilt: `scripts/build_coverage_inventory.py` needs the API 579 source PDF, which is not in the
  repository, and no coverage changed. It stays 2.0.28 (its `application_version` field says 0.99.31).
- Single sign-in (design §5) and the per-firm infrastructure (§6) are later increments. Firm isolation stays one deployment per firm.
- Templates and the materials library stay firm-wide: a template made from a restricted project's values is shared deliberately by
  the member who made it.
- The PEs' decisions M-1 (restriction from the first pilot) and M-2 (whether a reader role is wanted) are still open; the reader
  role is built so it can be offered or withheld.
