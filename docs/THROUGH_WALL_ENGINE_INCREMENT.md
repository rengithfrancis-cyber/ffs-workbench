# Through-wall crack and leak-before-break in the main assessment — application 0.36.0

Application **0.36.0**; engine **0.20.0**; applicability register **0.12.0**; study report template **1.0.12**; coverage inventory **1.22.0**. The calculators (through-wall 1.1.0, LBB 1.1.0) are unchanged; SQLite schema 3 and the study/archive envelopes are unchanged.

Implemented by Claude as the temporary development owner. Checks are **implementation verification by the author**, not independent review. New decisions are recorded in the [engineering decisions register](ENGINEERING_DECISIONS_REGISTER.md) (EDR-C22, C23, D06, G16).

## What changed

### 1. Through-wall crack in the engine (`crack_type = through_wall`)

The **Crack type** selector in Method & coefficients (inside-surface templates) runs the KCTCL/RCTCL through-wall solution in the assessment engine, so results are saved, reported, compared and used in studies.

| Template | Loading |
|---|---|
| Example 9.5 (KCSCLE1, pressure) | Eq. 9B.159, Gp, crack-face pressure included; Pm = pRi/t, Pb = p/2 |
| Inside Demethanizer templates (KCSCLE2, polynomial) | Eq. 9B.157 with the membrane and bending equivalents of the primary polynomial (Eqs. 9B.4/9B.5) and crack-face pressure p |

- **Residual and secondary stress:** both profiles are reduced to membrane and bending equivalents the same way. K_residual and K_secondary are reported separately, as for surface cracks.
- **Points:** the **inside surface is reported as the base position and the outside surface as the edge position** (`location` = inside_surface / outside_surface), so existing FAD, ξ, study, plot and comparison machinery applies. The FAD effective length uses c at both points (`fad_length`).
- **Inputs not used:** the depth a is not used and is labelled as stored but unused, and the coefficient source is disabled. When the current characterization recategorizes the flaw, **Use recategorized c** applies ct (Eq. 9.10).
- **Refused combinations:**
  - outside templates;
  - manual A0/A1;
  - the Eq. 9B.187 mode;
  - "neglect small bending";
  - infinite length together with through-wall;
  - LBB together with through-wall;
  - fatigue growth of a through-wall crack.
- **Applicability (register 0.12.0):** through-wall mode requires the crack surface and crack shape declarations `through_wall`. The geometry and coefficient-binding rows check the Tables 9B.6/9B.7 domain (t/Ri 0.01–1, λ ≤ 9).
- **Report:** a **Through-wall crack influence coefficients** section (table corners and weights per surface, reference stress with Mt), surface-labelled points and G0/G1/Gp. The study report adds a Crack type row (template 1.0.12), and comparison records the crack type.

### 2. Leak-before-break inside a surface-flaw assessment (`lbb` options)

The **Leak-before-break · 9.5.2** card in Method & coefficients (modulus, plasticity correction, optional detectable leak area and basis) adds an LBB block to the result:
- **STEP 1** is this assessment's numerical FAD result for the existing surface flaw.
- **STEPS 2–4** use the LBB calculator with the assessment's resolved Kmat, yield, Lr cut-off and base constraint, and the loading reduced as in section 1.
- **Requirements:** it needs the current-input FAD with automatic Table 9.3 ξ; enabling it switches ξ to Table 9.3.
- **Display:** the Assessment tab shows an LBB card, and the report adds a Leak-before-break section with the 9.5.2.2 limitations.
- **Units:** SI runs convert lengths, stresses and toughness; a test checks US/SI equivalence.

### Records

- Options left at their defaults (`crack_length`, `crack_type`, `lbb`) are omitted from the calculation fingerprint and the scope fingerprint, so earlier payload shapes are unchanged.
- **Engine 0.20.0:** the 0.19.0 saved-study fixture is archived as `docs/fixtures/engine-0190-saved-study-response.json` and current fixtures regenerated. The archived-study reopen test now uses it.

## Decisions (need engineering approval)

- **EDR-C22, linearized polynomial loading.** For polynomial templates the through-wall K and LBB use the membrane and bending equivalents of the primary polynomial. A strongly non-linear stress distribution through the wall is represented only by its linear equivalent.
- **EDR-C23, residual and secondary profiles reduced the same way.**
- **EDR-G16, engine LBB settings.**
  - STEP 1 is this load case only.
  - The base-point constraint is used at both through-wall surfaces.
  - The resolved Kmat (supplied, indexed or Master Curve) is used for the through-wall crack.
  - The Master Curve size basis stays as entered for the surface flaw (see D06).
- **EDR-D06, Master Curve size correction.** The size correction uses 2c as the crack-front length for every crack type. For a through-wall crack the front length is nearer t, and for an infinite crack it is unbounded. This is existing behaviour, now recorded.

## Inventory 1.22.0

The 9B.5.1, KCTCL/RCTCL and 9.5.2 notes record engine use; status counts are unchanged from 1.21.0.

## Verification (implementation verification)

Recorded in [evidence/through-wall-engine-0360.json](evidence/through-wall-engine-0360.json).

- **`tests/test_through_wall_engine.py` (7 tests):**
  - Engine equals the stateless calculator for the pressure template: K, K_residual, Lr, Kr, and an effective length using c.
  - The polynomial template equals the stateless membrane/bending mode with Eqs. 9B.4/9B.5.
  - Refusals, crack-surface and crack-shape declarations, the coefficient-binding row (including out of range), and the growth refusal.
  - Default options keep the payload shape.
  - LBB: STEP 1 equals the assessment FAD status; Eq. 9.21; at the critical length Kr is on the FAD curve within 1e-6.
  - **US/SI equivalence** of the critical length (1e-6) and leak area (1e-5); the FAD and Table 9.3 requirements.
  - Save, reports (through-wall and LBB sections) and comparison crack types.
- **Browser, `through-wall-engine.spec.cjs`:**
  - Through-wall selection hides the surface-only controls, labels the inside/outside constraints and makes geometry editable.
  - Run, save, report, then switch back to surface.
  - Enable LBB: ξ switches to Table 9.3, the LBB card shows STEP 2.
  - Reload and restore the through-wall snapshot; 390 px layout.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **376 tests, OK**. `npm run test:unit`: **59 pass**. `npm run test:study-data-api`: **passed**.
- `bash scripts/verify-browser.sh`, final run after a flaw-geometry label fix: start **2026-10-16T16:03:03.309Z**, 139.8 s, **86 passed**, 0 skipped/unexpected/flaky, **86 empty browser-error logs**. The preceding full run also passed 86/86.

## Open

- Circumferential through-wall cracks and LBB in the engine (needs circumferential orientation declarations and templates).
- Fatigue growth of through-wall cracks.
- Leak-rate models; multiple load cases.
