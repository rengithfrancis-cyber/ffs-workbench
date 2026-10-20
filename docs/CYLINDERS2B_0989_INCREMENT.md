# Cylinders II-b: longitudinal semi-elliptical cracks, embedded cylinders and 9C.14 — application 0.98.9

Application **0.98.9**, engine 0.44.0, longitudinal calculator **1.0.0**, weight-function calculator **1.2.0**, flaw figures **2.13.0**,
coverage inventory **1.88.0**. Seventh increment of the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md). Implementation verification
by the implementing author; independent review and engineering qualification remain open. Every result keeps `not_evaluated`.

## What changed

- **Longitudinal crack tool** (`backend/ffs/longitudinal.py`, `/api/longitudinal-crack`, the "Longitudinal crack · KCSCLE" tab, saved as
  tool runs): the longitudinal semi-elliptical surface crack of 9B.5.10–9B.5.12 on **both surfaces** — KCSCLE1 under pressure by Eq. 9B.187
  (inside) or **Eq. 9B.188 (outside)**, KCSCLE2 by Eq. 9B.193 with the crack-face pressure for an inside crack; G0/G1 from Tables 9B.12/9B.13
  (Eqs. 9B.189/9B.190), G2–G4 by 9B.14.3, Q by Eqs. 9B.15/9B.16 so that **a/c runs to 2.0**; the **9B.5.10.2(e) long-crack interpolation**
  below a/c = 0.03125 with the Table 9B.10 values (Eqs. 9B.191/9B.192, the EDR-C116 reading). Reference stress RCSCLE1/RCSCLE2 by Eq. 9C.85
  with Pm/Pb per 9C.5.1.2(b) (Pb = −p/2 for an outside crack) or Eqs. 9C.4/9C.5, Ms by Eq. 9C.18 (net section, recommended) or Eq. 9C.17
  (local, C entered); for 1 ≤ t/Ri ≤ 3 under pressure the **9C.14 heavy-wall σref = F_ref·p with the Table 9C.2 column of the cracked
  surface** (the external column is used for the first time). The printed notes of 9B.5.10.2 and 9C.5.10.2 are listed with every result
  (EDR-C118, EDR-C119).
- **Why a tool and not the engine:** the main assessment's outside-surface templates are fixed report reproductions whose imported polynomial
  coordinate origin is unverified (EDR-C06); the tool takes σ(x) with x from the cracked surface and has no such ambiguity. The engine's
  inside-surface Eq. 9B.187 route is unchanged, and the tool reproduces its K at both points and its reference stress to 1e-12 (EDR-C118).
- **Weight-function tool 1.2.0:** KCSCLL3 and KCSCLE3 accept the outside surface (Tables 9B.10/9B.13 outside rows); the EDR-C73 inside-only
  restriction is withdrawn for these two families (EDR-C120).
- **Embedded cracks in cylinders:** Figures 9B.17–9B.20 are drawn for KCECLL, KCECCL, KCECLE and KCECCE (9B.5.16.2–9B.5.19.2 note (a)); the
  d1/t > 0.5 re-characterization of Figure 9B.4 is stated in the drawing (flaw figures 2.13.0).
- **Inventory 1.88.0:** 9B.5.10–9B.5.12, 9B.5.16–9B.5.19, 9C.5.10–9C.5.12, 9C.5.16–9C.5.19, 9C.14 and 9C.14.1 and their sub-clauses, Eqs.
  9B.187–9B.193, 9C.85/9C.86, 9C.107/9C.108 and 9C.124, Tables 9B.12/9B.13/9C.2 and Figures 9B.15, 9B.17–9B.20 covered with modes and named
  tests. 9C.14 is complete: Eq. 9C.124 with Tables 9C.1–9C.4, inside and outside columns, for every crack type of 9C.14.2(a).

## Checks recorded with the tests

- The tool's inside pressure K and 9C.85 reference stress equal the engine's full Eq. 9B.187 route (itself checked against 50-digit
  weight-function integrals) at both crack-front points.
- Eq. 9B.188 is re-evaluated by hand from the printed form with the Table 9B.13 coefficients; as t/Ri → 0 the inside and outside pressure
  K agree to 1e-4 (the two tables share the flat-plate row).
- Table 9C.2: F_ref = 1.090 (internal) and 1.343 (external) at t/Ri = 1.5, a/c = 0.25, a/t = 0.4 (PDF 807).
- The long-crack blend reproduces w·G(0.03125) + (1 − w)·G^L at the deepest point and is continuous at a/c = 0.03125 on both surfaces.

## Verification

Manifest `docs/evidence/cylinders2b-0989.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite (new `tests/browser/longitudinal.spec.cjs`; the tool-tab count is 18). Inventory regenerated with its hash; gap analysis and access
matrix regenerated.

## Next

0.98.10: spheres (9B.6, 9C.6) — Eqs. 9B.203–9B.215 and 9C.109/9C.110 mapped, notes as rule checks, embedded sphere figures.
