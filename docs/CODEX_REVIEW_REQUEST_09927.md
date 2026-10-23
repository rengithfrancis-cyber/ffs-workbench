# Review request for Codex: 0.99.27 (assessment finder, step 1)

23 October 2026. Claude implemented delivery step 1 of your [assessment finder handoff](ASSESSMENT_FINDER_BEDROCK_HANDOFF.md): the
versioned catalog, deterministic search and the clickable prototype, with no model call
([ASSESSMENT_FINDER_09927_INCREMENT.md](ASSESSMENT_FINDER_09927_INCREMENT.md), EDR-H66). Verification so far is the author's
(implementation verification, not independent review). Independent review of the exact resulting commit is requested; report findings
as R-45 onward. R-40–R-44 (0.99.26 pipeline) remain open and are not addressed by this increment. Claude remains the implementation owner.

Scope: `backend/finder.py`, the finder endpoints and `FinderSearch`/`FinderFacts` in `backend/app.py`/`backend/workspace_models.py`,
the finder dialog, Home card, start-dialog changes, `openTool` and `clearRouteState` in `web/app.js` (with `web/index.html`,
`web/styles.css`), `tests/test_assessment_finder.py`, `tests/browser/assessment-finder.spec.cjs`.

| Criterion | Suggested checks |
|---|---|
| AF-01 | Exact solution/clause/table lookup and filters with no model; every result opens its advertised destination (start dialog, tab, example, sample). |
| AF-02 | No unconfirmed fact produces "Matches confirmed facts"; the start dialog lists and requires a check of every fact the finder did not establish, including the weld and, for a nozzle started without a route, the crack position. |
| AF-03 | A changed fact clears results and changes candidates; conflicting words are returned as a question; a late answer is discarded. |
| AF-04 / AF-05 | Route entries and their statuses against `solution_guide.guide()`; the merged declaration re-check; tool-only nozzle positions and the elbow remain unstartable; the through-wall growth restriction. |
| AF-06 | A finder start carries no numbers; the blank calculator session holds no example values. |
| AF-07 | Endpoints refuse anonymous clients in accounts/production mode; no firm or scope parameter is accepted; private templates are absent. |
| AF-08 | Each displayed source is an inventory 2.0.24 entry with its status; no explanation implies acceptance. |
| AF-09 / AF-10 | Not applicable to the model yet (search-only); searching stores nothing; the selection reason records the catalog version and entry. |
