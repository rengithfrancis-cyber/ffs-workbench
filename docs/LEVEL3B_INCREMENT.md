# Level 3 Method B material-specific FAD (backend) — application 0.72.0

Application **0.72.0**, engine **0.32.0**, new provider **material_fad 1.0.0** (backend/ffs/material_fad.py; backend/ffs/fad.py; backend/ffs/models.py; backend/ffs/applicability.py), inventory **1.50.0**. No schema change; no frontend change in this increment (the editor UI is the next increment). Current saved-study fixtures regenerated for engine 0.32.0; the 0.31.0 fixture is archived as `docs/fixtures/engine-0310-saved-study-response.json`.

**Owner context:** decided 2026-10-17 — "implement an explicit material-specific FAD option using entered material data and provenance. Preserve the existing curve as the default and retain the uncertainty/applicability requirements." Codex's design recipe (review §Method B) is followed.

## What was implemented

- **An explicit, versioned provider, selected per calculation.** A `CalculationRequest` may carry `fad_curve` (base/weld metal, E, 0.2% offset yield, tensile strength, stress–strain points, provenance). When present, the envelope ordinate is Eqs. **9.19/9.20** (9.4.4.1(b) STEP 3, PDF 473) built from that data; when absent — the default — the general Eq. 9.22 curve is used **unchanged** (`fad_ordinate` untouched; requests without the option keep their earlier record shape).
- **Material-data discipline (STEP 1/2):** HAZ is refused (the clause excludes it); at least seven strictly monotonic points with the first at ≤ 0.7·σys; provenance required; the curve's yield must equal the assessment yield used for Lr; engineering data must reach σuts, never exceed it (post-necking refused), and convert by Eqs. **2E.37/2E.38** (Annex 2E.3.3.1, PDF 152); true-data imports are accepted only as **total** true strain and labelled as supplied.
- **εref and the cut-off:** εref is the total true strain at the true stress Lr·σys, piecewise-linear between the entered points; below the first point the chord from the origin overestimates a convex curve's strain (conservative). Nothing is extrapolated: the effective cut-off is min(assessment Lr,max, σf/σys with σf by Eq. **2E.9** per Figure 9.19 Note 2(e) (PDF 515, 150), data coverage), and its composition is recorded. **Kr(0) = 1 exactly** (Eq. 9.20).
- **Interaction unchanged:** the Level 2 plasticity-interaction route is kept (STEP 4 permits it); the Annex 9A alternative is not implemented. ξ, Φ and the point Kr values are identical between the general and material runs — only the envelope differs.
- **Archived evidence:** the result's `fad.material_curve` block carries the entered points, the true curve, the conversion statement, the provenance, the sampled curve ordinates (for replotting without recalculation) and a canonical SHA-256 fingerprint; `curve_reference`, `cutoff_basis` and `scope` state the basis, and the scope adds: the **9.4.4.2 sensitivity/uncertainty treatment is not performed — no Level 3 acceptance is claimed**. Saved runs and studies carry the block automatically (per-case bindings; the request hash covers `fad_curve`).

## Checks (implementation verification — not an independent review)

- **Python 583** (new tests/test_material_fad.py, 8 tests): Eq. 9.19 reassembled independently point by point; 2E.37/2E.38 conversion by hand; exact Lr = 0 endpoint; continuity near 0 for a low-hardening (n = 20) material and conservative behaviour for a strongly hardening one; cut-off = min(flow ratio, coverage) with refusal past coverage; US/SI parity to 12 places; labelled true-data import; eleven refusal paths (HAZ, plastic basis, sampling, noninvertibility, post-necking, coverage, yield mismatch, modulus sanity, elastic floor); engine integration (general run byte-compatible with Eq. 9.22, material run's limit equals the provider, archived block complete, record shape preserved for requests without the option).
- **JavaScript 62; 9 contracts; browser 115** (frontend untouched; full suite re-run on the final tree).
- **Full counts and freeze:** see `docs/evidence/materialfad-0720.json`.

## Known limits

- **API-only in this increment:** the Method & coefficients editor, the FAD chart drawn from the archived ordinates, and report/studies/compare surfacing are the next increment; until then the option is exercised through the calculation API.
- The εref reading (true strain at Lr·σys on the true curve) and the piecewise-linear interpolation are recorded interpretations for the engineer (EDR-C85).
- A material-specific envelope is **not** a Level 3 assessment: 9.4.4.2 sensitivity/uncertainty evidence remains outstanding and the result says so. Disposition stays `not_evaluated`.
