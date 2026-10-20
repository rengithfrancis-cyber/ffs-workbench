# Home templates card refresh — application 0.98.2

Application **0.98.2**, engine 0.44.0, schema 10, coverage inventory 1.81.0 (version only). No change to calculations, records,
reports, review rules or routes. Implementation verification by the implementing author. No new register entry: the change is a
screen refresh, not an engineering decision.

## What GitHub CI found on 0.98.1

`own-workflow.spec.cjs` failed on the GitHub browser job (run 39352338258; it had passed locally twice): after saving an assessment
template and returning Home, the "Your templates" card showed **0 saved** although the template had been created. The other five
jobs passed. The trace in the run's Playwright report shows `POST /api/templates` 201 followed by `GET /api/templates` 200 with the
new template in the body.

**Cause.** Saving a template reloads the list (`loadTemplates`) and the test, like a user, can open Home before that reload has
answered. Home rendered with the previous (empty) list, and when the reload answered nothing re-rendered the card. A fast machine
answered the reload before the click; the CI runner did not. The race dates from 0.95.0, when templates were added.

**Fix.** `loadTemplates` now refreshes the Home card in place when the list arrives, if the card is on screen. The test is unchanged.

## Verification

Manifest `docs/evidence/templatesrefresh-0982.json` (Python on SQLite and on a local PostgreSQL server with retained log, JavaScript,
contracts, full browser suite). The coverage inventory was regenerated for the version stamp only (1.81.0) with its integrity hash
updated; `docs/PART9_GAP_ANALYSIS.md` regenerated.
