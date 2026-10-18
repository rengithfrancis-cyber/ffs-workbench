# Code-figure schematics and engineering report — application 0.38.0

Application **0.38.0**; coverage inventory **1.24.0** (application version only). The engine (0.20.0), applicability register (0.12.0), study report template (1.0.12), calculators, SQLite schema 4 and saved-record formats are **unchanged**, so no fixture was regenerated. New components: flaw figures **1.0.0** and engineering report template **1.0.0**.

**Owner request (2026-10-16):** "I want the demo to show images based on the choices they pick according to the ASME code and then generate a report similar to Demethanizer_Model-low-bound-indexing-method as output."

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review.

## What changed

### Flaw figures that follow the selections (`backend/figures.py`, `POST /api/flaw-figure`)

Each figure has three panels:
- **A · Orientation:** the shell with the crack on the inside surface (hidden line), the outside surface or through the wall. It is drawn longitudinal or circumferential, finite or full length, with the opening stress (hoop or axial) and the pressure.
- **B · Figure convention:** the dimensioning convention of the applicable code figure (wall bands about the centre line, Ri, t, 2c, a and x from the cracked surface). For a circumferential through-wall crack it is a ring section.
- **C · Crack plane to scale:** the entered a, c and t drawn at one scale, with the a/t, a/c and t/Ri values. A wall much thicker than the crack is truncated and labelled as truncated.

How the selections map to the figure and solutions (2021 text; figures on PDF 756–759, clause titles 9B.5.x and 9C.5.x):

| Selection | Figure | Stress intensity | Reference stress |
|---|---|---|---|
| Finite surface crack, longitudinal (inside or outside) | 9B.15 (PDF 759, printed 9B-235) | KCSCLE1 (9B.5.10) / KCSCLE2 (9B.5.11) | RCSCLE1 / RCSCLE2 |
| Infinite-length surface crack, longitudinal | 9B.13 (PDF 757) | KCSCLL1 (9B.5.4) / KCSCLL2 (9B.5.5) | RCSCLL1 / RCSCLL2 |
| Through-wall, longitudinal | 9B.11 (PDF 756) | KCTCL (9B.5.1) | RCTCL |
| Through-wall, circumferential | 9B.12 (PDF 756) | KCTCC1 (9B.5.2) / KCTCC2 with moment (9B.5.3) | RCTCC1 / RCTCC2 |

Where the figures appear:
- **Flaw geometry card (Assessment tab):** it replaces the static drawing and redraws when a, c, t, Ri, crack length, crack type or the template surface change.
- **Through-wall and Infinite-crack tool tabs:** each gets its own figure. Switching the through-wall orientation to circumferential draws Figure 9B.12.

The drawings are original and follow the code conventions; nothing is copied from the standard (EDR-H07). On the Through-wall tab, the basis text now cites the clause pages and the figure page separately. Previously it gave the clause pages as if they were the figure page.

### Engineering report (`backend/engineering_report.py`)

- **Saved run:** `GET /api/assessments/{id}/engineering-report`, opened from **Engineering report ↗** in the top bar.
- **Project:** `GET /api/projects/{id}/report`, opened from **Project report ↗** on the Home card and in the project ⋯ menu.

The layout follows the Demethanizer reference report: blue title bands, label/value tables and a "Step N.." sequence. The order is:
1. **Cover** (project report only): standard, equipment, prepared by, contents, generated time, software versions and the prototype status.
2. **Table of contents.**
3. **Crack-Like Flaw #⟨draft⟩** for the latest run of each draft:
   - the details table (level, project, equipment, flaw details, solutions, geometry, parent component);
   - the flaw figure;
   - the stress profiles;
   - the **Results Summary**;
   - STEPs 1, 3, 4–12.
4. **⟨study⟩, Parametric Study** for each saved study in the project:
   - the flaw identifier link and the varied input;
   - a FAD with numbered Base (+) and Edge (×) points;
   - a table of each point's varied value, Lr, Kr at the base and Kr at the edge.

**Worked equations (KCSCLE2 finite surface branch).** The report writes each step as an equation with the values substituted:
- KIR/KIC with Tref (9F.47/9F.45);
- Pm and Pb (9C.4/9C.5), λa (9C.19), Mt (9C.8), Ms (9C.18), α (9C.86), g (9C.32), σref (9C.85) and Lr (9.11);
- the interpolated A0/A1 table; G0/G1 (9B.189/190), Q (9B.15), M1–M3 and N1–N3 (9B.267–272), and G2–G4 at the base and edge (9B.275–280);
- KI^P and KI^R (and KI^S when a secondary profile exists) at the base and edge (9B.193);
- aeff and ceff (9.13 or 9.14 by constraint), Φ0 (9.12), KJ (9.15), X (9.16), ξ from Table 9.3 with its interpolation corners, Φ (9.17) and Kr (9.18);
- the FAD (Eq. 9.22) with each Kr compared to its envelope value.

All equation numbers were checked against the 2021 text (STEP 10 on PDF 471 was rendered and inspected).

**Reproduction guard (EDR-H08).** Every substituted result is recomputed from the recorded inputs, coefficients and profiles. It must match the saved engine output within a relative 10⁻⁶; if any value differs, the report withholds the equations and shows only the recorded values. Other branches (KCSCLE1 example and pressure, infinite length, through-wall) show the recorded trace, K values and interaction results.

**Wording.** A FAD point is reported as **"Inside FAD envelope"** or "Outside FAD envelope", never "Acceptable". The disposition stays **Not evaluated**. Part 3 brittle fracture, LOSS/FCA and tensile strength are shown as not evaluated or not recorded rather than inferred.

### Demo workspace

The Demethanizer project now reproduces the reference report's lower-bound method:
- **Toughness:** KIR indexed to the printed Tref (−13.3 °F for CD1-1, −12.82 °F for AB1-1);
- **Constraint and lookups:** plane-stress effective dimensions, automatic Table 9B.12 and Table 9.3 lookups;
- **Studies:** 10-point measured-depth studies over the source ranges, 0.0268–0.1 in for CD1-1 and 0.0228–0.1 in for AB1-1.

The CD1-1 draft has three runs; the latest returns to the reported depth. The demo script adds the figure and report steps.

## Reproduction of the reference report

The CD1-1 values match the source report (printed pp. 17–25) to the printed digits:

| Quantity | Source | Engineering report |
|---|---|---|
| Kmat (KIR) | 27,632.62 psi√in | 27,632.62 psi√in |
| Pm / Pb | 28,210 / 3,692 psi | 28,210 / 3,692 psi |
| λa, Mt, Ms | 0.2412, 1.0218, 1.0006 | 0.2412, 1.0218, 1.0006 |
| σref, Lr | 29,494 psi, 0.7374 | 29,494 psi, 0.7374 |
| G0–G4 base | 1.1129, 0.6854, 0.5268, 0.4409, 0.3858 | identical |
| KI^R base / edge | 5,166.68 / 2,384.63 psi√in | 5,166.69 / 2,384.63 psi√in |
| ξ base / edge | 1.1826 / 1.1827 | 1.1826 / 1.1827 |
| Kr base / edge, Kr limit | 0.8414 / 0.3884, 0.8597 | 0.8414 / 0.3884, 0.8597 |
| Parametric Kr base, points 1 / 10 | 0.5317 / 0.9378 | 0.5317 / 0.9378 |

Differences:
- **KI^R base:** the 0.01 psi√in difference is rounding.
- **AB1-1 Kmat:** 27,626.89 against the printed 27,626.95. This is consistent with the source using an unrounded Tref (EDR-D07).

## Checks (implementation verification)

- **Python:** 392 passed (9 new in `tests/test_engineering_report.py`).
  - Figure and solution mapping for seven selections; well-formed SVG.
  - Dimension labels drawn to scale; FAD numbering.
  - The figure endpoint and its validation.
  - The CD1-1 values against the source report.
  - The substitution is withheld for a tampered record.
  - Outside-surface, SI and secondary-profile reproduction.
  - Recorded-steps fallback for Example 9.5, infinite and through-wall runs.
  - The seeded project report: sections, contents, parametric values, the empty project and 404.
- **Updated seed test:** the Demethanizer project now has 5 runs and 2 studies.
- **JavaScript:** 59 passed. **Contracts:** passed.
- **Browser:** `tests/browser/figures-report.spec.cjs`, 2 tests.
  - The figure follows depth, crack length and the through-wall orientation.
  - Engineering report from a saved run.
  - Project report from the Home card.
  - No horizontal scroll at 390 px.
- **Full suite:** **89/89** browser tests passed (start 2026-10-17T00:23:21Z). The first full run failed one existing assertion in `outside.spec.cjs`, which looked for the replaced card's capitalised "Outside" label; the assertion was updated to the new figure card. Frozen as `docs/evidence/figures-report-0380.json`.
- **Visual review:** rendered pages of all figure variants, the report and the parametric pages were compared with the reference PDF (pages 16–25).

## Known limits

- **Equation substitution covers KCSCLE2 only.** KCSCLE1, infinite and through-wall runs show recorded values only.
- **Contents and page numbers:** the contents lists sections with links, not page numbers. Printed pages are numbered by the browser's page footer where supported.
- **Figures:** circumferential surface cracks (9B.14/9B.16) are not drawn, because the engine does not implement them.
- **Out of scope:** the reference report's Section VIII Division 2 component pages and the Part 3 brittle fracture check are not reproduced.
- **Unchanged status:** engineering acceptance and publication status remain open; the disposition is `not_evaluated`.
