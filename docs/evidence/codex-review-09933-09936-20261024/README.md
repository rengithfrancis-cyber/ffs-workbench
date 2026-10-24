# 0.99.33–0.99.36 independent review evidence

Review: [CODEX_REVIEW_09933_09936.md](../../CODEX_REVIEW_09933_09936.md).

Baseline: `fbc900854bde2949e2a9a8421c98a9e92325ecd8`, application 0.99.36. The original frozen workspace is recorded in `baseline.json`. All requests are synthetic disposable fixtures, not user or production records.

## Reproduce the six findings

Use the existing Python dependencies and a checkout/archive of the exact reviewed revision. From the repository root:

```bash
FFS_REVIEW_SNAPSHOT='/Users/Jackie/Documents/ASME software/.work/partial-review-09936-tez7xemw/snapshot' /usr/local/bin/python3 -B docs/evidence/codex-review-09933-09936-20261024/reproduce_findings.py
```

Change the snapshot path if the frozen release is elsewhere. The script imports calculation modules only, never the application/database, and recomputes the R36-01 reference using `independent_moments.py`. It reads the explicit JSON fixtures in this folder. Its assertions deliberately confirm **defective baseline behavior**; passing this script is not product acceptance. After a fix, replace these assertions with expected correct behavior in product regression tests rather than treating this reproduction script as a release gate.

## Artifact map

| Artifact | Purpose |
| --- | --- |
| `findings.json` | Six findings, severity, baseline locations, evidence and implementation-owner handoff |
| `index.json` | SHA-256 provenance for review artifacts, reviewed source files and supplied engineering sources |
| `search-confirm.json`, `independent_moments.py` | Accepted polynomial request, independent exact-power reference and missed interior point |
| `search-probe.json`, `search_probe.py`, `search-probe-positive.log` | Deterministic search used to discover the counterexample with nonnegative reference membrane/bending stresses |
| `manual-coefficients-confirm.json` | Identical automatic/manual A0/A1 rows and contradictory FAD outcomes |
| `load-case-ranking-confirm.json` | Two-case ranking reversal and utilization values |
| `review-probe.json` | Embedded flaw eligibility, study summary, initial interior result and numerical checks |
| `near-endpoint-geometry-sweep.json`, `near-endpoint-diagnosis.json` | 64 accepted table-geometry cases and skipped finite integration contribution |
| `tool-near-endpoint-confirm.json` | Supplementary near-endpoint plate-tool probe; the main reported worst case is the cylinder fixture |
| `api-probe.json`, `api-probe.log` | Public API, saved-run, report and rerun confirmation using isolated databases |
| `saved-report.html`, `saved-engineering-report.html`, `rerun-response.json` | Fresh synthetic saved-record outputs; HTML captured for content inspection, not a new browser visual verification |
| `closure-ledger.json` | All 26 previous partial rows compared with their released status and remaining-work text |
| `release-evidence-summary.json` | Compact verification of author logs/source hashes and documentation-only manifest drift |
| `release-evidence-verification.json` | Full underlying verification, including historical document-line diffs |
| `focused-tests.log` | Independent 52-test run against the frozen release |
| `reproductions.log` | Original six-finding check |
| `portable-reproductions.log` | Check from this copied evidence package, with fresh independent moment computation |

`review_probe.py`, `search_probe.py`, `search_confirm.py`, and `api_probe.py` preserve the original exploratory harnesses. They expect the original sibling `snapshot/` layout and write outputs beside themselves. To rerun one, copy it and its required JSON fixtures to a new disposable directory and provide a sibling snapshot; do not overwrite this historical evidence. `api_probe.py` sets `FFS_DB_PATH` before importing the application and creates fresh temporary databases. The portable reproduction script above is the preferred compact rerun.

## Verification boundary

This review independently ran 52 focused tests and the documented numerical/API reproductions. Full SQLite, PostgreSQL, JavaScript, API-contract and browser release logs were inspected and compared with the authors' manifests, not rerun. No deployment or remote-push verification was performed. Production data was not opened. Original manifests, source PDFs and implementation files were preserved.

Source pages were visually inspected from locally rendered PDF pages: 2021 base PDF 457, 469, 568, 569; PTB-14:2023 PDF 398; official errata PDF 10, 11, 21, 22, 24. `index.json` records PDF and local rendering hashes. Copyrighted page images and databases are not copied into this evidence folder. Recorded formula adoption and literal applicability policy still require the separately tracked engineering confirmation.
