# 0.99.62 — Second repair of R-86 from Codex's review of 0.99.61

[Codex's repair review](CODEX_REVIEW_09961.md) of `aa20a80` found R-86 still open: during "Save the draft and reload", applying the
example's property methods (a button, not a typed field) and returning to the original tab let the reload discard that change, because
the 0.99.61 edit generation counted DOM input events only and the navigation stamp compared places, which are equal after leaving and
returning. R-85's typed-tool case is repaired; the five P3 tests pass; 0.99.60's source and pairing review remains pending. This
increment repairs the remaining path. It is the author's own implementation verification, not independent review
([CODEX_REVIEW_REQUEST_09962.md](CODEX_REVIEW_REQUEST_09962.md)). Engine 0.68.1 unchanged; inventory 2.0.58 (versions only). No
engineering assumption is added.

## Rule

- **Every assessment change is an edit.** `invalidate()`, the one function every change to the assessment goes through (typed inputs,
  presets, apply and reset buttons, imported and generated values, the example's property methods), now advances the edit generation,
  beside the page-wide input listener that still covers fields outside the assessment.
- **Every render advances a monotonic navigation epoch.** A save-and-reload compares the epoch, not the place, so leaving a tab and
  returning during the save is a move and keeps the page. Nothing in the save path itself renders (the workspace refresh redraws the
  lists only), so an undisturbed save still reloads.
- **A completion never clears a later edit.** `saveDraft` (0.99.61) keeps the title, basis and dirty flag when the edit generation moved
  during the save; with the generation now advanced by button-driven changes, the applied methods stay unsaved on the page and the status
  says so; the second save carries them.

## Tests

New `tests/browser/repair-09962.spec.cjs` (2): Codex's probe inverted (the applied method survives on the page, revision 2 keeps the
earlier mode, a second save-and-reload stores the applied mode as revision 3 and then reloads); leaving a tab and returning with no change
keeps the page and offers the plain reload. Both fail on a clean archive of 0.99.61. The 0.99.61 and 0.99.59 cases pass unchanged.

## Versions

Application 0.99.62; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.58 (statuses unchanged). No schema change (14).
A deployment kit is built for the review; the 0.99.61 kit is superseded; 0.99.56 remains live until Codex closes R-86.
