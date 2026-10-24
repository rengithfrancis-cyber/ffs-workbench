# Whole crack-front FAD for the longitudinal cylinder — application 0.99.36

Application **0.99.36**, engine **0.63.0**, engineering report template **2.42.0**, schema 14, coverage inventory **2.0.32**. Packages P3/P4
and the P5 closure of [the partial-completion plan](CLAUDE_PARTIAL_COMPLETION_PLAN.md). Register row EDR-H75. Closes the last four partial
entries (KCSCLE1, KCSCLE2, RCSCLE1, RCSCLE2): **the inventory has no partial entry left**. Implementation verification by the implementing
author, not independent review.

## What changed

9.4.3.2 STEP 12.2 asks for the critical location along the crack front. The longitudinal cylinder routes with automatic Table 9B.12/9B.13
coefficients now evaluate the whole front (`backend/ffs/crack_front.py`, `engine.longitudinal_front`):

| Item | Rule |
|---|---|
| Endpoints | Unchanged: deepest (φ = 90°) and surface (φ = 0°) points by the dedicated 9B.14.3 forms; the result's two `points` are unchanged, so every existing consumer and stored record reads as before |
| Interior | G0/G1 from the same table rows at β = 2φ/π, G2–G4 by the 9B.14.4 kernel as adopted (EDR-H74); K-primary by the same form as the endpoints (full Eq. 9B.187/9B.188, the G0-only KCSCLE1 form, or the stress polynomial), K-residual and K-secondary at the same angle |
| FAD per point | STEPs 8/9 on the point's own K; Table 9.3 ξ at its own Lr/X; FAD length √(c²cos²φ + a²sin²φ) (PTB-14 Example 9.7, PDF 398); the deepest-point constraint |
| Search | 5° grid on 5°–85° and a golden-section refinement of the highest grid Kr to 1e-4° (at most 60 iterations); both endpoints are candidates; the refined Kr and its change from the grid are reported |
| FAD verdict | The governing complete result over the endpoints and the interior: an interior point outside the envelope makes the FAD outside; the level outcome lists the governing interior point |
| Incomplete front | A manual or published ξ is bound to an endpoint and never serves an interior point: where a secondary/residual K needs ξ, the front and the FAD are incomplete |
| Not changed | The reference stress (a section property, RCSCLE1/RCSCLE2); the published-example reproductions (endpoint-only, bounded reproductions); other routes |

**Example where the endpoints miss the answer** (`tests/test_crack_front_09936.py`): Ri = 60 in, t = 1 in, a = 0.6 in, c = 1.5 in, 458 psi, full Eq.
9B.187, no residual stress. Both endpoints are inside the FAD; the front at φ ≈ 85.8° is not, so the FAD is outside and the Level 2 criterion is not
met. An independent dense scan (0.01° steps, K recomputed from the tables, the kernel and Eq. 9B.187 written out in the test) gives the same
governing Kr to 1e-6 and angle to 0.02°. Shallow cracks remain governed by the deepest point.

The browser test found, before release, that the interior first used the polynomial form while the endpoints of a new assessment used the
G0-only KCSCLE1 pressure form; the front now uses exactly the endpoint form (a regression test checks it).

## Plan ledger (P5)

| Partial entry | Closed in | Basis |
|---|---|---|
| clause:9.4.3.1 | 0.99.34 | Literal Level 2 policy, owner decision (EDR-H73) |
| clause:9B.14.4, equation:9B.281–9B.300 (21) | 0.99.35 | Adopted kernel, owner decision after independent derivation (EDR-H74) |
| solution:KCSCLE1/KCSCLE2/RCSCLE1/RCSCLE2 | 0.99.36 | Whole-front FAD (EDR-H75) |

Errata (P0): 0.99.33 (EDR-H72). Every closure is `implemented_pending_review`; none is qualified.

Remaining, explicitly **not** delivered by this plan:

- **Assessment domain.** The saved assessment keeps 0.03125 ≤ a/c ≤ 1.0 (the shared a ≤ c validator and the coefficient provider); the code's
  tables reach a/c = 2.0 with the long-crack blend below 0.03125, which only the longitudinal calculator offers. Extending the assessment needs the
  Q branch above a/c = 1 through characterization, growth and interaction checks.
- **Other semi-elliptical routes** (plate, sphere, circumferential cylinder, the 9B.14 arbitrary-stress families, KCSCCE3 etc.) keep their endpoints;
  the same front machinery could serve them once their interior G0/G1 and paired reference stresses are reviewed.
- The plan's other incomplete branches — 9.3.6.6(b)(2)(ii) interpolation, 9.4.3.4/9I general profiles, Annex 9J Level 2 MAT (with errata items 21/22),
  the 9.4.4 probabilistic option, VIII-3 KD-4, leak-rate/COA models, external databases — stay as recorded in their inventory rows.
- PE confirmation of EDR-H72–H75; a committee answer would supersede the two owner decisions. Independent review of 0.99.33–0.99.36.
