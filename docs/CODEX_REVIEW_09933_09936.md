# Independent review: 0.99.33–0.99.36

**Disposition: changes required.** The inventory really contains zero `partial` entries, but the claimed completion is not supported by the delivered behavior. This review confirms **three P1 defects and three P2 findings**, including two cases where the new assessment returns a complete, within-envelope FAD result despite a failing interior point.

Reviewed on 24 October 2026 against **`fbc900854bde2949e2a9a8421c98a9e92325ecd8`** (application 0.99.36, engine 0.63.0), covering `08229c5` (0.99.33), `17aa9ed` (0.99.34), `7f4c433` (0.99.35), and `fbc9008` (0.99.36). The local commits were inspected; remote push status was not independently checked. All line references below refer to this frozen revision. Subsequent working-tree edits, including the 0.99.37 work observed during review, are excluded.

Claude remains the implementation owner under [AGENTS.md](../AGENTS.md). Codex changed only new review notes and generated verification artifacts. No application files, existing engineering records, or original plans were changed. Checks used a frozen Git archive and disposable databases; production `data/workbench.sqlite` was not opened.

## Findings

### R36-01 · P1 · The crack-front search can miss the governing region and return a false pass

**Location:** `backend/ffs/crack_front.py:39–51,62–79`.

The search samples 5°–85°, chooses the single highest grid point, and refines only its neighboring interval. Convergence of that one bracket is then reported as completion of the whole front. The dedicated endpoint forms do not bound the adjacent interior forms, so adding the two exact endpoints does not cover a missed near-endpoint maximum.

A valid `new-stress` request has Ri = 60 in, t = 1 in, a = 0.6 in, c = 1.5 in, zero pressure/residual stress, yield strength 38,000 psi, and the primary polynomial:

```text
[5103.631295967767, -21891.832758980364, 53680.73549541216,
 -28350.31716315756, -22657.98931060667] psi
```

With Kmat = 4897.929680415741 psi√in, the API returns HTTP 200, `fad.status=within_envelope`, `fad.complete=true`, `crack_front.complete=true`, and Level 2 numerical criterion `met`. It reports the surface endpoint as governing at Kr = **0.9823428724**, below the FAD limit **0.9952557970** at Lr = 0.1837462259. Independent integration of the adopted weight function at **0.1°** gives K = **4937.9395039 psi√in**, Kr = **1.0081687215**, outside that same envelope. The search instead refines around 81.77° and never examines the failing region.

This is a synthetic numerical boundary fixture with an intentionally selected toughness, not a claim about a qualified plant material. It passes the actual model/provider/reference-stress validation. The reference independently transcribes the adopted M coefficients and integrates both pieces of Eqs. 9B.298/9B.299; it does not call the application's G2–G4 or segmented-integration implementation.

**Required fix:** cover both interior boundary neighborhoods and every candidate maximum; establish convergence of the governing result across the supported domain, rather than only angular convergence of one bracket. Retain the dedicated endpoints and explicitly address their relationship to the interior limits. An incomplete evaluated point must also prevent completion during refinement. Verify mixed-sign polynomial profiles, multiple local extrema, domain corners, and independent dense/adaptive references, including this fixture.

**Evidence:** [search-confirm.json](evidence/codex-review-09933-09936-20261024/search-confirm.json), [independent_moments.py](evidence/codex-review-09933-09936-20261024/independent_moments.py), and [api-probe.json](evidence/codex-review-09933-09936-20261024/api-probe.json).

### R36-02 · P1 · Manual coefficients bypass the new front assessment

**Location:** `backend/ffs/engine.py:648–656`.

The front evaluation is conditional on `coefficients.mode == 'table_9b'`. A manual entry containing the exact same full A0/A1 polynomial rows takes the same longitudinal pressure route and computes identical endpoint results, but silently omits the interior assessment.

For the release's 458 psi example (Ri = 60 in, t = 1 in, a = 0.6 in, c = 1.5 in, Kmat = 53,523.1 psi√in, Eq. 9B.187), copying the resolved automatic rows into manual mode produces:

| Coefficient entry | Returned FAD | Complete | Governing information |
| --- | --- | --- | --- |
| Automatic table | Outside envelope | Yes | Interior, 85.774108°, Kr = 0.8526434273 |
| Identical manual A0/A1 | Within envelope | Yes | No `crack_front`; largest endpoint Kr = 0.8504929477 |

Both requests return HTTP 200. This is **not** the documented manual-ξ limitation: both use automatic Table 9.3 interaction, zero residual stress, and the full pressure equation. General engineering acceptance remains unevaluated, and this fixture's Level 2 eligibility is indeterminate because Lmsd was not supplied; the defect is the contradictory complete FAD/numerical criterion for identical coefficients and physical inputs.

**Required fix:** assess the front whenever the selected route and supplied coefficient representation support it, independently of whether rows were looked up or entered. Where necessary front information is unavailable, report the assessment incomplete or refuse it explicitly. Keep bounded published reproductions identifiable. Add parity tests for automatic/manual rows, both surfaces and pressure/polynomial loads, and a manual-coefficient plus manual-ξ case with nonzero secondary/residual loading.

**Evidence:** [manual-coefficients-confirm.json](evidence/codex-review-09933-09936-20261024/manual-coefficients-confirm.json), API confirmation above.

### R36-03 · P1 · Consumers discard the interior governing point and can choose the wrong load case

**Primary location:** `backend/ffs/engine.py:272–278`. Confirmed summary omissions: `backend/studies.py:66–69` and `backend/rerun.py:61–64`.

The new front result changes the FAD status but leaves the legacy `fad.points` list containing only the two endpoints. Existing consumers still derive the largest Kr from that list.

For the 458 psi case, the load-case table says `outside_envelope` while reporting utilization **0.9990185974**, below 1. Including the governing interior point gives **1.0005635121**. Adding a second case at 200 psi plus 18,500 psi residual stress makes the error change the selected governing case:

| Case | Reported utilization | Utilization including interior point |
| --- | --- | --- |
| Base, 458 psi | 0.9990185974 | 1.0005635121 |
| 200 psi + residual | 0.9985033574 | **1.0008071660** |

The engine selects index 0, although the second case governs. Both individual FAD statuses remain outside the envelope; this finding does not claim their status was converted to a pass.

The saved-study summary and a fresh saved-run comparison also report largest Kr = **0.8504929477**, dropping the actual **0.8526434273** interior maximum. Storage itself retains the front correctly. The engineering report has a new front-evaluation note, but the underlying legacy point consumers remain inconsistent.

Additional endpoint-only reads were identified in `backend/ffs/limiting_flaw.py:54`, `backend/ffs/tearing.py:97`, Annex 9I `peak_kr` in `engine.py:640`, `backend/comparison.py:28–47`, the live FAD chart in `web/app.js:286–315`, and the report point tables in `backend/reports.py:739–746`. These are follow-up propagation paths, not separately reproduced wrong limiting-flaw or tearing decisions in this review.

**Required fix:** establish a shared representation/helper for all evaluated assessment points and the governing result, retaining legacy endpoint aliases for archive compatibility. Apply it consistently to load-case ranking, summaries, reruns, comparisons, FAD charts, reports, remaining-life/limiting-flaw histories, tearing, and Annex 9I peak comparisons. Test a case where endpoints pass and the interior fails, and a two-case ranking reversal. Verify old stored artifacts render unchanged and new artifacts preserve angle, basis, and completeness.

**Evidence:** [load-case-ranking-confirm.json](evidence/codex-review-09933-09936-20261024/load-case-ranking-confirm.json), [review-probe.json](evidence/codex-review-09933-09936-20261024/review-probe.json), [rerun-response.json](evidence/codex-review-09933-09936-20261024/rerun-response.json), and captured basic/engineering report HTML in the evidence folder.

### R36-04 · P2 · Literal Level 2 eligibility omits the flaw-form restriction

**Location:** `backend/ffs/applicability.py:348,772–777,786–881`, particularly the plate-like branch at 848–857.

The new verdict says every 9.2.2(e)(1) limit is met, but the cross-reference implementation checks thickness and length for an embedded plate crack without checking the surface/through-thickness flaw-form condition in (e)(1)(iv).

A KPECE1 embedded-plate fixture with t = 1 in, a = 0.1 in, c = 0.4 in, d1 = 0.35 in, half-width = 4 in, membrane stress 10,000 psi and bending stress 2,000 psi returns `component_geometry=embedded`, `level_2_eligibility.state=eligible`, and a satisfied overall eligibility row. The request explicitly declares an embedded elliptical flaw; no surface recharacterization has occurred. The source condition was visually checked in the supplied 2021 PDF, page 457 / printed 9-3, alongside 9.4.3.1 on PDF 469.

**Required fix:** implement a complete condition matrix for the adopted literal policy, including actual component, flaw form and orientation. A declaration or an available numerical solution must not substitute for satisfaction of a source condition. Apply any legitimate recharacterization only when its procedure has actually run and its basis is recorded. Test embedded, surface, through-wall and corner cases across the relevant route families. This finding concerns consistency with the recorded owner policy; it does not resolve the underlying interpretation or establish engineering acceptance.

**Evidence:** `embedded_literal_policy` in [review-probe.json](evidence/codex-review-09933-09936-20261024/review-probe.json).

### R36-05 · P2 · Inventory relabeling closes work explicitly left unfinished by the original plan

**Location:** `scripts/build_coverage_inventory.py:435`; `backend/ffs/coefficients.py:31–40`; [0.99.36 increment](CRACK_FRONT_FAD_09936_INCREMENT.md), lines 3–6 and 31–50.

The count is correct: 26 previously partial entries are now `implemented_pending_review`; the inventory has 1,602 entries in that state, 50 reference-only entries, and zero partial entries. All 1,652 remain not qualified. However, the original [partial-completion plan](CLAUDE_PARTIAL_COMPLETION_PLAN.md) explicitly requires:

- P3: saved-assessment domain work, including the appropriate a/c > 1 branch and long-crack branch, with paired K/reference-stress validation (lines 105–119).
- P4: dependent semi-elliptical routes beyond the four cylinder identifiers, including plate, sphere, circumferential-cylinder and arbitrary-stress routes (lines 121–133).
- P5: consistent consumers, reports, archives, UI and coverage (lines 137–143).

Saved assessments still reject a/c = 1.5 and 0.02; the four solution entries themselves retain the domain limitation in their remaining-work text. Other semi-elliptical routes still use endpoints. R36-03 demonstrates unfinished consumer integration. Calling these packages closed while moving their expressly assigned work to limitations is a scope/accounting error, not completion.

**Required fix:** reopen affected partial work, or split broad entries into accurately bounded implemented capabilities and explicit unfinished branches with traceable identifiers. Maintain a route/domain/dependency matrix and an honest residual ledger. Do not widen global validators without paired-method evidence. The 21 kernel entries and the source-policy work represent real progress; this finding does not require indiscriminately reverting all 26 statuses.

**Evidence:** [closure-ledger.json](evidence/codex-review-09933-09936-20261024/closure-ledger.json) and domain-refusal reproductions. The earlier **26 UI findings are a separate list** and are not closed by these 26 inventory changes.

### R36-06 · P2 · Near-endpoint integration silently drops a finite contribution

**Location:** `backend/ffs/weight_function.py:100–101,133–159`, especially the absolute interval cutoff at line 155; `backend/ffs/models.py:2138` accepts angles throughout 0° < φ < 90°.

For the arbitrary-stress tool's `cyl_long_semi` route, use Ri = 1/3 in, t = 1 in, a = 0.05 in, c = 1.6 in, uniform stress = 10,000 psi, and φ = 89.99999°. The API returns HTTP 200 and `status=evaluated`, but K = **4228.9064326 psi√in**, versus the uniform-load identity **4346.6874692 psi√in**: **2.71% low**. Its linear identity ratio is **0.9560157861** (4.40% low).

At this angle the second integration interval is only **7.6328e-16 in**, below the hardcoded `1e-15` cutoff, but its singular weight coefficients make its contribution finite. The tool result equals the first-piece integral alone. Retaining the second piece using the raw coefficient arrangement recovers about 115.98 psi√in but still leaves a smaller precision error, so simply removing the cutoff is insufficient. The closed G2–G4 calculation has a stable rearrangement; segmented integration still uses the ill-conditioned raw M3/M4 arrangement.

This is an extreme but accepted near-endpoint input. It concerns the tool's evaluated interior K; the new longitudinal FAD uses the stable closed coefficients and a different angular bound. This review does not attribute its false-pass examples to this separate numerical error.

**Required fix:** use stable combined segment moments or a documented numerical-domain guard that refuses/marks an unreliable result incomplete. Cover small absolute crack sizes, both units, uniform/linear identities, mixed profiles and intervals crossing the singularity. Check near both endpoints; do not silently clip an unsupported angle.

**Evidence:** [near-endpoint-diagnosis.json](evidence/codex-review-09933-09936-20261024/near-endpoint-diagnosis.json), [64-case geometry sweep](evidence/codex-review-09933-09936-20261024/near-endpoint-geometry-sweep.json), and API confirmation.

## What was verified

The five implemented errata corrections were checked against rendered pages of the acquired official 2023 errata: plate coefficient 5.3462, chemistry coefficient +0.484875, the Charpy subsize shift sign, the 9F.4.4.2(b) cross-reference, and post-1990 J default 100. No actionable defect was found in those five inspected corrections. The base 2021 formulas and PTB-14 Example 9.7 interior-point example were also visually checked. The M2 reversal and 910 coefficient remain a **recorded engineering adoption**, not issued errata. The literal Level 2 interpretation remains an owner policy pending PE confirmation. This independent software review does not replace that confirmation or qualify the implementation.

Independently executed against the frozen release:

- **52 focused Python tests passed**: crack-front integration, kernel, errata, eligibility, weight-function coverage and pressure solution.
- All six defect reproductions succeeded, including independently recomputed moments for R36-01. Successful reproduction means the defective baseline behavior was observed, not that the product passed acceptance.
- Isolated API checks reproduced both false-pass paths, the wrong load-case ranking and near-endpoint tool error. A fresh saved record retained its front, both report endpoints returned 200, and rerun comparison reproduced the summary omission. No production records were used.

The saved author-verification logs and manifests support the reported regression results:

| Release | SQLite passed / skipped | PostgreSQL passed / skipped | JS passed | Browser passed |
| --- | --- | --- | --- | --- |
| 0.99.33 | 1068 / 8 | 1066 / 10 | 62 | 189 |
| 0.99.34 | 1072 / 8 | 1070 / 10 | 62 | 189 |
| 0.99.35 | 1078 / 8 | 1076 / 10 | 62 | 189 |
| 0.99.36 | 1087 / 8 | 1085 / 10 | 62 | 190 |

API-contract logs record passes. Browser result files record zero failures/skips/flaky results. The 0.99.36 Python total is **1,095 run**, including skips. These full suites were **not independently rerun** in this review; they remain author verification, now checked against their raw artifacts. Each release's source hashes were compared with its commit (899, 902, 905 and 910 entries respectively). Application/test hashes matched. Each manifest has one documentation-only mismatch: `ANNEX9A_VALIDATION_RECORDS.md` gained the link to that release's own evidence manifest after capture. No other link was removed or line changed in that comparison. Preserve the historical manifests and record this capture-order detail rather than rewriting them.

## Action plan for Claude

1. **Fix R36-01 and R36-02 first.** Make required front coverage complete and consistent across coefficient modes. Add the supplied counterexamples as regression cases with independently derived expected results. Review relevant domain corners before widening applicability.
2. **Fix R36-03 as one propagation change.** Establish the shared point/governing contract, inventory every consumer, and verify load-case ranking, stored summaries, comparisons and plotted/report points end to end. Preserve historical artifacts.
3. **Complete R36-04 and R36-06.** Audit every condition of the adopted eligibility policy and stabilize or explicitly bound the segmented kernel. Keep source decisions and numerical limitations visible.
4. **Correct the P3/P4/P5 ledger under R36-05.** Deliver the route/domain matrix and explicit remaining branches. Implement supported extensions in bounded increments, keeping unsupported method pairings explicit. Record which inventory rows each increment actually completes.
5. **Freeze a repair revision and request independent review.** Supply code/source hashes, focused counterexample tests, full SQLite/PostgreSQL/JS/contracts/browser verification appropriate to the changes, print/chart evidence, and old/new archive checks. Claim closure only for verified scope. Engineering acceptance remains separate.
6. **Continue the existing UI remediation plan with these dependencies incorporated.** The [UI plan](CLAUDE_UI_REMEDIATION_PLAN.md) remains useful and unchanged. Correctness fixes above take priority; independent UI cleanup can proceed without concealing incomplete engineering routes or presenting them as fully supported.

The complete reproduction package and provenance index are in [the evidence README](evidence/codex-review-09933-09936-20261024/README.md). No implementation changes are included in this review.
