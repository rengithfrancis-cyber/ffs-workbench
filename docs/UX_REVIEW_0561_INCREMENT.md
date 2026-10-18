# User-perspective demo walkthrough and fixes — application 0.56.1

Application **0.56.1**; coverage inventory **1.42.1** (metadata only). Engine 0.30.0, all calculators, applicability register 0.19.0, report templates and record formats are unchanged. All changes are in `web/app.js` wording and defaults.

**Owner request (2026-10-17):** walk the demo workspace as a human engineer would, and make sure there are no issues or inconsistencies, the figures are correct, the example templates are relevant and it is user-friendly.

Implemented by Claude as the temporary development owner. The walkthrough checks the author's own product; it is not an independent review.

## 1. The walkthrough

A fresh demo workspace was seeded in a scratch database and served by a scratch server, then walked with a scripted browser session as a user would:

- **Home**, with all ten projects, the recent runs and the example templates.
- **One saved draft from every project** (Demethanizer CD1-1 through-wall, Example 9.5, PTB-14 CC-2, SP-1, PL-1, EM-1, NZ-1, BR-2, RG-1): the Assessment tab with the flaw figure, and Method & coefficients.
- **The workspace tabs** on CD1-1: Applicability, Material & stress, Remaining life, Calculation trace, Basis & revisions, Compare runs, Studies.
- **All thirteen tool tabs.**

30 full-page screenshots were inspected (`.work/verification/ux-review-0561/screens/`), with **zero browser console errors**.

**Confirmed good:**
- Every flaw figure matches its case: 9B.15 (Example 9.5), 9B.11 (through-wall), 9B.14 (360° circumferential, outside), 9B.23 (sphere inside), 9B.2(a) (plate), 9B.3(a) (embedded), 9B.27 (nozzle corner), 9B.32 (bolt), 9B.28(a) (ring toe), each with the entered dimensions and the right configuration caption.
- The example templates (Example 9.5 and the eight Demethanizer source cases) are listed consistently on Home and in the sidebar, and each demo project description matches its runs.
- Unit switching, the input labels per geometry (used/unused fields), the applicability banner and the prototype disclaimers read correctly.

## 2. Defects found and fixed

| # | Finding | Fix |
|---|---|---|
| U1 | The **page header** showed the template's method (KCSCLE1/KCSCLE2) for every draft, even when the assessment was a ring, bar, bolt, nozzle, embedded, plate, sphere, circumferential, through-wall or infinite selection — e.g. RG-1 read "… / KCSCLE1" while the whole page was about KRCSCCL1. | A single `activeMethod()` helper now feeds both the header subtitle and the Method & coefficients title. Verified in the live demo for all nine geometries (KRCSCCL1, KBSC, KNCC2, KCECCL, KCTCL, KCSCCL1, KSSCCE1, KPTC, KCSCLE1/2). |
| U2 | The Method & coefficients note said "Coefficient lookups for the **circumferential tables** are recorded with the run" for every alternative geometry, including bolts and rings. | Reworded: "Automatic coefficient lookups for the selected geometry are recorded with the run (calculation record)." |
| U3 | The **Ring-stiffened crack tool** defaults showed floating-point noise ("1.04700000000000", "27.4052250000000") when derived from a non-round thickness. | The derived defaults are rounded to 1e-6. The other tools derive by exact halving/quartering and were clean. |
| U4 | Every sidebar draft was labelled "Revision N · **partial solver**" — undefined jargon. | Now "Revision N · not evaluated", the disposition language used everywhere else. |

**Regression:** `tests/browser/ring-engine.spec.cjs` now asserts the header names the active method (KRCSCCL1), covering the `activeMethod()` chain.

## Checks (implementation verification)

The full Python, JavaScript, contract and browser runs, with counts, are recorded in `docs/evidence/ux-review-0561.json`.

## Observations kept, not changed

- Opening a demo draft shows "Run to calculate" until the engineer runs it; the immutable saved runs are reached from the Records strip and the Saved-runs list. That is the designed draft/record split.
- The Flaw characterization (9.3.6) card appears for geometries where c is unused (360°, bar); it stays generic and NOT RECORDED there.
- The tool-tab row is long (13 tools). Grouping it is a possible P1 polish item, recorded in DEMO_READINESS_TODO.md.
