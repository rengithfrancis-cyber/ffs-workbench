# The 9B.14 weight-function solutions — application 0.59.0

Application **0.59.0**; weight-function calculator **1.0.0** (`backend/ffs/weight_function.py`); coverage inventory **1.45.0**. Engine 0.31.0, applicability register 0.20.0, flaw figures 2.7.0 and the saved-record formats are unchanged.

**Owner request (2026-10-17):** "finish the gap first" — the weight-function family is the largest remaining named-solution block.

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. Scope

There is a new tool tab, **Arbitrary stress · 9B.14**, which calls `POST /api/weight-function`. It implements the weight-function method (Eqs. 9B.261–9B.272) and the eight arbitrary-stress solutions that use it:

| Family | K solution | G0/G1 source | Reference stress (printed pointer) |
|---|---|---|---|
| Plate, infinite length | KPSCL2 | Table 9B.2 equation form | RPSCL2 → 9C.3.2 |
| Plate, semi-elliptical | KPSCE3 (fw per Eq. 9B.48) | Table 9B.12 at t/Ri = 0 | RPSCE3 → 9C.3.4 |
| Cylinder, longitudinal infinite | KCSCLL3 | Table 9B.10 (inside) | RCSCLL3 → 9C.5.4.1 (Eq. 9C.64) |
| Cylinder, longitudinal semi | KCSCLE3 | Table 9B.12 (inside) | RCSCLE3 → 9C.5.10.1 (Eq. 9C.85) |
| Cylinder, circumferential 360° | KCSCCL3 | Table 9B.11 | RCSCCL3 → 9C.5.8 (Eq. 9C.77, Ri/t ≥ 2) |
| Cylinder, circumferential semi | KCSCCE3 | Tables 9B.14/9B.15 | RCSCCE3 → 9C.5.13.1 |
| Sphere, 360° | KSSCCL3 | Table 9B.18 | RSSCCL3 → 9C.5.4.1 |
| Sphere, semi-elliptical | KSSCCE3 | Tables 9B.19/9B.20 | RSSCCE3 → 9C.5.10.1 |

**Input:** the through-wall stress σ(x) as up to 5001 points (x/t, σ) spanning the full wall, x from the cracked surface, piecewise linear; include any crack-face pressure in σ(x). The separate pressure input feeds only the circumferential hoop term σmc (EDR-C72). Pm and Pb come from the exact piecewise-linear Eqs. 9C.1/9C.2.

**Integration (EDR-C71):** each segment is integrated in closed form (the weight functions are sums of half-integer powers times a linear σ), so there is no quadrature error for the entered distribution.

**Disposition:** stays **not evaluated**.

## 2. Verification identities (the heart of this increment)

- **Uniform entry:** K = σ0·G0·√(πa/Q) **identically** (1e-12) at every point of all eight families — the defining identity of the M/N coefficients.
- **Linear entry:** K = σ1·G1·(a/t)·√(πa/Q) identically.
- **Quartic oracle:** a quartic sampled on 4000 segments reproduces the existing KPSCE2, KCSCCE2 and KSSCCE2 calculators **end to end** (K, Kr and σref) to ~1e-7 — those families derive G2–G4 by the same 9B.14.3 relations.
- **Method difference documented (EDR-C72):** the families whose "…2" solutions tabulate their own G2–G4 differ slightly from the 9B.14.3 relations: KCSCLL ~0.002 %, KSSCCL ~4e-5 %, KCSCCL ~1.7 % at the test geometry. Both are printed methods; σref matches exactly in all cases.
- **Pm/Pb:** hand-checked for a two-segment profile and against the closed-form 9C.4/9C.5 for a sampled quartic.

## 3. Decisions recorded

- **EDR-C71:** the piecewise-linear closed-form integration and its identities.
- **EDR-C72:** pressure only feeds σmc; pc belongs in σ(x); RCSCCL3 for Ri/t ≥ 2; the tabulated-vs-derived G2–G4 bounds.
- **EDR-C73:** longitudinal-cylinder families inside-surface only; KPSCE3 at the project's KPSCE2 limits; fw outside the integral.

## Checks (implementation verification)

- **Python:** `tests/test_weight_function.py`, 7 tests (the identities, the oracles, Pm/Pb, refusals including the full-wall span and ordering, US/SI with converted points, the API with the "…3" figure labels).
- **Browser:** `tests/browser/weightfn.spec.cjs` — the uniform identity asserted in-browser, family switching with the right figures (9B.2(a), 9B.22), the stale-result withdrawal on editing a stress point, the span refusal, the SI switch and the 390 px layout.
- **Full counts and freeze:** see `docs/evidence/wf-0590.json`.

## Known limits

- **Not in the engine:** the weight-function solutions are a stateless tool (an assessment-side arbitrary profile would need its own recorded input format).
- **9B.14.4** (G2–G4 at arbitrary φ) and **9B.14.6** (numerical-integration references) are not implemented; the closed-form segment integration replaces the latter.
- Longitudinal cylinder families: inside surface only. No published worked example. Tensile branch only.
