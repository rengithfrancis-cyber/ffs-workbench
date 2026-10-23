# Assessment finder, catalog and search — application 0.99.27

Application **0.99.27**, engine 0.61.0 (unchanged), schema 13 (unchanged), coverage inventory **2.0.24**, finder catalog **1.0.0**.
Delivery step 1 of [ASSESSMENT_FINDER_BEDROCK_HANDOFF.md](ASSESSMENT_FINDER_BEDROCK_HANDOFF.md) (Codex design, owner-accepted
23 October 2026): the catalog and a searchable prototype. **No model is called**; the Bedrock-backed guided interpretation is step 2.
Register row EDR-H66. Implementation verification by the implementing author, not independent review; review is requested in
[CODEX_REVIEW_REQUEST_09927.md](CODEX_REVIEW_REQUEST_09927.md).

## What changed

| Part | Change |
|---|---|
| `backend/finder.py` (new) | The versioned catalog (185 entries) and deterministic search. Route entries (77) are **generated from the solution guide** by running every declaration it accepts, so the catalog restates no eligibility rule; each keeps the fact values for which the guide offers it. Curated entries: 22 calculator tools and assessment workflows (with the workspace tab and whether they need an open assessment), 11 Annex 9D residual stress clauses (from `residual_clause`), 3 unsupported combinations with their alternatives, 8 out-of-scope damage types (Parts 4–13), the 9 published examples and the 55 worked samples. Every source is resolved against the coverage inventory with its implementation and qualification status. |
| Search | Exact identifiers (solution codes, clauses, `Table 9B.22`, route, tool and sample ids); words with a curated synonym list and one-edit typing correction; filters for component, crack form, orientation, stress input and objective (extent, cracked surface and weld under "More facts"). Words only **suggest** facts; a suggestion counts once the user confirms it. Conflicting words are returned as a question, never resolved by ranking. |
| Labels | **Matches confirmed facts**, **Needs information** (the facts the route depends on that are not confirmed are listed), **Tool only**, **Unsupported combination**. A fact is "depended on" when the guide offers the route for only some of its values, or when the route it opens changes with it (the cracked surface of a cylinder or sphere surface crack). |
| `GET /api/finder`, `POST /api/finder/search` | Read-only; signed-in like every other route in accounts/production mode. Request model `FinderSearch` (`extra='forbid'`): query ≤ 500 characters, enumerated facts, limit ≤ 50; a firm or scope field is refused (422). Nothing is stored. |
| Web | A **Find the right assessment** card on Home and a link in the start dialog open the finder dialog: search box, fact filters, one question at a time with **I don't know**, labelled result cards with sources and statuses. A late answer never replaces a newer query; changing a fact clears the results. |
| Destinations | **Start assessment…** opens the existing start dialog with the route's declaration and the confirmed facts. The facts the finder did not establish (and the weld at the flaw) are highlighted and listed, and **Start stays disabled until the user ticks that they checked them**. No numbers carry over. The recorded solution-selection reason notes the finder catalog version and entry. **Open tool** opens the tab in the open workspace, or a blank calculator session (no project, no draft, no example values); the remaining-life and fatigue-growth workflows, which work on an open assessment, offer the start dialog instead. **View example** and **Open worked sample** use the existing flows. |

## Decisions (EDR-H66)

- The guide stays the only route rule: the finder enumerates it and re-checks the merged declaration before offering Start; the start dialog re-fetches the guide and the calculation's `selection_record` still refuses a mismatch.
- Unknown is a first-class value. The start dialog's selects always hold a value, so the finder marks the unestablished ones and requires an explicit check; it does not trust the dialog's defaults (AF-02).
- A through-wall crack with a remaining-life or fatigue-growth objective is an unsupported combination (the existing `through_wall_selected` refusal), with leak-before-break and crack opening area offered instead; the remaining-life and growth workflows are excluded for it.
- Private templates are **not** searched (handoff: "ship the curated catalog first"); the catalog states `private_templates: deferred`.
- Provenance uses the existing solution-selection reason text, not a schema change; the full provenance record (model and prompt versions, confirmed declaration) comes with step 2.

## Not in this step

Bedrock (adapter, structured output, partial interpretation, usage limits, Terraform permissions), the 40-prompt evaluation set and the
PE trial in beta (beta's stand-up is tabled by the owner; Codex's R-40–R-44 on the pipeline are open). The finder is search-only and
must remain usable when the model is later disabled, throttled or unavailable (AF-09).

## Verification

`tests/test_assessment_finder.py` (21 tests): every route entry is the guide's candidate with the guide's status for its declaration;
every sample route, tab, example and sample destination exists; every source resolves to the inventory with matching statuses;
exact lookups, typing errors and the handoff's seed cases (vessel, nozzle, through-wall remaining life, fillet toe, repair-weld
embedded flaw, arbitrary stress, Charpy, general corrosion); a correction changes the candidates; injected text cannot produce an
entry outside the catalog or a start the guide does not offer; three identical searches rank identically; the API bounds and refuses
unknown fields; searching saves nothing. `tests/browser/assessment-finder.spec.cjs` (5 tests): suggestions are not facts and nothing
matches until confirmed, one question at a time with I don't know; the through-wall remaining-life restriction with its alternatives;
a route start requires the unestablished facts to be checked, carries no example values and records the finder in the selection
reason; a tool opens blank from Home with nothing saved; a delayed answer does not overwrite a newer query.
