# Crack-front route matrix (0.99.41, EDR-H82, Codex R-54/R36-05)

9.4.3.2 STEP 12.2 asks for the critical location along the crack front. This matrix states, route by route, what the product evaluates.
It is the honest residual ledger for plan packages P3/P4/P5 of [CLAUDE_PARTIAL_COMPLETION_PLAN.md](CLAUDE_PARTIAL_COMPLETION_PLAN.md).
The inventory rows carry the same statement.

| Route (solution / reference stress) | Coefficients | Crack front evaluated | Open work |
|---|---|---|---|
| Longitudinal cylinder template, inside/outside — KCSCLE1/RCSCLE1, KCSCLE2/RCSCLE2 | Automatic Table 9B.12/9B.13 | **Whole front** (endpoints 9B.14.3; interior by the adopted 9B.14.4 kernel, EDR-H74/H75/H82) | P3 delivered in 0.99.60 (EDR-H97): the assessment takes the printed domain 0 < a/c ≤ 2.0 (Q by Eq. 9B.16 above 1; the note (e) long-crack blend below 0.03125), paired with Eq. 9C.85 or Table 9C.2, checked against the calculator cell by cell on both surfaces. Independent review and engineering qualification remain. Inventory status **implemented pending review** |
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
| Plate with a hole, bore surface and corner — KPHSC1, KPHSC2 (RPHSC1, RPHSC2) (0.99.43, Codex L1) | 9B.4.3/9B.4.4 | Endpoints only (φ = π/2 and 0) | P4 |
| Nozzle corner, quarter-circular — KNCC1, KNCC2 (RNCC1, RNCC2) (0.99.43) | 9B.8.1/9B.8.2 | The solution's points only | P4 |
| Round bar and bolt, semi-circular — KBSCC, KBSC (RBSCC, RBSC) (0.99.43) | 9B.10 | The solution's points only | P4 |

**Rule (0.99.43, EDR-H84).** Every solution row whose source title names a curved front (semi-elliptical, elliptical, quarter-circular or
semi-circular) carries a crack-front statement in the inventory. The rows are found by that title, not by a code pattern; 0.99.41's
pattern missed the hole, nozzle and bar/bolt rows. `tests/test_front_repair_09941.py` checks every such row.

**Consumers (P5, closed in 0.99.41 under R-52).** Wherever a front is evaluated, the governing point over endpoints and interior is used by
load-case ranking, saved studies, reruns, run comparisons, the limiting-flaw search, the tearing series, crack growth, the Annex 9I
peak Kr, the run, engineering and study reports and the FAD chart (`backend/ffs/fad_points.py`).

**Search (0.99.41, R-50).** A 1° scan on 1°–89° plus 10⁻⁴°, 10⁻³°, 0.01°, 0.05°, 0.1°, 0.25° and 0.5° from each endpoint. Every local maximum
is refined by golden-section search to 10⁻⁴°. An interior maximum within 0.5° of an endpoint, and within 10⁻⁶ relative of that endpoint's
Kr, was treated as that endpoint in 0.99.41–0.99.42; that tie rule is withdrawn in 0.99.43 (EDR-H84) because it could report a lower
Kr across the FAD limit. The governing point is the highest Kr found. The remaining change at each end of the scan is reported (`edge_trend`).
