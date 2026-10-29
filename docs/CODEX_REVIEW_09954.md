# Independent closure review — FFS Workbench 0.99.54

Reviewed 28 October 2026 against application `5007f0336b28bc2e6becb83364e5d56408f12d19`; review request `7bf5068524661baf4a7e1b5576cb32584b8ad328`. Previous review/evidence commit: `e71333f7ec9864cb19c31d59c0bccf08f975c840`.

**R-82 is repaired and can close. A neighboring P2 issue remains: R-83, a pending comment save clears the thread target of a later reply while preserving its text. The next submission becomes a new thread.** I recommend repairing R-83 before deployment; this is not an unqualified clean-release recommendation.

The review used an isolated archive and disposable databases. Claude remains implementation owner. No shared application implementation, owner document, production database or AWS resource was changed. Review artifacts are uncommitted.

## R-83 — P2: A completed reply save detaches a later reply from its chosen thread

**Location:** `web/app.js:1841–1844`, particularly the independent resets of `body`, `parent_id` and `resolves` at `:1843`; compare the explicit Reply action at `:1835` and `clearSent` at `:1809`.

The shared helper compares and resets each field separately. When the user changes the reply text during a pending save, `body` is retained. But `parent_id` still equals the submitted thread ID, so completion clears it. The preserved text is now rendered as a **New comment**, even though it was composed as a reply. Explicitly choosing Reply on that same thread again does not help: assigning the same ID is indistinguishable from leaving the target untouched.

**Deterministic independent reproduction:**

1. Create a root comment on a saved assessment. Choose Reply and submit `First reply`.
2. Let the real server save it, but hold the POST response in the browser.
3. While that response is pending, click **Reply again on the same root**. Wait for its refresh to show the first saved reply, then type `Second reply typed while saving`. The editor still identifies the action as Reply.
4. Release the first POST response. The second text survives, but the completion handler clears its target and renders it as a new comment.
5. Submit the surviving text. The stored second comment has **`parent_id: null`**, rather than the root's ID. The first reply remains correctly attached, and there are now two root threads.

The desired-behavior assertion fails on the persisted API result, not merely a transient DOM state. A simpler variant that types the second reply without clicking Reply again fails the same way. Both use real server writes, deterministic held responses and no guessed sleep. The second variant makes the user's new target choice explicit.

This is a comment association defect, not deletion of the text or corruption of the first saved reply. The form changes from Reply to New comment when the response arrives, but it does not ask the user to choose a new thread; the text they entered under Reply is subsequently saved with a different relationship.

**Repair direction:** preserve the pending composition's action/target together with its text. A completed save must not clear the target of a later reply, including a new Reply action selecting the same ID. Track composition/target edits or treat the reply body and target as one submission context. Keep the successful-save reset when no later composition exists, and preserve explicit cancel or switches to other threads. Add regression cases for both variants above. Per-field value equality alone cannot distinguish a fresh selection of the same target.

**Evidence:** [explicit-action probe](evidence/codex-review-09954-20261028/codex-explicit-reply-09954.spec.cjs), [failure log](evidence/codex-review-09954-20261028/explicit-reply.log), [stored result](evidence/codex-review-09954-20261028/explicit-reply-target.json), `explicit-reply-before.png`, `explicit-reply-after.png`; the simpler case is in `codex-completion-09954.spec.cjs`, `browser-independent-verified.log` and `reply-target.json`.

The inline 0.99.53 comparison had the same behavior. This is a neighboring pre-existing gap exposed by auditing the shared reset rule, not a regression introduced by extracting the helper in 0.99.54. No additional finding is inferred for resolution actions without a reproduction.

## R-82 closure and the three review questions

**R-82 can close.** Both original independent late-edit probes pass unchanged: review notes and issuance conclusion text survive their earlier save. Independent broader probes also preserve every edited review scalar, every edited issuance scalar including the supersession reason, and a changed disposition set. The original R-79/R-81 probes and all six cross-record success/error checks still pass.

1. **Field lists:** the review list covers state, reviewer name/role, notes and dispositions. The issuance list covers conclusion, text, reference, open-workspace issuer name and supersession reason. Record IDs and the existing issuance ID are structural context, not editable draft fields. Authenticated issuer identity comes from the server/session; the hidden draft issuer field adds no editable omission. Resetting untouched review/issuance fields to their existing fresh defaults preserves prior behavior. Comments deliberately retain name, role and anchors as before. No missing editable review/issuance field was found; comments' relationship fields have the coupling problem in R-83.
2. **Whole-object dispositions:** acceptable for this form. A change to any flag keeps the complete in-progress disposition set rather than clearing the rest of the context. The independent probe submits one flag, adds another while pending, and verifies both remain. The author's separate test checks that an untouched disposition set is cleared after its own save. Per-flag clearing is not required to close R-82. The snapshot is a JSON string, so subsequent nested edits do not mutate it; insertion-order differences can retain more, but do not cause loss of changed values.
3. **Second card check:** correct. An independent probe lets A's review POST finish, holds the ensuing workspace GET, navigates to B and types B's review notes, then releases the GET. B's notes survive and no extra B review GET is issued. The same-record probes verify that A still refreshes when it remains visible.

## Independent verification

| Check | Result |
|---|---|
| Immutable manifest | All 1,304 recorded hashes match |
| Python / SQLite | 1,227 run, passed; 8 skipped |
| Python / disposable PostgreSQL | 1,227 run, passed; 10 skipped |
| JavaScript | 69 passed |
| Frontend API contracts | Passed |
| Original full browser suite | 252/252 passed on its first run, no retries or flaky results; 11.2 minutes |
| Independent 14-case browser group | 13 passed, 1 failed: R-83's typed-reply case |
| Explicit same-target Reply action probe | 1 failed: R-83 confirmed on the persisted parent ID |
| Original starter calculations | 55/55 calculate |
| Material/route sweep | 440 cases: 431 resolved with matching previews, 6 expected missing supplied-toughness refusals, 3 expected bolt/nozzle Master Curve refusals |
| Master Curve API sweep | 52 accepted and 3 expected refusals; no unexpected results, request-check 500s, hidden-c changes or neutral-value changes |
| Public-tool yield guards | 28 expected-status checks passed |
| Embedded-ring bound | 56 checks passed |

The independent passing browser group consists of the six cross-record success/error cases, original R-79 and R-81 probes, two original R-82 probes, and three broader field/workspace probes. The original full suite was collected before adding these probes to the isolated copy. An initial independent-run filename filter also matched the enclosing `codex-...` directory and selected the full suite; that extra runner was stopped and replaced with a path-anchored filter. Its incomplete output is not counted as a test result or an application failure.

Previous calculation and owner-feedback software closures retain their status under these regression checks. H91, H92, H94 and H95 remain PE items. This review does not establish engineering acceptance or prove absence of all application defects.

## Deployment artifact check

Read-only local checks confirm:

- Application archive SHA-256: `24af73b7385ab6f5f771c449d4ae08f0396c9191cf50212eb7c778220e4a7007`; **917 regular files**.
- Operators archive SHA-256: `c2179c329279f19db0844ae45d5c07c271b88b5044f7eb7acecd899a90769c90`; **6 regular files**.
- All **148** matched runtime files under backend, web and scripts agree byte-for-byte with application commit `5007f03`.
- No filenames matched the checked database, PDF, private-key or credential patterns. This is filename screening, not a comprehensive secret-content audit.

The hashes and file counts agree with the handoff. AWS preflight, image publication, migration and the claimed upgrade rehearsal were not independently rerun. Nothing was deployed.

Evidence is under [docs/evidence/codex-review-09954-20261028](evidence/codex-review-09954-20261028/). Source and probes ran in `.work/codex-review-09954/`; shared implementation and tests remain unchanged.
