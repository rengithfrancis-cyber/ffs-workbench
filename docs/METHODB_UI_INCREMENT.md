# Method B curve editor and plotting — application 0.73.0

Application **0.73.0**, engine **0.32.1** (web/app.js; backend/ffs/fad.py one-line fix). Completes the owner's third 2026-10-17 decision: the Level 3 Method B material-specific FAD (backend in 0.72.0, docs/LEVEL3B_INCREMENT.md) is now selectable and auditable from the workspace.

## What changed

1. **Method & coefficients → "FAD curve · Level 3 Method B option" card.** The default stays the general Eq. 9.22 curve. Selecting the material curve opens the editor: base or weld metal (HAZ is not offered — the clause excludes it, and the server refuses it), elastic modulus, tensile strength, engineering/true data type, the stress–strain points (one pair per line) and the **required provenance** text. The curve's 0.2% offset yield is taken from the assessment yield strength automatically, so the Lr basis and the curve can never diverge. After a run, the card shows the recorded conversion statement, flow stress, material Lr,max, cut-off composition and the curve fingerprint.
2. **The current-FAD chart plots the archived ordinates.** With a material run, the envelope is drawn from the `fad.material_curve.ordinates` recorded in the result (no recalculation), the card is tagged `data-fad-curve="material_9_19"` with a METHOD B CURVE chip, and the chart's source note prints the result's `curve_reference`. General runs keep the catalogue Eq. 9.22 curve, byte-identical.
3. **Carry-through.** The selection lives in the calculation request, so drafts, saved runs, revisions and study cases persist and restore it (loadOptions round-trips the editor); the US↔SI switch converts the entered moduli, strengths and point stresses with the rest of the workspace.
4. **Engine 0.32.1:** the 0.72.0 backend compared the curve yield against the unit-normalized engine value, spuriously refusing SI Method B requests; the check now compares in the request's own units. Fixtures regenerated; the 0.32.0 fixture is archived (`engine-0320-saved-study-response.json`).

## Checks (implementation verification — not an independent review)

- **Browser:** new `tests/browser/material-fad.spec.cjs` — general default asserted, Method B entry through the card, archived-ordinate chart and chips, recorded conversion/fingerprint on the card, exact Kr-point equality with the general run (interaction unchanged), US↔SI switch with envelope parity to 9 places, the too-few-points refusal with guidance, and restoration of the general default.
- **Python 583; JavaScript 62; 9 contracts** (full suites on the final tree).
- **Full counts and freeze:** see `docs/evidence/methodbui-0730.json`.

## Known limits

- ~~The engineering report still charts the general envelope for Method B records~~ **Resolved in 0.74.0** ([REPORT_FIX_0740_INCREMENT.md](REPORT_FIX_0740_INCREMENT.md), EDR-C86): the reports draw the archived ordinates and print the recorded basis. The result's `curve_reference`, `cutoff_basis` and scope text are stored and shown on screen.
- No Level 3 label or acceptance is produced anywhere; the 9.4.4.2 sensitivity/uncertainty treatment remains outstanding (EDR-C85). Disposition stays `not_evaluated`.
