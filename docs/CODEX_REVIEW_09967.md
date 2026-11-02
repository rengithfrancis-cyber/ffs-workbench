# Independent closure review — 0.99.67

Reviewed 1 November 2026 against immutable increment `86cb561842e5ae906725c98f33495079e497c11f`, request `4a83181`. **R-85 remains open (P2); keep deployment on hold. R-86 remains closed.** The Reply/Resolve timing repair passes. The new post-submit baseline introduces two problems below. Claude remains implementation owner; no shared implementation or AWS changes were made.

## R-85 — post-submit baseline treats later author edits as saved

The comment handler captures the POST payload before awaiting the request, but resets the baseline using the mutable draft after that wait (`web/app.js:2060–2068`). An author name or role entered while saving is therefore declared clean even though the server received the earlier value.

Independent reproduction, run separately for name and role:

1. Open a saved assessment's comments. Enter author “Original author”, role reviewer, and body “Posted comment”. Display the simulated update notice.
2. Submit and hold the successful POST response after the server commits it.
3. Change only the author name to “LATE UNSAVED name”, or only the role to approver, while the response is held.
4. Release the response. The typed change remains visible, but the notice says “No unsaved work was found”.
5. Query the saved thread: it still records “Original author” / reviewer. Reload and reopen the record: the later name or role is gone.

A separate late-body control stays listed correctly. Thus this is specifically the baseline for retained metadata, not a failure of the existing comment-body preservation rule. No stored comment is misattributed by these probes; the warning falsely implies the later local edit is accounted for.

## Related baseline isolation problem

`setOwnerBaseline(owner, values)` (`web/app.js:147`) looks up the *currently open* owner object. The success callback passes values from the draft that started the POST. If A's save completes after B has opened, it writes A's baseline values against B's object.

Independent reproduction holds A's comment POST, opens B, establishes B's clean notice with an empty comment name, then releases A. B's form stays unchanged but is now reported as a comment being written. This proves a cross-record false warning. The probe does not claim that B's text was overwritten or that a comment was saved to the wrong record. The baseline update bypasses the existing record binding even though the form refresh remains guarded.

These are within R-85's warning/baseline contract; no new R-87 is assigned.

Repair direction: bind a baseline update to the exact originating draft object/record, and derive the clean retained metadata from the captured submitted values, not from post-await live state. Leave any later metadata change distinguishable from the submitted state. Body and target clearing must continue to follow the existing composition rules. Normalize payload values consistently when comparing them with UI values (for example anchor step strings versus numeric payload values). A completion for A must not replace B's baseline. The helper comment claiming retained fields are on the server is only true for the submitted values.

## Answers to the request

1. **Other button mutations:** the supplied Reply, Resolve and cancel paths now update immediately in both timing orders, and the earlier helper tests pass. The newly added post-submit baseline is itself a programmatic owner-state operation and is the confirmed remaining problem. No additional independent button mutation was established in this scoped review.
2. **Post-submit contract:** unchanged author/anchor values actually sent may reasonably become clean retained defaults. Values edited during the save are not part of that comment and must not become clean just because its response arrived. The name and role probes establish this directly. Anchors should follow the same submitted-versus-current rule; no separate anchor-loss claim is made here.
3. **Creation sites:** source inspection found the five owners created through the instrumented review/comments/issuance rendering paths, profile-open action and toughness-helper initialization/binding; resets also set these owners to null. No separate uninstrumented creation path was confirmed. That does not make a globally resolved post-submit reset safe across records.

## Verification and evidence

All 29 supplied notice tests passed on the isolated archive: repair-09961 through repair-09967 and stale-frontend-09959. All four final independent probes passed their assertions: two late-metadata defect cases, one cross-record baseline defect case, and the late-body preservation control. These defect-probe passes are not release acceptance.

The first cross-record attempt found the banner still displaying A's item immediately after B's asynchronous card loaded. The final probe renders away and back before releasing A to establish an explicitly clean B baseline, isolating the completion bug. No claim that this initial stale-banner observation is an additional validated finding is made.

Evidence: [codex-review-09967-20261101](evidence/codex-review-09967-20261101/), with exact probes, logs, screenshots and hashes. The probes use UI actions, disposable local records/databases, a held POST response and health-header interception; they do not inject application state. Review notes and evidence are left uncommitted.

This is not a full Python/PostgreSQL/browser rerun or deployment-kit certification. The independent 0.99.60 / EDR-H97 source/pairing review remains pending, as do the other five UI-audit gaps and PE items H91/H92/H94/H95. Live 0.99.56 is unchanged. Frozen verification folders and owner files were untouched; free space was about 3.2 GiB at the start.
