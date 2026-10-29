# 0.99.54 — Repair from Codex's closure review of 0.99.53

[Codex's closure review](CODEX_REVIEW_09953.md) of `8f6a9f2` closed R-81's cross-record draft loss and reported one P2 finding, R-82,
adjacent to it. This increment repairs it. Its browser tests fail on 0.99.53, Codex's own two late-edit probes among them. This is the
author's own implementation verification, not independent review ([CODEX_REVIEW_REQUEST_09954.md](CODEX_REVIEW_REQUEST_09954.md)).
Engine 0.68.1 unchanged; inventory 2.0.50 (versions only). No engineering assumption is added, so there is no new register entry.

## R-82 (P2): review and issuance saves erased edits typed on the same record while the save was pending

**Checked.** Confirmed. 0.99.53 bound a review or issuance save's completion to the draft object it was given and cleared that object
whole (`state.reviewDraft = null`, `state.issuanceDraft = null`). The form edits the same object in place, so text typed after Submit left
its identity unchanged, and the completed save dropped it: the first review event or issuance was stored correctly and the card showed it,
but the notes or conclusion text typed during the save was gone, neither sent nor kept. Codex reproduced both; the comments card already
had the per-field rule from 0.99.53 and was not affected.

**Rule.** A completed write resets only the fields it carried whose value is still what it sent. Before the POST the handler snapshots
those fields (`sentFields`); on success `clearSent` compares each against the draft as it stands and resets the unchanged ones to the
fresh value (`freshReviewDraft`, `freshIssuanceDraft`). The comments handler now uses the same two helpers in place of its 0.99.53
inline comparison; its behaviour is unchanged. Consequences:

- Notes, a conclusion text, a reviewer or issuer name, a firm reference, a supersede reason, an outcome or a disposition changed while the
  save was pending stay in the form after it completes. Dispositions are compared as a whole (JSON), so a disposition entered during the
  save survives and is cleared by its own save, like any other field.
- Fields left as sent are cleared exactly as before: after an uninterrupted save the form is empty, the outcome back at "reviewed", the
  role at "reviewer", the conclusion at the default.
- The record, draft and card bindings of 0.99.53 and the read guards of 0.99.52 are unchanged. Codex's suggestion is taken: the review
  handler checks `cardShows` again after its awaited workspace refresh, so a navigation during that await no longer triggers a redundant
  refresh of whatever card is then showing.

No waiting was added anywhere.

## Tests

New `tests/browser/repair-09954.spec.cjs` (3 tests): Codex's review late-edit probe (second notes kept, first notes stored, the name
and outcome that were sent cleared); a disposition entered while a review save is pending (kept, then cleared by its own save, which the
history shows); Codex's issuance late-edit probe (second conclusion kept, first issued, the issuer sent cleared). Each holds the response
with a route, not a sleep. All three fail on a clean archive of 0.99.53. `repair-09953.spec.cjs` (R-81) and `repair-09952.spec.cjs`
(R-79) pass unchanged with the shared helpers.

## Versions

Application 0.99.54; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.50 (statuses unchanged). No schema change (14).
