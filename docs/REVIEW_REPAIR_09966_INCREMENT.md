# 0.99.66 — Fifth repair of R-85 from Codex's closure review of 0.99.65

[Codex's closure review](CODEX_REVIEW_09965.md) of `12e3e05` found the profile-text, Charpy, first-order-stress and library-default cases
repaired (21 notice tests) and R-85 still open on a false-negative boundary of the 0.99.65 classification: an edit classified as "staged"
was skipped by the edit ledger on the assumption that its owner's notice predicate covered every field, while the review predicate checked
notes and dispositions only and the profile predicate text, source and result only. Three independent probes: a reviewer name typed on a
saved record and a review outcome chosen but not recorded both got "No unsaved work was found" and were lost on reload; the profile builder's
x-column choice alone was omitted beside a dirty draft. Codex also identified the issuance conclusion statically. R-86 stays closed. Codex's
repair direction: a staged classification must not by itself suppress a warning; suppression needs evidence that the specific edit is
represented by a warning, has been saved or applied, or has reverted to its baseline, with each owner's fields reviewed together. This
increment does that. It is the author's own implementation verification, not independent review
([CODEX_REVIEW_REQUEST_09966.md](CODEX_REVIEW_REQUEST_09966.md)). Engine 0.68.1 unchanged; inventory 2.0.62 (versions only). No engineering
assumption is added.

## Rule

- **Owners edited in place compare their complete editable state with a baseline.** Each such owner in `STAGED` declares its object and
  its editable fields: the review draft (state, reviewer name and role, notes, dispositions), the comment draft (body, author name and role,
  anchor STEP and section, thread target), the issuance draft (conclusion, conclusion text, firm reference, issuer name, supersede reason),
  the profile builder (basis method, x-column, points, source) and the Charpy and temperature helpers (the four entries). `ownerChanged`
  takes the baseline the first time the owner's object is seen, which is before any edit: a fresh object is pristine by construction
  (`freshReviewDraft`, `freshIssuanceDraft`, the comment literal, the builder's literal, the empty helpers; the actor prefill runs in the
  render that creates it), and `recordEdit` takes it before the first edit's handlers run. The owner is listed while its state differs
  from that baseline, so every field counts; a revert clears the item, and a recorded submit clears it too because `clearSent` restores the
  sent fields in place.
- **A staged classification suppresses nothing by itself.** A staged record in the ledger is skipped only when its owner's item is already
  listed; otherwise the owner is listed whenever its state still differs from its baseline. The owners whose predicates already compare the
  complete state with what is saved or applied (measured-flaw draft, multiple-flaw rows, policy, library, calculators by baseline, the
  working study) are unchanged.
- The earlier narrower predicates remain as additional conditions (notes or dispositions; a comment body or anchor; issuance text; a fitted
  profile result; a helper entry), so nothing listed in 0.99.65 is listed less.
- The 0.99.65 ledger, the 0.99.63 calculator baselines and the 0.99.62 save binding are otherwise unchanged. The profile item now reads
  "points, source or choices".

## Tests

New `tests/browser/repair-09966.spec.cjs` (3): Codex's reviewer-name probe inverted, with the name cleared back to the baseline reporting
no unsaved work again; the review outcome chosen and not recorded, cleared by recording the acceptance, then an issuance conclusion chosen
without any text listed; the profile x-column choice alone beside the dirty draft with the save button naming the loss, cleared by choosing
the original column back. All three fail on a clean archive of 0.99.65 (`1d0af62`). The 21 earlier notice tests pass; the 0.99.65 profile
test carries the new item wording.

## Versions

Application 0.99.66; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.62 (statuses unchanged). No schema change (14).
A deployment kit is built for the review; the 0.99.65 kit is superseded; 0.99.56 remains live until Codex closes R-85.
