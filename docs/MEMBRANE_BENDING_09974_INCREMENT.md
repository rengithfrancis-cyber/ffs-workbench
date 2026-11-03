# 0.99.74 — Membrane and bending on the longitudinal cylinder routes as the first-order primary profile (owner decision 3, EDR-H99)

The owner's third decision of 2 November 2026 (feedback round 2, item F2-4 of [USER_FEEDBACK_2_ACTION_PLAN.md](USER_FEEDBACK_2_ACTION_PLAN.md)):
a flaw declared under **membrane and bending** on the longitudinal surface-crack cylinder route is no longer "not offered"; the Table 9B.12
polynomial solution takes it through the first-order primary profile. This is the author's own implementation verification, not independent
review ([CODEX_REVIEW_REQUEST_09974.md](CODEX_REVIEW_REQUEST_09974.md)). It adds a representation of the stress input, not a new solution:
engine 0.68.1; the polynomial route computes exactly what it computes for the same σ0–σ4 entered by hand (the unit test proves equality).
Inventory 2.0.70. The engineering assumption is recorded as **EDR-H99**.

## Rule

- **The mapping.** σ(x) = σm + σb·(1 − 2x/t), x from the cracked surface, bending tension at the cracked surface positive: σ0 = σm + σb,
  σ1 = −2σb, σ2 = σ3 = σ4 = 0 (Eq. 9B.3 with two terms). It is the convention the sphere and through-wall forms already use in "Use σ0 +
  σ1·x/t". The reference stress of the polynomial route (RCSCLE2/RCSCLL2) follows from the coefficients as for any entered polynomial;
  crack-face pressure is added separately by the K solution, as before.
- **The guide.** On the longitudinal surface-crack cylinder route (finite or infinite length, inside or outside surface) the declared loading
  "Membrane and bending" now maps to KCSCLE2/KCSCLL2 with the KCSCLE2 template, beside "Pressure" (KCSCLE1/KCSCLL1) and "Stress
  polynomial" (KCSCLE2/KCSCLL2); the candidate's note says how the stresses enter. The start dialog therefore starts such a flaw on the
  stress template, and the Method & coefficients guide shows the route AVAILABLE. The circumferential surface-crack route keeps its axial
  polynomial form (membrane and bending there is still taken by the arbitrary-stress route).
- **The builder.** "Build primary profile…" offers a third basis, **Membrane and bending stresses (first-order)**, with σm and σb and the
  convention stated; Fit shows the exact coefficients (fit error zero) and the usual chart; Apply writes σ0–σ4 and records the basis
  (`primary_profile.method = membrane_bending`, σm, σb, source). The engine re-derives the profile from the recorded basis and reports
  whether it matches the coefficients used (the "edited after building" rule of 9B.2.2.3 builders), and the engineering report prints the
  mapping, σm and σb and the coefficients.
- The builder's σm and σb are staged work in the update-notice inventory (the 0.99.66 owner fields).

## Tests

`tests/test_membrane_bending_09974.py` (4): the guide offers membrane and bending on the finite and infinite longitudinal routes (KCSCLE2 /
KCSCLL2) and still not on the circumferential surface route; the first-order profile and its sign convention (σb negative at the cracked
surface gives σ1 positive), the re-derivation check and its failure when a coefficient is edited; a run on the recorded basis equals the
same polynomial entered by hand (every Kp and Lr identical) and records the basis; the builder endpoint and the model validation.
`tests/browser/membrane-bending-09974.spec.cjs` (2): a new assessment declared under membrane and bending starts on KCSCLE2, the builder's
new basis fills σ0 = 25,000 and σ1 = −10,000 from σm = 20,000 and σb = 5,000, the saved draft carries the basis and the run re-derives it;
the Method & coefficients guide no longer marks the route "LOADING NOT OFFERED". The 0.99.49 tests that pinned the old offer are updated.
Both new files fail on a clean archive of 0.99.73.

## Versions

Application 0.99.74; engine 0.68.1; templates 1.1.0; finder 1.0.1; inventory 2.0.70. No schema change (14): the basis is a value of an
existing recorded block. No deployment kit is built for this increment; 0.99.69 to 0.99.74 join the next kit after Codex's review. The
owner's three decisions of 2 November are delivered; next are the remaining feedback items F2-5b and F2-5c.
