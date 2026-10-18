# Applicability layout (P1-2) — application 0.67.0

Application **0.67.0**. Backend, engine, applicability register (0.20.0) and all saved-record formats are unchanged — a frontend layout increment (web/app.js, web/styles.css). Every check, declaration, evidence field and note is still present; nothing was removed or reworded except the summary gaining the satisfied count.

**Owner context:** P1-2 from docs/DEMO_READINESS_TODO.md ("applicability tab length", sized M): the tab ran ~5,400 px tall because ~30 check cards and ~10 evidence forms rendered fully expanded.

## What changed

1. **Checks grouped by status.** The check cards render in three groups — **Not satisfied**, **Requires review**, **Satisfied** — in that order, each with a count label. The satisfied group is collapsed behind "Satisfied · N — show"; the two groups that need attention stay expanded. The `data-check`/`data-status` contract is unchanged (the cards stay in the DOM), so saved records, reports and every existing spec read them as before.
2. **Summary first.** The card's summary line now carries all three counts (it previously omitted satisfied) alongside the existing scope, register version and Level-2 eligibility line.
3. **Evidence forms collapsed.** Each engineering-evidence editor is a `<details>` whose summary shows the review title and a status chip; it opens automatically whenever the entry has recorded content (status, reviewer, evidence or a binding), so an in-progress review never hides.

## Checks (implementation verification)

- **Browser:** `workflows.spec.cjs` opens the inspection review via its summary before recording it (the only spec that edits evidence forms); all `data-check`/`data-status` assertions across nine specs pass unchanged; the 390 px overflow checks pass.
- **Full counts and freeze:** see `docs/evidence/applayout-0670.json`.

## Known limits

- The grouping is per status only; a filter by check kind (declaration / geometry / evidence) was considered and skipped as unnecessary at the current check count. P1-1 (number formatting, long-paragraph disclosure — needs owner decision D3) and P1-4 (tool defaults / save-to-project — introduces a new record type, owner decision) remain open.
