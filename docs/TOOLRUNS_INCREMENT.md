# Immutable tool-run records (P1-4) — application 0.71.0

Application **0.71.0**, SQLite schema **5**, new record type **tool run 1.0.0** with printable-report template **1.0.0** (backend/tool_runs.py, backend/tool_report.py, backend/storage.py, backend/app.py, web/app.js, web/index.html). Engine (0.31.0), the assessment/draft/study record formats and every existing archive are unchanged; the schema-5 migration only **adds** the `tool_runs` table with immutability triggers.

**Owner context:** P1-4 decided 2026-10-17 — "add immutable, versioned tool-run records with project linkage, server-verified calculations, JSON export and reports. Reopening must not recalculate." Codex's design recipe (review §P1-4) is followed throughout.

## The record contract

- **Every tool calculate response now carries `tool` and `fingerprint`** (SHA-256 of the canonical response). The frontend retains the exact previewed request per tool; **Save to project…** (a bar inside each of the 16 tools' result cards) sends `{tool, request, title, project_id, expected_fingerprint, idempotency_key}`.
- **The server never trusts the client's numbers:** `POST /api/tool-runs` revalidates the request through the tool's own pydantic model, recalculates through the **same endpoint function** (a registry built from the endpoint objects — no duplicated calculation path) and refuses the save (409) when the recomputed fingerprint differs: stale preview, changed inputs or a changed calculator. Identical retries with the same idempotency key return the stored record (200, like saved studies); a reused key with different content is refused.
- **Records are immutable:** SQLite triggers block UPDATE/DELETE; the record stores the normalized request, the full response (including the FAD SVG), calculator/app versions, the fingerprint, project link and disposition `not_evaluated`.
- **Reopening never recalculates:** `GET /api/tool-runs/{id}` returns the stored payload verbatim (tested with the calculator patched to fail), `…/report` renders a printable page from the stored record with every note printed, and the exact-JSON link serves the record itself.
- **Project protection:** a project with saved tool runs cannot be permanently deleted (archive still works), and tool runs count toward project activity.

## UI

The save bar lives inside each result card, so the stale-inputs sweep removes it with the result — a stale preview cannot be saved from the screen, and the server check backs that up. A new **Records › Tool runs** tab lists the records (filter by project) and opens each read-only: metadata, fingerprint, the stored FAD figure, result scalars, complete notes and the report/JSON links. A failed save keeps the form and reuses its idempotency key on retry.

## Checks (implementation verification — not an independent review)

- **Python:** 575 tests (new tests/test_tool_runs.py, 10 tests over all 16 tools): deterministic fingerprints on every tool; save/reopen/report per tool; idempotent retry and reused-key refusal; stale-fingerprint, unknown-project and invalid-request refusals with nothing saved; reopen with the calculator patched to raise; SQLite immutability; schema 4 → 5 migration preserving rows; project delete protection; list pagination/filter; SI round trip stored exactly.
- **Browser:** tests/browser/tool-runs.spec.cjs drives the full UI cycle (create project → calculate ring → save → stale edit removes the bar → list → reopen from the stored record → report fetch → 390 px layout).
- **JavaScript:** 62 unit tests; 9 contracts (the save handler and capture live behind guards the stub harness tolerates).
- **Full counts and freeze:** see `docs/evidence/toolruns-0710.json`.

## Known limits

- A tool run records a **numerical tool result** with its original scope — not an applicability determination or an engineering approval (the report and the UI say so).
- Standalone (project-less) saves use the same contract server-side but are not offered in the UI (project-bound save was the decided first requirement).
- "Load these inputs back into the tool" (an editable copy that would lead to a new record) is deferred; the exact JSON is exported today. Tool defaults and summary sentences (the small P1-4 sub-items) remain open.
- Register: EDR-H11.
- **0.74.0:** the printable report (template 1.1.0) prints the complete stored request and result with unrounded values — the 1.0.0 template omitted nested blocks ([REPORT_FIX_0740_INCREMENT.md](REPORT_FIX_0740_INCREMENT.md), EDR-H12).
