# Fixes for the Codex status review of 0.53.0 — application 0.54.1

Application **0.54.1**; engine **0.29.1**; embedded, nozzle and bar crack calculators **1.0.1**; coverage inventory **1.40.1**. Applicability register 0.18.0, report templates, SQLite schema 4 and the study/archive envelopes are unchanged.

**Source:** [the Codex status review](CODEX_STATUS_REVIEW_0530.md) of the frozen 0.53.0 build, relayed by the owner. Codex reviewed and changed no implementation files.

Implemented by Claude as the temporary development owner. The checks below verify the author's own fixes; they are not an independent review of them.

## F1 (medium): compression credit from a negative secondary SIF — fixed

**Finding:**
- The embedded and nozzle calculators refused a negative primary or residual SIF but not a negative secondary SIF.
- The engine added the signed value into K<sup>SR</sup>. A compressive secondary stress could therefore lower Kr and change the envelope status.
- Codex's reproduction (KNCC1) moved from 1.0098 outside the envelope to 0.8940 inside it.
- The in-flight bar adapter (0.54.0) had the same omission.

**Fix:** the embedded, nozzle and bar calculators now refuse a negative secondary SIF at any evaluated point, with the message the cylinder paths use. Signed coefficients whose resulting SIF is non-negative remain valid. This is recorded as **EDR-C62**.

**Regression:** `tests/test_tensile_branch.py`, 3 tests.
- **Refusal everywhere:** a −5,000 psi secondary stress is refused for KNCC1, KNCC2, KPECE1, KPECE2 and KBSCS. The plate and sphere controls already refused it.
- **Codex reproduction:** the exact case is outside the envelope without the secondary stress, and returns 422 with it through `/api/calculate`. A study preview marks it blocked.
- **Signed coefficients:** they still calculate for KNCC2 and KPECE2 when the resulting SIF is positive.

## F2 (medium): tool edits left old results visible — fixed

**Finding:** the tool input handlers cleared the stored result but did not re-render. The previous K, FAD and envelope status stayed on screen next to edited inputs.

**Scope:** the same pattern was in **all eleven tool tabs**, not only the five Codex listed:
- multiple flaws;
- fatigue growth;
- through-wall;
- Level 1;
- circumferential;
- LBB;
- infinite crack;
- COA;
- sphere;
- plate;
- bar, nozzle and embedded.

**Fix:**
- A shared `staleTool(key)` helper in `web/app.js` clears the stored result.
- It keeps the result card title, sets the status chip to **INPUTS CHANGED**, and replaces the body with "Inputs changed since the last calculation. Calculate again for current results."
- It removes the result figure card that shows the old dimensions.
- It does not re-render, so the edited field keeps focus.
- It replaces the bare `state.…Result=null` at all 24 input and change handlers that did not already re-render.

**Regression:** `tests/browser/tool-staleness.spec.cjs` covers the bar, nozzle, embedded, plate and sphere tools. For each it:
- calculates;
- edits one input;
- checks that the chip reads INPUTS CHANGED, the stale note is present, the FAD and figure card are gone, the envelope status is gone, and the field is focused;
- runs a failing calculation (422) and checks that no result or figure returns.

## F3 (low): release metadata — fixed

- `package.json` and `package-lock.json` were still at 0.37.0. They now carry the application version, **0.54.1**.
- `docs/NEXT_INCREMENT.md` named 0.37.0 as the current work. It now points to this fix, the README list of 0.38.0–0.54.0 and the gap analysis. The 0.37.0 entry is kept as "Previous".

## Versions and records

- **Engine:** 0.29.1. The refusal changes which inputs calculate; values for accepted inputs are unchanged.
- **Fixtures:** the 0.29.0 saved-study fixture is archived as `engine-0290`.
- **Earlier records:** saved records keep their own versions and are not recalculated.

## Checks (implementation verification)

The full Python, JavaScript, contract and browser runs, with counts, are recorded in `docs/evidence/review-fix-0541.json`.

## Not addressed here

- The review's general observation stands: A–F coverage is incomplete (70 partial and 30 unimplemented named solutions in the 0.53.0 inventory).
- The engineering interpretations it lists remain open register entries: EDR-C53 (dn), EDR-C55 (nozzle Pm) and EDR-C58 (Rth).
