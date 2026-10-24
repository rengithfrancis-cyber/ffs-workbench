# UI review package U6: production navigation — application 0.99.40

Application **0.99.40**, engine 0.65.0 (unchanged), schema 14, coverage inventory **2.0.36**. Package U6 of
[the UI remediation plan](CLAUDE_UI_REMEDIATION_PLAN.md), closing it: every finding of the review is fixed
([UI_REMEDIATION_STATUS.md](UI_REMEDIATION_STATUS.md)). Register row EDR-H81. Implementation verification by the implementing author, not
independent review. Navigation only; no calculation changes.

| Recommendation | Change | Evidence (`tests/browser/navigation-09940.spec.cjs`) |
|---|---|---|
| **IA-01** | Home keeps projects, recent runs, one New assessment and templates. The 55-card sample gallery, the hard-coded "Open an example" button and the published-examples card left Home; the sidebar's permanent source-example list became three destinations: **Learn** (the 55 worked samples, grouped and searchable), **Reference** (the nine exact source reproductions with their fixed basis; not templates) and **Tools** (the 21 calculators, searchable). Each has a deep link (`#learn`, `#reference`, `#tools`) and browser back/forward. In an assessment the calculator tabs fold behind a **Tools** toggle; they show when a tool is active or the user opens them | Desktop and 390 px: Home has no sample or example launchers and no horizontal overflow; each destination lists its items; search filters Learn; back returns Home; `/#reference` opens Reference; the toggle shows and hides the calculators; a tool opened from Tools shows its row |
| **IA-02** | Templates sit on Home beside New assessment, each with its route, units, revision and author. Finder search of private templates stays deferred and is not claimed | SI template shows "SI units · revision 1" |

Example, sample and tool ids, deep links into records, saved calculations and archives are unchanged; the browser test fixtures open
examples through Reference and samples through Learn.
