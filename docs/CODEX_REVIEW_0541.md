# Independent Codex follow-up review — 0.54.1

Reviewed the frozen [review-fix-0541.json](evidence/review-fix-0541.json), application 0.54.1 / engine 0.29.1. All **353 source hashes** matched in the frozen snapshot before and after this review. Root files also matched at the initial check. Checks ran against an isolated copy at `/private/tmp/ffs-codex-review-0541-du_rpdcm/source`, with disposable databases and `FFS_DB_PATH` set before imports. Claude retains development ownership; no implementation, test, dependency or shared-plan files were edited.

## Findings resolved

**F1 — closed.** The embedded, nozzle and bar calculators now reject any negative resulting secondary SIF before FAD evaluation. The change checks the computed contribution rather than forbidding signed coefficients. The exact negative-secondary request preserved from Codex's 0.53.0 review now returns **HTTP 422**. Its positive baseline still has edge Kr **1.0098320238052976** and remains outside the envelope. The new tensile-branch tests pass for all seven listed branch cases, including study blocking and signed profiles with positive SIFs. Inspection of the three calculator diffs against 0.54.0 shows only the negative-secondary guards, their error messages and calculator-version changes; no accepted-case formula was altered.

**F3 — closed.** Frozen package.json and package-lock.json both identify 0.54.1, as does the current entry in NEXT_INCREMENT.md. Historical entries remain intact.

**F2 — fixed for the five originally identified tool interfaces.** The shared `staleTool` helper removes the rendered result body and FAD, marks the status stale, clears stored results, and removes the corresponding old result figure. Its code preserves the edited input. The archived new browser scenario passed for bar, nozzle, embedded, plate and sphere, including focus preservation and failed-calculation behavior. This pass reviews the implementation and that recorded result; it does not supply a new live browser execution.

## Remaining follow-up R1 — Low: two input groups invalidate on blur rather than while typing

Locations in frozen `web/app.js`: **199** (`bindMultipleFlaws`, `[data-flaw-row]`) and **270–272** (`bindGrowth`, `[data-growth]`). Both still attach the `staleTool` call to **onchange** only. The growth form uses this selector for ordinary numeric fields such as target cycles; flaw rows use ordinary numeric depth/length inputs. For these controls, typing emits input events and leaves the old displayed result and stored form values unchanged until a change event on blur. There is no global input listener that compensates.

This is narrower than the original persistent-staleness defect: leaving the field triggers the new invalidation. However, the release note's broader claim that any input immediately removes old results is not yet true for these groups. The five-tool browser regression does not cover them.

**Reproduction:** calculate a fatigue-growth result; type a new target-cycle value and keep the field focused. The old growth result remains until blur. Likewise, group multiple flaws, then type a new depth/length in one row without leaving the field: the previous grouping remains visible. An isolated execution of the actual frozen binding functions confirmed no installed input handler, no invalidation on input, and successful invalidation only when onchange was invoked.

**Suggested fix:** use input events for the numeric/text controls in those groups, while retaining change events where needed for selects. Add regression checks that type after a completed result, explicitly retain focus, and verify immediate invalidation before blur. Preserve source-text values and avoid rerendering the edited field. Evidence: `.work/verification/codex-review-0541/event-probe.mjs` and `event-probe.json`.

## Verification performed

- Independently reran **516 Python tests**, all pass (8.594 s).
- Independently reran **59 JavaScript tests** and **nine frontend/API contract checks**, all pass. App JavaScript syntax also passes.
- Inspected the archived browser JSON: **106 passed**, zero skipped/flaky/unexpected results, no global/per-result errors. All **106 inline browser-error attachments** decode to empty arrays. Run started **2026-10-17T06:11:54.694Z**, duration **172.594 s**. No new live browser/server was launched.
- Confirmed the archived engine-0290 saved-study fixture is an exact byte-for-byte copy of the preceding 0.54.0 fixture. Existing immutable archive behavior passes the Python suite.
- Verified the unchanged frozen source after checks. Logs and reproductions are indexed in [the independent evidence](evidence/codex-review-0541.json), under `.work/verification/codex-review-0541/`.

No further numerical defect was found in this focused fix review. R1 remains a small UI follow-up. This is not an exhaustive review of the intervening 0.54.0 bar integration, every alternative geometry, report layout or complete Part 9/A–F coverage. The published external engineering-register artifact was not inspected. Source interpretation, engineering qualification and final acceptance remain separate open work.
