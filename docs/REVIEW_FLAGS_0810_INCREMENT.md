# Review flags, demo exemplar rule and the clause-completeness matrix — application 0.81.0

Application **0.81.0**, engine 0.36.0 (unchanged), coverage inventory 1.55.0. First increment of
[PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md) (owner: "let's make sure we have a plan to address all. Let's start
building"), delivering postmortem actions 1, 3 and 5 of [POSTMORTEM_PE_REVIEW_2026-10-17.md](POSTMORTEM_PE_REVIEW_2026-10-17.md).

## What changed

### Review flags (backend/review_flags.py; EDR-H18)

One function derives, from a calculation request and its recorded basis, the list of STEP inputs that have no recorded basis:

| Code | STEP | Raised when |
|---|---|---|
| `residual_not_sourced` / `residual_zero` | 2 | a uniform residual stress at a welded geometry carries no source (bars and bolts excluded) |
| `load_evidence_missing` | 1 | the basis has no loading evidence |
| `toughness_evidence_missing` | 4 | a supplied K<sub>mat</sub> has no material evidence (Annex 9F routes carry their own basis) |
| `inspection_evidence_missing` | 5 | the basis has no inspection and sizing evidence |
| `cutoff_entered` | 12 | the L<sub>r</sub> cut-off is the entered value without a Figure 9.19 note 2 basis |
| `tee_junction_stiffness` | 8 | the 9B.12.2 route has no stiffness statement |

Flags change no result. They are attached to every saved run (`review_flags` on the list and the record), to a draft through
`POST /api/review-flags`, printed in the report's results summary ("Review flags: none" or the list by STEP), shown as a card
on the Basis & revisions tab and as a badge on saved runs in the sidebar. A uniform residual stress may now carry its
`source` (EDR-C97), printed in STEP 2; records without it keep their shape.

### Demo exemplar rule (scripts/seed_demo_workspace.py, tests/test_demo_exemplar.py)

Every seeded demo record now carries a basis for every STEP: residual stress by the Annex 9D clause of its joint (sphere
9D.7.1, plate and ring 9D.11.1, embedded plate 9D.11.1 and cylinder 9D.5.1, nozzle 9D.10.1, fillet 9D.11.1), or a sourced value
(the benchmark reproductions keep their printed values with the source stated; bars state that no weld exists); loading,
material and inspection evidence on every basis; the cut-off basis stated as "unknown" (1.0, note 2(f)); the Example 9.5
benchmark saved through a draft with its basis. The test seeds a disposable database and fails if any of the 24 records
carries a flag, or if any report fails to reproduce its worked equations in STEP order 1–12.

### Clause-completeness matrix (scripts/build_clause_completeness.py → docs/CLAUSE_COMPLETENESS.md)

For every saved run in the demo workspace, one row per record with the basis of each of STEPs 1–12 (loads, stress forms and
residual clause, strength and cut-off basis, toughness route, flaw dimensions and evidence, reference stress, L<sub>r</sub>,
K solution and route, K<sub>I</sub><sup>SR</sup> origin, constraints, K<sub>r</sub>, FAD status) and the remaining flags. All 24
rows read "none". Regenerated after every increment.

## Checks (implementation verification — not an independent review)

- `tests/test_review_flags.py` (4): every flag on a bare record, cleared by sourced inputs and Annex 9F routes, zero-residual
  and bar cases, the tee-junction flag; records, list, draft endpoint and report text.
- `tests/test_demo_exemplar.py` (2): no flagged demo record; every demo report worked and in step order.
- Browser `review-flags.spec.cjs`: the Basis-tab card, a sourced uniform residual and a stated cut-off clearing their flags,
  the saved-run badge.
- Python 637, JavaScript 62, contracts 9, browser 121 on the final tree. See `docs/evidence/reviewflags-0810.json`.

## Next in the plan

0.81.x register triage (interpretation vs omission), then 0.82.0 review states and sign-off.
