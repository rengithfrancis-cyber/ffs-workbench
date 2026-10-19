# Demo readiness — audit and to-do list

**Goal (owner, 2026-10-16):** present the FFS Workbench to an engineer as a finished-looking product. Development details and project tracking stay available but **in the background**. Projects can be **created and deleted**. Every page and tab should be ready for the demo.

**Basis:** a walkthrough of every tab at 1440 px and 390 px on application 0.36.0 (screenshots in the session scratchpad, `demo/00–95`). Nothing in this list is implemented yet. Items are ordered so the work can be picked up from the top.

Legend: **P0** must have for the demo · **P1** strongly recommended · **P2** nice to have. Effort: S (≤ ½ day), M (≈ 1 day), L (2+ days).

---

## Status (application 0.37.0)

- **D1–D4 decided by the owner (2026-10-16): the recommendations below were accepted.**
- **Done in 0.37.0:** P0-1 (project rename/archive/restore/delete-if-empty), P0-2 (Home dashboard), P0-3 (grouped navigation), P0-4 (Development area: build, tracker, verification history, decisions, reference library), P0-5 (stale coverage text and plan replaced), P0-6 (empty states with actions), P0-7 (demo seed and `scripts/demo.sh`), P0-8 (`docs/DEMO_SCRIPT.md`).
- **Also done from P1:** P1-1 dropdown styling and stress-chart sizing.
- **Done in 0.38.0 (owner request 2026-10-16: "show images based on the choices … according to the ASME code and generate a report similar to Demethanizer_Model-low-bound-indexing-method"):**
  - P1-1 flaw geometry figure: it now follows the selections and is drawn to scale (Figures 9B.11/9B.12/9B.13/9B.15), on the assessment, Through-wall and Infinite-crack tabs;
  - most of P1-5: an **Engineering report** per saved run and a **Project report** per project, with a cover, contents, flaw sections, worked STEP equations (KCSCLE2), FAD charts and parametric-study pages.
  - See [FIGURES_REPORT_INCREMENT.md](FIGURES_REPORT_INCREMENT.md).
- **Done in 0.39.0 (owner: "go ahead and cover all"):** worked equations for every branch, Annex 2C component pages, the Part 3 brittle fracture check, and a paginated report with page numbers ([COMPONENT_REPORT_INCREMENT.md](COMPONENT_REPORT_INCREMENT.md)). P1-5 is complete.
- **Done in 0.40.0:** one relevant code figure everywhere (owner request) and a primary stress profile builder ([PROFILE_FIGURE_INCREMENT.md](PROFILE_FIGURE_INCREMENT.md)).
- **Done in 0.41.0–0.42.0 (owner requests):** Level 1 screening and the Part 9 gap analysis ([LEVEL1_INCREMENT.md](LEVEL1_INCREMENT.md)); circumferential surface cracks as a tool ([CIRC_SURFACE_INCREMENT.md](CIRC_SURFACE_INCREMENT.md)) and, in 0.43.0, in saved assessments and reports ([CIRC_ENGINE_INCREMENT.md](CIRC_ENGINE_INCREMENT.md)); 0.44.0 the 9.5.1 remaining-life workflow ([REMAINING_LIFE_INCREMENT.md](REMAINING_LIFE_INCREMENT.md)); 0.45.0 sphere cracks as a tool ([SPHERE_INCREMENT.md](SPHERE_INCREMENT.md)) and, in 0.46.0, in saved assessments and reports ([SPHERE_ENGINE_INCREMENT.md](SPHERE_ENGINE_INCREMENT.md)); 0.47.0 flat-plate cracks as a tool ([PLATE_INCREMENT.md](PLATE_INCREMENT.md)) and, in 0.48.0, in saved assessments and reports ([PLATE_ENGINE_INCREMENT.md](PLATE_ENGINE_INCREMENT.md)); 0.49.0 embedded cracks as a tool ([EMBEDDED_INCREMENT.md](EMBEDDED_INCREMENT.md)) and, in 0.50.0, in saved assessments and reports ([EMBEDDED_ENGINE_INCREMENT.md](EMBEDDED_ENGINE_INCREMENT.md)). 0.51.0 nozzle corner cracks as a tool ([NOZZLE_INCREMENT.md](NOZZLE_INCREMENT.md)) and, in 0.52.0, in saved assessments and reports ([NOZZLE_ENGINE_INCREMENT.md](NOZZLE_ENGINE_INCREMENT.md)). 0.53.0 round bars and bolts as a tool ([BAR_INCREMENT.md](BAR_INCREMENT.md)) and, in 0.54.0, in saved assessments and reports ([BAR_ENGINE_INCREMENT.md](BAR_ENGINE_INCREMENT.md)). 0.55.0 ring-stiffened cylinders as a tool ([RING_INCREMENT.md](RING_INCREMENT.md)) and, in 0.56.0, in saved assessments and reports ([RING_ENGINE_INCREMENT.md](RING_ENGINE_INCREMENT.md)). 0.57.0 fillet-weld cracks as a tool ([FILLET_INCREMENT.md](FILLET_INCREMENT.md)). 0.58.0 in saved assessments and reports ([FILLET_ENGINE_INCREMENT.md](FILLET_ENGINE_INCREMENT.md)). 0.59.0 the 9B.14 weight-function solutions as a tool ([WF_INCREMENT.md](WF_INCREMENT.md)).
- **Done in 0.67.0:** P1-2 — the applicability checks are grouped Not satisfied / Requires review / Satisfied (satisfied collapsed behind a count), the summary line adds the satisfied count, and each engineering-evidence form is collapsed behind its title with a status chip (opens automatically once it has content) ([APPLICABILITY_LAYOUT_INCREMENT.md](APPLICABILITY_LAYOUT_INCREMENT.md)).
- **Done in 0.66.0:** P1-6 — on phones the sidebar is a drawer behind a ☰ menu button (choosing an item closes it), and a 768 px tablet breakpoint narrows the fixed sidebar; the layout test now covers 1440/1024/768/390 px ([SIDEBAR_INCREMENT.md](SIDEBAR_INCREMENT.md)).
- **Done in 0.65.0:** P1-3 — a save-state chip beside the Save/Run buttons (DRAFT SAVED / UNSAVED EDITS / RESULT NOT SAVED / SAVED RUN), an explanatory tooltip on the disabled Export JSON button, and the template named in the subtitle when a draft or run has its own title ([HEADERSTATUS_INCREMENT.md](HEADERSTATUS_INCREMENT.md)).
- **Done in 0.64.0:** P1-7 — the 16 tool tabs are grouped into four labelled categories (Screening & life, Cylinders, Plates & spheres, Attachments & general) in the tools row; labels hide and the row scrolls on narrow widths ([TOOLTABS_INCREMENT.md](TOOLTABS_INCREMENT.md)).
- **Done in 0.56.1 (owner: user-perspective demo walkthrough):** header method, lookup-note wording, ring-tool defaults, sidebar status label ([UX_REVIEW_0561_INCREMENT.md](UX_REVIEW_0561_INCREMENT.md)).
- **Done in 0.69.0:** P1-1 part 1 — four-significant-figure summary displays with exact-value tooltips, no padded zeros, and one K/Kmat unit per page (US ksi√in end to end, editors converting to the stored psi√in exactly) ([FORMATTING_INCREMENT.md](FORMATTING_INCREMENT.md), EDR-C83).
- **Done in 0.70.0:** P1-1 part 2 — method-notes disclosures per D3 ([DISCLOSURE_INCREMENT.md](DISCLOSURE_INCREMENT.md), EDR-C84). **P1-1 is complete.**
- **Done in 0.71.0:** P1-4 save-to-project — immutable, server-verified tool-run records across all 16 tools with list/open, report and exact JSON ([TOOLRUNS_INCREMENT.md](TOOLRUNS_INCREMENT.md), EDR-H11). Tool defaults and result summary sentences remain as small follow-ups.
- **Done in 0.72.0–0.74.0:** Level 3 Method B material-specific FAD end to end — backend option (EDR-C85), editor UI and archived-ordinate chart, and the printed engineering/project reports (EDR-C86); tool-run reports print the complete stored payload (EDR-H12) ([REPORT_FIX_0740_INCREMENT.md](REPORT_FIX_0740_INCREMENT.md)).
- **Done in 0.75.0 (owner request):** P1-5 visual polish — a modern system-font design with one accent colour across every served report ([REPORT_DESIGN_0750_INCREMENT.md](REPORT_DESIGN_0750_INCREMENT.md), EDR-H13).
- **Done in 0.76.0 (owner request):** the web UI shares the report palette and typography ([UI_THEME_0760_INCREMENT.md](UI_THEME_0760_INCREMENT.md)).
- **Done in 0.97.2 (Codex review R-01–R-05):** loopback-only local mode, sign-in attempt limits, secret-referenced AWS first-administrator task ([ACCESS_REVIEW_FIXES_0972_INCREMENT.md](ACCESS_REVIEW_FIXES_0972_INCREMENT.md)).
- **Done in 0.97.0 (enterprise review E-01):** sign-in for every customer-data route in deployments; first administrator provisioned on the server ([ACCESS_CONTROL_0970_INCREMENT.md](ACCESS_CONTROL_0970_INCREMENT.md)).
- **Done in 0.96.1 (enterprise review E-03):** report integrity — recorded text verbatim, source and method qualification in every report ([REPORT_INTEGRITY_0961_INCREMENT.md](REPORT_INTEGRITY_0961_INCREMENT.md)).
- **Done in 0.96.0 (owner request):** enterprise language for engineering-firm users ([ENTERPRISE_LANGUAGE_0960_INCREMENT.md](ENTERPRISE_LANGUAGE_0960_INCREMENT.md)).
- **Done in 0.95.0 (owner request):** own templates and the company checklist ([OWN_WORKFLOW_0950_INCREMENT.md](OWN_WORKFLOW_0950_INCREMENT.md)).
- **Done in 0.94.0 (owner request):** first-time user journey and sample projects ([FIRST_USER_JOURNEY_0940_INCREMENT.md](FIRST_USER_JOURNEY_0940_INCREMENT.md)). For the demo: Home → *Learn with the sample projects* → any sample → follow the step guide.
- **Done in 0.93.0 (owner request):** PostgreSQL workspace, production container and Compose stack with HTTPS and backups, GitHub Actions CI ([DATA_DEPLOYMENT_0930_INCREMENT.md](DATA_DEPLOYMENT_0930_INCREMENT.md), [DEPLOYMENT.md](DEPLOYMENT.md)). The demo itself still runs locally on SQLite (`scripts/demo.sh`). 0.93.1: production on AWS (deploy/aws, not yet applied); code in the private GitHub repository.
- **Done in 0.92.1 (owner request):** inputs not used by the selected route are greyed out with the reason ([INPUT_RELEVANCE_0921_INCREMENT.md](INPUT_RELEVANCE_0921_INCREMENT.md)). Open owner decision: the sub-size Charpy convention (EDR-D14).
- **Done in 0.92.0 (owner request):** every option of the three owner workbooks is available or stated by the source as a general method ([WORKBOOK_OPTION_COVERAGE.md](WORKBOOK_OPTION_COVERAGE.md)); the sub-size Charpy sign question awaits the owner.
- **Done in 0.91.0 (product-levers plan, phase E):** PDF of every report from the server and the record re-run with a difference table ([PDF_RERUN_0910_INCREMENT.md](PDF_RERUN_0910_INCREMENT.md)).
- **Done in 0.90.1 (product-levers plan, phase D):** Annex 9H constraint-modified toughness for surface flaws ([CONSTRAINT_9H_0901_INCREMENT.md](CONSTRAINT_9H_0901_INCREMENT.md)); phase D complete.
- **Done in 0.90.0 (product-levers plan, phase D):** Level 3 record and Method D ductile tearing with Table 9F.3 J-R curves ([LEVEL3_0900_INCREMENT.md](LEVEL3_0900_INCREMENT.md)); Annex 9H follows in 0.90.1.
- **Done in 0.89.0 (product-levers plan, phase D):** Master Curve T0 adjustments (dynamic, arrest, hydrogen, temper embrittlement), the 9D.4.2 pressure-test factor and the Figure 9.19 note 3 cut-off, each with its basis recorded ([LEVERS_0890_INCREMENT.md](LEVERS_0890_INCREMENT.md)).
- **Done in 0.88.0 (product-levers plan, phase D):** guided solution selection on the Method tab; the demo fillet-weld records state why KFWSCE1 was chosen over the 9B.12.2 route ([SOLUTION_GUIDE_0880_INCREMENT.md](SOLUTION_GUIDE_0880_INCREMENT.md)).
- **Done in 0.87.0 (product-levers plan, phase D):** multiple load cases per assessment with the governing case and a Load Cases table in the report; the demo through-wall record carries an upset case ([LOAD_CASES_0870_INCREMENT.md](LOAD_CASES_0870_INCREMENT.md)).
- **Done in 0.86.0 (product-levers plan, phase D):** materials library with Table 2E.7 strength curves, weld procedures and provenance; the demo file carries one demo material and one demo weld procedure ([MATERIALS_0860_INCREMENT.md](MATERIALS_0860_INCREMENT.md)).
- **Done in 0.85.0 (product-levers plan, phase C):** the workspace policy layer; the demo exemplar rule is now the demo workspace's policy and refuses any save that would break it ([POLICY_0850_INCREMENT.md](POLICY_0850_INCREMENT.md)).
- **Done in 0.84.0 (product-levers plan, phase B):** local accounts with roles, sign-in, account stamps on every change and an append-only audit log; the demo file carries three demo accounts ([IDENTITY_0840_INCREMENT.md](IDENTITY_0840_INCREMENT.md)).
- **Done in 0.83.0 (product-levers plan, phase B):** threaded comments on every saved record, anchored to a STEP or section, printed as a report appendix; the PE's PDF mark-up now has a home in the product ([REVIEW_COMMENTS_0830_INCREMENT.md](REVIEW_COMMENTS_0830_INCREMENT.md)).
- **Done in 0.82.0 (product-levers plan, phase B):** engineering review states and sign-off with report marks; register triage ([REVIEW_WORKFLOW_0820_INCREMENT.md](REVIEW_WORKFLOW_0820_INCREMENT.md)).
- **Done in 0.81.0 (product-levers plan, phase A):** review flags on every record, the demo exemplar rule (no flagged demo record, enforced by a test) and the clause-completeness matrix ([REVIEW_FLAGS_0810_INCREMENT.md](REVIEW_FLAGS_0810_INCREMENT.md)).
- **Done in 0.80.0 (PE annotated review):** 9B.12.2 tee-junction route, 9F.4.4.2 Option A and Table 9F.2 toughness estimates, explicit STEP 9/STEP 10 statements ([PE_REVIEW_0800_INCREMENT.md](PE_REVIEW_0800_INCREMENT.md)).
- **Done in 0.79.0 (owner: "finish everything that is open"):** P1-4 tool result summary sentences; P1-5 scripted report audit per crack type; P2-1 dark theme; P2-2 shortcuts and focus states; P2-3 getting-started card; P2-4 What's new; P2-5 About dialog (product name decision stays with the owner) ([POLISH_0790_INCREMENT.md](POLISH_0790_INCREMENT.md)).
- **Done in 0.78.0 (owner: "continue with what is open"):** report STEP order 1–12 with STEP 5 flaw dimensions and STEP 3 tensile strength; Lr cut-off by Figure 9.19 note 2; heat input from welding parameters; typical modulus pre-filled in the COA/LBB tools (P1-4 defaults) ([CUTOFF_STEPS_0780_INCREMENT.md](CUTOFF_STEPS_0780_INCREMENT.md)).
- **Done in 0.77.0 (PE finding, owner: "fix everything"):** Annex 9D residual stress for every joint (tee joints, girth ⊥, seam ∥, spheres, tanks) with clause selection per geometry, and STEP 2 / STEP 4 provenance in the engineering report; demo FW runs re-seeded ([RESIDUAL_BASIS_0770_INCREMENT.md](RESIDUAL_BASIS_0770_INCREMENT.md)).
- **Remaining:**
  - Decisions only: product name (P2-5); outside-surface templates with Annex 9D once the engineer states the template datum; Figure 9.19 note 3; the Codex review of 0.74.0–0.79.0.
  - P2.

## Owner decisions of 2026-10-17 (with the Codex review of 0.60.0–0.67.0)

1. **P1-1 / D3 decided:** four significant figures for summary displays, **full precision retained internally and in exports**; consistent K/Kmat units on a page; collapse long explanations while keeping **errors and applicability status always visible**.
2. **P1-4 decided:** add **immutable, versioned tool-run records** with project linkage, server-verified calculations, JSON export and reports. **Reopening must not recalculate.**
3. **Level 3 Method B decided:** implement an explicit material-specific FAD **option** using entered material data and provenance; **the existing curve stays the default**, and the uncertainty/applicability requirements are retained.

These proceed in that order after the review fixes (0.68.0). Codex's detailed design recommendations for each are in [CODEX_REVIEW_0600_0670.md](CODEX_REVIEW_0600_0670.md) §"Recommended decisions".

## Decisions needed from the owner before starting

| # | Decision | Recommendation |
|---|---|---|
| D1 | **What "delete project" means.** Runs, drafts, revisions and studies are immutable engineering records (AGENTS.md, all increment docs), and the database has no delete path. | **Archive by default** (hidden from the sidebar, recoverable from an "Archived" filter, records kept for audit). Allow a **permanent delete only for a project with no saved runs or studies**, behind a typed-name confirmation. |
| D2 | **Demo data.** The demo opens on an empty workspace: no projects, no saved runs, no studies, and empty Compare/Studies/Basis tabs. | Add a **"Load demo workspace"** action (and a CLI seed script) that creates one demo project with Example 9.5 and Demethanizer drafts, 3–4 saved runs, a saved study, an LBB run and a through-wall run, in a **separate demo database file** so the normal workspace is never touched. |
| D3 | **How much of the "not for acceptance" messaging stays visible.** — **DECIDED 2026-10-17** (see "Owner decisions" above): collapse long explanations; errors and applicability status stay visible; disposition stays `not_evaluated` everywhere. | Keep one concise, always-visible status chip ("Prototype · results not for equipment acceptance") and move the long caveats into an expandable "Method notes & limitations" section on each card. Disposition stays `not_evaluated` everywhere. |
| D4 | **Which tool tabs appear in the main navigation.** | Group them under a **Tools** menu (Crack opening, Fatigue growth, Infinite crack, Through-wall, Leak-before-break). Move **Reference library** and **Delivery plan** into a **Development** area (see P0-4). |

---

## P0 — must have for the demo

### P0-1 Project management: create, rename, archive, delete (M)
- **Backend:**
  - `PATCH /api/projects/{id}` (rename, description).
  - `POST /api/projects/{id}/archive` and `/restore`.
  - `DELETE /api/projects/{id}`, allowed only when the project has no saved runs or studies (per D1); returns 409 otherwise with a clear message.
  - A schema migration adds an `archived_at` column; immutable run, study and revision records are never modified.
- **UI:**
  - Each project in the sidebar gets a "⋯" menu: Rename, Archive, Delete.
  - A confirmation dialog shows the project name and what will happen. Delete needs the name typed.
  - An "Archived projects" toggle with Restore.
- **Tests:** API tests (archive hides, restore shows, delete refused with runs, delete allowed when empty, audit records intact), a browser scenario, and a migration test on an archived 0.36 database.
- **Docs:** a register entry for the archive/delete policy.

### P0-2 Home / project dashboard (M)
- Opening the app currently drops straight into the first template (CD1-1) with 15 tabs. Add a **Home** view:
  - project cards (name, description, last activity, number of drafts, runs and studies, latest FAD status chip);
  - "New project", "Open example";
  - recent runs.
- The sidebar "Local workspace 01" label becomes the workspace name, with a switch to the demo workspace (D2).

### P0-3 Navigation regrouping (M)
- At 1440 px the tab bar overflows; "Fatigue growth", the later tools, "Reference library" and "Delivery plan" are hidden behind horizontal scroll. Reorganise:
  - **Assessment workflow tabs:** Inputs (Assessment), Method, Material & stress, Applicability, Results & trace.
  - **Records:** Basis & revisions, Compare runs, Studies.
  - **Tools ▾** menu: Crack opening (9E), Fatigue growth (9F.5), Infinite crack, Through-wall, Leak-before-break.
  - **Development** area: see P0-4.
- Keep tab IDs and deep links stable; update the browser tests' tab names.

### P0-4 "Development" area in the background (M)
One place, reached from the sidebar footer or an "About this build" link. It replaces the always-visible development content:
- **Build and versions:**
  - app, engine, register, report template and calculator versions, inventory version;
  - the governing source with its publication-status caveat.
- **Verification:**
  - the latest evidence manifest: Python, JS, contract and browser counts with dates;
  - a list of increments with links to their docs.
  - Read from `docs/evidence/*.json` through a small read-only endpoint.
- **Project tracking:**
  - replace the stale static **Delivery plan** with a tracker generated from the increment history and this to-do list (done / in progress / next / open);
  - coverage counts by annex from the inventory.
- **Engineering decisions:** a summary of the decisions register (92 entries, 6 possibly non-conservative), with a link to the published page and the Markdown file.
- **Reference library:** moved here.

### P0-5 Fix stale content (S)
- **Reference library → "Annex A–F implementation coverage"** is out of date:
  - 9E says **"Planned"** although 9E longitudinal, circumferential and sphere COA are implemented;
  - 9B, 9C and 9D list only the early branches;
  - 9F omits Master Curve and growth.
  - Generate this card from the inventory instead of hard-coded text.
- **Delivery plan:** "01 Standard and numerical data — NEXT", "02 … IN PROGRESS" no longer reflect status. Replace it per P0-4.
- **Banner text:** "Manual coefficients and numerical FAD checks are available for the selected cylinder branch" undersells the current scope. Replace it per D3.

### P0-6 Empty states with actions (S)
- **Basis & revisions:** the empty card has text only. Add a **"Create assessment draft"** button inline.
- **Compare runs:** "Save at least two runs" → add **"Save current run"** and, with demo data, show a populated comparison.
- **Studies:** "No saved studies" → a **"Start study from current inputs"** button already exists; also add "Open demo study".
- **Saved snapshots (sidebar):** call them **"Saved runs"** consistently, and show the project and date.

### P0-7 Demo workspace seed (M) — see D2
- `scripts/seed_demo_workspace.py --database <path>` creates a reproducible demo dataset through the public API only, so records are genuine. The UI action "Load demo workspace" starts a server-side seed into a separate file.
- **Contents:**
  - project "Demethanizer revalidation 2026" with drafts for CD1-1 (inside) and AB1-1, saved runs (supplied toughness, then indexed KIR), a scenario study varying depth, and a through-wall run of a recategorized flaw;
  - project "Example 9.5 training" with a run that includes leak-before-break and a fatigue-growth record.
- Acceptance: Compare, Studies, Basis & revisions and reports all have content right after seeding.

### P0-8 Demo script (S)
- `docs/DEMO_SCRIPT.md`, a 10–15 minute storyline:
  1. Home → open project.
  2. Inputs.
  3. Run → FAD.
  4. Applicability.
  5. Trace and report (print/PDF).
  6. Compare two runs.
  7. Study plot.
  8. Tools: through-wall and LBB.
  9. Development area: verification, decisions register.
- Include talking points for the "not for acceptance" status and the open engineering decisions.

---

## P1 — strongly recommended

### P1-1 Visual consistency (M)
- **Native selects** are unstyled (system font, square border) next to styled inputs on every form. Style `select` like `.input-wrap` across Assessment, Method, Material, Applicability and all tools.
- **Stress-profile chart** (Calculation trace, Material & stress): the SVG scales with card width, so at 1440 px the axis text is about 30 px ("Stress (psi)" dominates). Fix the viewBox and font sizing, or cap the chart height.
- **Number formatting:**
  - K values mix ksi√in (results) with psi√in (Kmat input), e.g. "15.613 ksi√in" next to "53,523.100 psi√in". Show K and Kmat in the same unit on a page.
  - Trim spurious precision ("16,500.0000 psi", "53,523.100"): a significant-figure policy per quantity.
- **Flaw geometry card:** the diagram is static. Show the actual a, c, t proportions (and a through-wall or infinite variant), or label it clearly as illustrative.
- **Long explanatory paragraphs** at the top of every card (Method, COA, tools): reduce to one line plus an expandable "Method notes" disclosure (D3).

### P1-2 Applicability tab length (M)
- The page is about 5,400 px tall at desktop: two long columns of evidence forms and check cards. Show a **summary** first (counts, blocking items, the Level 2 literal checks). Collapse each evidence form behind "Record review", and group the check cards into Satisfied / Requires review / Not satisfied with filters.

### P1-3 Header and status (S)
- The page title keeps the template name ("Example 9.5") even inside a project draft. Show **Project › Draft/Run name**, with the template as a subtitle.
- **Export JSON** looks disabled until a run is saved; add a hint or hide it until available. Show **Print report** next to Save when a saved run exists.
- Footer text ("Calculation complete · partial result · not saved") → a clear save-state indicator near the Save button.

### P1-4 Tool tabs as a product (M)
- Pre-fill sensible demo defaults where a value is required (modulus E is blank in the COA, LBB tab and LBB card). Label any default as **"typical, edit for your material"**.
- Add "Use assessment inputs" consistently, and **"Save to project"** for tool results. They are stateless today, so in a demo nothing persists.
- Give results a short summary sentence (e.g. "Critical through-wall length 2.35 in; LBB flaw 2.60 in is outside the envelope") above the detail tables.

### P1-5 Report polish (M)
- Audit the printed calculation and study reports: cover block with project, equipment and engineer; table of contents; page numbers; consistent units; method-notes appendix; decisions-register reference.
- Check the PDF output for each crack type (surface, infinite, through-wall, LBB).

### P1-6 Mobile and tablet (S)
- At 390 px the sidebar stacks above the page and the tab bar scrolls. Add a collapsible sidebar (hamburger) and a compact tab/menu bar; test at 768 px as well.

---

## P2 — nice to have

- **P2-1** Dark theme pass (tokens already exist for part of the UI).
- **P2-2** Keyboard shortcuts (Run: Ctrl/⌘+Enter; Save: Ctrl/⌘+S) and visible focus states on custom controls.
- **P2-3** Onboarding tour (3–4 steps) for first launch.
- **P2-4** In-app changelog ("What's new in 0.36") sourced from increment docs.
- **P2-5** Branding: a product name decision, favicon and logo refresh, an About dialog.

---

## Constraints to keep while doing this

- Immutable records stay immutable; archive/delete per D1 only.
- Every result keeps the disposition `not_evaluated`; nothing in the demo polish may imply equipment acceptance.
- Browser runs only through `bash scripts/verify-browser.sh`; a disposable `FFS_DB_PATH` for every Python run; the demo database must never be `data/workbench.sqlite`.
- UI changes update the browser specs (tab names will change under P0-3).
- New engineering-relevant choices go into `docs/ENGINEERING_DECISIONS_REGISTER.md`; republish the register page.
- Shell note for scripts: `cp` and `rm` are aliased to interactive; use `command cp -f` / `command rm -f`.

## Suggested order and rough size

1. D1–D4 decisions (owner).
2. P0-1 project management.
3. P0-7 demo seed.
4. P0-3 navigation.
5. P0-2 home.
6. P0-4 development area.
7. P0-5 stale content.
8. P0-6 empty states.
9. P0-8 demo script.

That is about 6–8 working days for P0. P1 is another 5–6 days, and P2 is optional.
