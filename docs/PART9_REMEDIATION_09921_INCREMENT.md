# Remediation, monitoring and documentation — application 0.99.21

Application **0.99.21**, engine 0.57.0 (unchanged), schema 13, coverage inventory **2.0.18**, engineering report 2.38.0. Eighth increment of
[PART9_COMPLETION_PLAN.md](PART9_COMPLETION_PLAN.md). Implementation verification by the implementing author, not independent review.
Register row EDR-H60.

## What changed

- **Remediation (9.6, 9.8.3).** The basis records the remediation methods applied — removal or repair, crack arrest, process changes, barrier
  linings, injection, weld overlay, leak monitoring (9.6.2.1–9.6.2.7) — each with the reason for it; a method without a reason is noted
  (9.8.3). The 9.6.1 objective is stated with the record.
- **In-service monitoring (9.7).** The monitoring plan records the NDE method, interval, validation and sizing allowance. A growing flaw
  without monitoring and an unvalidated method are noted (9.7.1, 9.7.2); with the 9.4.3.5 limiting flaw size, the limiting depth less the
  sizing allowance is shown as the maximum depth for continued operation (9.7.2).
- **Monitoring-system documents (9.8.4(a)–(e))** are recorded and checked when a monitoring or leak-detection system applies.
- **Documentation checklist (9.8.2(a)–(k)).** Every engineering report now lists, for the run's level, which documentation items come from
  the calculation (level outcome, SIF and reference-stress sources, FAD, growth, margins), which from the basis (loads, material, inspection,
  partial safety factors, sensitivity) and which are missing. 9.8.1's Part 2, 2.8 information is not reproduced.
- **Inventory.** With this increment no Part 9 clause, table, figure or equation remains "not implemented" (14 → 0); five Part 9 entries stay
  partial (see the plan's last row) and the 9B/9C partial solutions are the next work.

## Verification

`tests/test_part9_remediation.py` (3 tests): methods, notes, the maximum depth and the documents; the 9.8.2 checklist empty and complete; the
report and the API. `tests/browser/remediation.spec.cjs`. Manifest `docs/evidence/part9remediation-09921.json`.
