# Multiple surface flaws (9.3.6.5) — application 0.23.0

Application **0.23.0**, engine **0.15.0**, study report template **1.0.10**, coverage inventory **1.9.0**. Register (0.10.0), SQLite schema and archive envelopes are unchanged.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review.

## Source

Supplied 2021 PDF 464–465 (9.3.6.5) and Figure 9.8(a)–(c) (PDF 495–497). The criteria are written as labels on the figure, which I read from the rendered pages.

| Rule | Implemented |
|---|---|
| (b)(1) characterize each flaw first | Each entered flaw must already be parallel to a principal plane, with its effective 2c and a. A grouped characterization must therefore use the perpendicular or Option 1 length method and measured depth. |
| (b)(2) alignment | Parallel planes spaced **≤ 13 mm (0.5 in)** are coplanar. Each unit system uses its own printed value. Chains of such planes are grouped together, the conservative reading. Projected flaws that overlap or touch combine into the inscribed rectangle: overall length, greatest depth. |
| (b)(3) combination, surface flaws | Figure 9.8(b), surface flaw #1: neighbouring coplanar surface flaws combine when **S ≤ max(0.5a1, 0.5a2)**. Each neighbouring pair is tested on its own dimensions, so chains of qualifying pairs combine. As (b)(3) permits, the enlarged flaw is not re-tested with its combined dimensions; a test records this behaviour. |
| (a), (c) | The result lists each resulting flaw. The source says independent flaws are analysed separately with the worst case governing, and that combination is not required for fatigue or SCC growth; both are stated as notes. |

Limits are inclusive, with a roundoff allowance (relative 1e-9) so that a measured gap exactly equal to the limit qualifies. Without it, 1.1 − 1.0 = 0.1000000000000001 would fail a 0.1 limit.

Not implemented: subsurface and clad-interface criteria (the d ≥ 0.4a and S ≤ a1-or-a2 cases of Figures 9.8(b)/(c)), non-aligned coplanar flaw geometry beyond length-wise neighbours, and the SIF/limit-load alternative in (d).

## Behaviour

- **Assessment → Flaw characterization → Multiple flaws · 9.3.6.5:**
  - Enter flaws as label, plane position, start, 2c and a, then **Group flaws**.
  - The read-only `POST /api/multiple-flaws` endpoint returns the resulting flaws, the rule applied to each and every pairwise check.
  - **Use as measured flaw** copies the chosen resulting flaw into the characterization draft with the group attached. The user then previews and applies it to a and c as usual.
- **The request records** `characterization.flaw_group` (flaws and selected index). The engine re-evaluates the group and requires the measured 2c and a to equal the selected resulting flaw; otherwise the calculation is refused with the expected values. Editing the measured length or depth, or the length or depth method, by hand drops the group link.
- **Reports** add a "Multiple flaws (9.3.6.5)" table with the entered flaws and the resulting flaws (selected marked), the coplanar spacing and the notes. The characterization clauses start with 9.3.6.5.
- **Unit switching** converts the flaw table and any recorded group.

The previous current fixture is preserved as `docs/fixtures/engine-0140-saved-study-response.json`.

## Inventory 1.9.0

- Clause 9.3.6.5 is `partial`, mapped to `backend/ffs/multiple_flaws.py`; 9.3.6.1 and 9.3.6.4 remain `not_implemented`.
- Counts: 849 not implemented, 143 partial, 630 mapping pending, 24 reference only, 6 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/multiple-flaws-0230.json](evidence/multiple-flaws-0230.json).

- **`tests/test_multiple_flaws.py` (6 tests):**
  - Coplanar spacing inclusive at 0.5 in, separate at 0.51 in, 13 mm in SI; chained planes.
  - Overlapping and touching projections.
  - Combination boundary exactly at 0.5·max a, and above it.
  - Chaining pairs, and the documented no-retest case.
  - Characterization record, mismatch refusal and Option 2 refusal.
  - API and report.
- **`tests/browser/multiple-flaws.spec.cjs`:** three flaws grouped into two resulting flaws, the selected one carried through preview, apply and calculation with the clauses recorded, and 390 px layout.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **296 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`, final run: start **2026-10-16T07:00:48.572Z**, 127.6 s, **78 passed**, 0 skipped/unexpected/flaky, **78 empty browser-error logs**.
- The first run (06:57:46Z) also passed 78/78, but its screenshot showed truncated values in the flaw table and an outdated card introduction ("multiple-flaw interaction not implemented"). Both were fixed (input widths in `web/styles.css`, wording in `web/app.js`), and the final run covers them. The first run is kept as `browser-run1-results.json`.

## Open

- Subsurface and clad-interface criteria, and branched networks (9.3.6.4).
- Engineering acceptance of the plane-chaining reading and of not re-testing combined flaws.
