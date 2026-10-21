# Characterization and inspection — application 0.99.17

Application **0.99.17**, engine **0.54.0**, schema 13, coverage inventory **2.0.14**, datasheet 1.1.0. Fourth increment of
[PART9_COMPLETION_PLAN.md](PART9_COMPLETION_PLAN.md). Implementation verification by the implementing author, not independent review.
Register row EDR-H56.

## What changed

- **Embedded flaws in the multiple-flaw grouping (9.3.6.5, Figure 9.8).** A flaw entry may be embedded (height 2a, ligament d to the reference
  surface). Flaws are rectangles in their plane; overlapping projections combine; a pair combines when its separations along the length and
  through the depth are both within half the extent of the larger flaw — S ≤ max(0.5a1, 0.5a2) for two surface flaws, S ≤ max(a1, a2) for two
  embedded flaws, S ≤ max(0.5a_surface, a_embedded) for a mixed pair, read from the rendered Figure 9.8(b)/(c) (PDF 496–497). A combined flaw
  touching the surface is a surface flaw of depth to its deepest point; otherwise it is embedded with its ligament and height. Surface-only
  groups give the results they gave before.
- **Recategorization by Eqs. 9.8/9.9 (9.3.6.6(b)(1), Figure 9.9(a)).** An embedded flaw with d < 0.4a_b is recategorized as a surface flaw with
  2c_s = 2c_b + 2d and a_s = 2a_b + d before grouping. On the embedded route the same rule is reported as an applicability check with the
  recategorized dimensions (not a declaration block; the embedded solutions' own domains still refuse near-surface flaws).
- **Branched networks (9.3.6.4, Figure 9.6).** A new depth method takes the network's maximum depth a0 and uses a = 1.2·a0; the length is the
  rectangle with the 9.3.6.2 length methods.
- **Characterization notes.** The 9.3.6.1 statement is recorded; through-wall and a/t > 0.8 notes now point at the through-wall routes; the
  9.3.6.6(b)(2)(ii) interpolation alternative is stated as not implemented.
- **Inspection (9.3.7).** The datasheet records the sizing uncertainty and uninspectable regions, with notes when the length was sized visually,
  the depth not by UT, or a region could not be inspected.
- **Inventory.** Eqs. 9.1–9.10 and Figures 9.2–9.9 implemented; no equation remains unmapped. Not implemented 44 → 28; partial 158 → 145.

## Verification

`tests/test_characterization_09917.py` (7 tests): Eqs. 9.8/9.9 and the 0.4a boundary; the embedded-route check; embedded pairs; stacked and
nonaligned pairs; recategorization before grouping; the branched depth; the inspection notes. `tests/browser/multiple-flaws.spec.cjs` adds an
embedded-flaw case. Engine 0.54.0: study fixtures regenerated. Manifest `docs/evidence/part9characterization-09917.json`.
