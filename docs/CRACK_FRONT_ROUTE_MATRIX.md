# Crack-front route matrix (0.99.41, EDR-H82, Codex R-54/R36-05)

9.4.3.2 STEP 12.2 asks for the critical location along the crack front. This matrix states, route by route, what the product evaluates.
It is the honest residual ledger for plan packages P3/P4/P5 of [CLAUDE_PARTIAL_COMPLETION_PLAN.md](CLAUDE_PARTIAL_COMPLETION_PLAN.md).
The inventory rows carry the same statement.

| Route (solution / reference stress) | Coefficients | Crack front evaluated | Open work |
|---|---|---|---|
| Longitudinal cylinder template, inside/outside — KCSCLE1/RCSCLE1, KCSCLE2/RCSCLE2 | Automatic Table 9B.12/9B.13 | **Whole front** (endpoints 9B.14.3; interior by the adopted 9B.14.4 kernel, EDR-H74/H75/H82) | P3: saved-assessment domain a/c ≤ 1.0 and ≥ 0.03125. The a/c > 1 branch to 2.0 and the long-crack blend are calculator-only and need paired K/reference-stress validation first. Inventory status **partial** |
| Same | Manual A0/A1 rows (0.99.41, R-51) | **Whole front**; a G0-only row uses [G0, 0, 0, 0, 0] | Manual ξ is endpoint-bound. With a residual or secondary K the front, and so the FAD, is incomplete. Use Table 9.3 |
| Same | Published example (mode `example`) | Endpoints only, by design | None: an exact reproduction of the published example |
| Plate surface — KPSCE1/2/3 (RPSCE1/2/3) | As implemented for the route | Endpoints only | P4 |
| Plate embedded — KPECE1/2 (RPECE1/2) | As implemented for the route | The route's tabulated points only | P4 |
| Cylinder circumferential surface — KCSCCE1/2/3 (RCSCCE1/2/3) | Tables 9B.14/9B.15; 9B.14 family | Endpoints only | P4 |
| Cylinder longitudinal arbitrary stress — KCSCLE3 (RCSCLE3) | 9B.14 family | Endpoints only (the tool diagnoses one angle) | P4 |
| Cylinder embedded — KCECLE, KCECCE (RCECLE, RCECCE) | As implemented for the route | The route's tabulated points only | P4 |
| Sphere surface — KSSCCE1/2/3 (RSSCCE1/2/3) | Tables 9B.19/9B.20; 9B.14 family | Endpoints only | P4 |
| Sphere embedded — KSECCE (RSECCE) | As implemented for the route | The route's tabulated points only | P4 |
| Fillet-weld toe — KFWSCE1 (RFWSCE1) | Table 9B.22 | Endpoints only | P4 |

**Consumers (P5, closed in 0.99.41 under R-52).** Wherever a front is evaluated, the governing point over endpoints and interior is used by
load-case ranking, saved studies, reruns, run comparisons, the limiting-flaw search, the tearing series, crack growth, the Annex 9I
peak Kr, the run, engineering and study reports and the FAD chart (`backend/ffs/fad_points.py`).

**Search (0.99.41, R-50).** A 1° scan on 1°–89° plus 10⁻⁴°, 10⁻³°, 0.01°, 0.05°, 0.1°, 0.25° and 0.5° from each endpoint. Every local maximum
is refined by golden-section search to 10⁻⁴°. An interior maximum within 0.5° of an endpoint, and within 10⁻⁶ relative of that endpoint's
Kr, is that endpoint (the front is continuous there). The remaining change at each end of the scan is reported (`edge_trend`).
