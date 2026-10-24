# UI applicability review — frozen 0.99.31

Reviewer: Codex applicability subagent. Baseline `e374af9154a0f992927b7959a21456dc32836af6`. All line numbers below refer to the frozen snapshot. No application or shared documentation was edited. No app module, database or server was opened.

Executed `probe.py` with `/usr/local/bin/python3 -B`; results are in `probe.json`. The probe covers 1,280 core combinations across all 10 component types, 4 crack forms, 2 orientations, 2 extents, 2 surfaces and 4 load types; another 1,920 nozzle combinations and 512 tee-attachment combinations exercise the location-specific mapping. These are 3,712 guide evaluations (some overlapping default cases), plus four engine reproductions. This is a guide-contract sweep, not qualification of 3,712 engineering cases.

The core sweep returned 356 available candidate rows across 264 declarations, 492 loading-not-supported rows and 192 not-implemented rows. Those counts are descriptive, not a count of defects. Nozzle and tee matrices are separately recorded.

## AP-1 — P1: Ring methods offered for incompatible orientation, extent and surface

**Confirmed.** `backend/ffs/solution_guide.py:208–211` checks only `component=ring_stiffened_cylinder` and `crack=surface`; orientation, extent and surface are ignored. `SolutionDeclaration` allows those dimensions independently (`models.py:2477–2486`). Thus a longitudinal, finite, outside-surface declaration returns both `ring_one` and `ring_both` as AVAILABLE.

The actual saved-assessment route always calculates a 360° circumferential crack using the internal-ring configuration: `RingOptions` has no configuration field (`models.py:2282–2294`), `ring_engine.py:44–50` does not pass a configuration, and `ring.py:114` defaults to internal pressure. The standalone tool does separately support outside-ring vacuum; that does not make the saved route an outside method.

Reproduction: `focused.ring_wrong_geometry` and `engine[case=ring_wrong_geometry]` in `probe.json`. The frozen engine accepts the contradictory recorded declaration and reports `solution_consistent=true`, because `selection_record` checks only the candidate's limited route keys (`solution_guide.py:340–355`). This is not merely an unclickable option: an immutable selection record can claim consistency with a different flaw geometry.

Source: supplied 2021 PDF 559 / printed 9B-35, visually inspected. 9B.9.1 is specifically a circumferential 360° toe crack under pressure; 9B.9.1.2(e)/(f) distinguish internal-ring/internal-pressure and external-ring/vacuum configurations. PDF 560 / 9B-36 inherits those conditions for two toes.

Action: derive fixed ring facts from the selected configuration or refuse incompatible declarations; show the required 360° circumferential inside configuration before route selection. Give the external-vacuum tool its own explicitly bounded destination until it is supported by saved assessments. Revalidate the full normalized declaration on the server before claiming consistency. Regression: each of orientation, extent and surface changed independently must either change to an appropriate supported route or produce a precise refusal; saved declarations must match the actual solution.

## AP-2 — P1: Pure membrane/bending is incorrectly advertised as a ring pressure-method loading

**Confirmed.** `solution_guide.py:210–211` gives both ring pressure methods a `membrane_bending` loading entry. The actual primary SIF is exclusively `p*Mp*sqrt(pi*a)` (`ring.py:122`); the entered axial surface stresses feed reference stress (`ring.py:131`), not the primary SIF.

Reproduction: `focused.ring_membrane` and `engine[case=ring_membrane]`. Declare circumferential/full/inside, membrane and bending. Use Ri=50 in, t=1 in, a=.4 in, Ar=4 in², pressure=0, axial stresses at ID/OD=3000/1500 psi, residual=0, yield=40000 psi, toughness=80000 psi√in. The available ring route accepts the declaration, produces primary K=0, marks the selection consistent and returns FAD `within_envelope`.

This result does not demonstrate that the pressure formula itself is wrong. It demonstrates that the UI has selected a pressure-only formula for a declared different loading, omitting that loading from fracture driving force. Source Eq. 9B.226 / 9B.227 and the pressure-only method title are on PDF 559–560; source PDF 559 was visually inspected.

Action: remove membrane/bending from the ring pressure route's declared compatible loads, or introduce a separately sourced and validated stress-driven ring method. Explain that ring surface stresses are reference-stress inputs and cannot replace the pressure driver. Test pressure=0 with nonzero axial stresses as a forbidden/misdirected guided combination rather than a successful generic ring assessment.

## AP-3 — P2: Plate-hole corner cracks require the user to misdeclare them as surface cracks

**Confirmed.** `solution_guide.py:179–188` offers KPHSC1 and KPHSC2 only under `crack=surface`. `crack=corner` returns a single NOT IMPLEMENTED row. `web/app.js:1826` reinforces the mistake by labelling the corner choice “Corner (nozzle)”.

Reproduction: compare `focused.hole_corner` (no available routes) and `focused.hole_surface` (KPHSC1 and KPHSC2 both available), with component=plate_with_hole and loading=membrane_bending. The source separates 9B.4.3 surface crack in the bore (KPHSC1) from 9B.4.4 corner crack (KPHSC2): PDF 542 / printed 9B-18 was visually inspected. The saved hole editor itself labels KPHSC2 “Corner crack” (`web/app.js:3084`).

Action: model “surface in bore” and “corner at hole” as distinct compatible crack forms; route a corner declaration directly to KPHSC2 and remove its nozzle-only label. Ensure the finder, start dialog, existing template declarations and saved scope records use the same classification. Regression: a true plate-hole corner declaration is selectable without falsifying its crack form; a bore-surface declaration does not silently select a corner model.

## AP-4 — P2: Nozzle/tee general solutions use an obsolete tool-only capability table

**Confirmed product-capability contradiction.** `TOOL_ONLY` and `ASSESSMENT_ROUTES` at `solution_guide.py:25–45` predate integrations. `listed_candidates` at lines 66–75 still reports methods outside that static mapping as not available in a saved assessment. Examples: nozzle A surface→KCSCCL3/KCSCCE3 TOOL ONLY; nozzle B surface→KCSCLL3/KCSCLE3 TOOL ONLY; shell positions C/E and D/F surface→KPSCE3 TOOL ONLY; nozzle A or circumferential-tee through-wall→KCTCC1/2 TOOL ONLY.

Those underlying saved-assessment methods exist elsewhere in the same guide: arbitrary families at lines 86–99 and circumferential through-wall at lines 127–133. `tests/test_integration_matrix.py:37–38` explicitly expects no tool-only named K solution. Exact focused outputs for all four non-G nozzle locations and three crack forms are in `probe.json`.

Source 9B.8.3 (PDF 559, visually inspected) lists these method families for the relevant nozzle locations, conditional on a stress analysis of the uncracked connection and stiffness limitations. This finding does not authorize bypassing those conditions to reuse a simple unnotched pressure solution.

Action: replace duplicated hard-coded capability tables with shared route definitions and retain location-specific source requirements. If the missing piece is the nozzle/tee stress adapter or context record, say that specifically; do not claim the underlying method is only a calculator. Test every source-listed location/code against a correct destination or a precise, current limitation. Avoid fixing only the visible TOOL ONLY label while leaving an unsafe adapter.

## AP-5 — P2: Force-and-moment declarations hide implemented circumferential cylinder routes

**Confirmed.** The UI exposes force_moment as a loading value, but the circumferential through-wall branch maps only pressure, membrane_bending and polynomial (`solution_guide.py:127–133`). Declaring force_moment returns LOADING NOT OFFERED although the pressure option explicitly carries net-section force and moment.

Reproduction: `focused.cylinder_circ_force` has no available route. The same geometry, entered through `CircumferentialOptions(shape=through_wall, loading=pressure, axial_force=100000, moment=5e6)` with pressure=0 runs successfully as KCTCC2; see `engine[case=circ_force_supported_by_engine]`. Its two primary K values are nonzero and FAD completes. `models.py:1604–1615` already documents and supports this request.

Source 9B.5.3 / Eqs. 9B.169–175, PDF 547 / printed 9B-23: the force and global bending terms are explicit (source text inspected). Similar discoverability needs checking for 360° surface and semi-elliptical circumferential routes, but the reproduced through-wall case is sufficient to confirm the defect.

Action: separate a user-facing load classification from an internal branch name such as `loading=pressure`. Offer force/moment where implemented and source-supported, preserve a zero-pressure case, and refuse combinations that truly lack a method. Do not broadly enable the longitudinal crack case, where net axial force/moment do not produce the opening hoop stress. Regression: legitimate force/moment routes are discoverable and invalid orientations remain explained.

## AP-6 — P2: Nozzle/tee general candidate lists ignore finite versus full extent

**Confirmed declaration-contract defect.** `listed_candidates` (`solution_guide.py:61–75`) filters crack form but ignores declared extent and orientation. With nozzle A, embedded, finite, the guide offers both the infinite KCECCL and elliptical KCECCE as available. The same occurs for other location lists and tee attachments. Position A also defines a circumferential neck crack while the independent orientation selector remains longitudinal by default.

Reproduction: `focused.nozzle_A_embedded` and `engine[case=nozzle_finite_decl_infinite_route]`. A declaration explicitly saying finite (and the default longitudinal orientation) is accepted with a circumferential infinite embedded request and reports `solution_consistent=true`. The selected method title is shown, so this is not an invisible model switch; it is still a contradictory stored declaration and compatibility claim. The source's list of alternatives in 9B.8.3 does not itself establish an approximation policy for ignoring the user's declared geometry.

Action: derive orientation from nozzle position where it is fixed; filter candidate shape by extent, or require an explicit approximation basis that records both the actual flaw and the modelling choice. Apply the same rule to tee lists. Regression: finite/full and A/B orientation mismatches cannot be marked consistent by omission from route keys.

## Shared architecture recommendation

Use one versioned capability definition for method identity, source applicability, implemented domains, load transformations, required evidence, workflow support and destination. Generate guide candidates, finder facets, start-dialog options and server validation from it. Treat “code permits”, “implemented”, “input-complete”, “reviewed” and “engineering accepted” as separate states. Existing `available` means only that a route exists for a coarse declaration; it must not be styled or recorded as satisfying the full source applicability.

For every route, add invariants: selecting an option preserves or explicitly changes declared facts; unsupported values are either absent or visibly disabled with a reason; no ignored input can be presented as contributing to the result; every template/example points at a current capability; and the saved declaration must describe the actual solver. Keep externally referenced/nozzle general solutions distinct from a ready-to-run solver lacking their source-required stress analysis.

## Coordination and limits

The controls reviewer owns two related findings: the ring joint picker omits tee_fillet despite requiring the 9D.11 tee profile, and the general Annex2C/Part3 component card invokes cylinder equations on non-cylinder routes. Parent was informed of finder.py's broad remaining-life objective tags even for ring routes that refuse remaining life. These should not be counted twice.

Previously documented 9.4.3.1 ambiguity, partial crack-front coverage and a/c/long-crack assessment restrictions remain valid context, not newly discovered defects in this review. The live 0.99.32 errata edits are outside this frozen baseline. The 2021 source copy remains marked for committee use; the review checks the implementation against that supplied source and does not establish issued-edition applicability. PDF skill was read and used for critical page rendering/inspection. No browser test was run by this subagent; parent handles actual UI evidence.
