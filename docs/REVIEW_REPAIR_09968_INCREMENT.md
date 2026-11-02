# 0.99.68 — Seventh repair of R-85 from Codex's closure review of 0.99.67

[Codex's closure review](CODEX_REVIEW_09967.md) of `86cb561` found the thread-target cases repaired (29 notice tests) and R-85 still open on
the post-submit comment baseline added in 0.99.67: it was built from the live draft after the await, so an author name or role edited while
the save was in flight read as clean although the server had the earlier value (and was lost on reload), and it was written against
whichever comment draft was open, so a completion for record A reset record B's baseline (a false warning on B). Late comment-body edits
remained protected. R-86 stays closed. Codex's repair direction: bind the baseline update to the originating draft, derive the clean retained
metadata from the submitted values rather than post-await state, keep the composition rules for body and target, compare like with like.
This increment does that. It is the author's own implementation verification, not independent review
([CODEX_REVIEW_REQUEST_09968.md](CODEX_REVIEW_REQUEST_09968.md)). Engine 0.68.1 unchanged; inventory 2.0.64 (versions only). No engineering
assumption is added.

## Rule

- **The post-submit baseline is the submitted state, for the submitting draft only.** Before the POST is awaited, the comment handler
  captures the UI values it carries (author name and role, anchor STEP and section, as the form holds them). After success the baseline is
  set from those values with an empty body and no thread target, and `setOwnerBaseline` applies it only if the draft that started the
  submit is still the open comment draft; another record's draft is never rebaselined. A name, role or anchor changed during the save
  therefore differs from the baseline and stays listed; the composition rules of 0.99.53 and 0.99.55 for body and target are unchanged.
- **The comment owner's baseline is its only predicate.** The earlier narrower condition (a body, anchor or STEP present) is removed for
  comments: after an add, a retained anchor is part of the clean state, and before any add, a typed anchor differs from the creation
  baseline and is listed anyway.
- The 0.99.67 creation-time baselines, the 0.99.66 field lists, the 0.99.65 ledger and the 0.99.62 save binding are otherwise unchanged.

## Tests

New `tests/browser/repair-09968.spec.cjs` (5): Codex's probes inverted with a held POST response: an author name, a role and (control) a body
edited while the save is in flight each stay listed and the stored comment keeps the values it was sent with; a comment saved on record A
leaves record B's clean baseline untouched; and metadata unchanged during the save (name and anchor section) is the clean state afterwards.
On a clean archive of 0.99.67 (`4a83181`) the name and cross-record tests fail, and the unchanged-metadata control fails too (the retained
anchor fired the narrower predicate, a stale warning); the body control passes there as intended. The role variant also passes on 0.99.67
in the author's runs, so it does not discriminate the 0.99.67 defect Codex observed for the role; it is kept as a guard of the contract. The 29 earlier notice tests and the comments suite pass unchanged.

## Versions

Application 0.99.68; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.64 (statuses unchanged). No schema change (14).
A deployment kit is built for the review; the 0.99.67 kit is superseded; 0.99.56 remains live until Codex closes R-85.
