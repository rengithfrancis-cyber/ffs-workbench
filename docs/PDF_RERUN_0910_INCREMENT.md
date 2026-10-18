# Server-side PDF and record re-run — application 0.91.0

Application **0.91.0**, engine 0.42.0 (unchanged), workspace schema 10 (unchanged), coverage inventory 1.66.0 (version only).
First increment of phase E of [PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md) (owner: "go ahead").

## What changed

### Server-side PDF (backend/pdf.py; EDR-H24)

- `.pdf` endpoints for the engineering report, the calculation record, the tool-run report, the study report, the project report
  and the re-run report. Each renders the same HTML the browser prints and prints it with headless Chromium
  (`--print-to-pdf`, no header or footer), so the PDF is the printed document: the engineering report's Letter sheets become
  pages one to one.
- The renderer is found automatically: `FFS_PDF_BROWSER`, a Playwright Chromium build, Google Chrome or Chromium, or
  `chromium`/`google-chrome` on PATH. `GET /api/pdf/status` says whether one is present. Without one the PDF endpoints answer
  503 with that message; the browser's Print / Save as PDF remains.
- The policy print gate (0.85.0) and the review marks apply to PDFs exactly as to the HTML. Nothing is stored.

### Record re-run (backend/rerun.py; EDR-H25)

- `GET /api/rerun/{assessment|tool_run|study}/{id}` validates the stored request with today's models, calculates it with
  today's engine and compares the stored and current results leaf by leaf: changed values (with the relative change), added
  and removed leaves, and identity fields (fingerprints, hashes, engine version) listed apart.
- A key-quantity table leads (solution, engine version, Lr, Kr, Kmat, FAD status, cut-off, applicability, disposition for a run;
  the status fields for tool runs and studies).
- A request today's engine refuses is reported as not re-runnable with the reason.
- `/report` renders the comparison as a page and `/report.pdf` as a PDF. Nothing is written: the stored record is unchanged
  and the re-run is neither a new record nor a review.

### Web form

The topbar of a saved run gains *PDF ↓* and *Re-run ↗*; tool-run records and saved studies gain the same pair; the project
menu gains *Project report PDF ↓*.

## Checks (implementation verification — not an independent review)

- `tests/test_pdf_rerun.py` (4): the leaf comparison; re-runs that are identical, changed (a record saved with an older result)
  and refused, the unchanged stored record, the 404s, tool runs and studies; the 503 without a renderer; every report as a
  PDF with the engineering report's page count equal to its sheet count on Letter, and the policy print gate on PDFs.
- Browser `pdf-rerun.spec.cjs`: the PDF link and response, the re-run page.
- Python 683, JavaScript 62, contracts 9, browser 132 on the final tree. See `docs/evidence/pdfrerun-0910.json`.

## Next

0.92.0 data and deployment: PostgreSQL option, backup and restore, deployment recipe, queued studies, SSO on the local identity.
