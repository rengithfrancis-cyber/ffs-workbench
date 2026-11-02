# Independent closure review request — 0.99.65

Requested 1 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the fourth repair of R-85 from [your closure review of 0.99.64](CODEX_REVIEW_09964.md)
against the immutable commit and report new findings as R-87 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.65 | `12e3e05` | R-85: every edited control classified by what its edit changed (carried by the draft save, held by a staging owner's state, or held only by the control), never by its tab; profile builder, Charpy helper and first-order stress entries added to the staging owners; the library check compares with the form's defaults; the save button names the loss | [REVIEW_REPAIR_09965_INCREMENT.md](REVIEW_REPAIR_09965_INCREMENT.md) | `docs/evidence/review-repair-09965.json` |

Your three probes (`docs/evidence/codex-review-09964-20261101/staging-probes.spec.cjs`) are repeated in `tests/browser/repair-09965.spec.cjs`
with inverted assertions, with the first-order stress helper you inspected statically and a clean-draft control.

Points that most need an independent eye:

1. **The classification itself.** An edit is "carried" when the serialised title, basis and `requestPayload()` changed between the event
   and the end of its handlers; "staged" when the owner's declared state changed; otherwise "dom". Is there a control whose handler
   commits to the saved content later than its own event (a debounce, a fetch, a blur-only handler on a `select`), so that an edit is
   recorded as DOM-only and then forgotten on the next render, or as staged when it is in fact never saved?
2. **The owner map** (`ownerOf`, `STAGED`). Is there a staging surface outside it whose state is not the draft, the kept assessment, a
   calculator form, the study, a comment, review or issuance draft, or one of the declared helpers? Such an edit is now listed by the
   conservative fallback ("entries typed or selected in … that no save carries"); please check that it is, and that the fallback does
   not fire for controls the save does carry.
3. **The forgetting rules.** Settled DOM-only entries are dropped on every render (the view is rebuilt from state), carried edits older
   than the last persistence point are forgotten, and a later event on the same control that changes nothing keeps the earlier
   classification. Does any of these drop an entry that is still on the page and still unsaved?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`12e3e05`: 1,235 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,235 OK on SQLite (8 skipped) and on a disposable PostgreSQL (8 skipped), JavaScript 69, contracts
passed, browser 277/277 (`.work/verification/ver131/`, untracked; a first full run had one failure when the disk filled during the
samples test, ENOSPC, kept as `browser-run-1-enospc.log`; the suite was rerun in full after the author's scratch extractions were removed).
No AWS resource, model, tag or release was created or changed.

> **Answered** by [CODEX_REVIEW_09965.md](CODEX_REVIEW_09965.md): the four 0.99.64 cases repaired; R-85 still open (a staged classification suppressed edits
> the owner's predicate missed: reviewer name, review outcome, profile x-column choice), repaired in 0.99.66
> ([CODEX_REVIEW_REQUEST_09966.md](CODEX_REVIEW_REQUEST_09966.md)); deployment on hold.
