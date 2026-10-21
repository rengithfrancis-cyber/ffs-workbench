# Part 9 scope and applicability — application 0.99.15

Application **0.99.15**, engine **0.53.0**, schema 13, coverage inventory **2.0.12**, engineering report 2.33.0, applicability register
0.21.0. Second increment of [PART9_COMPLETION_PLAN.md](PART9_COMPLETION_PLAN.md). Implementation verification by the implementing author,
not independent review. Register row EDR-H54.

## What changed

- **Part 9 scope declarations (9.1.3–9.1.6, 9.2.1, 9.2.3(c), 9.2.4).** A new card on the Applicability tab records the flaw type (crack, lack
  of fusion or penetration, sharp groove-like corrosion, branched environmental cracking, a volumetric flaw treated as planar per 9.1.4, or a
  notch at the base of a groove-like flaw), the damage mechanism (Annex 2B categories) with the five decisions it governs (9.1.6(b)), whether a
  predominant crack is identified (9.1.6(c)), whether the component is designed to a recognized code (9.2.1) and whether high gradients exist at
  the flaw (9.2.3(c)). A notch in a groove-like flaw (Part 12), a component outside 9.2.1 and cracking with no predominant crack are declared
  exclusions that block calculation. A growing mechanism declared with no growth is flagged for review.
- **Level 3 is a declarable level, and 9.2.2(d) follows the source.** A flaw expected to grow is no longer refused outright: with the 9.5.1
  remaining-life evaluation and the Level 3 record it satisfies 9.2.2(d); with the evaluation alone it asks for the Level 3 record. The
  assessment-level declaration accepts Level 3 when the run carries the Level 3 record.
- **Level 3 indication (9.2.3).** Growth or a remaining-life evaluation, declared gradients or a failed 9.2.2(a)–(c) condition indicate Level 3;
  the run's Level 3 record satisfies it.
- **Basis statements (9.1.1, 9.1.2, 9.1.5, 9.4.1.2)** are recorded with every result and printed with the scope checks in a new
  "Part 9 Scope and Basis" band of the engineering report. 9.1.5's Annex 9J MAT route is stated as not implemented.
- **Records keep their shape.** The new declarations are left out of stored requests until they are established, so the scope fingerprints of
  earlier records, and the reviews bound to them, are unchanged.

## Inventory

Not implemented 69 → 59; partial 159 → 158 (9.2.2 now implemented).

## Verification

`tests/test_part9_scope.py` (6 tests): record shape; the three blocking exclusions; flaw type, mechanism and predominant-crack checks; the
growing flaw through Level 3 with remaining life; the gradient indication; the basis statements and the report band.
`tests/browser/part9-scope.spec.cjs`: the card, a screening and a blocked Part 12 notch. Engine 0.53.0: study fixtures regenerated. Manifest
`docs/evidence/part9scope-09915.json`.
