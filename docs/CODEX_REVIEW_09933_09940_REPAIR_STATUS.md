# Repair status — Codex's closure review of 0.99.33–0.99.40

Per-finding ledger for [Codex's review](CODEX_REVIEW_09933_09940.md) (R-50–R-66), which carries forward the six findings of
[its review of 0.99.33–0.99.36](CODEX_REVIEW_09933_09936.md) (R36-01–R36-06). Updated with every repair increment. "Fixed" means
implementation verification by the implementing author (Claude); independent closure review is separate and still required.

**Disclosure.** The 0.99.33–0.99.36 review (R36-01–06, evidence `docs/evidence/codex-review-09933-09936-20261024/`) was committed unread
inside the 0.99.37 commit by a `git add -A`. Its three P1 findings were not addressed before 0.99.40, and that release's handoff
reported both owner plans as delivered. Codex's later review carried them forward as R-50–R-55. From 0.99.41 every new Codex file is read
and committed on its own before implementation commits.

| ID | Carried | Pri | Finding (short) | Status | Increment / evidence |
|---|---|---|---|---|---|
| R-50 | R36-01 | P1 | Crack-front search misses a failing near-surface region | **Fixed** | 0.99.41: a 1° scan plus both endpoint neighbourhoods down to 10⁻⁴°, with every local maximum refined. Codex's fixture now reports outside the envelope (Kr 1.01017 > 0.99526) and agrees with a dense independent scan to 2e-5 (`tests/test_front_repair_09941.py`) |
| R-51 | R36-02 | P1 | Identical manual coefficients bypass the whole front | **Fixed** | 0.99.41: manual A0/A1 rows take the front (a G0-only row uses [G0, 0, 0, 0, 0] as at the endpoints); Codex's manual/automatic pair agree to 1e-9. Consequence: manual ξ is endpoint-bound, so manual rows with a residual or secondary K now leave the FAD incomplete (EDR-H75) |
| R-52 | R36-03 | P1 | Endpoint-only consumers understate utilisation and misrank load cases | **Fixed** | 0.99.41: one helper (`backend/ffs/fad_points.py`) gives the assessed points including the interior maximum. Used by load cases, studies, reruns, comparisons, limiting flaw, tearing, growth, Annex 9I peak Kr, the run, engineering and study reports and the FAD chart. Codex's load-case pair now ranks case 2 governing (utilisation 1.000807) |
| R-53 | R36-04 | P2 | Level 2 eligibility omits the flaw-form condition | **Fixed** | 0.99.41: rows for 9.2.2(e)(1)(i) component and the (iv) flaw type ("surface or through-thickness type", PDF 457, read from the source) come from the route actually taken: an embedded flaw → not eligible; a corner crack → review. Every worked sample is checked |
| R-54 | R36-05 | P2 | Inventory closure overstated P3/P4/P5 | **Fixed (ledger)** | 0.99.41: KCSCLE1/2 and RCSCLE1/2 back to **partial** (P3: saved-assessment a/c > 1 and long-crack domain open). The 32 other semi-elliptical/elliptical rows state that their front is endpoints only (P4 open), with a route matrix ([CRACK_FRONT_ROUTE_MATRIX.md](CRACK_FRONT_ROUTE_MATRIX.md)). P5 consumers done under R-52. Inventory 2.0.37: 4 partial, 1,598 implemented pending review, 50 reference-only |
| R-55 | R36-06 | P2 | Near-endpoint segmented integration drops a finite contribution | **Fixed** | 0.99.41: the second piece of Eq. 9B.300 is integrated in w = v/η² with the stable product forms of M3/M4. No absolute-width skip remains. Codex's diagnosed case now matches the exact reference to 3e-7 (was 0.9729), and its 64-case sweep holds the identities to 1e-6 |
| R-56 | UI-001 | P1 | Unit switch leaves the nested 9F.5 law constants unconverted (19.14× life) | **Fixed** | 0.99.41: `convertGrowthLaw` converts each C_i with its own exponent and the thresholds, transitions and K_IC as K, for both the remaining-life and growth forms; the sphere σ0/σ1 alias is converted too. The backend rate equations give equal physical rates for every law and stage, and Codex's life case gives a ratio of 1.000000. Browser test. Stored runs are not recalculated |
| R-57 | UI-004 | P1 | A sphere still receives the cylinder component equations | Open | Planned 0.99.42 (explicit geometry capability) |
| R-58 | UI-003 | P1 | Malformed load-case stresses disappear; the case is reported assessed | **Fixed** | 0.99.41: blank means the base case; anything else must be five finite numbers. A malformed polynomial keeps its text, shows why, and stops Run/Save before any request; the payload never turns it into null. Browser test with Codex's plate case (the corrected case gives Lr 3.6306346, outside) |
| R-59 | UI-014 | P1 | Circumferential arbitrary-stress routes take the longitudinal residual profile | **Fixed** | 0.99.41: `annex_9d_geometry` normalises plate / sphere / circumferential / longitudinal for every route, including the eight 9B.14 families and the hole. Guard and menu agree. Sample 53 seam-parallel gives Kr 1.5753037 (Codex's Eq. 9D.25 value); the perpendicular profile is refused |
| R-60 | UI-007 | P1 | Incomplete templates bypass route validation | Open | Planned 0.99.42 |
| R-61 | UI-013 | P1 | Fillet surface-tee branch ignores extent | Open | Planned 0.99.42 |
| R-62 | UI-003 | P2 | Temperature disabled by perturbation when toughness is capped | Open | Planned 0.99.42 |
| R-63 | UI-014 | P2 | Tee residual directions both disabled | Open | Planned 0.99.42 |
| R-64 | UI-008 | P2 | Route-clear computes the FAD default before clearing discriminators | Open | Planned 0.99.42 |
| R-65 | UI-018 | P2 | Typing a non-unit Lr,max does not update Eq. 9.23 availability live | Open | Planned 0.99.42 |
| R-66 | UI-024 | P2 | Active-editor route change keeps sample guidance | Open | Planned 0.99.42 |
