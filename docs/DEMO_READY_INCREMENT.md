# Demo-ready product shell — application 0.37.0

Application **0.37.0**; workspace schema **4**; coverage inventory **1.23.0** (application version only). The engine (0.20.0), applicability register (0.12.0), report template (1.0.12), calculators and saved-record formats are **unchanged**; no fixture was regenerated.

Implemented by Claude as the temporary development owner, following the owner's acceptance of decisions D1–D4 in [DEMO_READINESS_TODO.md](DEMO_READINESS_TODO.md). Checks are **implementation verification by the author**, not independent review.

## What changed

### Projects (P0-1, decision D1)

- **Schema 4** adds `project_archive` and an append-only `project_events` log (triggers forbid update and delete). Existing tables and rows are not altered; a test migrates a schema-3 file and compares the rows.
- **API:**
  - `PATCH /api/projects/{id}` renames.
  - `POST /api/projects/{id}/archive` and `/restore`.
  - `DELETE /api/projects/{id}` succeeds **only when the project has no drafts, saved runs or studies**. Otherwise it returns 409 and asks for Archive.
  - `GET /api/projects/{id}/events` lists the history.
  - `GET /api/projects?include_archived=true` includes archived projects.
  - Each project reports draft, run and study counts and its last activity.
- **UI:** a ⋯ menu on each project (sidebar and Home) with Rename, Archive or Restore, and Delete.
  - Delete of an empty project needs the name typed.
  - Delete of a project with records explains why and offers **Archive instead**.
  - Archived projects appear under Home → Show archived.

### Home dashboard (P0-2)

The app opens on **Home**:
- workspace name;
- the Prototype status strip;
- counts of projects, assessments, saved runs and studies;
- project cards (assessments, latest runs, actions);
- recent runs;
- example templates.

The brand logo and a sidebar **Home** item return to it.

### Navigation (P0-3, decision D4)

- **Grouped tabs:** the tab bar is grouped into **Assessment** (Assessment, Method & coefficients, Material & stress, Applicability, Calculation trace), **Records** (Basis & revisions, Compare runs, Studies) and a **Tools** row (Crack opening, Fatigue growth, Infinite crack, Through-wall, Leak-before-break). All tabs are visible at desktop width.
- **Development content moved:** Reference library and Delivery plan moved to the Development area.
- **Naming:** "Saved snapshots" are now **Saved runs** throughout.

### Development & verification area (P0-4)

Reached from the sidebar or **About this build**, and backed by the read-only `GET /api/development`:

| Tab | Shows |
|---|---|
| Overview | Every version (application, engine, register, report template, schema, calculators), the governing-source status, and the latest frozen verification (tests and scope) |
| Project tracker | Phases and items from `docs/roadmap.json` with progress |
| Verification history | All 35 frozen increment manifests (version, date, scope, known limits, test counts) |
| Engineering decisions | Register totals by effect, sections, the 7 possibly non-conservative entries, and links to the file and the published page |
| Reference library | Source material, the Annex coverage card (updated, no longer "9E Planned"), the coverage inventory and Demethanizer case coverage |

### Prototype status strip (decision D3)

The long "Development preview" banner is replaced by a concise **Prototype** strip: "Numerical Part 9 checks with recorded sources and assumptions. Results are not an equipment acceptance." It links to the build details. Disposition remains `not_evaluated` everywhere.

### Empty states (P0-6)

- **Basis & revisions** offers **New assessment from current inputs**.
- **Compare runs** offers **Save current run**.
- **Home** offers **New project** when the workspace is empty.

### Demo workspace (P0-7, decision D2)

- `scripts/seed_demo_workspace.py` builds a reproducible demo through the public API: 3 projects, 4 assessments, 7 saved runs (including through-wall and LBB) and a saved study.
- It **refuses `data/workbench.sqlite`**.
- `scripts/demo.sh` seeds `data/demo-workspace.sqlite` when absent (or when `DEMO_RESET=1`) and serves it on port 8788, labelled **Demo workspace**.
- The demo storyline is in [DEMO_SCRIPT.md](DEMO_SCRIPT.md).

### Polish (P1-1, part)

- Dropdowns use the input styling.
- The stress-profile chart is capped in width (it no longer renders 30 px axis text).

## Verification (implementation verification)

Recorded in [evidence/demo-0370.json](evidence/demo-0370.json).

- **`tests/test_project_management.py` (4 tests):**
  - the lifecycle and event history;
  - delete-if-empty, with refusal and records kept (the audit event survives the delete);
  - the append-only event log; 404s and validation;
  - schema 3 → 4 migration without row changes.
- **`tests/test_development.py` (3 tests):**
  - the development summary (versions, sorted releases, decision counts, roadmap);
  - the workspace label;
  - the demo seed (expected projects and counts, refusal of the normal workspace).
- **Browser, `home-projects.spec.cjs`:**
  - Home empty state; create, rename, and delete with a wrong-name then correct-name confirmation.
  - A project with a saved run is archived instead, shown and restored.
  - All Development tabs; 390 px layout.
- **Existing specs:** updated for the Home landing (`openExample` opens templates from the sidebar), the moved Reference library, "Save run", and reloads that now return to Home.
- **Visual review:** a temporary tour on a seeded demo workspace (Home, assessment with LBB, Compare, Development tabs, phone layout).

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **383 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`: start **2026-10-16T19:18:07.750Z**, 135.1 s, **87 passed**, 0 skipped/unexpected/flaky, **87 empty browser-error logs**. Earlier runs in this increment found and fixed: the aria-disabled menu item, Home-only top-bar buttons, the duplicated library cards, and the two restart specs.

## Open

P1 items in [DEMO_READINESS_TODO.md](DEMO_READINESS_TODO.md): units and precision, Applicability layout, header/status, tools saving to projects, report polish, and the tablet/mobile sidebar.
