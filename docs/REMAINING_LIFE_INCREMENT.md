# Remaining-life workflow (9.5.1) — application 0.44.0

Application **0.44.0**; engine **0.24.0**; remaining-life workflow **1.0.0** (`backend/ffs/remaining_life.py`); engineering report template **2.2.0**; coverage inventory **1.30.0**. The applicability register (0.13.0), SQLite schema 4 and the study/archive envelopes are unchanged.

**Owner request (2026-10-17):** "go ahead with the remaining-life workflow", item 2 of [the gap analysis](PART9_GAP_ANALYSIS.md).

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. Workflow

A new assessment tab, **Remaining life · 9.5.1**, adds an optional `remaining_life` block to the assessment request. The engine grows the crack from the assessment size, and the result is saved with the run like the LBB and component blocks.

| 9.5.1.2 | Implementation |
|---|---|
| STEP 1 | The assessment's numerical Level 2 FAD at the initial size. Level 3 (9.4.4) is not implemented (EDR-C35). The remedial measures considered (9.6) are recorded. |
| STEP 2 | Mechanism (9.5.1.1(a)) and growth model, with the data source and the service environment. Both are required text. |
| STEP 3 | The future operating conditions considered (text), plus the loading model. Cyclic mechanisms use primary-load factors (constant amplitude or a repeated load block). Time-dependent mechanisms use a sustained primary-load factor. Residual and secondary stresses are constant. |
| STEP 4 | Depth grows with the deepest-point rate and length with the surface-point rate (Heun integration, adaptive blocks). A 360° or infinite-length crack grows in depth only. |
| STEP 5 | The FAD at every size with automatic Table 9.3 ξ. Growth stops when the point leaves the FAD, a/t exceeds 0.8 (9.3.6.6), or K exceeds the upper limit of a time-dependent law. |
| STEP 6 | Life in cycles or hours (and years) versus the required life times the margin: numerically met, not met or not determined. The monitoring plan is recorded; conditions (2)–(5) are listed as not evaluated. |
| STEP 7 | The next-inspection guidance and the recorded monitoring plan. |

**Mechanisms:**

| Mechanism | Law |
|---|---|
| Fatigue | 9F.5.2 laws and the Table 9F.4/9F.5 presets (air), as in the growth tool |
| Corrosion fatigue | User constants for the environment (tabulated air data refused, 9F.5.1.4(b)). Optionally, a superimposed stress-corrosion term per cycle: the time law at the block's peak K times the cycle duration (EDR-C33). |
| Stress corrosion cracking | 9F.171 da/dt = D1·K^n1, 9F.172 da/dt = D2·t^n2 (t = t0 + elapsed), 9F.173 da/dt = D3, applied for Kth ≤ K ≤ KIC. KIC defaults to the assessment Kmat (EDR-C34). |
| Hydrogen assisted cracking | 9F.174 da/dt = D·K^n for Kth ≤ K ≤ KIC-H (KIC-H required) |

**K for time-dependent growth:** K = f<sub>s</sub>·K<sub>P</sub> + K<sub>SR</sub> (EDR-C32).

**Units:**
- Rates: in/cycle or mm/cycle, and in/h or mm/h.
- K: ksi√in or MPa√m.
- Unit switch: constants and thresholds are converted when the assessment units change.

**Applies to:** longitudinal semi-elliptical cracks (automatic Table 9B.12/9B.13 coefficients), infinite-length cracks, and circumferential cracks (0.43.0). Through-wall cracks are refused (that is the 9.5.2 case). The FAD with automatic Table 9.3 ξ is required. The "Run assessment with remaining life" button switches on what the workflow needs.

## 2. Reports and demo

**Engineering report.** It adds a remaining-life section:
- STEPs 1–7 with the recorded law, data, environment, loading, sizes, stop reason, life and the STEP 6 comparison;
- a chart of depth and half-length against life;
- selected rows of the growth history;
- a remaining-life row in the Results Summary.

These values are shown as recorded (they are integration results, not substituted equations).

**Calculation record.** It adds a "Remaining life · 9.5.1" section with the full growth history.

**Demo.** The Example 9.5 benchmark project gains "Example 9.5 · remaining life (fatigue, 9.5.1)". It uses Table 9F.5 welded upper-bound data, a two-step load block, 2,000 required cycles and a margin of 2.

## Decisions recorded

EDR-C32 to EDR-C35: the K definition, the corrosion-fatigue superposition, the law limits and the scope of the workflow.

## Checks (implementation verification)

- **Python:** `tests/test_remaining_life.py`, 11 tests.
  - Eq. 9F.172 against its closed form (0.2 % at the default step), with second-order convergence for a finer step.
  - Eq. 9F.173 constant rate and the threshold.
  - 9F.171 with n = 0 equals 9F.173.
  - Fatigue identical to the existing growth tool (cycles, size, stop and criterion).
  - HAC stops at KIC-H, and SCC uses Kmat by default.
  - Corrosion-fatigue superposition shortens the life and has no effect above Kth.
  - The STEP 6 criterion table, and the refusals.
  - A circumferential crack.
  - Saved run, engineering report and calculation record.
  - Records without the block are unchanged.
- **Integrator:** `crack_growth.integrate` gains an optional time argument for 9F.172. The existing growth tests are unchanged.
- **Browser:** `tests/browser/remaining-life.spec.cjs` checks:
  - fatigue (FAD stop, chart, STEPs), then SCC in hours;
  - save, the engineering report and the Assessment summary card;
  - reopening the run with its options, and the 390 px layout.
- **Fixtures:** the 0.23.0 saved-study fixture is archived as `engine-0230`.
- **Full counts and freeze:** see `docs/evidence/remaining-life-0440.json`.

## Known limits

- **Not implemented:**
  - the Level 3 assessment;
  - the 9.5.1.3 alternative (ASME VIII-3, KD-4);
  - the temperature-adjusted fatigue forms (9F.137–9F.139, 9F.142/9F.143);
  - the trilinear, Forman, NASGRO and Collipriest laws;
  - the 9F.5.7 unit conversions of user data;
  - embedded cracks.
- **Not modelled:** retardation, load-sequence effects and crack initiation elsewhere.
- **Studies:** a study case with this block re-runs the growth for each case.
- **The stand-alone Fatigue growth tool remains** for quick previews.
- **Disposition:** stays not evaluated.
