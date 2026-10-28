# Independent review — FFS Workbench 0.99.49

Reviewed 28 October 2026 against application commit `38f336be0c6848721776f36c5ca90dd34c7647dd`, with the review request at `8b7bc3284e5e4987420184ae909ade2229b6fe44`.

**Disposition: changes required. Do not treat the owner feedback as fully closed or approve 0.99.49 for deployment on this review.** Five substantive findings remain, including an existing calculation dependency exposed by the broader review. Passing the existing tests does not cover these combinations.

The owner's root `FFS_Feedback.docx` is byte-identical to the preserved evidence copy. I read its text and inspected all eight original figures. Neither copy nor the figures were changed. Tests ran against an isolated archive with disposable databases, not the user's local assessment database or AWS. Claude remains the implementation owner; this review changes no application implementation.

## Findings

### R-72 — P1: Master Curve consumes a dimension declared unused, and the new request checker crashes when it is blank

**Locations:** `backend/ffs/relevance.py:71`, `:93–119`; `backend/ffs/properties.py:301–302`; `backend/ffs/request_check.py:57–62`.

Selecting Master Curve on a route whose geometry has no half-length leaves `inputs.half_length = null`. Relevance says that field is unused. However, Master Curve unconditionally evaluates `2 * request.inputs.half_length` for its crack-front length.

Two independently reproduced consequences:

* The new `/api/request-check` toughness preview returns HTTP 500 for **23 of the 55 starter configurations** after changing their material to Master Curve with valid T0, temperature and evidence strings. This covers 360° and infinite cracks, nozzles, round bars/bolts and ring geometries. The browser round-bar probe reproduces the 500 while entering the material. Catching TypeError would hide the exception but would not resolve the calculation issue.
* `calculate()` fills unused blank inputs with neutral stand-ins before resolving material properties. Consequently, the same accepted requests calculate toughness using an invented half-length. Switching the existing neutral-value test variant from `t` to `1.7t` changes Kmat on **19 of those 23 configurations**. The others happen to reach the length cap. On sample-35 (infinite plate, t = 1 in), Kmat changes from **79.84046 to 72.18258 ksi√in**; Kr changes from **0.28425 to 0.31440**. The material record reports L = 2 or 3.4 in despite the entered half-length being blank.

This is also reproducible without changing the test variant: supply c = 1 or 1.7 in in that request. Relevance still says `used: false`, but the results change. See `hidden-half-length.json`. Thus the problem is not merely a test-only perturbation.

The half-length dependency predates this release; the new preview exposes it as a user-facing server error. Define an engineering-supported length for each supported geometry/material combination, or refuse the combination with an actionable message. Make relevance, validation, preview and calculation agree. Never let a neutral placeholder decide Kmat. Add material-by-geometry tests, including blank and perturbed unused fields, rather than only each route's original supplied-toughness sample. No assertion here that the correct engineering length is either of the two probe values.

**Evidence:** `master-curve-500-reproduced.json`, `master-neutral-reproduced.json`, `hidden-half-length.json`, `master-curve-browser.json`, `master-curve-500.png`, and the fourth browser regression probe.

### R-73 — P1: Explicitly entered ambient yield is silently overwritten by the assessment yield

**Location:** `web/app.js:1237–1243`, the `specified_yield === previous` propagation rule.

The implementation uses numerical equality to infer that the specified minimum ambient yield is still linked to the assessment yield. Equality does not establish that provenance. In the browser, open Example 9.5, select ASME VIII toughness, explicitly enter **38000 psi** into specified yield (equal to the current assessment yield), then change the Assessment yield to **30400 psi**. On returning to Material & stress, the explicitly entered ambient yield is now **30400 psi**.

These are distinct physical quantities, as the increment itself explains. This violates the promised “follows it until you edit it” behavior and can alter toughness without an explicit material edit. A saved or independently entered value that happens to match the previous assessment value is also subject to this rule.

Track an explicit user choice/provenance for linking, or use a one-time prefill. Stop following on any explicit edit, including entry of the same numeric value, and preserve that independence through save/reopen and unit changes. Do not infer permission to overwrite an engineering input from equality.

**Evidence:** `explicit-yield.json`, `explicit-yield.png`, and the first browser regression probe (expected 38000, received 30400).

### R-74 — P2: Annex 9H toughness preview disagrees with the actual run

**Locations:** `backend/ffs/request_check.py:46–62`; `backend/ffs/properties.py:497–501`; `backend/ffs/constraint_9h.py:145–160`.

The preview replaces the entered residual and secondary profiles with uniform residual/none. It retains the old scalar residual input when non-null, even though that scalar may be marked unused. Annex 9H's constraint correction depends on the actual stresses, so this replacement changes the material calculation.

With the saved request in `constraint-request.json`, Master Curve plus Annex 9H and a zero polynomial residual profile displays **Kmat = 79.77 ksi√in**, while an actual calculation of the same request returns **69.21704 ksi√in**. Two further residual profiles give actual Kmat values of **77.78918** and **63.91077 ksi√in**, while the preview remains **79.77381**. This is a real browser-visible mismatch, not just a discrepancy in an internal API field.

Preserve all inputs used by the selected material method. If the prerequisite stresses are not ready, withhold the final Kmat and explain what is needed, or clearly label a deliberately different intermediate quantity. Compare preview against a full calculation for stress-dependent methods. The actual engine calculation uses the entered profile in this probe; this finding is about the preview, not an allegation that its engine result is wrong.

**Evidence:** `constraint-request.json`, `constraint-preview-reproduced.json`, `browser-preview.json`, `constraint-preview.png`, and the second browser regression probe.

### R-75 — P2: The original psi/ksi mistake remains accepted in the public toughness tools

**Locations:** `backend/ffs/properties.py:240–249` versus `backend/ffs/toughness_9f4.py:84–90` and the exemption path through `backend/ffs/toughness_9f.py:24`.

The new guard is applied in the assessment material resolver, but the standalone toughness/Charpy tools call the underlying reference-temperature functions without it. Both `/api/toughness-estimation` and `/api/charpy-toughness` return **HTTP 200** for US `specified_yield: 36`.

Using curve A/carbon steel, the toughness-estimation API at 0 °F produces **Tref = −78.349 °F and KIC = 100 ksi√in** for 36 psi. Correcting only the input to 36000 psi produces **Tref = +73.736 °F and KIC = 37.945 ksi√in**. The Charpy tool likewise accepts the erroneous exemption input. This is the same class of mistake shown in the owner's Figure 2 through another user-accessible entry point. These tools do not automatically set an assessment's material; do not confuse this finding with automatic corruption of saved assessments.

Centralize the agreed validation/units policy across consumers of σmsys and test both units and public tool APIs. The exact 10 ksi / 69 MPa engineering floor still needs the PE confirmation recorded in EDR-H91; this review verifies the inconsistent enforcement, not that “below any structural steel” is universally justified.

**Evidence:** `tool-unit-guard-reproduced.json` contains requests, statuses and complete responses for both values on both endpoints.

### R-76 — P2: Unsupported declared weld silently falls back while the form claims it inherited that weld

**Locations:** `web/app.js:2683–2705`, `defaultAnnex9d()` and `residualWeldNote()`.

When the declaration's weld is unavailable for the route, the default function falls back to a different weld. The new note nevertheless says the displayed weld “was set from” the declared weld. Reproduction: choose an embedded plate route with membrane-and-bending loading, declare **Repair weld**, apply the candidate, then select Annex 9D. The form selects **longitudinal_seam** but says **“Weld from the solution guide: Repair weld. The weld below was set from it…”**.

An unsupported repair-weld distribution need not be made available. Instead, show the incompatibility and require a deliberate supported choice, or explicitly identify the fallback and its reason. Do not claim the declaration was carried through when it was replaced. The issue is the actual selected weld and false provenance message; the probe does not establish that an embedded plate's `shell: cylinder` option is itself invalid.

**Evidence:** `weld-default.json`, `weld-default.png`, and the third browser regression probe (repair expected, longitudinal_seam selected).

## Owner feedback, point by point

| Feedback | Independent result |
|---|---|
| Material values in two places; Figure 2 unit mistake | Prefill and assessment guard work in the tested normal flow. Not closed: R-73 silently overwrites an explicit value; R-75 leaves the same mistake in the tools. |
| Flaw size in two places | Verified the folded derivation under a/c, application of measured dimensions and retained recorded state. The supplied browser scenario passes. No new defect found in this change. |
| Indexed curve cannot run; show Kmat | Required evidence labels, tab-local checks and the basic indexed-curve preview work. Not closed as a general preview guarantee: R-72/R-74. Also see the smaller gap below. |
| Loading listed but not offered | Verified loading annotations, route-specific explanation and the “Use pressure” switch. The supplied browser scenario passes. No new defect found in this change. |
| Annex 9D inputs and refusal | Normal supported-weld inheritance, folded optional fields and full-pressure adoption pass. Not closed for unsupported declarations: R-76. |

Smaller gap: `toughness_preview()` validates the entire calculation request before resolving material. For the indexed-curve probe with complete material numbers, blank pressure or depth suppresses Kmat and returns no material-specific reason, even though those fields do not enter that toughness equation. The UI then says Kmat will appear once its inputs are entered. `preview-unrelated-inputs.json` records this. Resolve only the prerequisites of the chosen toughness method, while retaining the full assessment's separate completeness check; Annex 9H and Master Curve still require their genuine dependencies.

For EDR-H92, adoption of full Eq. 9B.187 in the exercised supported flow is visible in the status/note and method field and is constrained by coefficient availability. I found no independent defect in that adoption itself. This does not cure the weld-selection provenance issue.

## Verification and scope

All tests below were run independently against the archived release, not inferred from Claude's frozen evidence:

| Check | Result |
|---|---|
| Frozen manifest hashes | 1,092 checked; no mismatches |
| Python, SQLite | 1,207 tests; passed, 8 skipped |
| Python, disposable PostgreSQL | 1,207 tests; passed, 10 skipped |
| JavaScript unit tests | 69 passed |
| Frontend API contracts | Passed |
| Original browser suite | 237/237 passed, no retries (10.6 minutes) |
| Original calculation samples | All 55 calculate unchanged |
| Material/route matrix | 440 cases (55 samples × 8 modes): 411 resolved with matching preview; 23 Master Curve TypeErrors; 6 expected model refusals for supplied mode with missing supplied toughness |
| Additional browser regression probes | Four deliberate desired-behavior assertions fail and reproduce R-72, R-73, R-74 and R-76 |
| Public-tool unit-error probes | Both endpoints accept 36 psi; requests and results preserved |
| Master Curve unused-input sweep | 23 request-check 500s; 19 calculations change under the neutral-value perturbation |

SQLite skipped the PostgreSQL-only tests and two optional boto3 request-shape tests. PostgreSQL exercised its database/restore paths; its skips include SQLite-specific tests and the two boto3 tests. No live Bedrock invocation, AWS rollout, exhaustive equation re-derivation or PE approval of the proposed yield floor was performed. The archive sits under the repository, so the old-revision git availability check can still find the enclosing git history.

The prior “crack” finder report is resolved on this version. Independent searches return 85 routes without facts, 60 for cylinder, 26 for sphere, 43 for embedded, and 18 for plate/surface; with facts, returned entries match the corresponding empty-query/facts search. The original finder browser regression also passes in the full run. Keeping zero results for `crack xyzzy` is consistent with preserving the explicit unmatched term; it is not the original generic-query defect.

The broader gap is coverage of interactions: tests for each geometry's starter material and each feature in isolation can pass while material-by-geometry, material-by-stress-profile and user-edit provenance remain wrong. Add those invariants to the next repair's regression suite. No finite test run proves all application states, but the checks above cover the shipped suites, all starter calculations and targeted combinations beyond the author's cases.

## Evidence and reproduction

Evidence: [codex-review-09949-20261028](evidence/codex-review-09949-20261028/). `SHA256SUMS.json` inventories the preserved files. The final browser-probe log deliberately contains failures: those are independent findings, separate from the original suite.

`probe_backend.py` runs against a supplied source directory and a writable evidence directory:

```sh
python3 -B probe_backend.py /path/to/archived-source /path/to/evidence
```

Copy `constraint-request.json` into that evidence directory to include the Annex 9H comparison. The script creates a disposable API database and writes the Master Curve, helper-tool and finder observations. It restores the neutral-value test switch after each probe. `independent_sweep.py` records the broader matrix and assumes the review layout with sibling `source/` and `evidence/` directories.

For the four UI cases, put `codex-independent-09949.spec.cjs` in the isolated source's `tests/browser/`, keep `constraint-request.json` and `master-curve-500.json` in the sibling `evidence/` directory, then run that file using the repository's Playwright configuration and normal test dependencies. These tests assert the desired behavior, so all four fail on the reviewed release. Their requests and four screenshots are preserved separately from browser traces.

Review artifacts are left uncommitted. No deployment, application fix, owner-file deletion or database change was made.
