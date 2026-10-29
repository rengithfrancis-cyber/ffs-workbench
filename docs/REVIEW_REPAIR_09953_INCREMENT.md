# 0.99.53 — Repair from Codex's closure review of 0.99.52

[Codex's closure review](CODEX_REVIEW_09952.md) of `48cad58` closed R-79 and R-80, completed R-72's software geometry closure (EDR-H94
and EDR-H95 still pending PE acceptance), preferred the warned embedded-ring bound to a refusal, and reported one P2 finding, R-81. This
increment repairs it. Its browser tests fail on 0.99.52, Codex's own held-save probe among them. This is the author's own implementation
verification, not independent review ([CODEX_REVIEW_REQUEST_09953.md](CODEX_REVIEW_REQUEST_09953.md)). Engine 0.68.1 unchanged; inventory
2.0.49 (versions only). No engineering assumption is added, so there is no new register entry.

## R-81 (P2): a late comment-save response for record A erased the draft being typed on record B

**Checked.** Confirmed. 0.99.52's read guards bound every GET to its card's latest turn and record, but the completion of a POST was not
bound to anything: the comments success callback replaced the global `state.commentDraft` with record A's cleared draft and refreshed
whichever card was on the page. With A's save held while the user opened B and typed, A's completion cleared B's editor. A's comment was
saved; B's unsaved text was lost. The review and issuance success callbacks had the same shape (`state.reviewDraft = null`, a refresh of
the current card); Codex reproduced the comments case only.

**Rule.** A write's completion belongs to the record that started it, in all three cards:

- The draft it clears is the draft object it was given, and for a comment only the fields it sent and that are unchanged since (body,
  reply target, resolve target). Text typed after Submit on the same record survives the save; another record's draft is never touched.
- It refreshes the card only while the card still shows that record (`cardShows`); after navigating away nothing is re-read or re-rendered
  on the other record, and the status line reports the save.
- A failed write reports into the card's error line only while the card shows the record; otherwise the status line carries the message,
  never another record's form.

No waiting was added anywhere. The read guards of 0.99.52 are unchanged.

## Notes from the review

- Codex's preference is recorded: keep the warned embedded-ring bound (EDR-H95) for PE evaluation rather than refuse; the crack-plane
  reading itself remains a PE item. No change.
- The attribution of the earlier `comments.spec.cjs` intermittency to R-79 stays "likely cause" (HANDOFF wording checked).
- The 0.99.52 kit's archive was reported with 799 files; Codex counted 834 regular files. The count in this note's kit is taken from the
  tarball listing of regular files.

## Tests

New `tests/browser/repair-09953.spec.cjs` (3 tests): Codex's held-save probe (B's draft intact, B not refreshed by A's save, A's comment
saved, A's form clear afterwards); text typed after Submit on the same record survives the save and only the sent text is cleared; the
review-card variant (B's review notes intact while A's event is recorded as SUBMITTED). Each holds the response with a route, not a sleep.

## Versions

Application 0.99.53; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.49 (statuses unchanged). No schema change (14).
