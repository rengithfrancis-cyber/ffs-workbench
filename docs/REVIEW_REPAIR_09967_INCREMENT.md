# 0.99.67 — Sixth repair of R-85 from Codex's closure review of 0.99.66

[Codex's closure review](CODEX_REVIEW_09966.md) of `0fe5584` found the reviewer-field and profile-choice cases repaired (24 notice tests) and
R-85 narrowed to the comment thread target. Four independent probes (Reply and Resolve, each before and after the first notice): a thread
chosen before the first notice inventory was captured by `ownerChanged` as the clean baseline, so the notice said "No unsaved work was found"
and, after cancel, raised a false warning; a thread chosen while the notice was visible did not refresh it, because the target buttons fire no
input event. No comment body was lost. R-86 stays closed. Codex's repair direction: take the baseline where the clean object is created, after
the actor prefill and before any command can mutate it; have every target command refresh the notice; verify completed submissions against
the intended clean baseline. This increment does that. It is the author's own implementation verification, not independent review
([CODEX_REVIEW_REQUEST_09967.md](CODEX_REVIEW_REQUEST_09967.md)). Engine 0.68.1 unchanged; inventory 2.0.63 (versions only). No engineering
assumption is added.

## Rule

- **The baseline is taken at creation.** `ownerChanged(owner)` is now called where each clean object is created, after the actor prefill and
  before any command or edit can touch it: the review card after its prefill, the comments card after its prefill (so before Reply, Resolve
  or cancel), the issuance card when its draft is set, the profile builder when it is opened, the Charpy and temperature helpers when they are
  bound. First observation remains the fallback, and `recordEdit` still observes before an edit's handlers run.
- **Target commands refresh the notice.** Reply, Resolve and cancel (`chooseTarget`) queue a notice refresh after the mutation, so a chosen
  thread is listed at once as "a comment being written" and a cancel clears it at once, with no tab render needed.
- **A submitted comment resets the baseline to what remains.** After a successful add, `setOwnerBaseline('comment', …)` makes the retained
  fields (an author name and anchor kept for the next comment, now recorded on the server) the clean state with an empty body and no thread
  target, so only a body typed or a target chosen during the save stays listed (the 0.99.53/0.99.55 composition guards are unchanged).
- The 0.99.66 field lists and ledger, the 0.99.63 calculator baselines and the 0.99.62 save binding are otherwise unchanged.

## Tests

New `tests/browser/repair-09967.spec.cjs` (5): Codex's four probes inverted (Reply and Resolve, each chosen before the first notice and while
the notice is shown: listed at once, cleared at once by cancel, and still clean after a render), and a reply typed and added that clears the
item while the thread choice is not kept as the clean state. All five fail on a clean archive of 0.99.66 (`fdf9194`). The 24 earlier notice
tests and the comments suite pass unchanged.

## Versions

Application 0.99.67; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.63 (statuses unchanged). No schema change (14).
A deployment kit is built for the review; the 0.99.66 kit is superseded; 0.99.56 remains live until Codex closes R-85.
