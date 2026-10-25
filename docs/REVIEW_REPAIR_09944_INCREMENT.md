# 0.99.44 — Repairs from the multi-agent code review of 0.99.43 (EDR-H85)

The owner ran a multi-agent code review (`/code-review ultra`) on 0.99.43 (`a9bbaec`) before deploying it. It reported ten findings. This
increment checks each one against the code and repairs it. Findings 1–4, 6 and 10 have tests that fail on 0.99.43. Finding 5 is correct
to rounding on 0.99.43 and now has an invariance test; findings 7–9 are consistency changes (8 has an agreement test). The review was an automated reviewer working from the code; this increment is the author's own
implementation verification. Neither replaces Codex's independent closure review
([CODEX_REVIEW_REQUEST_09941_09944.md](CODEX_REVIEW_REQUEST_09941_09944.md)). Engine 0.68.1; inventory 2.0.40 (versions only).

| # | Finding | Checked | Repair |
|---|---|---|---|
| 1 | The whole-wall residual guard refused a crack-face fit only when its recorded range was below the wall (`fit_range_x_over_t < 1`); the 9D.12 repair profile records a/t, so a range of 1 would pass, while the form hides the repair profile on these routes | Confirmed as a guard/menu disagreement. Through `calculate` it cannot be reached today, because the model refuses a depth ≥ t. Every through-wall and hole sample refuses the repair profile at 0.3 t and 1.0 t repair depths | The guard refuses the repair weld on every whole-wall consumer by its weld, whatever the recorded range |
| 2 | `declaration_for` took the first loading the guide offered for the route and recorded it as the engineer's declaration | Confirmed: sample 22 (KCTCL, declared membrane and bending) was given "pressure"; 37 of the 55 sample routes can be declared with more than one loading or orientation | The loading and orientation are the engineer's statements. After a route edit, the save dialog sends the earlier declaration (`prior_declaration`). The server keeps its loading and orientation when the new route offers them, or takes the only one the route offers, and otherwise refuses with the reason. A derived declaration is stored with `declaration_derived: true`. With the prior declaration, all 55 samples derive their own route, loading and orientation. Templates 1.0.7 |
| 3 | A malformed template calculation (a route block that is not an object) gave a 500 | Confirmed: `tee_junction: "x"` and `plate: 5` raised AttributeError or TypeError past the handler | `entered_route_of` refuses a calculation without a method family, and any route block that is not a set of options, with a ValueError (422). `build` also turns any lookup or type error in a derivation into a 422 |
| 4 | An empty placeholder block beside the real one decided the route (first in the fixed order) | Confirmed: `plate: {}` beside sample 30's hole block classified the route as plate | A calculation with more than one route block is refused (`ROUTE_BLOCKS`). No sample carries two |
| 5 | The second piece of Eq. 9B.300 mapped x with a·s while its width was a(1 − s), so the two need not meet at x = a | The effect is at rounding level. A collinear breakpoint placed anywhere in the second piece changed K by at most 4e-16 relative to K, and 4e-14 relative to the second piece itself, down to 90° − 10⁻⁶°, the narrowest angle the coefficients accept. There the piece is already narrower than one floating-point step at x = a | The second piece is mapped from x0 = a − a(1 − s), for both its bounds and σ(w), so it meets the tip exactly. The first piece keeps a·s. The collinear-breakpoint invariance is now a test. Weight-function calculator 1.7.1 |
| 6 | Rate-law range warnings were collected from every rate evaluation, including a predictor that ended the integration | Confirmed in both integrators (growth tool and remaining life): one set was shared by every evaluation | Each evaluation returns its own warnings. `integrate` keeps those of the recorded states and of the predictor of each accepted step, and drops those of a trial that stopped the integration. Codex's B31.12 case still records its Eq. 9F.170 warning. Growth 1.4.1; remaining-life workflow 1.2.1 |
| 7 | `build` re-ran the guide match that `declaration_for` had just made | Confirmed | `derive_declaration` returns the declaration with its route and title; `build` uses them |
| 8 | A third copy of the through-wall rule (`whole_wall_consumer`) beside the input relevance | Confirmed (two copies in code that must agree; applicability builds its own requirement rows) | `relevance.through_wall` is the one rule; it reads a request as entered or validated, and `whole_wall_consumer` uses it. A test checks that both agree on every sample |
| 9 | The sample-guidance reset was copied at nine sites, four of which left the sample's route key behind | Confirmed | `detachSample()` clears the sample and its route key everywhere. The editor resets still clear the journey step (which is not sample-specific) |
| 10 | A late guide response still replaced the reason field inside the guide card, losing focus while it was typed | Confirmed by a browser test that fails on 0.99.43 | The focused field inside the card (by id, or its declaration key) is refocused with its caret after the card is replaced |

## Tests

`tests/test_review_repair_09944.py` (one class per finding) and browser `tests/browser/repair-09944.spec.cjs` (F2: the prior declaration is
sent and the template is marked derived; F10: focus and caret kept, checked to fail on the 0.99.43 card replacement). Changed tests:
`tests/test_review_repair_09943.py` (a derivation without a prior either answers the sample's route or refuses; Codex's edited-plate case
sends its earlier declaration) and `tests/test_own_workflow.py` (templates 1.0.7). The saved-study fixtures in `docs/fixtures/` were
regenerated for engine 0.68.1; only versions, hashes, identifiers and timestamps changed.

## Versions

Application 0.99.44; engine 0.68.1; weight-function calculator 1.7.1; growth 1.4.1; remaining-life workflow 1.2.1; templates 1.0.7;
inventory 2.0.40 (statuses unchanged: 4 partial, 1,598 implemented pending review, 50 reference only). No schema change (14).
