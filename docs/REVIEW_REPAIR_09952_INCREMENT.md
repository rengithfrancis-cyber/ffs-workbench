# 0.99.52 — Repair from Codex's closure review of 0.99.51 (EDR-H95)

[Codex's closure review](CODEX_REVIEW_09951.md) of `8133222` closed R-77, R-78 and R-73, kept R-74 to R-76 closed, and reported two P2
findings, R-79 and R-80, which keep R-72's geometry closure partial. This increment repairs both. Its Python tests fail on 0.99.51 (17 subtest
failures); its browser tests fail on 0.99.51 too (Codex's own held-response probe is one of them). This is the author's own implementation
verification, not independent review ([CODEX_REVIEW_REQUEST_09952.md](CODEX_REVIEW_REQUEST_09952.md)). Engine 0.68.1 unchanged; inventory
2.0.48 (versions only).

## R-79 (P2): an older comments response could hide a successfully saved reply

**Checked.** Confirmed. `refreshCommentsCard` started one read when Reply or Resolve was selected and another after the comment was saved;
every response wrote the card, so a slower pre-save response replaced the saved reply or reopened a resolved thread on screen. The record
was never wrong, only the display, and the user could reasonably post the reply again. This is also the likely cause of the intermittent
`comments.spec.cjs` failure reported with 0.99.48 and 0.99.51 (a reply "not rendered within 10 s" when the post-save read lost the race).

**Rule.** A card refresh writes its host only if it is still the latest refresh of that card (`state.commentsTurn`) and the host is still
on the page showing the same record type and id. Every write (the POST of a comment, a review event or an issuance) advances the turn
first, so a read started before the write can no longer change the card; the refresh after the write renders the saved state. A superseded
response is dropped, its draft untouched. The same guard is applied to the review card and the issuance block, which had the same shape
(`state.reviewTurn`, `state.issuanceTurn`); the review-flags card already had one. No waiting was added anywhere, in the app or the tests.

## R-80 (P2): embedded 360° cracks were classified as infinite for the Master Curve length

**Checked.** Confirmed. `EmbeddedOptions.shape == 'infinite'` is one label for two geometries: an infinite-length crack in a plate or a
longitudinal cylinder crack (KPECL, KCECLL, §9B.5.16) and a 360° ring inside the wall for a circumferential cylinder crack or a sphere
(KCECCL §9B.5.17, KSECCL §9B.6.8). 0.99.51 sent all of them to the literal infinite branch, so a shell whose whole circumference was 2.64 in
was recorded as "2c beyond the 4 in cap" without the EDR-H94 warning. The numbers were hidden by the cap on the worked samples.

**Rule (EDR-H95).** The helper dispatches on the component and orientation, not the label:

| Embedded crack | 2c | Standing |
|---|---|---|
| Plate or longitudinal cylinder, infinite length (KPECL, KCECLL) | beyond the cap, so L is the cap | literal |
| Elliptical, any component (Figure 9B.5) | 2c as entered | literal |
| Circumferential cylinder or sphere, 360° (KCECCL, KSECCL) | the circumference of the crack plane, 2π(Ri + max(d1, t − d1)) | pending PE confirmation |

An embedded flaw breaks no surface, so the 0.99.51 surface-length reading is not copied to it: its 2c is its length in its own plane, which
is what Figure 9B.5 draws for the elliptical crack and what the entered 2c already gives. For the ring that length is the circumference of
the crack plane. The request does not record which surface x = 0 is (EDR-C48: "chosen by the user, normally the inside surface"), so the
ring's radius is one of Ri + d1 and Ri + t − d1; the farther is read, which is the longer L and so the lower KJc. Both lie inside the wall,
so the reading is bounded by 2πRi and 2π(Ri + t) and is symmetric in d1 ↔ t − d1; nothing reaches the cap by assumption. The run warns
("2c read as the flaw's length in the crack plane … pending PE confirmation (EDR-H94, EDR-H95)") and the record carries the basis with the
solution, figure and radius. Recording the datum surface in `EmbeddedOptions` would remove the bound; that is a model change left for a
later increment. The elliptical embedded basis is now labelled "elliptical embedded crack (Figure 9B.5)" rather than "semi-elliptical".

Codex's rows (`embedded-length.json`, read unchanged): sample-11 and sample-42 at scale 1 give rings of 129.4 in and 757.8 in, both beyond
the cap, so their Kmat is unchanged; sample-11 at scale 0.02 gives 2.589 in, below the cap, and a higher Kmat than 0.99.51 reported for it.

## Scope notes from the review

- The ring helper's `getattr(opt, 'external', False)` branch is unreachable from a saved assessment (`RingOptions` has no `external`
  field); it is not described as verified external-ring support. Left as is; noted in EDR-H94's verification column.
- "A loaded or converted assessment starts unlinked" in the 0.99.51 note meant loading through `setCalculation` (a saved record, a copy,
  a new assessment), not a US/SI unit change, which keeps the recorded link. Clarified here; the behaviour is unchanged and tested.

## Tests

New `tests/test_review_repair_09952.py` (5 tests): Codex's three rows read as rings in the crack plane, warned and recorded, with the
preview equal to the run, Kmat unchanged where the ring is longer than the cap and higher where it is shorter; the ring inside the wall and
symmetric in the datum over 0.1 ≤ d1/t ≤ 0.9, never assumed at the cap; the plate and longitudinal infinite cracks literal and unwarned;
the four elliptical embedded samples at 2c as entered; every embedded sample previewing exactly the run. `tests/test_review_repair_09950.py`
is updated for the elliptical label.

New `tests/browser/repair-09952.spec.cjs` (2 tests): Codex's held-response probe (the reply stays after the older response is released)
and the same ordering around Resolve (the thread stays resolved). Both hold the response with a route, not a sleep.

## Versions

Application 0.99.52; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.48 (statuses unchanged). No schema change (14).
