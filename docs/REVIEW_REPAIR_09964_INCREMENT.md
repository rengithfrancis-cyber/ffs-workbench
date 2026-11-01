# 0.99.64 — Third repair of R-85 from Codex's closure review of 0.99.63

[Codex's closure review](CODEX_REVIEW_09963.md) of `328f624` found the calculator repair complete (12 notice tests and 21 independent
calculator checks) and R-85 still open on one omission: with a dirty draft, measured-flaw entries typed into the 9.3.6 helper but not
applied were absent from the notice, because the 0.99.61 catch-all treated every touched workspace tab as covered by the draft save, and
"Save the draft and reload" then discarded them. R-86 stays closed. This increment repairs the omission. It is the author's own
implementation verification, not independent review ([CODEX_REVIEW_REQUEST_09964.md](CODEX_REVIEW_REQUEST_09964.md)). Engine 0.68.1
unchanged; inventory 2.0.60 (versions only). No engineering assumption is added.

## Rule

- **Staged helper work is inventoried by state, with its real fate.** `unappliedHelpers()` lists: measured-flaw entries (9.3.6) whose
  draft differs from the applied characterization or its defaults ("not part of the draft; lost on reload unless applied first");
  multiple-flaw rows (9.3.6.5) that differ from the grouped flaws in the applied characterization; on the verification pages, policy
  edits that differ from the saved policy and a reference-library entry with anything entered. None of these is part of what the draft
  saves, and the notice says so; nothing is applied silently to persist it.
- **A tab is never assumed covered.** The edit listener marks an edit made inside a helper (the measured-flaw fields, the multiple-flaw
  table), and when a draft is dirty or a new assessment pending, a touched tab with helper edits is still listed (generically, when no
  named helper item already covers it) instead of being dropped with the assessment fields.
- The 0.99.63 calculator inventory and the 0.99.62 save binding are unchanged.

## Tests

New `tests/browser/repair-09964.spec.cjs` (4): Codex's helper probe inverted (with a dirty draft the notice lists the measured-flaw
entries beside the draft edits, two items); the same helper with a pending new assessment (listed beside the kept assessment); a
multiple-flaw row added and not grouped; policy edits on the verification pages, cleared by saving them. All four fail on a clean archive
of 0.99.63.

## Versions

Application 0.99.64; engine 0.68.1 (unchanged); templates 1.1.0; finder 1.0.1; inventory 2.0.60 (statuses unchanged). No schema change (14).
A deployment kit is built for the review; the 0.99.63 kit is superseded; 0.99.56 remains live until Codex closes R-85.
