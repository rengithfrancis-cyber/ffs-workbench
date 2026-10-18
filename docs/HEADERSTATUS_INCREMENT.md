# Header and status (P1-3) — application 0.65.0

Application **0.65.0**. Backend, engine, inventory and all saved-record formats are unchanged — a frontend status increment (web/index.html, web/app.js, web/styles.css).

**Owner context:** P1-3 from docs/DEMO_READINESS_TODO.md ("header and status", sized S), the next queued demo-readiness item after P1-7.

## What changed

1. **Save-state chip.** A chip beside the Save/Run buttons states the record state at a glance: **DRAFT SAVED** (open draft, no pending edits), **UNSAVED EDITS** (amber; draft with pending edits), **RESULT NOT SAVED** (amber; calculated in the example workspace without saving), **SAVED RUN** (the shown result is an immutable record). It replaces reliance on the footer line ("Calculation complete · partial result · not saved") without removing it.
2. **Export JSON tooltip.** The disabled Export button now explains itself ("Run the calculation first — JSON export needs a result") and, once enabled, names what it downloads. The Calculation-record and Engineering-report links continue to appear in the top bar when a saved run exists.
3. **Template in the subtitle.** When a draft or saved run carries its own title, the subtitle appends "Template: <example name>", so the page shows Project (breadcrumb) › Draft/Run (title) with the source template identified — the structure P1-3 asked for.

## Checks (implementation verification)

- **Browser:** `tests/browser/workflows.spec.cjs` asserts the chip through the draft → run transition (DRAFT SAVED → SAVED RUN), both Export tooltips and the Template subtitle; the full suite re-run covers every other view.
- **Full counts and freeze:** see `docs/evidence/headerstatus-0650.json`.

## Known limits

- The chip reflects the four workspace record states only; study-case and development views keep their own status lines. P1-1, P1-2, P1-4 and P1-6 remain open.
