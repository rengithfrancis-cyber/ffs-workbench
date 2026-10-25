# Independent applicability closure — 0.99.41/.42

Baseline: frozen snapshot `b3ae7d5` (application0.99.42, engine0.67.0), reviewing repairs introduced in `daf7d3e` and `b3ae7d5`. Read the current review request at `docs/CODEX_REVIEW_REQUEST_09941_09942.md`, repair status, increment notes, and route matrix. Claude remains implementation owner. This review edited only its own artifacts, did not open the normal database, and did not launch a browser or server. HTTP checks use TestClient with explicit disposable `FFS_DB_PATH` and inherited database URL removed.

## Per-finding closure

| Prior finding | Verdict | Evidence |
|---|---|---|
| R-53 — actual flaw form in eligibility | **Closed for original omission** | Embedded samples now get `level2_flaw_form=not_satisfied` and `not_eligible`; attaching a surface-characterization block to an actual embedded calculation does not change that. Surface and through-wall route forms pass their form row. Nozzle/hole corners explicitly remain review-required. Two author eligibility tests pass, including all non-bar worked samples;55sample route capabilities independently inspected. |
| R-54 — honest residual ledger | **Partial** | Four KCSCLE/RCSCLE rows are correctly partial;32other rows explicitly disclose endpoints only. The new regex misses semi-elliptical KPHSC1/2 and paired RPHSC1/2, and the route matrix omits those routes. Finding L1 below. P5 numerical consumer closure belongs to the separate root/front review. |
| R-57 — cylinder-only component equations | **Closed** | Sphere ordinary/arbitrary/embedded routes refuse the cylinder component check; plate/hole/arbitrary-plate refuse; ordinary and circumferential cylinder positive controls run. Capabilities inspected for55samples, component blocks executed for12representative routes. API reproductions show sphere422 and cylinder200. |
| R-59 — physical geometry for residuals | **Original defect closed; new P1 regression** | Previous KCSCCE3/KCSCCL3 perpendicular requests now refuse; parallel succeeds, and sample53 reproduces Kres50.1823439ksi√in/Kr1.5753037/outside_envelope. Menu agrees. However, new hole-to-plate normalization admits a crack-face fit into a whole-wall membrane consumer: H1 below. |
| R-61 — finite tee methods versus full extent | **Closed for original defect** | All four original full-extent tee calculation requests now refuse. Author tests check all4attachments×3loadings plus finite positive counterparts, full hole bore/corner and nozzle corner declarations. API full-extent flat-plate tee422. |
| R-63 — both valid tee directions disabled | **Closed** | Both directions are present and calculate on ring/fillet/plate historical requests. API sample16parallel200; no empty direction list. Browser closure belongs to root. |

### Corner and recharacterization boundary

Supplied PDF457 (printed9-3), visually checked, names surface and through-thickness forms in9.2.2(e)(1)(iv). The new corner row explicitly withholds a satisfied form verdict pending engineering interpretation; it does not silently classify corners as eligible. No source basis was established here to require that review flag to be removed. Existing embedded-to-surface characterization evidence does not change the calculation's actual route automatically; the independent contradictory characterization probe remains not eligible. This closes the original flaw-form omission without claiming complete Part9 applicability.

## H1 — P1: hole residual menu admits a crack-face fit that is extrapolated over the entire wall

**New regression introduced by R-59's broader physical-geometry normalization.** Both otherwise-identical requests are refused at frozen0.99.40 (`comparison-09940.json`);0.99.42 permits them. Permitting the full-thickness profile is the intended extension; permitting the partial fit is incorrect for this consumer.

**Smallest relevant baseline locations:**

- `backend/ffs/properties.py:19–20` newly classifies `hole` as plate.
- `backend/ffs/properties.py:55–60` admits plate residual providers without checking the existing `partial` flag for the hole consumer.
- `backend/ffs/hole_engine.py:47–48` converts the polynomial to its full-wall membrane equivalent.
- `backend/ffs/residual_9d.py:149–156` explicitly records that a crack-face polynomial is invalid beyond x=a.

**Reproduction:** Start from sample32 (KPHSC1), use depth0.2in and thickness1in, and replace residual with:

```json
{
  "mode": "annex_9d",
  "weld": "tee_joint",
  "profile_fit": "crack_face",
  "direction": "perpendicular",
  "yield_strength": 38000,
  "source": "Independent WPS",
  "applicability_note": "Independent main plate as welded"
}
```

`/api/input-relevance` offers `tee_joint.fits=["crack_face","full_thickness"]`. `/api/calculate` returns200. The returned record states `fit_range_x_over_t=0.2` and “The polynomial is not valid beyond x = a.” The polynomial closely fits the initial straight segment, approximately `[48000,-174528,0,0,0]`psi. `hole_engine.spec` nevertheless integrates it to x/t=1, yielding residual membrane stress−39263.99996psi. This is outside the recorded fit domain and replaces the source's second segment with extrapolated compression.

| Same sample32 load/geometry | Full-thickness fit | Crack-face fit wrongly extrapolated |
|---|---:|---:|
| Equivalent residual membrane, psi |15302.617|−39263.99996|
| Deepest-point Kres, ksi√in |29.3129479|−75.2122061|
| Deepest-point Kr |1.17639696|0.53683866|
| Numerical FAD result |outside_envelope|within_envelope|

The negative residual K is then set to zero by the implemented STEP9 rule, concealing the tensile residual driving force. Sample33 KPHSC2 repeats the outside→within reversal. A through-wall hole request also accepts the partial fit when a depth is supplied. Plate polynomial/weight-function positive controls use the profile on the crack face and do not exhibit this consumer mismatch.

**Source basis, independently rendered and visually checked:** PDF527 (printed9B-3),9B.2.2.2(a)/Eq9B.1 integrates over the whole thickness;9B.2.2.3/Eq9B.4 is its polynomial equivalent. PDF831 (printed9D-13),9D.11.1.1/Eqs9D.49–9D.50 switches the piecewise profile at x/t=.275. At the reproduced1in thickness, the intended profile is tensile/nonnegative across the wall. The source does not support extending its first segment to x/t=1. This finding does not independently qualify the broader membrane-equivalent modeling choice for every hole location; it identifies an invalid profile-domain composition within the implemented method.

**Fix criteria:** guard on the stress consumer as well as component geometry. Any hole route consuming a full-wall membrane equivalent must receive a valid whole-thickness profile; withhold/refuse `crack_face`, or derive the needed whole-wall membrane directly from the original piecewise function. Do not silently extrapolate a partial fit. Keep valid tee full-thickness support and both tee directions. Check other partial profile producers, such as repair fits, against the same consumer requirement. Add API+UI negative tests for sc1/sc2 and a through-wall hole, and retain the full-thickness positive result and valid polynomial/weight-function positive controls.

**Artifacts:** `hole-fit-regression.json` contains the paired full requests/results; `api-probe.json` contains HTTP responses; `comparison-09940.json` establishes the baseline regression; `source-extracts.txt` and `.work/page-527.png`,`.work/page-831.png` preserve source evidence. Root can run `independent-applicability.spec.cjs`; this agent has not run it.

## L1 — P2: the new front-scope ledger still omits both semi-elliptical hole routes

**Baseline locations:** `scripts/build_coverage_inventory.py:609–617`, especially the regex at613; `docs/CRACK_FRONT_ROUTE_MATRIX.md:7–19`; implemented two-point loop `backend/ffs/hole.py:247–259`.

The generator says it annotates every other semi-elliptical/elliptical route, but its regex requires an E near the end of the solution code. KPHSC1 and KPHSC2 are explicitly semi-elliptical in their source/catalog titles yet do not match. Their paired RPHSC1/RPHSC2 rows also miss the note. All four remain `implemented_pending_review` with generic benchmark/qualification wording and no P4 open-work disclosure. The new route matrix has no plate-with-hole row.

This is observable without an inferred numerical failure: `hole.py` evaluates only φ=π/2 and0, and sample32/33 saved assessments return only those two points. The newly advertised ledger fails to record the same endpoint limitation it now records for32other rows. Inventory2.0.38 actual entries, the four corrected partial rows, and endpoint-note count are in `ledger-evidence.json`.

**Expected:** enumerate route front coverage from actual solver capabilities or an explicit exhaustive mapping, include KPHSC1/2 and paired reference-stress rows in the residual ledger/matrix, and test that every surface/corner/embedded route has an explicit front-scope statement. This is a ledger repair, not a request to implement a new full-front hole solver in this increment. No numerical interior-maximum counterexample was needed or claimed for this documentation finding.

## Checks and limits

- 15 author tests in `test_route_repair_09941.py` passed; 2 author flaw-form eligibility tests passed. Logs are preserved.
- 92 independent calculation attempts: 66 historical requests replayed plus 26 new component/profile/composition cases. Expected refusals are retained, not treated as execution failures.
- 55 worked-sample physical geometry, residual capability, component capability and eligibility-form records inspected.
- 11 isolated HTTP cases, each with input-relevance and calculate responses; normal database never opened.
- Two previous-version calculations demonstrate that H1's tee-hole combination was refused at 0.99.40.
- Supplied PDF 457/527/831 rendered and visually checked. Source extracts retained. Fixed supplied edition only; no claim of full-code qualification.

The additional tee/sphere composition probe can become eligible if the caller supplies a far-discontinuity distance contrary to its stated weld-toe context. With the distance unknown, the result remains indeterminate. This is retained as a hardening note, not promoted to another confirmed closure-blocking finding: it depends on contradictory user data and is not the R-53 flaw-form regression. The flat-plate distance condition was not generalized from the shell clause.

Re-run scripts with `/usr/local/bin/python3 -B` from the frozen snapshot: `../applicability/probe.py`, `../applicability/api_probe.py`, `../applicability/compare_09940.py`. All evidence filenames refer to this audit's own directory. Browser execution and final R-67-onward numbering remain with root.
