# Fatigue crack growth (9F.5.2) — application 0.24.0

Application **0.24.0**; crack growth calculator **1.0.0**; coverage inventory **1.10.0**. The assessment engine (0.15.0), register (0.10.0), report template (1.0.10), SQLite schema and archives are **unchanged**: no existing calculation, fingerprint or record changes.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review.

## Scope

A new **Fatigue growth · 9F.5** tab grows the current assessment's surface crack under constant-amplitude cycling and reports the growth history. It is a stateless calculator (`POST /api/crack-growth`): nothing is saved, and no remaining-life acceptance (9.5) is concluded (`disposition: not_evaluated`).

### Laws (supplied 2021 PDF 900–902)

| Law | Equations |
|---|---|
| Paris | 9F.134 |
| Paris with threshold | 9F.135/9F.136 |
| Modified Paris, welded joints | 9F.140/9F.141 (requires ΔKth) |
| Walker | 9F.144–9F.146 (m = 0 reduces to Paris); threshold applied to ΔK |

Not implemented: the temperature-adjusted forms (9F.137–9F.139, 9F.142/9F.143), trilinear and bilinear, Forman, NASGRO, Collipriest, and Division 3 models.

### Data presets (PDF 919–920)

Read from the rendered tables. Each unit system uses its own printed table.

| Preset | Table | C, n (US: in/cycle, ksi√in · SI: mm/cycle, MPa√m) | ΔKth |
|---|---|---|---|
| Barsom martensitic | 9F.4/9F.4M | 6.60E-9, 2.25 · 1.36E-7, 2.25 | 6.37(1 − 0.85R) ksi√in · 7.0(1 − 0.85R) MPa√m |
| Barsom ferritic-pearlitic | 9F.4/9F.4M | 3.6E-10, 3 · 6.89E-9, 3 | same |
| Barsom austenitic | 9F.4/9F.4M | 3.00E-10, 3.25 · 5.61E-9, 3.25 | same |
| Welded joints, upper bound (99.5 %) | 9F.5/9F.5M | 1.33E-9, 2.75 · 2.60E-8, 2.75 | 1.82 · 2.00 |
| Welded joints, mean (50 %) | 9F.5/9F.5M | 7.40E-10, 2.75 · 1.45E-8, 2.75 | 2.18 · 2.45 |

Every SI constant equals its US counterpart converted (×25.4 / 1.0988ⁿ) within 2 %. One exception is recorded: the printed mean-weld thresholds 2.18 ksi√in and 2.45 MPa√m differ by 2.3 % after conversion. Custom constants can also be entered; they convert with the unit system.

## Model (project choices, recorded with every result)

- **Cycling:** the primary loading (pressure, or the primary stress polynomial) cycles at constant amplitude between f_min·load and the full load; residual and secondary stresses are constant. At each tip ΔK = (1 − f_min)K_P and R = (f_min·K_P + K_SR)/(K_P + K_SR).
- **Growth:** depth grows with the deepest-point ΔK and half-length with the surface-point ΔK. The coefficients (automatic Table 9B.12) are re-evaluated at each size, which is why automatic coefficients are required. With a FAD, it is re-evaluated at full load with automatic Table 9.3 ξ.
- **Integration:** Heun's method (second order) with adaptive cycle blocks, limiting each block's change to Δa ≤ k·min(a, t) and Δc ≤ k·c (default k = 0.01).
- **Stop conditions:**
  - target cycles;
  - no growth (both ΔK at or below threshold), reported as below threshold with the target cycle count;
  - a/t = 0.8 or a/c = 1, reached exactly by a final partial block;
  - a solution-domain error;
  - the FAD point at full load leaving the envelope, reporting the last size inside it.
- **Refused:** example or manual coefficients, manual ξ, and a recorded 9.3.6 characterization (the grown size replaces it).

The source's cautions are stated with each result: growth data must represent the material and environment (9F.5.3.1), and thresholds may not apply with residual stress (9F.5.2.1).

## Inventory 1.10.0

- 9F.5.2.2, 9F.5.2.3, 9F.5.2.4, 9F.5.3.5 and 9F.5.3.6 are `partial`.
- Equations 9F.134–9F.136, 9F.140, 9F.141 and 9F.144–9F.146 are `partial`.
- Tables 9F.4, 9F.4M, 9F.5 and 9F.5M are `implemented_pending_review`.
- Counts: 840 not implemented, 156 partial, 622 mapping pending, 24 reference only, 10 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/crack-growth-0240.json](evidence/crack-growth-0240.json).

- **`tests/test_crack_growth.py` (8 tests):**
  - **Closed form:** the integrator alone, against the analytic Paris life for a constant geometry factor (n = 3), matches within 2e-4 both to a limit and at a target cycle count. Error falls as the square of the block size; it is 4e-5 at the default.
  - Below-threshold behaviour.
  - Every law by hand, including Walker with m = 0 and m = 0.4.
  - The Barsom R-dependent threshold in both systems.
  - Preset values and US/SI consistency, including the recorded mean-weld threshold difference.
  - Engine-coupled initial ΔK and R.
  - Depth-limit stop with step convergence: 0.02 vs 0.002 blocks agree within 0.5 %.
  - FAD-outside stop at the last in-envelope size; below-threshold stop; target-cycles stop.
  - Refusals; API.
- **`tests/browser/crack-growth.spec.cjs`:** short run from the assessment, initial ΔK against the trace, welded-joint preset to the FAD limit with the table cited, result cleared after an input change, and 390 px layout.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **304 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`, final run: start **2026-10-16T07:12:05.197Z**, 130.5 s, **79 passed**, 0 skipped/unexpected/flaky, **79 empty browser-error logs**.
- The first run (07:09:16Z) also passed 79/79. Its screenshot showed the preset select overflowing the card on desktop, which was fixed in `web/styles.css`; that run is kept as `browser-run1-results.json`. The screenshot shows the welded-joint upper-bound run reaching the FAD limit after 9,070 cycles (a 0.2 → 0.22561 in, c 1.6 → 1.60147 in).

## Open

- Variable-amplitude and block loading; environment-specific data (9F.5.3.7–9F.5.3.10, SCC, HAC).
- Temperature-adjusted laws.
- The 9.5 remaining-life procedure and its acceptance.
