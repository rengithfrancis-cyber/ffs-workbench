# Annex 9I crack-front averaged K — application 0.99.19

Application **0.99.19**, engine **0.56.0**, schema 13, coverage inventory **2.0.16**, engineering report 2.36.0. Sixth increment of
[PART9_COMPLETION_PLAN.md](PART9_COMPLETION_PLAN.md) (inserted: 9.4.3.4 refers to Annex 9I, which the supplied standard contains and which is
computable). Implementation verification by the implementing author, not independent review. Register row EDR-H58.

## What changed

- **Annex 9I.1.3.1 (9.4.3.4).** An optional run block computes the crack-front averaged K for Kr: the primary and the secondary-plus-residual
  stresses linearized over 0 ≤ x ≤ a (Eqs. 9I.1/9I.2), the averages Ḡ0 and Ḡ1 of the Table 9B.12/9B.13 β-polynomials in closed form
  (Eqs. 9I.7/9I.8: Σ A_i/(i + 1)), Ḡb = Ḡ0 − 2(a/t)Ḡ1 (Eq. 9I.10) and K̄ = (σm·Ḡ0 + σb·Ḡb)·√(πa/Q) (Eqs. 9I.11/9I.12), then Φ and Kr by the
  Level 2 steps. A negative averaged K is set to zero (STEPs 8/9).
- **Scope.** Longitudinal cylinder semi-elliptical surface routes (KCSCLE1/KCSCLE2) with the automatic coefficients; refused on any other route
  rather than ignored. A pressure route needs the primary linearization supplied with its basis (as for Annex 9H, EDR-H51). The 9I.1.2 limits
  (carbon and low-alloy steels in the transition region, no overlay or cladding, membrane-and-bending representable stresses, initiation of
  brittle fracture only) are the engineer's statements, recorded with the linearization deviation.
- **Recorded beside the peak-value FAD.** The engine's FAD keeps the peak values; the Annex 9I K̄, its Kr and status are recorded beside it,
  shown on the Assessment tab and in a report band, for the engineer to use under 9.4.3.4.
- **Not implemented:** 9I.1.3.2 (numerical integration of K over the crack front for general profiles), because K at an arbitrary crack-front
  position (9B.14.4/9B.14.5) is not available in the product.

## Verification

`tests/test_annex_9i.py` (4 tests): the closed-form average against Simpson integration of a seven-term polynomial; K̄ by hand with the average
lying between the surface and deepest values and the peak FAD unchanged; the pressure route, the refusals and the basis rule; the report.
`tests/browser/annex-9i.spec.cjs`. Engine 0.56.0: study fixtures regenerated. Manifest `docs/evidence/part9annex9i-09919.json`.
