# Follow-up fix for the Codex review of 0.54.1 — application 0.55.1

Application **0.55.1**; coverage inventory **1.41.1** (metadata only). Engine 0.29.1, all calculators, applicability register 0.18.0, report templates and record formats are unchanged.

**Source:** [the Codex review of 0.54.1](CODEX_REVIEW_0541.md), relayed by the owner.
- **Closed by Codex:** F1 (negative secondary SIF) and F3 (metadata).
- **Confirmed by Codex:** F2 is fixed for the five reviewed tools.
- **Remaining:** one low follow-up, R1.

Implemented by Claude as the temporary development owner. The checks below verify the author's own fix; they are not an independent review of it.

## R1 (low): two input groups invalidated on blur, not while typing — fixed

**Finding:**
- The fatigue-growth scalar fields (`[data-growth]`) and the multiple-flaw rows (`[data-flaw-row]`) called `staleTool` from **change** handlers.
- For typed fields, a change event fires only on blur. The old growth result or flaw grouping therefore stayed visible while the user typed.
- The 0.54.1 note's claim that any input withdraws the result at once was not true for these two groups.

**Fix:**
- Typed fields in both groups now update the form and call `staleTool` on **input**. This is immediate and does not re-render, so the field keeps focus.
- Dropdowns keep the **change** event; the growth dropdowns still re-render after it.
- The existing browser specs, which fill and then dispatch change, still pass.

**Regression:** `tests/browser/tool-staleness.spec.cjs` adds a second test. It:
- runs a fatigue-growth calculation, types a new target-cycle value with no blur, and checks the INPUTS CHANGED chip, the stale note, focus and the typed value;
- groups two flaws, types a new depth in one row with no blur, and checks the stale note, that the Figure 9.8 grouping is gone, focus and the typed value.

## Checks (implementation verification)

The full Python, JavaScript, contract and browser runs, with counts, are recorded in `docs/evidence/review-fix-0551.json`.
