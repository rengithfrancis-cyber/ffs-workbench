# 0.99.61 — Repair from Codex's review of 0.99.59

[Codex's review](CODEX_REVIEW_09959.md) of `c28a71b` held 0.99.59 for repair with two P2 findings on the stale-page notice (EDR-H96).
This increment repairs both. Its browser tests fail on 0.99.60, which carries the 0.99.59 notice unchanged (Codex's two probes among them,
inverted to assert the repaired behaviour). This is the author's own implementation verification, not independent review
([CODEX_REVIEW_REQUEST_09961.md](CODEX_REVIEW_REQUEST_09961.md)). Engine 0.68.1 unchanged; inventory 2.0.57 (versions only). No
engineering assumption is added; EDR-H96 is amended in effect by the rule below, recorded in its verification column.

## R-85 (P2): the notice's assurance ignored unsaved tool input and went stale

**Checked.** Confirmed. The notice decided between three sentences from `state.pending` and `state.dirty` alone and was rendered once,
on the first differing version. Typed input in a standalone calculator, a working study, a comment, review or issuance being written and
open dialogs were all covered by "Nothing unsaved is open; reloading loses no work", and a draft edited after the notice appeared never
got the save button.

**Rule.** The notice lists what is unsaved on the page and what the reload does to each item, and never gives a blanket assurance:

- `unsavedWork()` reports the unsaved new assessment (kept in this browser), unsaved edits to the saved draft (saved first by the second
  button), the working study when it is not the saved one, a comment, review event or issuance being written, every open dialog that takes
  entries, and, from a page-wide edit listener, "what you typed into {the tab, card, dialog or page}" for any field edited since the page
  loaded that none of the above covers. Only when that list is empty does it say "No unsaved work was found on this page", naming what
  was checked.
- The notice is refreshed as editing goes on: the edit listener, `status()` and `render()` queue a re-render, so the save button appears
  when a draft becomes dirty and an item disappears when its dialog closes. "Later" hides it until the next version change.
- The four study calls that bypass the API wrapper (preview, save, list, open) now report the server's version too, as Codex's detection
  answer asked.

## R-86 (P2): "Save the draft and reload" discarded edits typed during the save

**Checked.** Confirmed. The button awaited the save and reloaded unconditionally, and the save itself replaced the title, basis and dirty
flag from the response, so anything typed while the PUT was in flight was overwritten and then lost in the reload.

**Rule.** A save is bound to the record and the edit generation it started from, and a save-and-reload to the place as well:

- `saveDraft` snapshots the draft id and the edit generation before the PUT. If the user typed meanwhile, the saved revision is recorded
  but the title, basis and dirty flag are left as typed, and the status says the edits are kept and not yet saved. If another record was
  opened meanwhile, the response updates nothing on screen.
- "Save the draft and reload" reloads only when the edit generation, the navigation stamp (mode, home view, tab, draft, snapshot and saved
  record, not the calculation generation) and the dirty flag are all as they were; otherwise it keeps the page, re-renders the notice (the
  save button stays while edits remain) and says why.

## Tests

New `tests/browser/repair-09961.spec.cjs` (5): Codex's tool-input probe (the notice names "what you typed into the Level 1 … tab" and
never the blanket sentence); the notice following editing from "No unsaved work was found" to the save button without a new version
event, then a clean save-and-reload; Codex's late-edit probe inverted (the page is kept, the typed value survives, revision 2 holds the
earlier value, a second save carries the late edit as revision 3, then the reload happens); moving to Home during the save (no reload,
the save reported); a study list reply raising the notice. `stale-frontend-09959.spec.cjs` keeps its three cases with the itemised wording.

## Versions

Application 0.99.61; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.57 (statuses unchanged). No schema change (14).
A deployment kit is built for the review; 0.99.56 remains live and the 0.99.59/0.99.60 hold stands until Codex closes R-85 and R-86.
