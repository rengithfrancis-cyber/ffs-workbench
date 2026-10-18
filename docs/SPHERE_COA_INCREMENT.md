# Sphere crack opening area (9E.2.3) — application 0.26.0

Application **0.26.0**; COA calculator **1.2.0**; coverage inventory **1.12.0**. The assessment engine (0.15.0), register, report template, SQLite schema and archives are **unchanged**.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review.

## What changed

The COA tab adds **Meridional crack in a sphere (9E.2.3)**. With the longitudinal and circumferential cylinder cases already present, all three Annex 9E COA procedures are now covered.

| Item | Source (PDF) | Implemented |
|---|---|---|
| Pressure | Eq. 9E.22 (862) | COA = Hp·pRo²/(Ro² − Ri²)·2πc²/E |
| Membrane and through-wall bending | Eq. 9E.26 | (σm·H0 + σb(H0 − 2H1))·2πc²/E |
| Hp, H0, H1 | Tables 9E.5/9E.6 (869–870) | **Eighth-order polynomials** H = A0 + A1λ + … + A8λ⁸, λ = 1.818c/√(Ri·t); rows at Ri/t = 3, 5, 10, 20, 60, 100. Ri/t > 100 uses 100; Ri/t < 3 refused; linear interpolation in Ri/t is a project choice. |

### Transcription and checks

- **Text layer:** all 324 coefficients parsed.
- **OCR cross-check:** six cells were missed or shifted by OCR. All six were confirmed on the rendered pages to equal the text layer: inside H0 at Ri/t = 3 (A2, A3), inside H1 at 60 (A7), outside Hp at 3 (A5, A6) and outside H1 at 5 (A3).
- **c → 0 limits:** A0 agrees with the printed limits for every row. Hp is within 1.5 % of Eq. 9E.24 inside and 1 % of Eq. 9E.23 outside; H0 inside matches (Ri/Ro)² within 1.5 %; H1 inside is below 0.025; outside H0 and H1 are within 1.5 % of 1. The table labels (Hp, H0, H1) match the equations here, unlike Tables 9E.3/9E.4.
- **Dataset:** `table_9e_5_6_2021.json`, SHA-256 `0779998b…7e4f`.

### Project limit on λ (not printed)

The source gives no λ range for these polynomials, and polynomials diverge. Probing every row (`.work/verification/sphere-coa-0260/lambda-behaviour.txt`):
- every Hp/H0/H1 stays positive and increasing (beyond λ = 2) up to **λ = 8.96**;
- the Ri/t = 3 fits turn negative near λ = 10 (for example inside Hp at Ri/t = 3 is −24 at λ = 10).

The calculator therefore refuses **λ > 8** with an explanatory message. This is labelled a project limit, recorded in the dataset and stated with each result; it is not presented as a source rule.

## Inventory 1.12.0

- 9E.2.3, 9E.2.3.1 and 9E.2.3.2 are `partial`.
- Equations 9E.22–9E.30 are `partial`.
- Tables 9E.5/9E.6 are `implemented_pending_review`.
- Counts: 828 not implemented, 185 partial, 601 mapping pending, 24 reference only, 14 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/sphere-coa-0260.json](evidence/sphere-coa-0260.json).

- **`tests/test_coa.py` (+2):**
  - Limits for all 36 rows; the OCR-missed cells.
  - Eqs. 9E.22 and 9E.26 by hand with the polynomial at both surfaces.
  - The λ limit: allowed at 0.999 × 8, refused at 1.001 × 8.
  - Ri/t < 3 refusal; moment refusal.
- **Browser:** `coa.spec.cjs` runs the sphere case and checks the clause, equations and table label.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **311 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`: start **2026-10-16T07:29:42.190Z**, 130.2 s, **79 passed** on the first run, 0 skipped/unexpected/flaky, **79 empty browser-error logs**.
- Transcription and λ evidence: `.work/verification/sphere-coa-0260/` (`tables-text.json`, `ocr-crosscheck.json`, `table-parse.log`, `lambda-behaviour.txt`).

## Open

- Engineering approval of the λ ≤ 8 limit and of Ri/t interpolation.
- Leak rate and leak-before-break, which use the COA.
