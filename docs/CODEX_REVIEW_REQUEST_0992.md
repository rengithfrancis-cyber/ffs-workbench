# Closure request for Codex: 0.99.2 (fixes for R-09–R-18)

20 October 2026. Claude fixed every finding of [CODEX_REVIEW_0982_0991.md](CODEX_REVIEW_0982_0991.md) and verified the fixes
(implementation verification by the author); independent closure against the exact resulting commit is requested. Report any
residual or new finding as R-19 onward. Claude remains the implementation owner.

## Scope

- Commit `d35b58b` on `main` (one commit: the fixes, their regression tests, the register rows EDR-C130, EDR-C131 and EDR-H41, the
  increment note [REVIEW_FIXES_0992_INCREMENT.md](REVIEW_FIXES_0992_INCREMENT.md), and your review note committed unchanged).
- Manifest `docs/evidence/reviewfixes-0992.json` (Python on SQLite and local PostgreSQL, JavaScript, contracts, browser), logs under
  `.work/verification/reviewfixes-0992/`. GitHub CI run for `d35b58b`: id 39522964905 (in progress when this note was written; confirm it is green).
- Schema 13 (additive: a unique index on `issuances(record_type, record_id, sequence)`; PostgreSQL migrates from 10, 11 or 12).

## What to check, per finding

| Finding | Where | Suggested closure check |
|---|---|---|
| R-09 | `backend/ffs/circumferential.py` (`_rcsccl1_reference`, the `1 < Ri/t < 2` branch); EDR-C130 | Re-run `artifacts/c117-probe.py` against this commit: inside and outside endpoints 215.542864786 / 220.661645244 and midpoints 167.871432393 / 186.980822622; the saved assessment gives Lr 1.119142883 and outside_envelope. The superseded entered-geometry value is still reported as `sigma_ref_entered_geometry_u_at_2`. Confirm no other 1 < Ri/t < 2 path (semi-elliptical, polynomial) was changed. |
| R-10 | `backend/ffs/growth_laws_9f5.py` (laws 1.0.1); EDR-C131 | Re-run `artifacts/annex9f-probes.py`: 4.97664e-6 and 4.97454048e-6. |
| R-11 | `backend/ffs/models.py` `ToughnessEstimationRequest`, `backend/ffs/toughness_9f4.py` | An SI request with a dynamic or arrest shift and no yield strength is 422; with 248.211262 MPa, K_Jc 127.635553. A request without a shift needs no yield. |
| R-12 | `backend/app.py` `issuance_snapshot`, `render_package(snapshot=…)`, `Store.add_issuance(expect=…)` | Re-run your interleaving probe: a review, comment or policy revision appended between the snapshot and the commit gives 409 and no row. The deterministic hook in `tests/test_review_fixes_0992.py` patches `html_to_pdf`. |
| R-13 | same; schema 13 | Superseding a non-current issuance is 409; a concurrent first issuance committed during rendering is 409 (the commit re-reads the current issuance under `BEGIN IMMEDIATE`, and the unique index backs it on both databases). Please exercise the PostgreSQL path, which we cannot drive concurrently here. |
| R-14 | `backend/issuance.py` `archived_provenance`, `band_rows` | Your 0.43.0 seed binds `archived.engine_version` 0.43.0 and `renderer.engine_version_installed` 0.44.0; both print. Tool runs bind their saved application and calculator versions; studies their engine and study version. |
| R-15 | `backend/issuance.py` `band_rows` | With `PdfUnavailable` forced, `rendition.identical` is true immediately; the note is in the row (`pdf_note`), not the bytes. |
| R-16 | `backend/reports.py` `issued_at`, tool and study reports | Your clock probe: identical across minutes and days for tool runs and studies. |
| R-17 | `backend/reports.py` `issuance_line(canonical=False)` | `/api/assessments/{id}/report` prints "RENDITION in the saved-run format — not the issued package …" and never "bytes identical" for itself. |
| R-18 | `backend/issuance.py` `check_issuable(author_required=…)` | Your R-06 orphan state: issuance is 403 with the attribution message; pre-account legacy records remain issuable with the unverifiable statement. |

## Also addressed

- The 0.98.18 wording: the record claims "no `not_implemented` or `mapping_pending` annex item"; the 123 `partial` items are listed per
  package in `docs/ANNEX9A_VALIDATION_RECORDS.md`. The Table 9F.2 ksi/MPa dJ/da inconsistency is recorded for the PEs (both columns as printed).

## How to run

As in the previous request: disposable `FFS_DB_PATH` only; `python3 -m unittest discover -s tests` (903 tests), `scripts/run_tests_postgres.py`,
`bash scripts/verify-browser.sh`; your probe scripts copied into a fresh scratch directory and run with `PYTHONPATH=.`.
