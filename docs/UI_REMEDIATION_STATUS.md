# UI and applicability remediation — finding status

Closure ledger for [Codex's review of 0.99.31](CODEX_UI_APPLICABILITY_REVIEW_09931.md) and [the remediation plan](CLAUDE_UI_REMEDIATION_PLAN.md).
Each row names the increment that changed the behaviour and its evidence. "Fixed" means implementation verification by the implementing
author; independent closure review is separate. Updated with every package.

| ID | Pri | Finding (short) | Package | Status | Increment / evidence |
|---|---|---|---|---|---|
| UI-001 | P1 | Unit switch leaves newer material, FAD tensile, load-case and residual quantities unconverted | U1 | **Fixed** | 0.99.37: one dimension contract for every material provider, Annex 9D heat input/travel speed/mean radius, FAD tensile, library record, load cases, Method D, LBB and primary-profile basis (`web/property-options.mjs`); J-test and flow cut-off invariant in the browser (fails on 0.99.36) |
| UI-002 | P1 | Sample autofill copies source-unit numbers into other units | U1 | **Fixed** | 0.99.37: a worked sample starts locked to its units (like a template); a later unit change detaches the sample guidance; fill-in refuses another unit system |
| UI-003 | P1 | Load-case primary loads ignored by the selected solver | U2 | **Fixed** | 0.99.37: overrides go to the route's own load (plate/sphere/embedded stress, circumferential axial stress); an override the route does not consume is refused by perturbation, in the API and the form; each case records where its values went. Review plate case: case = direct 100 ksi result |
| UI-004 | P1 | Cylinder component check runs on a flat plate with a stand-in radius | U2 | **Fixed** | 0.99.37: refused by the engine without a cylindrical shell (inside radius and pressure in use); the checkbox is unavailable with the reason and an existing block shows a removal action |
| UI-005 | P1 | Ring methods accept incompatible crack geometry | U3 | **Fixed** | 0.99.38: ring routes only for the 360° circumferential inside toe crack (9B.9.1/9B.9.2); other declarations get a not-implemented row with the reason; the server refuses a contradictory selection (guide-based `selection_record`); sample-16/17 declarations corrected |
| UI-006 | P1 | Ring pressure methods offered for membrane/bending loading | U3 | **Fixed** | 0.99.38: ring routes take pressure only; membrane/bending, polynomial and force/moment are not offered; the note says ring surface stresses enter the reference stress only |
| UI-007 | P1 | Template start can undo the user's route selection | U4 | Open | |
| UI-008 | P1 | Opening an example does not fully clear the previous calculation | U4 | Open | |
| UI-009 | P1 | New assessment bypasses the unsaved-draft guard | U4 | Open | |
| UI-010 | P2 | Hole bore-surface vs corner cracks mapped wrongly | U3 | **Fixed** | 0.99.38: surface crack in the bore → KPHSC1, corner crack at the hole → KPHSC2; the corner label no longer says nozzle; sample-33 declaration corrected |
| UI-011 | P2 | Nozzle/tee lists call integrated methods TOOL ONLY | U3 | **Fixed** | 0.99.38: every 9B.8.3 / 9B.12.2 listed method is an assessment route (9B.14 families via the arbitrary-stress route, KCTCC1/2 via the circumferential through-wall route); no tool-only rows |
| UI-012 | P2 | Circumferential through-wall force/moment not offered | U3 | **Fixed** | 0.99.38: circumferential through-wall offers force and moment (zero pressure allowed); longitudinal force/moment still refused with its reason |
| UI-013 | P2 | Nozzle/tee lists ignore extent and location-implied orientation | U3 | **Fixed** | 0.99.38: listed methods filtered by the extent their shape implies and the orientation their code fixes; nozzle A/B and tee attachments set the orientation; a filtered-out list explains what the declaration needs |
| UI-014 | P2 | Residual menus expose server-refused combinations | U3 | **Fixed** | 0.99.38: `annex_9d_choices` derives the allowed weld/shell/direction/fit from the server guard itself and reaches the form through /api/input-relevance; refused options disabled, a saved refused value flagged; ring/fillet start-dialog joint is the tee |
| UI-015 | P2 | FAD selector shows Table 9.3 while state holds published_example | U5 | Open | |
| UI-016 | P2 | Annex 9I retained hidden after a route change | U4 | Open | |
| UI-017 | P2 | Generic assessments offer the example property preset | U5 | Open | |
| UI-018 | P2 | Eq. 9.23 selectable with an incompatible cut-off or Method B | U5 | Open | |
| UI-019 | P2 | Walker exponent not exposed or serialized | U5 | Open | |
| UI-020 | P2 | Busy state re-enables deliberately disabled controls | U5 | **Fixed** | 0.99.37 (needed by UI-003's locked fields): busy is an extra lock that releases only what it locked |
| UI-021 | P2 | Library E claimed applied but not used | U1 | **Fixed** | 0.99.37: explicit mapping to methods that take E at the assessment temperature; a test-temperature E is never overwritten; each claimed value compared |
| UI-022 | P2 | Outside reproduction drafts offer a refused Save as template | U5 | Open | |
| UI-023 | P2 | Template fetch failure shown as "0 saved" | U5 | Open | |
| UI-024 | P2 | Changed sample route keeps the sample guidance | U4 | Partly | 0.99.37 detaches it on a unit change; route/start-from changes in U4 |
| UI-025 | P2 | Finder offers remaining life for routes that refuse it | U3 | **Fixed** | 0.99.38: objectives stated per route by the guide (remaining life on surface cracks in cylinders, plates, spheres, at holes and the arbitrary families); a test runs every worked sample with remaining life to confirm |
| UI-026 | P2 | Ordinary words treated as exact internal IDs | U3 | **Fixed** | 0.99.38: a tool tab is exact only as `tool:<id>`; "ring" returns the ring routes, ring + remaining life returns none (correctly unsupported) |
| IA-01 | — | Production navigation: one New assessment, Learn, Reference, Tools | U6 | Open | |
| IA-02 | — | Template reuse as a first-class destination | U6 | Open | |
