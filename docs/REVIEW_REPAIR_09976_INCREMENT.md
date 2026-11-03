# 0.99.76 — Repair of R-90 from Codex's review of 0.99.75: the update notice across a unit switch

[Codex's closure review of 0.99.75](CODEX_REVIEW_09975.md) closed **R-89** (all seven focused browser checks and the 70 JavaScript tests
passed independently; the SI → US case of the original finding is now reported correctly, and the applied basis survives a save and reopen)
and held 0.99.75 for **R-90 (P2)**, a regression introduced by that repair: switching units made the update notice forget the builder's
unapplied entries. `convertAssessmentExtras` returns a cloned builder, the unit handler installs it as the new `state.profileBuilder`, and
`ownerChanged('profile')`, keyed by object identity, took the already-edited, already-converted fields as the clean baseline; the repair had
also cleared `result`, the owner's other reason to warn. The entries were still lost on Reload now / Resume pending, now unwarned. Codex's
desired-behaviour assertion passed on 0.99.74 and failed on 0.99.75. This increment repairs it. It is the author's own implementation
verification, not independent review ([CODEX_REVIEW_REQUEST_09976.md](CODEX_REVIEW_REQUEST_09976.md)). No calculation changed: engine 0.68.1,
inventory 2.0.72 (versions only).

## Rule

- **The builder's clean baseline converts with the builder.** Before the unit handler replaces the builder, it keeps the baseline recorded
  for that object. After the replacement it rebuilds the baseline's field values (`method`, `x_basis`, `text`, `source`, `membrane_stress`,
  `bending_stress`), converts them through the same `convertAssessmentExtras` call with the same direction, and sets them as the baseline of
  the new object (`setOwnerBaseline`). An edited builder therefore stays edited and listed by the notice, with its fate "lost on reload unless
  fitted and applied first"; an untouched builder's baseline converts to itself and stays clean; Apply and Close still clear the item as before.
  Nothing is applied or saved to achieve this, and no stale old-unit fit becomes applicable (the 0.99.75 drop of `result`, `basisPoints` and
  `error` is unchanged).
- A builder with no recorded baseline (none can exist today: `#profile-open` and `recordEdit` both record one) falls back to the first
  observation, as before.
- Choosing a method or x basis counts as a choice, as the 0.99.66 contract says ("points, source or choices"); the controls in the tests open
  the builder without choosing.

## Tests

`tests/test_property_options.mjs` (one new case): a clean baseline of nulls and blanks converts to itself, an edited one differs from the
converted clean baseline, the same entries convert alike with and without a result, and absent keys stay absent. `tests/browser/repair-09976.spec.cjs`
(4): Codex's notice assertion inverted (the item survives the switch, a tab change, and the switch back, with the converted values shown);
an untouched builder is never listed; after a conversion, fitting and applying clears the item (σ0 = 172.37 MPa); closing clears it and a
reopened builder starts clean until entries are typed. On a clean archive of 0.99.75 (`eb2118b`) the first, third and fourth browser tests fail
(each asserts the item after the switch) and the untouched-builder control passes, as it should; the unit case passes there too, since it
pins the conversion property the carry relies on rather than the carry itself, which lives in `web/app.js`.

## Versions

Application 0.99.76; engine 0.68.1; templates 1.1.0; finder 1.0.1; inventory 2.0.72 (versions only). No schema change (14). No deployment
kit is built for this increment; 0.99.69 to 0.99.76 join the next kit after Codex closes R-90.
