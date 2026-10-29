# 0.99.55 — Repair from Codex's closure review of 0.99.54

[Codex's closure review](CODEX_REVIEW_09954.md) of `5007f03` closed R-82, answered the three review questions (field lists complete,
whole-object dispositions acceptable, the second card check correct) and reported one P2 finding, R-83, adjacent to the shared reset
rule. This increment repairs it. Its browser tests fail on 0.99.54, Codex's two probes among them. This is the author's own
implementation verification, not independent review ([CODEX_REVIEW_REQUEST_09955.md](CODEX_REVIEW_REQUEST_09955.md)). Engine 0.68.1
unchanged; inventory 2.0.51 (versions only). No engineering assumption is added, so there is no new register entry.

## R-83 (P2): a completed reply save detached a reply composed while it was pending from its thread

**Checked.** Confirmed. Since 0.99.53 the comments save compared and reset `body`, `parent_id` and `resolves` one by one. A second reply
typed while the first reply's save was pending kept its text (the body had changed) but lost its thread (the parent was still the one
sent, so it was cleared): the form switched from "Reply" to "New comment" without asking, and the text composed as a reply was then
saved as a new root thread. Choosing Reply again on the same thread during the save did not help, because re-selecting the same id is
indistinguishable from leaving it. Codex reproduced both on the persisted `parent_id`; the 0.99.53 inline comparison behaved the same.

**Rule.** A comment's text and its thread target are one composition:

- The text is cleared only if it is unchanged since it was sent (as before).
- The target (`parent_id`, `resolves`) is cleared only when the text was unchanged **and** no target was chosen since the save started.
  Every explicit Reply, Resolve or cancel advances a per-draft target counter (`targetTurn`), so choosing the same thread again counts.
- Consequences: a reply typed during the save stays a reply; a target chosen again, even the same one, is kept; a cancel or a switch to
  another thread during the save holds; and an uninterrupted save still clears text and target together, so the form returns to
  "New comment" as before.

The review and issuance cards keep the 0.99.54 per-field rule (`sentFields`/`clearSent`), whose fields are independent scalars; the
comments handler states its composition rule inline. The record, draft and card bindings of 0.99.53 and the read guards of 0.99.52 are
unchanged. No waiting was added.

## Tests

New `tests/browser/repair-09955.spec.cjs` (3 tests): the reply typed during a pending reply save (Codex's simpler case: stays "Reply",
stored under the root, one thread); Reply chosen again on the same thread during the save (Codex's explicit-action case); and a control
that a reply save with nothing composed afterwards clears its target, with a cancel chosen during a save holding. Each holds the response
with a route, not a sleep. The first two fail on a clean archive of 0.99.54; the control passes there, as it documents retained behaviour.
`repair-09952.spec.cjs` (R-79), `repair-09953.spec.cjs` (R-81), `repair-09954.spec.cjs` (R-82) and `comments.spec.cjs` pass unchanged.

## Versions

Application 0.99.55; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.51 (statuses unchanged). No schema change (14).
