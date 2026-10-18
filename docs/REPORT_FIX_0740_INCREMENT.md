# Codex review 0.68.0–0.73.0 fixes F1/F2 — application 0.74.0

Application **0.74.0**: engineering report template **2.10.0**, flaw figures **2.10.0**, tool-run report template **1.1.0** (backend/engineering_report.py, backend/figures.py, backend/tool_report.py). Engine (0.32.1), the Method B provider (1.0.0), every record format, every fingerprint and the browser UI are unchanged; the general Eq. 9.22 chart output is byte-identical.

**Owner context:** [the Codex review of 0.68.0–0.73.0](CODEX_REVIEW_0680_0730.md) confirmed two medium-severity report defects. Both are closed here; no numerical result changes.

## F1 — Method B records now print their own FAD and basis

- **Chart from the archived ordinates.** `fad_chart` takes an optional `curve`: a list of archived `[Lr, Kr]` ordinates is drawn as recorded, clipped to the recorded effective cut-off (`fad.lr_max`), with a straight segment to the cut-off only when it falls between two archived abscissae (`envelope_ordinates`). `None` keeps the general Eq. 9.22 sampling unchanged; `False` draws no envelope (used by studies whose cases do not share one curve). Nothing is recalculated.
- **Attribution.** For a material-curve record the FAD table labels Kr(max) with Eq. 9.19 (Eq. 9.20 endpoint) and the caption says the curve is the Level 3 Method B material-specific curve plotted from the archived ordinates with its fingerprint — never "FAD curve: Part 9 Eq. 9.22".
- **Recorded basis.** A new "Method B Material Curve — Recorded Basis" band prints metal, data type, conversion (Eqs. 2E.37/2E.38 or true-curve acceptance), σys/σuts/E/σf, Lr,max(material), the cut-off composition, the provenance text as entered, the curve reference, provider version and equations, the full curve fingerprint, the recorded notes and the uncertainty limitation (9.4.4.2 not performed, no Level 3 acceptance), followed by the entered-and-true stress–strain table in the page's stress unit.
- **Studies in the project report.** The parametric-study figure draws the archived curve only when every plotted case carries the same curve fingerprint (caption names it); all-general studies keep Eq. 9.22; a mix draws no envelope and the caption says why.
- **General and legacy reports unchanged:** same caption, same Eq. 9.22 row, same 121-point sampled curve.

## F2 — Tool-run reports print the complete stored payload

- The request section renders **every** stored field, nested settings included (a growth record's `calculation` block with its inputs/coefficients/FAD options and the `growth` block; a weight-function record's `stress_points`); the heading now says "complete".
- The result section keeps the scalar summary and adds "Result detail (complete, as stored)": growth history and remaining-life blocks, crack-front points with their per-point FAD values, lookup corners, reference-stress blocks, stress profiles and any other structured block. Arrays of rows print as full-width tables (stress profiles as Position/Stress); null fields print as "—".
- Floats print as their shortest round-trip text (`repr`), never rounded (the old `%g` lost digits beyond six significant figures). The FAD figure is drawn, and the fingerprint/tool key stay in the record header.

## Checks (implementation verification — not an independent review)

- **Python 594** (+11): `MethodBReportTests` saves the Codex benchmark (governing Kr between the material limit 0.8392 and the general ordinate 0.9685) and checks the equation label, caption, provenance, fingerprint, basis table and the **plotted data** — the governing marker lies outside the drawn envelope and the drawn Kr,limit/Kr pixel ratio matches the recorded ratio to 2 %, which the general curve would fail; SI parity (same limit, MPa labels); general report unchanged; project report with material, general and mixed studies. `EnvelopeHelperTests` cover clipping/interpolation and the three chart modes. `test_tool_runs` adds a leaf-walk over **all 16 tools**: every scalar in the stored request and result (and every key) must appear in the report; explicit growth/weight-function nested-value assertions; exact-float printing.
- **JavaScript 62; 9 contracts; full browser suite** on the final tree.
- **Full counts and freeze:** see `docs/evidence/reportfix-0740.json`.

## Known limits

- The tool-run report is an evidence document: complete and unrounded by design (EDR-H12), so it is longer and denser than the on-screen summary.
- The run report (`/api/assessments/{id}/report`) already printed the stored `curve_reference`; it has no chart and is unchanged.
- Register: EDR-C86 (Method B report representation), EDR-H12 (tool report completeness); C85 and H11 cross-reference this increment.
