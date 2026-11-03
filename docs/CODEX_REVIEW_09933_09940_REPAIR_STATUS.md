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
| R-57 | UI-004 | P1 | A sphere still receives the cylinder component equations | **Fixed** | 0.99.42: `component_geometry` names the route's physical shell; only a cylinder whose radius and pressure are used takes the 2C.3.3.1 check; the same capability reaches the form. Codex's KSSCCE1 sphere is refused (was MAWP 395.26 psi by the cylinder equations) |
| R-58 | UI-003 | P1 | Malformed load-case stresses disappear; the case is reported assessed | **Fixed** | 0.99.41: blank means the base case; anything else must be five finite numbers. A malformed polynomial keeps its text, shows why, and stops Run/Save before any request; the payload never turns it into null. Browser test with Codex's plate case (the corrected case gives Lr 3.6306346, outside) |
| R-59 | UI-014 | P1 | Circumferential arbitrary-stress routes take the longitudinal residual profile | **Fixed** | 0.99.41: `annex_9d_geometry` normalises plate / sphere / circumferential / longitudinal for every route, including the eight 9B.14 families and the hole. Guard and menu agree. Sample 53 seam-parallel gives Kr 1.5753037 (Codex's Eq. 9D.25 value); the perpendicular profile is refused |
| R-60 | UI-007 | P1 | Incomplete templates bypass route validation | **Fixed** | 0.99.42: templates matched on structural route facts (`entered_route_of`), so the incomplete and the complete contradiction are both refused (Codex's TR-1 fixture: 422); stored templates reconciled on reading (`route_check`), conflicts disabled with the reason; Start refuses a template on another route; the save dialog takes the current route's declaration after a route edit |
| R-61 | UI-013 | P1 | Fillet surface-tee branch ignores extent | **Fixed** | 0.99.42: a full-extent tee (all four attachments), hole bore/corner or nozzle corner declaration gets no finite semi-elliptical route (listed as not implemented with the reason); guide 1.5.0 |
| R-62 | UI-003 | P2 | Temperature disabled by perturbation when toughness is capped | **Fixed** | 0.99.42: `case_field_dependency` — temperature is used by a temperature-dependent toughness method or the component check; pressure and residual by input_relevance; perturbation only for the polynomials and as fallback. Codex's capped KIC case: field enabled, hot and cold cases run (Kr 0.2252311 / 0.6255377) |
| R-63 | UI-014 | P2 | Tee residual directions both disabled | **Fixed** | 0.99.42: the tee joint offers both directions (9D.11.1.1/9D.11.1.2); both calculate on samples 16, 18 and 34 |
| R-64 | UI-008 | P2 | Route-clear computes the FAD default before clearing discriminators | **Fixed** | 0.99.42: the FAD default is derived after the route discriminators are cleared; Example 9.5 from a hole route sends published_example |
| R-65 | UI-018 | P2 | Typing a non-unit Lr,max does not update Eq. 9.23 availability live | **Fixed** | 0.99.42: `syncEq923` updates the Eq. 9.23 option and conflict while the cut-off is typed, focus kept |
| R-66 | UI-024 | P2 | Active-editor route change keeps sample guidance | **Fixed** | 0.99.42: a started sample records its route key; a defining route change detaches it (status message); the sample's own fill re-baselines the key |

## Codex's interrupted review of 0.99.41–0.99.42 (24 October 2026)

Codex's closure review stopped at its usage limit before a review was written; its notes and fixtures are in
`docs/evidence/codex-review-09941-09942-partial-20261024/`. Labels are Codex's where it gave them. All repaired in
[0.99.43](REVIEW_REPAIR_09943_INCREMENT.md); independent review pending.

| Label | Pri | Issue (short) | Status | Increment / evidence |
|---|---|---|---|---|
| (front) | — | Endpoint tie rule reports a pass while a higher interior point fails (R-50 repair) | **Fixed** | 0.99.43: tie rule withdrawn; the governing Kr is the highest found. Codex's 0.25° fixture is outside the envelope |
| (front) | — | Near-π/2 integration departs from the identities again (R-55 repair) | **Fixed** | 0.99.43: 1 − sin φ without cancellation, w pinned to [0, 1]; Codex's 256-case sweep to 1e-15 |
| H1 | P1 | Hole route takes a crack-face residual fit over the whole wall (R-59 regression) | **Fixed** | 0.99.43: `whole_wall_consumer` refuses crack-face and repair fits on hole and through-wall routes; menu agrees; sample 32 full-thickness Kr 1.1764 |
| L1 | P2 | Front-scope ledger misses the hole routes (R-54 repair) | **Fixed** | 0.99.43: rule by curved-front source title (44 rows + 4 partial); route matrix extended; tested |
| T42-1 | P2 | Empty circumferential block bypasses the route check (R-60 repair) | **Fixed** | 0.99.43: an empty block is a block; route facts equal `route_of` for every sample |
| T42-2 | P2 | Saving an edited plate derives an unsupported pressure declaration | **Fixed** | 0.99.43: no declaration sent after a route edit; the server derives it (`declaration_for`), checked on all 55 samples |
| T42-3 | P2 | A consistent legacy template's reconciled route is ignored by Start | **Fixed** | 0.99.43: the reconciled route is the effective route; stored revision unchanged |
| T42-4 | P2 | A late solution-guide response replaces the focused input (R-65 path) | **Fixed** | 0.99.43: the response replaces only the guide card |
| C1 | — | Sample guidance follows into another draft on the same route (R-66 path) | **Fixed** | 0.99.43: opening a draft or saved run clears the sample guidance |
| (controls) | — | B31.12 Eq. 9F.170 range (R < 0.5) not recorded in an integration | **Fixed** | 0.99.43: rate-law warnings met during the growth are recorded and stated |

## Multi-agent code review of 0.99.43 (24 October 2026)

An automated `/code-review ultra` run by the owner on `a9bbaec`, before deployment; not Codex's independent review. All repaired in
[0.99.44](REVIEW_REPAIR_09944_INCREMENT.md); independent review pending.

| # | Issue (short) | Status | Increment / evidence |
|---|---|---|---|
| 1 | Repair profile passes the whole-wall guard when its recorded range is a/t ≥ 1 | **Fixed** | Refused by the weld on every whole-wall consumer; unreachable through validated inputs before (depth < t) |
| 2 | Derived template declaration takes the first offered loading | **Fixed** | The prior declaration's loading/orientation kept, the only one taken, or refused; `declaration_derived` |
| 3 | Malformed template calculation gives a 500 | **Fixed** | 422 with the reason |
| 4 | An empty placeholder block decides the route | **Fixed** | More than one route block refused |
| 5 | Second-piece endpoints inconsistent near φ = π/2 | **Fixed (rounding level)** | Mapped from a − a(1 − s); collinear-breakpoint invariance test |
| 6 | Growth warnings from trials never recorded | **Fixed** | Only recorded states and accepted predictors |
| 7 | Duplicate guide match in template build | **Fixed** | `derive_declaration` returns the route |
| 8 | Third through-wall rule | **Fixed** | `relevance.through_wall` shared |
| 9 | Sample reset copied, route key left behind | **Fixed** | `detachSample()` |
| 10 | Late guide response loses focus inside the card | **Fixed** | Focus and caret restored; browser test |


## Codex's closure review of 0.99.41–0.99.44 (25 October 2026)

[Codex's review](CODEX_REVIEW_09941_09944.md) of `cce96d5` closed R-50–R-59 and R-61–R-66, and closed items 1, 2 and 4–10 of the multi-agent review above.
R-60 stayed partial, and item 3 was partial (now R-68). All three findings were repaired in [0.99.45](REVIEW_REPAIR_09945_INCREMENT.md); independent review is pending.

| ID | Pri | Issue (short) | Status | Increment / evidence |
|---|---|---|---|---|
| R-67 | P2 | A correctly declared template with an empty route block crashes the Method screen | **Fixed** | 0.99.45: one set of non-numeric defaults (`partial.with_defaults`) for the match, the stored template and the applied calculation (`route_check.calculation`); browser test saves, starts, opens every step and runs KCSCCE1 |
| R-68 | P2 | Malformed partial calculations give 500 or are stored (rest of item 3) | **Fixed** | 0.99.45: `partial.structure_error` before any read; Codex's matrix answers 422 with nothing stored; malformed stored templates listed as unusable |
| R-69 | P2 | Committed validation record omits the final manifest | **Fixed** | 0.99.45: `--pending` generation and a freeze guard; freshness test passes on a clean archive |
| R-60 | P1 | Templates (partial after R-67/R-68) | **Fixed (pending review)** | 0.99.45 with R-67 and R-68 |

## Codex's closure review of 0.99.45 (25 October 2026)

[Codex's review](CODEX_REVIEW_09945.md) of `f919e26` closed R-67 and R-69 and accepted the pending-manifest release check; R-68 and R-60
remained partial through R-70. Repaired in [0.99.46](REVIEW_REPAIR_09946_INCREMENT.md); independent review pending.

| ID | Pri | Issue (short) | Status | Increment / evidence |
|---|---|---|---|---|
| R-67 | P2 | Defaulted route block crashes Method | **Closed (Codex)** | 0.99.45 |
| R-69 | P2 | Stale validation record | **Closed (Codex)** | 0.99.45 |
| R-70 | P2 | Null or omitted required structures saved as consistent, fail at Start | **Fixed** | 0.99.46: null only for numbers and optional blocks; missing members by kind; multi-method blocks name their mode; null and omission sweeps judged by the model; browser starts every accepted variant |
| R-68 | P2 | Malformed partial calculations | **Fixed (pending review)** | 0.99.45 and 0.99.46 (R-70) |
| R-60 | P1 | Templates | **Fixed (pending review)** | 0.99.45 and 0.99.46 (R-70) |


## Codex's closure review of 0.99.46 (25 October 2026)

[Codex's review](CODEX_REVIEW_09946.md) of `6f71fbc` closed R-70; R-68 and R-60 remained partial through R-71. Repaired in
[0.99.47](REVIEW_REPAIR_09947_INCREMENT.md); independent review pending.

| ID | Pri | Issue (short) | Status | Increment / evidence |
|---|---|---|---|---|
| R-70 | P2 | Null or omitted required structures saved as consistent, fail at Start | **Closed (Codex)** | 0.99.46 |
| R-71 | P2 | Lists with the wrong number of members saved as consistent; the form shows no field for a missing position | **Fixed** | 0.99.47: every model length bound applied when a template is saved, reconciled and applied; each bound tested one short and one over; length sweep over one sample per route; completeness oracle narrowed to named rules |
| R-68 | P2 | Malformed partial calculations | **Fixed (pending review)** | 0.99.45, 0.99.46 (R-70) and 0.99.47 (R-71) |
| R-60 | P1 | Templates | **Fixed (pending review)** | 0.99.45, 0.99.46 (R-70) and 0.99.47 (R-71) |


## Codex's closure review of 0.99.47 and finder finding (25 October 2026)

[Codex's review](CODEX_REVIEW_09947.md) of `89dfac6` closed R-71, R-68 and R-60. Codex's separate finder finding is repaired in
[0.99.48](FINDER_GENERIC_09948_INCREMENT.md); independent review pending.

| ID | Pri | Issue (short) | Status | Increment / evidence |
|---|---|---|---|---|
| R-71 | P2 | Lists with the wrong number of members saved as consistent | **Closed (Codex)** | 0.99.47 |
| R-68 | P2 | Malformed partial calculations | **Closed (Codex)** | 0.99.45–0.99.47 |
| R-60 | P1 | Templates | **Closed (Codex)** | 0.99.42–0.99.47 |
| Finder | — | "crack" returns zero results, also with a confirmed component | **Fixed** | 0.99.48: generic-only queries use the confirmed facts or list the routes with the narrowing question |
| Timing | — | 0.99.45 R-67 browser test fills the start dialog before it loads | **Fixed (test)** | 0.99.48 |


## Owner feedback document (28 October 2026)

The owner's feedback (`docs/evidence/owner-feedback-20261028/`, copied unchanged) is answered in [0.99.49](OWNER_FEEDBACK_09949_INCREMENT.md);
independent review pending ([CODEX_REVIEW_REQUEST_09949.md](CODEX_REVIEW_REQUEST_09949.md)).

| ID | Issue (short) | Status | Increment / evidence |
|---|---|---|---|
| OF-1 | Material properties asked for on two tabs (yield typed twice; σmsys typed as 36 in the psi field) | **Fixed** | 0.99.49: σmsys prefilled from the Assessment yield; a wrong-unit σmsys refused where typed (EDR-H91); Kmat shown with the material inputs |
| OF-2 | Flaw size asked for twice (a, c and the 9.3.6 characterization) | **Fixed** | 0.99.49: the 9.3.6 derivation sits under a and c, folded until used |
| OF-3 | Indexed curve: "not able to run gives error"; Kmat should be calculated and shown | **Fixed** | 0.99.49: the request check resolves the toughness; Kmat and any reason it cannot be calculated shown before a run; the required evidence texts marked and listed on their tab |
| OF-4 | Loading in the list but "not offered" | **Fixed** | 0.99.49: the list marks the loadings no route takes; a note names the route that takes the declared one, with one-click switches |
| OF-5 | Annex 9D "does not seem to work", many unexplained inputs, should follow the flaw declaration | **Fixed** | 0.99.49: the profile starts from the declared weld; the full pressure equation it needs is adopted with it (EDR-H92); optional inputs folded |


## Codex's independent review of 0.99.49 (28 October 2026)

[Codex's review](CODEX_REVIEW_09949.md) of `38f336b` verified the flaw-dimension layout, the loading guidance and the finder repair and reported
R-72–R-76. Repaired in [0.99.50](REVIEW_REPAIR_09950_INCREMENT.md); independent closure review pending.

| ID | Pri | Issue (short) | Status | Increment / evidence |
|---|---|---|---|---|
| R-72 | P1 | Master Curve reads a half-length the route does not take; the preview crashed when blank; the stand-in decided Kmat | **Fixed** | 0.99.50: crack-front length from the route's geometry (EDR-H93); invariance to c and to the stand-ins on every sample |
| R-73 | P1 | Explicitly entered ambient yield overwritten by the Assessment yield | **Fixed** | 0.99.50: the link is a recorded choice, cleared by any entry |
| R-74 | P2 | Annex 9H preview disagreed with the run | **Fixed** | 0.99.50: 9H previewed from the request as entered or withheld with the reason |
| R-75 | P2 | The standalone tools accepted 36 psi | **Fixed** | 0.99.50: one guard for every consumer of σmsys |
| R-76 | P2 | Unsupported declared weld silently replaced while the note claimed it was followed | **Fixed** | 0.99.50: the note states the selected weld and why |
| — | — | Blank pressure or depth withheld the indexed-curve Kmat | **Fixed** | 0.99.50: only what the method cannot read is stood in |
| OF-1–OF-5 | — | Owner feedback of 28 October | **Fixed (pending review)** | 0.99.49 and 0.99.50 |


## Codex's closure review of 0.99.50 (28 October 2026)

[Codex's review](CODEX_REVIEW_09950.md) of `4171e24` closed R-74, R-75 and R-76 and reported R-77 and R-78 (R-72 and R-73 partial). Repaired
in [0.99.51](REVIEW_REPAIR_09951_INCREMENT.md); closure review answered ([CODEX_REVIEW_09951.md](CODEX_REVIEW_09951.md)).

| ID | Pri | Issue (short) | Status | Increment / evidence |
|---|---|---|---|---|
| R-74 | P2 | Annex 9H preview disagreed with the run | **Closed (Codex)** | 0.99.50 |
| R-75 | P2 | Tools accepted 36 psi | **Closed (Codex)** | 0.99.50 |
| R-76 | P2 | False weld provenance | **Closed (Codex)** | 0.99.50 |
| R-77 | P1 | Bolt crack treated as 360°; length vanished at a/D = 0.5; arc readings unsupported | **Closed (Codex)** | 0.99.51: Eq. 9F.83 read literally; bolts and nozzle corners refused; readings warned (EDR-H94) |
| R-78 | P2 | Cleared ambient yield refilled by an Assessment edit | **Closed (Codex)** | 0.99.51: the value follows only while the link is recorded |
| R-72 | P1 | Master Curve half-length | **Original defects closed (Codex); geometry closure partial (R-80)** | 0.99.50, 0.99.51 and 0.99.52 |
| R-73 | P1 | Yield provenance | **Closed (Codex)** | 0.99.50 and 0.99.51 |


## Codex's closure review of 0.99.51 (28 October 2026)

[Codex's review](CODEX_REVIEW_09951.md) of `8133222` closed R-77, R-78 and R-73, kept R-74 to R-76 closed, and reported R-79 and R-80 (R-72's
geometry closure partial). Repaired in [0.99.52](REVIEW_REPAIR_09952_INCREMENT.md); closure review answered ([CODEX_REVIEW_09952.md](CODEX_REVIEW_09952.md)).

| ID | Pri | Issue (short) | Status | Increment / evidence |
|---|---|---|---|---|
| R-79 | P2 | A slower pre-save comments response replaced the saved reply on screen | **Closed (Codex)** | 0.99.52: card refreshes bound to the latest turn and the record; a write advances the turn (comments, review, issuance) |
| R-80 | P2 | Embedded 360° cracks (KCECCL, KSECCL) read as infinite for the Master Curve length, cap asserted, no H94 warning | **Closed (Codex)** | 0.99.52: dispatched on component and orientation; the ring read in the crack plane at the farther radius, warned and recorded (EDR-H95) |
| R-72 | P1 | Master Curve length by geometry | **Closed (Codex, software); EDR-H94/H95 pending PE acceptance** | 0.99.50 to 0.99.52 |


## Codex's closure review of 0.99.52 (28 October 2026)

[Codex's review](CODEX_REVIEW_09952.md) of `48cad58` closed R-79 and R-80, completed R-72's software closure, and reported R-81. Repaired in
[0.99.53](REVIEW_REPAIR_09953_INCREMENT.md); closure review answered ([CODEX_REVIEW_09953.md](CODEX_REVIEW_09953.md)).

| ID | Pri | Issue (short) | Status | Increment / evidence |
|---|---|---|---|---|
| R-81 | P2 | A late comment-save response for record A erased the unsaved draft on record B | **Closed (Codex)** | 0.99.53: a write's completion is bound to its record, draft and card (comments, review, issuance); a comment save clears only what it sent |

## Codex's closure review of 0.99.53 (28 October 2026)

[Codex's review](CODEX_REVIEW_09953.md) of `8f6a9f2` closed R-81 (its six-case cross-record matrix for comments, review and issuance passed)
and reported R-82, adjacent to it. Repaired in [0.99.54](REVIEW_REPAIR_09954_INCREMENT.md); closure review answered ([CODEX_REVIEW_09954.md](CODEX_REVIEW_09954.md)).

| ID | Pri | Issue (short) | Status | Increment / evidence |
|---|---|---|---|---|
| R-82 | P2 | A review or issuance save erased edits typed on the same record while the save was pending (whole-draft clearing) | **Closed (Codex)** | 0.99.54: a completed write resets only the fields it sent that are unchanged since (`sentFields`/`clearSent`, shared with the comments card); dispositions compared as a whole |

## Codex's closure review of 0.99.54 (28 October 2026)

[Codex's review](CODEX_REVIEW_09954.md) of `5007f03` closed R-82 (field lists complete, whole-object dispositions acceptable, the second card
check correct) and reported R-83, adjacent to the shared reset rule. Repaired in [0.99.55](REVIEW_REPAIR_09955_INCREMENT.md); closure review answered
([CODEX_REVIEW_09955.md](CODEX_REVIEW_09955.md)).

| ID | Pri | Issue (short) | Status | Increment / evidence |
|---|---|---|---|---|
| R-83 | P2 | A completed reply save cleared the thread target of a reply composed while it was pending, which was then saved as a new thread | **Closed (Codex)** | 0.99.55: text and thread target are one composition; the target is cleared only when the text is unchanged and no Reply/Resolve/cancel was chosen since (`targetTurn`) |

## Codex's closure review of 0.99.55 (28 October 2026)

[Codex's review](CODEX_REVIEW_09955.md) of `d88a8a4` closed R-83 (23/23 independent race probes), answered the three review questions and
cleared 0.99.55 for a fresh PE-evaluation deployment preflight. One P3 test-maintenance finding, R-84, repaired in
[0.99.56](REVIEW_REPAIR_09956_INCREMENT.md); closure review answered ([CODEX_REVIEW_09956.md](CODEX_REVIEW_09956.md): R-84 closed, no new
findings, 0.99.56 cleared for a fresh PE-evaluation deployment preflight with the 0.99.55 kit still valid).

| ID | Pri | Issue (short) | Status | Increment / evidence |
|---|---|---|---|---|
| R-84 | P3 | The sample walk-through test waited for a detached Next control after a re-render had taken the page to Run (one four-minute timeout in Codex's full run; 5/5 isolated reruns passed) | **Closed (Codex)** | 0.99.56: the Next click is bounded and a failure re-evaluates the available action on the next pass; test only, no application change. Codex's fault injection: the old walker stalls, the repaired one recovers, a permanently blocked walk still fails its verdict |

## Codex's closure review of 0.99.56 (28 October 2026)

[Codex's review](CODEX_REVIEW_09956.md) of `1fb51cf` closed R-84 with fault injection and raised no finding; 0.99.56 was cleared for and
then deployed to the PE evaluation ([AWS_DEPLOYMENT_09956.md](AWS_DEPLOYMENT_09956.md)). Its one convenience note (a caught-click
diagnostic in the sample walk-through) is delivered, at the owner's request, in [0.99.57](REVIEW_REPAIR_09957_INCREMENT.md); review
requested ([CODEX_REVIEW_REQUEST_09957.md](CODEX_REVIEW_REQUEST_09957.md)). No numbered finding is open.

## Codex's review of 0.99.57 (28 October 2026)

[Codex's review](CODEX_REVIEW_09957.md) of `fdf01fe` accepted the caught-click diagnostic with no finding; R-84 stays closed and no R-85 was
raised. A local code review the owner ran on 0.99.57 raised test-only points (the Run click still unbounded, a duplicate walk in
`own-workflow.spec.cjs`, the error's call log dropped, history lost on loop failures, twelve identical timeouts before the early failure);
delivered in [0.99.58](REVIEW_REPAIR_09958_INCREMENT.md); review requested ([CODEX_REVIEW_REQUEST_09958.md](CODEX_REVIEW_REQUEST_09958.md)).
No numbered finding is open.

## Codex's UI coverage audit (1 November 2026)

[Codex's audit](CODEX_UI_COVERAGE_20261101.md) of 0.99.57 (runtime identical to the deployed 0.99.56) found no application defect and
proposed six coverage gaps. Status:

| Gap | Pri | Status | Increment / evidence |
|---|---|---|---|
| Deployment with an already-open browser tab | High | **Delivered** | [0.99.59](STALE_FRONTEND_09959_INCREMENT.md), EDR-H96: version on every reply, page knows its own, notice with a work-keeping reload, page and scripts no-cache; review requested ([CODEX_REVIEW_REQUEST_09959.md](CODEX_REVIEW_REQUEST_09959.md)) |
| Interrupted saves and uncertain outcomes | High | Open | |
| Session expiry while editing | High | Open | |
| Two browser tabs editing the same record | Medium | Open | |
| Safari and Firefox | Medium | Open | |
| Complete keyboard/accessibility journeys | Medium | Open | |

## Codex's review of 0.99.59 (1 November 2026)

[Codex's review](CODEX_REVIEW_09959.md) of `c28a71b` (the stale-page notice, EDR-H96) holds 0.99.59 for repair with two P2 findings. Both are
repaired in [0.99.61](REVIEW_REPAIR_09961_INCREMENT.md); Codex's repair review ([CODEX_REVIEW_09961.md](CODEX_REVIEW_09961.md)) found R-86 still open on a button-driven change,
repaired again in [0.99.62](REVIEW_REPAIR_09962_INCREMENT.md) and closed by Codex ([CODEX_REVIEW_09962.md](CODEX_REVIEW_09962.md)), which found R-85 still open on a
calculator preset, repaired in [0.99.63](REVIEW_REPAIR_09963_INCREMENT.md); its review ([CODEX_REVIEW_09963.md](CODEX_REVIEW_09963.md)) found one omission left, unapplied
helper entries with a dirty draft, repaired in [0.99.64](REVIEW_REPAIR_09964_INCREMENT.md); its review ([CODEX_REVIEW_09964.md](CODEX_REVIEW_09964.md)) found the tab still
taken as covered (profile builder and Charpy helper omitted, an untouched library form warned), repaired in [0.99.65](REVIEW_REPAIR_09965_INCREMENT.md); its review
([CODEX_REVIEW_09965.md](CODEX_REVIEW_09965.md)) found staged edits suppressed where the owner's predicate missed the field (reviewer name, review outcome, profile
column choice), repaired in [0.99.66](REVIEW_REPAIR_09966_INCREMENT.md); its review ([CODEX_REVIEW_09966.md](CODEX_REVIEW_09966.md)) narrowed R-85 to the comment
thread target (a Reply/Resolve chosen before the first notice taken as the clean baseline; no refresh on the target buttons), repaired in
[0.99.67](REVIEW_REPAIR_09967_INCREMENT.md); its review ([CODEX_REVIEW_09967.md](CODEX_REVIEW_09967.md)) found the post-submit comment baseline taking post-await state
and the open draft (a name or role edited during the save read as clean; a save on record A rebaselined record B), repaired in [0.99.68](REVIEW_REPAIR_09968_INCREMENT.md);
**closed by Codex** ([CODEX_REVIEW_09968.md](CODEX_REVIEW_09968.md): 34 notice tests and five further independent probes, no new actionable finding; the software hold
removed, not an approval of the release, its qualification or its kit). The 0.99.68 kit (`.work/pe-eval/deploy-09968/`) is the one offered for Codex's pre-deploy checks;
0.99.56 stays live until then. Codex's guidance for future held-response tests: establish a freshly evaluated notice state before asserting (the banner can still show the
preceding text before its queued refresh), without fixed sleeps.

| ID | Pri | Issue (short) | Status | Increment / evidence |
|---|---|---|---|---|
| R-85 | P2 | The notice says "Nothing unsaved is open" while a standalone tool holds typed input (lost on reload); the notice is rendered once and goes stale as editing state changes | **Closed (Codex, 0.99.68)** | 0.99.61: the notice lists what is unsaved (named states and a page-wide input catch-all) and refreshes as editing goes on; 0.99.63: every calculator's form state compared with its baseline, so presets, imports, resets and unit switches are inventoried; 0.99.64: staged helper work (measured-flaw entries, multiple-flaw rows, policy edits, a library entry) listed by state with its fate; 0.99.65: every edited control classified by what its edit changed (carried by the save, staged in an owner's state, or held only by the control), never by its tab; profile builder, Charpy helper and first-order stress entries added; the library check against the form's defaults; the save button names the loss; 0.99.66: the review, comment and issuance drafts, the profile builder and the Charpy helper compared with their baselines over every editable field, a staged classification suppressing nothing by itself; 0.99.67: baselines taken where the clean object is created, Reply/Resolve/cancel refreshing the notice, a submitted comment resetting the baseline to what remains; 0.99.68: that post-submit baseline built from the submitted values and bound to the submitting draft, the comment baseline its only predicate |
| R-86 | P2 | "Save the draft and reload" saves, then reloads unconditionally, so edits typed during the save are discarded | **Closed (Codex)** | 0.99.61: the save bound to its record and edit generation; 0.99.62: every assessment change advances the generation (`invalidate`) and every render a monotonic navigation epoch, so a button-driven change or a leave-and-return during the save keeps the page |
| R-87 | P2 | Applying a library material updates the Assessment yield but leaves the linked 9F and 9D yields stale, labelled "Entered", with the link still live (a later typed edit overwrites them); Codex's review of 0.99.70: the Learn sample fill bypassed the transition and a replaced sample profile inherited the old link | **Closed (Codex, 0.99.71)** | 0.99.70: every Assessment-yield change (typed, library) through one transition; linked consumers follow, entered ones stay; displays read the link flags alone; the example's property methods reset the links ([REVIEW_REPAIR_09970_INCREMENT.md](REVIEW_REPAIR_09970_INCREMENT.md)); 0.99.71: the sample fill is one ordered transition, replaced objects start unlinked, the filled yield propagates ([REVIEW_REPAIR_09971_INCREMENT.md](REVIEW_REPAIR_09971_INCREMENT.md)); closed by [CODEX_REVIEW_09971.md](CODEX_REVIEW_09971.md) (both repairs, plus saved/reopened overrides, unit changes, deliberate relinking and pending-assessment recovery) |
| R-89 | P1 | A unit switch converts the applied σ0–σ4 but not the recorded membrane-and-bending basis nor the builder's staged σm/σb: the basis reads the old numbers in the new units, and entries switched before building are built unconverted (Codex: SI entries switched to US gave Lr 0.0041 instead of 0.5997, a 145-fold understatement) | **Closed (Codex, 0.99.75)** | 0.99.75: the shared unit transition converts the basis and the staged entries (σ; x only when a distance) and drops a fit made in the old units; the builder says so until the next Fit ([REVIEW_REPAIR_09975_INCREMENT.md](REVIEW_REPAIR_09975_INCREMENT.md)); closed by [CODEX_REVIEW_09975.md](CODEX_REVIEW_09975.md) on seven focused browser checks (save and reopen across units, both point x conventions, a delayed old-unit fit) |
| R-90 | P2 | The 0.99.75 unit switch installs the converted builder as a new object, so the update notice's clean baseline is retaken from its already-edited, already-converted fields and the unapplied entries disappear from the notice (a reload then loses them unwarned); the desired assertion passes on 0.99.74 and fails on 0.99.75 | **Closed (Codex, 0.99.76)** | 0.99.76: the baseline converts with the builder through the same call and is set on the new object; an edited builder stays listed, an untouched one stays clean, Apply and Close still clear it ([REVIEW_REPAIR_09976_INCREMENT.md](REVIEW_REPAIR_09976_INCREMENT.md)); closed by [CODEX_REVIEW_09976.md](CODEX_REVIEW_09976.md) on fifteen independent browser checks (baseline preservation through repeated switches, Apply/Close, unit round trips, save and reopen, delayed fit responses) and 71 JavaScript tests; the software hold removed for 0.99.76 |
| R-88 | P3 | The SI default-cap display says 110 MPa√m while the engine uses the converted 100 ksi√in (109.88 MPa√m); entering the displayed value changes the result | **Closed (Codex, 0.99.70)** | 0.99.70: the display from the engine's conversion factor, "109.88 MPa√m (100 ksi√in converted, the value the engine uses)"; closed by [CODEX_REVIEW_09970.md](CODEX_REVIEW_09970.md) on an independent numeric comparison |
