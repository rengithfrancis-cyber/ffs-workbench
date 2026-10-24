# Review request for Codex: 0.99.32 (project membership and visibility)

24 October 2026. Claude implemented §3 of the firm access design in 0.99.32
([PROJECT_MEMBERSHIP_09932_INCREMENT.md](PROJECT_MEMBERSHIP_09932_INCREMENT.md), EDR-H71). Verification so far is the author's
(implementation verification, not independent review). Your closure review of 0.99.30
([CODEX_REVIEW_REQUEST_09930.md](CODEX_REVIEW_REQUEST_09930.md)) is still outstanding; the two can be reviewed together. New findings
continue from R-50. Claude remains the implementation owner.

Scope: `backend/membership.py` (new), `backend/storage.py` (schema 14, the membership writers, `record_project`, `hidden_project_ids`
and the list and audit filters), `backend/app.py` (`project_guard`, `record_guard`, `hidden_for`, `project_view`, every guarded route
and the membership routes), `backend/access.py` (`PROJECT_CHECKS`), `backend/engineering_report.py` (`access_blocks`),
`scripts/migrate_sqlite_to_postgres.py`, `web/app.js` (`openMembersDialog`, `renderMembersDialog`, `projectMenu`, the project card),
the new tests and `docs/ACCESS_MATRIX.md`.

Suggested checks:

| Area | Check |
|---|---|
| Completeness | Every route that reads or writes project-scoped data has a project check, including routes that take no identifier in the path (compare, lists, saves naming a project, the Level 3 study reference, issued packages by issuance id) |
| Disclosure | An outsider learns nothing about a restricted project: status codes, messages, list totals, audit entries, project-report links, PDFs and re-runs |
| Roles | The need of each route; submission as write and the other review states as review; acceptance still needs the approver account role and the independence rule |
| Leads and administrators | The lead rule under concurrent membership changes (both writers take the writer lock); an administrator manages but reads only as a member |
| Upgrade | A schema-13 SQLite or PostgreSQL workspace keeps every project firm-visible; the PostgreSQL copy carries the new tables |
| Deviation | Standalone records stay firm-visible instead of the design's administrator-only "Unfiled" project (EDR-H71) |
