# Variable-amplitude fatigue growth and rainflow counting — application 0.30.0

Application **0.30.0**; crack growth calculator **1.2.0**; rainflow counter **1.0.0** (new); coverage inventory **1.16.0**. The engine (0.16.0), register (0.11.0), report template (1.0.11), SQLite schema and archives are **unchanged**, so no fixture was regenerated.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review.

## Choosing this increment

The 0.29.0 report named two candidates: further Annex 9D residual-stress joints, or variable-amplitude growth. A source check and a web search on 2026-10-16 decided it.

- **Directly specified in the source.** 9.5.1.1(e) (PDF 475) says crack growth "is typically done using a numerical algorithm that explicitly increments the crack growth for some repeated block of representative service loading", and that "load blocks may be developed … using the rainflow or other cycle-counting method". Annex 14C.3.1 (PDF 1449–1450) gives the rainflow procedure step by step (ASTM E1049 three-point method with reordering).
- **Standard practice.** A real spectrum is translated into blocks of constant-amplitude reversals, with rainflow counting identifying the equivalent cycles ([eFatigue, variable amplitude](https://efatigue.com/variable/); [NIST NBSIR 86-3055](https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nbsir86-3055.pdf)). The same sources note that block-sequence retardation and acceleration exist. The source does not specify a retardation model; it only cites the Annex 9A references.
- **The remaining 9D joints are less usable now.** Spheres and heads, tanks, nozzle corner joints and tee joints (9D.7–9D.11) serve geometries the engine cannot assess yet. Repair welds (9D.12) are the one exception and stay a candidate.

**Decision:** repeated-block variable-amplitude growth with Annex 14C rainflow counting, using linear summation and no retardation.

## What changed

### Load block (growth 1.2.0)

`GrowthSettings.blocks` is an optional list of up to 500 steps `{cycles, min_factor, max_factor}`, with 0 ≤ f_min < f_max ≤ 1 as fractions of the full primary (assessment) load. Residual and secondary stresses stay constant. For each step at each crack tip:

- ΔK = (f_max − f_min)·K_P
- R = (f_min·K_P + K_SR)/(f_max·K_P + K_SR)
- the rate comes from the chosen law, with each step's own R-dependent threshold

The block rate is the **cycle-weighted mean** Σ nᵢ·(da/dN)ᵢ / Σ nᵢ. That is linear summation, with no load-interaction (retardation or acceleration) effects. Integration still uses adaptive Heun steps in cycles. Results add a `loading` record: the steps, cycles per block, blocks completed and the source. Constant amplitude is the special case of one step from f_min to 1, and its results are unchanged.

Because f_max ≤ 1, enter the assessment inputs at the highest load in the spectrum. The FAD stop check at full load then bounds every step. With both `blocks` and a nonzero `min_load_factor`, the request is refused rather than one being silently ignored.

### Rainflow counting (Annex 14C.3.1)

`backend/ffs/rainflow.py` and `POST /api/rainflow` follow 14C.3.1.2:
- STEP 2: reorder to start and end at the absolute maximum (periodic history).
- STEP 3: keep only peaks and valleys.
- STEPS 4–12: the X/Y range comparison (Eqs. 14C.60/14C.61), counting range Y and removing its two points.

The source records each cycle's range. The two closing points are kept as well, so each cycle becomes a load step with its own R. Identical cycles are grouped into steps, largest range first.

### Infinite-length cracks in growth

Since 0.29.0 the growth calculator would have failed on an infinite-length request, because it read a surface ("edge") point that doesn't exist. Now an infinite crack grows **in depth only** with the deepest-point ΔK. c is unchanged, the a/c = 1 limit doesn't apply, and the Table 9B.12 coefficient requirement is waived because Table 9B.10 is used.

### UI

The **Fatigue growth** tab gains **Cyclic loading** (constant amplitude, or variable amplitude with a repeated load block) and a block editor (add/remove steps). A load-history box with **Count cycles into block · Annex 14C** fills the steps and records the block source. The result summary shows the step count, cycles per block and blocks completed.

## Interpretations (need engineering approval)

1. Linear summation, no retardation: generally conservative for overload-type spectra, but not established for every sequence.
2. Load factors scale the primary loading only; residual and secondary stresses are constant through the block.
3. Rainflow cycles are full cycles of a periodic history (14C.3.1 with reordering). The history order is user supplied; STEP 1 asks for the worst-case sequence when it is unknown.

## Inventory 1.16.0

- 9.5.1.1 is `partial`, for item (e).
- The 9.5.1.2 note now covers variable amplitude and infinite-length cracks.
- Annex 14C is outside the Part 9 inventory and is cited in the code and results.
- Counts: 809 not implemented, 211 partial, 592 mapping pending, 24 reference only, 16 implemented pending review.

## Verification (implementation verification)

Recorded in [evidence/load-spectrum-0300.json](evidence/load-spectrum-0300.json).

- **`tests/test_load_spectrum.py` (9 tests):**
  - The ASTM E1049 repeating-history example gives ranges 3, 4, 7 and 9.
  - The 14C.3.1 count agrees with an **independent four-point stack count** on 300 random histories.
  - Constant-amplitude histories with intermediate points.
  - The block rate as a hand-computed weighted mean, with the governing step and per-step Barsom thresholds.
  - Validation refusals.
  - A one-step block reproduces constant amplitude (1e-9).
  - **A closed-form check:** for Paris without threshold or residual stress, a block of 10 cycles over 0–1 and 90 cycles over 0.25–0.75 gives a life equal to the constant-amplitude life × 100/(10 + 90·0.5³), within 1e-6.
  - Infinite-crack growth is depth-only.
  - The rainflow API, including its 422 refusal.
- **Browser, new scenario in `crack-growth.spec.cjs`:** switch to a load block, count an 8-point history (block 2×[0,1], [0.3,0.8], [0.5,0.6]), check the note and source, run (less growth than constant amplitude), refuse f_max = 1.5 with a 422, and check the 390 px layout.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **337 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`, final run after a CSS and wording fix: start **2026-10-16T14:22:42.906Z**, 137.6 s, **82 passed**, 0 skipped/unexpected/flaky, **82 empty browser-error logs**. The run before that fix had also passed 82/82.

## Open

- Load-sequence (retardation) models, which the source leaves to the Annex 9A references.
- Separate cycling of secondary stresses.
- 9D.12 repair-weld residual profiles.
- The Level 3 assessment and leak-before-break.
