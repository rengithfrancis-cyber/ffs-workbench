# Annex 9B.1–9B.2 and 9C.1–9C.2: stress analysis and surface correction — application 0.98.4

Application **0.98.4**, engine 0.44.0, schema 10, stress-analysis calculator **1.0.0**, solution guide 1.2.0, coverage inventory
**1.83.0**. Second increment of the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md). Implementation verification by the
implementing author; independent review and engineering qualification remain open. Every result keeps `not_evaluated`.

## What changed

**A stress-analysis module and tool (Stress analysis · 9B.2/9C.2, `/api/stress-analysis`, saved as tool runs).** Three optional
blocks, any combination:

- **Stress distribution (9B.2.2 / 9C.2.2).** Entered through-wall points give the statically equivalent membrane and bending
  stresses of Eqs. 9B.1/9B.2 (piecewise-linear σ(x), EDR-C108); five or more points also give the fourth-order fit of Eq. 9B.3
  (the existing least-squares fit, EDR-E12) with its Eq. 9B.4/9B.5 equivalents beside the integrated values. A polynomial can
  be entered directly (Eqs. 9B.3–9B.5, with the analytical Eq. 9B.1/9B.2 integrals as a check). Optional: the Eq. 9B.6 net-section
  terms evaluated at a position, and Eq. 9B.7 misalignment bending from an entered Rb (Part 8 is outside the inventory).
- **Surface correction factors (9B.2.3 / 9C.2.3).** λ (9C.7); the through-wall Mt by the recommended fits (9C.8 longitudinal,
  9C.14 circumferential, 9C.15 sphere) with the approximate (9C.9/9C.10, 9C.16), upper-bound (9C.11) and general G0/Gp forms
  (9C.12/9C.13, from the transcribed through-wall tables at both surfaces; Gp is not tabulated for the circumferential family)
  for comparison; with a depth, the surface-crack Ms^L (9C.17 with C), Ms^NS (9C.18 with λa of 9C.19), the elliptical-area
  variant (9C.20) and the area form (9C.21), the 9C.22/9C.23 choice (net section recommended) and the 9C.2.3.3(c) comparison.
  Tests check the net-section form against the engine's and the sphere solutions' inline code.
- **Load ratio and collapse (9C.2.4 / 9C.2.5).** Lr from a reference stress (9C.25) or from loads (9C.24/9C.26); with Kr, the
  Figure 9C.1 failure region (boundaries read from the figure, EDR-C106) and the plasticity enhancement 1 − Kr; the collapse type
  of a named reference-stress solution (9C.2.5.2(a), EDR-C107); the structural cut-off from gross and cracked-section collapse
  loads (9C.2.5.4(b)).

**Guidance.** The 9B.1/9C.1 general clauses (identifier scheme, Table 9B.1 summary, shell approximation, alternate sources) are
stated in the solution guide with the candidates, and the 9B.2.1/9C.2.1 stress-analysis requirements with every tool result.

**Table 9B.1** is transcribed as data (`backend/ffs/data/table_9b_1_2021.json`, 55 rows, hashed) and cross-checked with the
inventory's solution codes, pairs and clauses; the printed RPSCL for both 9C.3.2 and 9C.3.3 is read as RPSCL1/RPSCL2.

**Inventory 1.83.0.** The 9B.1, 9B.2, 9C.1 and 9C.2 clauses, equations 9B.1–9B.7 and 9C.1–9C.26, Table 9B.1 and Figure 9C.1 are
covered with their modes (see the gap analysis); the rest of Annexes 9B/9C follows the plan.

## Decisions (register)

EDR-C106 (Figure 9C.1 boundaries), EDR-C107 (collapse types), EDR-C108 (integration of entered points, Rb entered).

## Verification

Manifest `docs/evidence/stressanalysis-0984.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the
full browser suite (new `stress-analysis.spec.cjs`). Inventory regenerated with its hash; gap analysis regenerated.

## Next

0.98.5 per the plan: plates (9B.3, 9C.3) — Table 9B.3 fits, KPSCE1 finite-width forms, every note as a rule check, equation mapping.
