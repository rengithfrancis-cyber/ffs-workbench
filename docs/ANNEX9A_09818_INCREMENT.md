# Annex 9A validation records and closure of the annex coverage plan — application 0.98.18

Application **0.98.18**, engine 0.44.0, coverage inventory **2.0.0**. Sixteenth and closing increment of the [Annex 9A–9F coverage plan](ANNEX_COVERAGE_PLAN.md).
Implementation verification by the implementing author; independent review and engineering qualification remain open. Every result keeps
`not_evaluated` and no complete assessment method is qualified.

## What changed

- **Annex 9A validation records.** `scripts/build_validation_records.py` generates `docs/ANNEX9A_VALIDATION_RECORDS.md` from the coverage
  inventory and the engineering decisions register: the Annex 9A.1 technical-basis statement (the FAD approach and the source's own validation)
  followed by one record per work package listing the inventory items reproduced (kind, status, coverage mode), the implementation files, every
  test named as evidence in the coverage map, the source benchmarks and check forms cited, the register decisions that interpret the source, the
  frozen verification manifests, and the partial and review items still open. A test fails when the page is stale.
- **Annex index headings.** The "Tables" and "Figures" headings of Annexes 9B, 9C and 9F (9B.17/9B.18, 9C.17/9C.18, 9F.8/9F.9) are declared as
  reference entries: every table and figure beneath them is declared individually, and the heading itself carries no procedure.
- **Inventory 2.0.0.** No `not_implemented` or `mapping_pending` item remains in Annexes 9A–9F; the inventory status records that the annex
  mapping is complete and the Part 9 mapping continues; the qualification status is unchanged (EDR-C129). The gap analysis and the register
  page are regenerated.

## Verification

Manifest `docs/evidence/annex9a-09818.json`: Python on SQLite and local PostgreSQL, JavaScript units, API contracts and the full browser
suite. Inventory regenerated with its hash; gap analysis regenerated.

## Next

Platform increments resume at 0.99.0 (see [NEXT_INCREMENT.md](NEXT_INCREMENT.md) and [PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md)); the
Part 9 open items (102 entries) stay in the gap analysis as the remaining coverage backlog.
