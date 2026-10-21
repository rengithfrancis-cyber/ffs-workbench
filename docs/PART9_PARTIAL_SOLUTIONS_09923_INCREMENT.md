# Partial solutions: STEPs 8/9 and the solution families — application 0.99.23

Application **0.99.23**, engine **0.59.0**, schema 13, coverage inventory **2.0.20**, engineering report 2.40.0. Tenth increment of
[PART9_COMPLETION_PLAN.md](PART9_COMPLETION_PLAN.md) — item 4, the partial solutions. Implementation verification by the implementing author,
not independent review. Register row EDR-H62.

## What changed

- **9.4.3.2 STEPs 8/9 in every route.** "If K_I^P < 0, set K_I^P = 0"; "if K_I^SR < 0, set K_I^SR = 0" (PDF 471). Every solution module and the
  engine FAD now apply this instead of refusing the calculation. K_I^SR is the stress intensity of the combined secondary and residual stresses,
  so a negative secondary contribution enters the combined value, and only a negative total is set to zero. The recorded K values stay as
  computed (the engineering report's worked equations still reproduce them); the FAD point carries a note naming what was set to zero and the
  report prints it. **This supersedes the 0.53.0 Codex F1 refusal of a negative secondary SIF** with the source's rule; it is flagged for Codex
  and the PEs (EDR-H62).
- **Solution families reconciled.** The inventory still described 13 solution families as "stateless calculator; engine integration remains".
  All 50 named solutions have had assessment routes and guided starter samples since the coverage integration plan (0.99.3–0.99.10); their
  entries now say what they implement and that independent validation and qualification remain. 9C.99/9C.100 are in the circumferential
  through-wall route since 0.99.7.
- **What stays partial (26 entries), each for a stated reason:** 9.4.3.1 (the literal 9.2.2(e)(1) cross-reference for Level 2, a PE decision);
  9B.14.4 and Eqs. 9B.281–9B.300 (the general crack-front weight-function coefficients, whose printed M1–M4 do not reproduce the reference loads
  in this transcription, EDR-C123); KCSCLE1/2 with RCSCLE1/2 (K at intermediate crack-front positions needs 9B.14.4).

## Inventory

| Status | 2.0.10 (start of the plan) | 2.0.20 |
|---|---|---|
| Implemented, pending review | 1,359 | 1,576 |
| Partial | 159 | 26 |
| Not implemented | 88 | 0 |
| Mapping pending | 14 | 0 |
| Reference only | 32 | 50 |
| Qualified | 0 | 0 |

## Verification

The refusal tests of the fillet, hole, infinite-length, ring, through-wall, weight-function, property and tensile-branch suites now check
the STEPs 8/9 rule: the run completes, the zeroed value is named, and a negative combined K_I^SR gives the same Kr as none
(`tests/test_tensile_branch.py` across seven geometries). The engineering report reproduces a zeroed run. Engine 0.59.0: study fixtures
regenerated. Manifest `docs/evidence/part9partial-09923.json` covers 0.99.22 and 0.99.23 together (see the 0.99.22 verification note).
