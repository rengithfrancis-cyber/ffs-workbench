# Remaining-life comparison and circumferential COA — application 0.25.0

Application **0.25.0**; crack growth calculator **1.1.0**; COA calculator **1.1.0**; coverage inventory **1.11.0**. The assessment engine (0.15.0), register (0.10.0), report template (1.0.10), SQLite schema and archives are **unchanged**.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review.

## 1. 9.5 remaining life: numerical comparison only

**Source reading** (supplied 2021 PDF 475–477): subcritical crack growth is a **Level 3** assessment, referred to a knowledgeable engineer (9.5.1.1(g), 9.5.1.2). STEP 6 accepts continued operation only if all of these hold:
1. the cycles to the limiting flaw size, with an in-service margin, exceed the required period;
2. growth is monitored by a validated technique;
3. the observed rate is below the predicted rate;
4. upsets are avoidable;
5. a through-wall limiting flaw meets leak-before-break.

Only condition 1 is numerical, so only condition 1 is calculated.

The growth result now carries a `remaining_life` block:

| Growth stop | Status | Cycles to limiting size |
|---|---|---|
| FAD point leaves the envelope (STEP 5) | `limiting_size_reached` | the growth cycles |
| a/t > 0.8, recategorization to through-wall (9.3.6.6, STEP 5) | `limiting_size_reached` | the growth cycles |
| target cycles or below threshold | `not_reached_within_target` | at least the cycles run |
| a/c = 1 or a solution-domain error | `indeterminate` | not determined |

With **required operating cycles** and an **in-service margin factor** (≥ 1, user-supplied; the source sets no value), the numerical criterion is:
- `numerically_met` when cycles ≥ required × margin;
- `not_met` when a limiting size was reached first;
- `not_determined` otherwise.

Conditions 2–5 and the Level 3 assessment are listed as **not evaluated**, and the disposition stays `not_evaluated`. The 9.5.1.3 alternative (ASME VIII-3 KD-4) is not implemented.

## 2. Circumferential through-wall COA (9E.2.2)

| Item | Source (PDF) | Implemented |
|---|---|---|
| Pressure | Eq. 9E.10 (861) | COA = H0·pRo²/(Ro² − Ri²)·2πc²/E |
| Membrane and through-wall bending | Eq. 9E.14 | (σm·H0 + σb(H0 − 2H1))·2πc²/E |
| Global bending moment | Eq. 9E.19 | H5·Mx·Ro/((π/4)(Ro⁴ − Ri⁴))·2πc²/E, with Mx in lbf·in or N·mm |
| H = (A0 + A1λ + A2λ²)/(1 + A3λ + A4λ² + A5λ³) | Tables 9E.3/9E.4 (867–868) | As printed; Ri/t > 100 uses 100; linear interpolation in Ri/t is a project choice; Ri/t < 1 refused |

### Source labelling, resolved on evidence

Tables 9E.3/9E.4 label their three row groups **Hp, H0, H1**, while table note 1 and Eqs. 9E.10–9E.21 use **H0, H1, H5**. The printed c → 0 limits identify the groups:

| Group | Inside surface (Table 9E.3) | Outside surface (Table 9E.4) | Identified as |
|---|---|---|---|
| First ("Hp") | → (Ri/Ro)² | → 1 | H0 |
| Second ("H0") | → about 0 | → 1 | H1 |
| Third ("H1") | → (Ri/Ro)³ | → 1 | H5 |

Fit scatter against the limits is up to 3.1 % for H0 and H5 (inside, small Ri/t). The inside H1 tends to 0.0009–0.08 rather than exactly 0. The mapping is recorded in the dataset and in each result.

### Transcription

The text-layer parse of all 252 coefficients was cross-checked with OCR. The one difference was an OCR-dropped minus sign (outside, Ri/t = 3, A4); the rendered page shows −4.1762E-02, matching the text layer. Dataset `table_9e_3_4_2021.json`, SHA-256 `2a8eb871…6451`.

The COA tab gains an orientation selector and the moment field; the result table shows H0/H1/H5 for circumferential cracks. A moment entered for a longitudinal crack is refused.

## Inventory 1.11.0

- 9E.2.2 and 9E.2.2.1–9E.2.2.3 are `partial`.
- Equations 9E.10–9E.21 are `partial`.
- Tables 9E.3/9E.4 are `implemented_pending_review`.
- 9.5.1.2 is `partial`.
- Counts: 833 not implemented, 173 partial, 610 mapping pending, 24 reference only, 12 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/remaining-life-coa-0250.json](evidence/remaining-life-coa-0250.json).

- **`tests/test_crack_growth.py` (+2):** every remaining-life status and criterion, the margin validation, and an engine-coupled run.
- **`tests/test_coa.py` (+3):**
  - The row-group limits for all 42 rows; the confirmed sign.
  - Eqs. 9E.10, 9E.14 and 9E.19 by hand at both surfaces, with superposition.
  - Moment refusal for longitudinal cracks.
  - SI scaling (×25.4²) with a converted moment.
- **Browser:** circumferential COA with a moment in `coa.spec.cjs`; the remaining-life inputs and summary in `crack-growth.spec.cjs`.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **309 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`: start **2026-10-16T07:22:38.066Z**, 130.5 s, **79 passed** on the first run, 0 skipped/unexpected/flaky, **79 empty browser-error logs**.
- Transcription evidence: `.work/verification/remaining-life-coa-0250/circ-ocr-crosscheck.json`, `circ-tables-text.json` and `circ-table-parse.log`.

## Open

- The Level 3 assessment, STEP 6 conditions 2–5, and leak-before-break (9.5.2).
- Variable-amplitude loading.
- Sphere COA (9E.2.3) and the moment-orientation effects (9E.1.2.5).
- A source correction for the table labels.
