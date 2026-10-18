# External ring under vacuum and the pointer-clause guides — application 0.61.0

Application **0.61.0**; ring crack calculator **1.1.0**; flaw figures **2.9.0**; coverage inventory **1.47.0**. Engine 0.31.0, applicability register 0.20.0 and the saved-record formats are unchanged.

**Owner request (2026-10-17):** "finish the gap first" — the two remaining Annex 9B/9C items that are not new solutions: the 9B.9.1.2(f) vacuum configuration and the pointer clauses.

Implemented by Claude as the temporary development owner. The checks below verify the author's own implementation; they are not an independent review.

## 1. External ring under partial or full vacuum (EDR-C77)

The **Ring-stiffened crack** tool gains a **Configuration** selector (Figure 9B.28):

- **Internal ring · internal pressure (a)** — unchanged, the 0.55.0 behaviour.
- **External ring · partial or full vacuum (b)** — the same KRCSCCL1/KRCSCCL2 solution applied per 9B.9.1.2(f): the pressure field becomes the **magnitude of the pressure differential |Δp|**; Mp (Table 9B.21) and the 9C.9 reference-stress chain are unchanged (σmc = |Δp|·Ri/t enters Eq. 9C.78 squared); the uniform-residual G0 uses the **outside** Table 9B.11 column because the crack is at the outside surface. The result notes carry the source's conservatism statement (compressive shell membrane; only the local attachment bending is tensile). The figure shows panel (b): external ring, vacuum arrows, crack(s) at the outside toe(s).

Saved-assessment (engine) ring blocks remain internal-pressure only (known limit).

## 2. Pointer-clause guide tables (EDR-C78)

Three clause families define no solutions of their own and direct the user to existing ones with σ(x) from a stress analysis of the uncracked component. They are now served as guide tables, like the 0.51.0 9B.8.3 nozzle guide:

| Clauses | Guide location | Content |
|---|---|---|
| Sleeve-reinforced cylinders 9B.10 / 9C.10 | Arbitrary stress · 9B.14 tab | Cracks A/B → through-wall, …3 and embedded solutions with their tabs |
| Clad plates and shells 9B.13 / 9C.13 | Arbitrary stress · 9B.14 tab | Plates/cylinders/spheres → the …3 solutions; the clause names the weight function as the only effective method for the clad-interface gradient |
| General tee junctions 9B.12.2 / 9C.12.1.3 | Fillet weld crack tab | The four junction families → plate/cylinder/sphere solutions with their tabs |

The 9B.8.3 nozzle guide now routes the …3 forms to the Arbitrary stress tab (they were "not implemented" before 0.59.0). The six clauses are inventoried as guide-partial, not as implemented solutions.

## Checks (implementation verification)

- **Python:** `tests/test_ring.py` gains `test_external_ring_vacuum` (same Mp, outside G0, σmc, the conservatism note, refusals) and the API test covers Figure 9B.28(b); 557 total.
- **Browser:** `tests/browser/ring.spec.cjs` adds the configuration switch (|Δp| label, 9B.28(b), same Mp, the note); `fillet.spec.cjs` and `weightfn.spec.cjs` assert the guide cards.
- **Full counts and freeze:** see `docs/evidence/ringvac-0610.json`.

## Known limits

- The vacuum configuration is tool-only; engine assessments remain internal-pressure.
- The |Δp| reading is a project decision (the clause gives no substitution rule) — EDR-C77.
- The guides are navigation aids; the stress analysis behind every pointer clause is the engineer's.
