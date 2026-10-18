# Codex review 0.55.1 finding N1 — application 0.73.1

Application **0.73.1** (web/app.js, one binding line; tests/browser/crack-growth.spec.cjs regression). Backend, engine (0.32.1), records and every other view are unchanged.

**Owner context:** the owner relayed [the Codex review of 0.55.1](CODEX_REVIEW_0551.md); its R1 verification needed no action (closed back in 0.55.1), and its separate low-severity finding **N1** was still present through 0.73.0.

## N1 — load-block source text was coerced to a number

`bindGrowth` treated a value as text only for SELECT elements or the key `source`, so the **Load block source** text input (`block_source`) went through `Number(...)`: ordinary text became NaN → null in the JSON payload, and `GrowthSettings` (which requires a string) rejected the run instead of preserving the entered evidence. The binding now decides **by input type** — anything that is not a `type="number"` input stays text — which fixes `block_source`, keeps `source` working, covers any future text field in the form, and leaves every numeric field's conversion unchanged. The rainflow history textarea and the remaining-life tool's `data-rl-text` fields were already bound correctly and are untouched.

## Checks (implementation verification — not an independent review)

- **Browser:** the variable-amplitude spec now types `Operating spectrum A` into the block source and asserts the submitted request and the recorded result carry it verbatim (`loading.source`).
- **Python 583; JavaScript 62; 9 contracts; full browser suite** on the final tree.
- **Full counts and freeze:** see `docs/evidence/n1fix-0731.json`.

## Known limits

- None beyond the existing register; no engineering interpretation was involved (a UI event-handling defect).
