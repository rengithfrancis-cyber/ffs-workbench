# Enterprise language for engineering-firm users — application 0.96.0

Application **0.96.0**, engine 0.44.0 (unchanged), engineering report template 2.23.0, workspace schema unchanged, coverage inventory 1.73.0 (version only).
Owner request (2026-10-18): "I want to give this product to engineering firm as an enterprise SaaS product. Thoroughly go through the UI
and make the description for the engineering audience in these different companies and remove anything that creates confusion."

## Decision register

- **EDR-H33** — what engineering-firm users see: shared display rules, the Verification & administration area and the reworded
  screens (below). Neutral: presentation only; values and stored records are unchanged.

## What changed

### Display rules (backend/ffs/data/display_rules.json, backend/display.py)

One list of `[pattern, replacement]` rules, used by the server for every report (HTML and PDF, through `ReportHTML`) and by the
web app for every screen (`displayClean` on each render, and a mutation observer for text written afterwards, such as figure
captions, tool results and status messages). The app receives the rules from `GET /api/journey`. Stored records keep their
original text; only what is shown and printed changes.

| Shown before | Shown now |
|---|---|
| Register IDs, e.g. `(EDR-C40/C41)`, `per EDR-H12` | removed (the Engineering basis page is the register) |
| Page numbers of one PDF copy, e.g. `(PDF 772, printed 9B-248)`, `Figure 9B.33 · PDF 772` | removed; clause, table, figure, equation and printed-page references stay |
| "Supplied API 579-1 …", "supplied 2021 copy", "publication status unverified", "provisional source", "pending independent review" | the standard named plainly; the source-status caveat is stated once, on the Verification page |
| "not implemented" | "outside the scope of this tool" / "not available in this tool" |
| "the template's cylinder …" (meaning the published example) | "the cylinder …" |
| "prototype" | "calculation record" / "this tool" |
| Version tags such as `(0.89.0)`, owner-instruction notes | removed |
| "FOR ASME COMMITTEE USE ONLY" footer notes, "Owner confirmed publication status is unknown", slide-deck provenance (`Sample.pptx, slides 1–6`) | removed |
| "Supplied 2021 …" | "API 579-1:2021 …" |

Clause numbers such as `(9.4.4)` are kept (the version-tag rule matches only `0.xx.y`).

### Screens

- Status strip and footer state what the tool does — Level 2 crack-like flaw calculations to API 579-1/ASME FFS-1:2021 Part 9,
  Annexes 9A–9F, with every source and assumption recorded — and that the fitness-for-service decision remains with the assessing
  engineer.
- **Verification & administration** replaces "Development & verification": Verification, Engineering basis, Release checks,
  Standard coverage, Policy & checklist, Materials library, Accounts, Audit log. The development tracker and changelog are no longer
  shown; release checks are labelled calculation & server tests, interface logic tests and end-to-end scenarios, and described as
  automated checks of the implementation, not an independent validation.
- **Standard coverage** lists the governing standard, the PTB-14 worked examples and the plant case study, and a "Before production
  use" list for the firm: confirm the edition and errata applied, verify the engineering-basis entries (those marked "verify first"
  first), review the interpolation of the tabulated solutions, run the firm's own benchmark cases, and purchase the standard.
- Published examples are called examples, not templates ("template" now means only the user's own saved templates); demo wording
  removed ("Fill typical values", "Load the recommended policy"); solution guide chips read NOT AVAILABLE; About no longer shows the
  database file.
- Printed traceability tables (Table 9.3, cylinder coefficient and pressure-solution lookups) keep the dataset and source hashes, the
  table range and the interpolation, and no longer print the publication-status and publication-note rows (the records keep them).
- Engineering report: "Engineering calculation package — fitness-for-service acceptance NOT EVALUATED"; status "Calculation record —
  not an equipment acceptance".
- Demo workspace reseeded with the reworded policy name and material label.

## Proof

- `tests/test_display_rules.py`: the rules clean every sample form and are idempotent; clause numbers are kept; Node applies the same
  rules with the same result; `/api/journey` serves them; every seeded demo project, study and assessment report is free of register IDs, PDF page numbers,
  "not implemented", "prototype", "template's", the committee-use footer, owner notes, slide-deck provenance and version tags.
- Report tests now expect the printed (cleaned) form of stored text; the tool-run completeness test compares each stored value
  through the same rules. A screen-by-screen text crawl of the demo workspace (home, start dialog, every assessment and tool tab, every
  administration tab, About, every project report) found no remaining internal terms.
- Python, JavaScript units, API contracts and the full browser suite: see `docs/evidence/enterprise-0960.json`.

These are implementation checks by the implementing author, not an independent review.
