# 0.99.63 — Second repair of R-85 from Codex's closure review of 0.99.62

[Codex's closure review](CODEX_REVIEW_09962.md) of `63341f0` closed R-86 and found R-85 still open: loading a calculator preset (PTB-14
Example 9.6 in the circumferential calculator) replaces the tool's form state without an input event, so the update notice said "No
unsaved work was found" and the reload lost the inputs. The 0.99.61 catch-all saw input events only and the 0.99.62 assessment
invalidation counter does not run for calculators. This increment repairs it. It is the author's own implementation verification, not
independent review ([CODEX_REVIEW_REQUEST_09963.md](CODEX_REVIEW_REQUEST_09963.md)). Engine 0.68.1 unchanged; inventory 2.0.59
(versions only). No engineering assumption is added.

## Rule

- **Calculator inputs are inventoried by state, not by events.** Each of the 21 calculators keeps its inputs in one form object in
  `state` (`TOOL_FORMS` maps them to their tabs). After every render, the baseline of any form that has just appeared is recorded; the
  notice lists "inputs changed or selected in the {calculator} calculator · not kept across a reload (a saved tool run is kept on the
  server)" for every form whose state differs from its baseline, however it was changed: typed, a preset, an import, a reset or a
  switch of units. Opening the calculators afresh resets the baselines.
- **One entry per calculator.** The typed catch-all of 0.99.61 no longer repeats a calculator the baseline already lists, and its wording
  is "inputs typed or selected in {the tab, card, dialog or page}", as Codex asked, rather than claiming they were typed.
- The unused navigation stamp of 0.99.61 is removed (Codex's cleanup note); the monotonic epoch of 0.99.62 stands.

## Tests

New `tests/browser/repair-09963.spec.cjs` (2): Codex's preset probe inverted (the notice names the circumferential calculator and never
says no unsaved work); a calculator opened and left untouched reports no unsaved work, and typing in it is then inventoried once. Both
fail on a clean archive of 0.99.62. The 0.99.61 typed-tool case keeps its assertion with the new wording.

## Versions

Application 0.99.63; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.59 (statuses unchanged). No schema change (14).
A deployment kit is built for the review; the 0.99.62 kit is superseded; 0.99.56 remains live until Codex closes R-85.
