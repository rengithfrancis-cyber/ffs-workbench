# 0.99.65 — Fourth repair of R-85 from Codex's closure review of 0.99.64

[Codex's closure review](CODEX_REVIEW_09964.md) of `add995c` found the measured-flaw repair complete (16 notice tests) and R-85 still open:
the notice still took a touched workspace tab as covered by a dirty draft unless the control carried the 0.99.64 helper flag, which named
only the measured-flaw controls. Three independent probes: primary-stress profile points and source entered in the 9B.2.2.3 builder but not
applied were absent from the notice and lost by "Save the draft and reload"; Charpy helper entries were absent; and an untouched materials
library form raised "a reference-library entry being entered". R-86 stays closed. Codex's repair direction: remove the blanket inference,
suppress a warning only when the particular control's entry is demonstrably carried by the save, with an explicit inventory of editable
surfaces and a conservative fallback for unclassified edits. This increment does that. It is the author's own implementation verification,
not independent review ([CODEX_REVIEW_REQUEST_09965.md](CODEX_REVIEW_REQUEST_09965.md)). Engine 0.68.1 unchanged; inventory 2.0.61
(versions only). No engineering assumption is added.

## Rule

- **Every edited control is classified by what its edit changed, never by the tab it sits in.** The page-wide edit listener records each
  edited control (`recordEdit`) with its owner (`ownerOf`: a dialog, the first-order stress inputs, the multiple-flaw table, the 9.3.6
  helper, the profile builder, the Charpy and temperature helpers, the issuance, comments or review card, the materials library or policy
  form, a calculator tab, the Studies tab, or the assessment itself). Once the control's own handlers have run (`settleEdits`, a zero
  timeout, also forced before the notice is built) the edit is classified: **carried** when the content a draft save or the kept new
  assessment holds (title, basis and `requestPayload()`) changed; **staged** when the owner's staging state changed (the owner's state then
  decides what the notice says); **dom** when nothing in state changed, so the entry lives only in the control and is listed for as long as
  the control still holds that value (a render rebuilds the view from state, so a settled DOM-only entry is dropped on render; one whose
  owner's state now reflects it is staged or carried by then).
- **Staging owners are declared once** (`STAGED`): measured-flaw entries, multiple-flaw rows, policy edits and a library entry as in
  0.99.64, plus the primary-stress profile points and source until applied to σ0–σ4, the Charpy and temperature helper entries (9F.1–9F.4,
  T_local), and the first-order stress entries (σ0, σ1) that are held by their controls until the button uses them. Each is listed with
  its real fate; nothing is applied silently to persist it. The library check compares the draft with the same defaults that create it, so
  an untouched form is not a warning.
- **The conservative fallback.** A DOM-only entry whose owner has no named item is listed as "entries typed or selected in … that no save
  carries"; a carried edit with neither a dirty draft nor a kept new assessment to hold it is listed as before ("not on the server unless
  you saved them"); carried edits older than the last persistence point (draft saved or opened, new assessment started) are forgotten.
- **The button says what it does not save.** When other listed work exists, the button reads "Save the draft and reload (the other listed
  work is lost)", as Codex suggested; the warning remains the contract, the button does not refuse.
- A comment being written now also counts an anchor section or STEP; an issuance also counts an issuer name typed in the open workspace.
- The 0.99.63 calculator inventory and the 0.99.62 save binding are unchanged.

## Tests

New `tests/browser/repair-09965.spec.cjs` (5): Codex's profile probe inverted (the profile item beside the draft edits, two items, the
button naming the loss, the saved draft without the staging, as warned); the Charpy helper beside a dirty draft; an untouched library
form reporting no unsaved work and a typed name then listed; first-order stress entries listed while held by their controls and gone once
the button uses them; a clean draft with the profile builder and the helpers opened and untouched reporting no unsaved work. The first four
fail on a clean archive of 0.99.64 (`e27d341`); the control passes there and here. The 16 earlier notice tests pass unchanged.

## Versions

Application 0.99.65; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.61 (statuses unchanged). No schema change (14).
A deployment kit is built for the review; the 0.99.64 kit is superseded; 0.99.56 remains live until Codex closes R-85.
