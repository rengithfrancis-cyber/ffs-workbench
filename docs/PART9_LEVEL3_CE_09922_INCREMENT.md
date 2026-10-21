# Level 3 Methods C and E — application 0.99.22

Application **0.99.22**, engine **0.58.0**, schema 13, coverage inventory **2.0.19**, engineering report 2.39.0. Ninth increment of
[PART9_COMPLETION_PLAN.md](PART9_COMPLETION_PLAN.md). Implementation verification by the implementing author, not independent review.
Register row EDR-H61.

## What changed

- **Method C (9.4.4.1(c), Annex 9G.4.2).** The Level 3 record accepts Method C with the engineer's elastic-plastic finite element results: the
  applied primary stress and J at each load step, E and ν, the operating primary stress and the elastic K_I^SR with how it was obtained. The
  product carries out STEPs 4–14: K_J (Eq. 9G.1), the elastic K per unit stress from the initial steps (STEP 5), Kr = K_I^P/K_J (Eq. 9G.2), Kr at
  Lr = 1 (Eq. 9G.4), the stress where the curve reaches it and F_ref (Eqs. 9G.5/9G.6), the FAD curve to the Figure 9.19 cut-off (STEP 8), the
  operating Lr, Φ by the Part 9 procedure (STEP 12) and Kr (Eq. 9G.7), and draws the J-based FAD (Figure 9G.7(c)). The analysis itself (9G.3) is
  the engineer's; the 9G.5 driving-force method is not offered.
- **Method E (9.4.4.1(e))** records the recognized procedure used (BS 7910, R-6, …), its basis and its result as documentation.
- **Part 9 now has one partial entry:** 9.4.3.1, whose reading (the literal 9.2.2(e)(1) cross-reference for Level 2) is an open PE decision.

## Verification

`tests/test_level3_c_e.py` (4 tests): Eqs. 9G.1 and 9G.4 by hand; synthetic finite element results from a Ramberg–Osgood material through
Eq. 9.19 with a known F_ref (1.4) and elastic K slope (1.9) — Method C recovers both within 0.2 % and 0.3 %; the method rules and the
K_I^SR source rule; Method E and the report. `tests/browser/level3-method-c.spec.cjs`. Engine 0.58.0: study fixtures regenerated.

**Verification note.** The 0.99.22 verification run (ver81) was invalidated: I edited files for 0.99.23 while it ran, and six saved-studies
browser tests failed against the changed fixtures (Python on SQLite and PostgreSQL had passed). 0.99.22 was therefore not frozen on its own;
it is verified and frozen together with 0.99.23 from one clean run (ver82), manifest `docs/evidence/part9partial-09923.json`.
