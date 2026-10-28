# Independent closure review — FFS Workbench 0.99.50

Reviewed 28 October 2026. Application: `4171e24190a87544cbae5280fc2d826653b4ddd5`. Review request: `f40195ebbe4a695ee8b41ce861e0846032737f0c`. Prior independent review/evidence commit: `1d9b1d50fa57b397e925157c35693bf70c5d7c82`.

**Disposition: changes required; keep 0.99.50 on hold.** R-74, R-75 and R-76 close on the evidence below. R-72's placeholder/500 defect and R-73's explicit-number overwrite are repaired, but their replacements are not fully correct. Two additional findings, R-77 and R-78, prevent unconditional closure of those areas.

The review used an isolated archive of the application commit. No implementation files, owner documents, production databases or AWS resources were changed. Claude remains the implementation owner. The two new regressions are demonstrated separately from the original passing suites.

## R-77 — P1: Master Curve models the bolt's surface crack as a 360° crack

**Location:** `backend/ffs/master_curve.py:50–55`, especially the common return for `shape == '360'` and `shape == 'bolt'`. The new test at `tests/test_review_repair_09950.py:98–99` explicitly requires these shapes to have the same basis and therefore reinforces the wrong assumption.

The bolt route is KBSC/RBSC, a **semi-circular or straight-front surface crack**, not a circumferential crack around the remaining ligament. This is stated in the existing `backend/ffs/bar.py:1–7`, in the supplied standard's **§9B.11.4 and §9B.11.4.2(a), printed p. 9B-38 / PDF page 562**, and in **Figure 9B.32, printed p. 9B-247 / PDF page 771**. I read the source text and inspected the rendered figure. It depicts a local surface crack with the two possible fronts, not a 360° front.

Nevertheless, `crack_front_length()` gives a bolt `L = 2π(D/2 − a)`. This makes the assumed length shrink to zero as a local surface crack reaches the centre of the bolt. A thread root specifies the reference radius; it does not make a surface crack circumferential.

**Independent reproduction:** use sample-15, retain its D = 1.5 in bolt geometry/loading, choose Master Curve with T0 = 0 °F and T = 68 °F, then vary a/D within the bolt route's stated range. Both request-model validation and the supplied-toughness calculation accept all four cases:

| a/D | Assigned L (in) | Master Curve Kmat (ksi√in) | Result |
|---|---:|---:|---|
| 0.10 | 3.769911 | 70.80664 | Calculates with the circumference basis |
| 0.40 | 0.942478 | 92.59703 | Calculates with the circumference basis |
| 0.49 | 0.094248 | 100.00000 | Reaches the upper-shelf cap as the invented circumference tends to zero |
| 0.50 | 0 | — | Preview reports division by zero; calculation refuses with “Inputs exceed the supported numerical range.” |

The upper endpoint a/D = 0.5 is permitted by §9B.11.4.2(b) and the existing bolt implementation. A straight crack front at that depth spans the diameter; it has not vanished. The supplied-toughness control demonstrates that the new Master Curve length causes the failure, not a general refusal of that geometry. The displayed/result Kmat is affected before the endpoint too. This review does not claim a final replacement Kmat without resolving the actual front and the 9F.83 interpretation.

**Required repair:** do not dispatch bolts to the 360° formula. Establish the applicable front and an engineering-supported mapping to the Master Curve length parameter. The current `BarOptions(shape='bolt')` represents either front without distinguishing them; obtain any information necessary to distinguish them or explicitly refuse unsupported/ambiguous combinations. Do not invent another default. Add source-based geometry and endpoint tests, not assertions that merely repeat the helper's string labels. Include uncapped lengths and shallow/deep flaws so the 4 in cap cannot hide a wrong rule.

**Evidence:** `bolt_probe.py`, `bolt-length.json`, `bolt-probe.log`, and the rendered source pages in the evidence directory. This is a new defect introduced by the R-72 repair. R-72's old placeholder reproduction passes, but the repair cannot yet be accepted as correct.

## R-78 — P2: Explicitly clearing σmsys still permits an assessment edit to fill it, falsely labelled “Entered”

**Location:** `web/app.js:1245`, `(m.specified_yield == null || state.yieldLinked)`, together with the explicit-entry handler at `web/app.js:3275`.

The new provenance flag correctly protects an explicitly entered number, including a number equal to the assessment yield. But the null-value alternative bypasses that flag after an explicit clear.

**Browser reproduction:** open Example 9.5 → Material & stress → ASME VIII toughness → clear the specified minimum ambient-yield field. The field's input handler sets `yieldLinked = false`, and the note changes to “Entered.” Change the Assessment yield to **30400 psi**, then return to Material & stress. The cleared field now contains **30400**, and its note says **“Entered: the specified minimum at ambient…”**.

The user deliberately left the material value incomplete. It is silently replaced by a different physical quantity and then mislabelled as user-entered. This also contradicts the stated rule that any entry clears the link. The desired-behavior browser assertion fails (expected blank, received 30400); a separate explicitly entered 38000 psi → SI → US → assessment-yield edit test passes.

**Required repair:** only propagate the assessment value while the recorded link is active. An unlinked blank is an intentional incomplete value, not permission to prefill. Keep the distinction after save/reopen and template loading as well. The initial prefill can remain a deliberate link established by the method-selection action.

**Evidence:** `codex-closure-09950.spec.cjs`, `browser-closure.log`, `cleared-yield.json`, `cleared-yield.png`. R-73's original explicit-number test closes, but its broader no-overwrite guarantee remains incomplete.

## Closure decisions

| Finding | Independent result | Decision |
|---|---|---|
| R-72 | All 23 old requests avoid HTTP 500, and neither the supplied hidden c nor neutral stand-ins change Kmat. However, the new bolt rule contradicts its source geometry and fails at a permitted endpoint (R-77). | **Partial; not closed** |
| R-73 | Original 38000 → assessment 30400 probe passes. Explicit value also survives a unit roundtrip. Explicit blank is still overwritten (R-78). | **Partial; not closed** |
| R-74 | Original Annex 9H request and two further residual profiles preview the run's toughness exactly. The preview restores the actual pressure, residual scalar and primary coefficients and retains the actual profiles. | **Closed for the reported defect** |
| R-75 | Both original tool endpoints return 422 for 36 psi and 200 for 36000 psi. A further 28 API cases cover all seven changed tool paths in US/SI with accepted and rejected values; all match expectations. Source review confirms the shared guard at the assessment resolver and tool consumers. | **Closed for inconsistent enforcement** |
| R-76 | The unsupported repair-weld declaration now produces a warning identifying the unsupported declaration and actual fallback; it no longer claims that the declared weld was followed. | **Closed for false provenance** |

The smaller indexed-curve preview gap is repaired in the tested cases: blank pressure/depth/radius/half-length that the method does not read no longer hide its Kmat. This does not mean every incomplete route block can be previewed; the request model still validates the other blocks.

For the owner's original five feedback points: the flaw-dimension layout and loading guidance retain their verified status; the basic indexed-curve preview and required-text guidance pass; the reported 9D note/default confusion is repaired. The material-entry point remains only partially closed because of R-78. The broader app's Master Curve correctness remains blocked by R-77 even though the original indexed-curve example is repaired.

## Engineering interpretation that remains separate from software closure

I inspected **§9F.4.3.3(c), Eq. 9F.83, printed p. 9F-17 / PDF page 887** of the supplied `API 579-ASME-FFS-1_2021.pdf`. It defines the parameter for a surface or embedded flaw as `L = min[2c, 100 mm (4 in)]`. That page does not itself specify substituting physical arcs for c-based lengths on nozzle or bar fronts. Invariance under irrelevant inputs establishes that placeholders no longer leak into results; it does not establish those geometric substitutions.

EDR-H93 appropriately records pending PE confirmation. The nozzle/bar arc substitutions and the broader geometry mapping should remain explicitly unaccepted interpretations until supported. This is distinct from R-77, where the supplied source positively identifies a different bolt topology. Do not use “every real vessel reaches the cap” as a test oracle: bolts and small uncapped geometries are represented by the application and materially exercise the new rules.

The existing 10 ksi / 69 MPa floor's engineering basis likewise remains the PE question recorded in EDR-H91. Closing R-75 means the agreed guard is consistently enforced at the reviewed consumers, not that this review certifies that floor for all materials.

## Independent verification

| Check | Result |
|---|---|
| Immutable source manifest | All 1,131 listed hashes match the application archive |
| Python / SQLite | 1,216 run, passed with 8 skipped |
| Python / disposable PostgreSQL | 1,216 run, passed with 10 skipped |
| JavaScript unit tests | 69 passed |
| Frontend API contracts | Passed |
| Original browser suite | 241/241 passed, no retries (10.7 minutes), including all four repair tests |
| Unchanged starter calculations | 55/55 calculate |
| Independent material/route matrix | 440 combinations: 434 resolve with matching preview, 6 expected supplied-toughness missing-input refusals; no other errors |
| Original 23 Master Curve requests | 0 request-check 500s; 0 changes under the neutral-value perturbation |
| Public-tool guard matrix | 28/28 expected statuses across seven paths, two unit systems and valid/invalid yields |
| Additional UI probes | Unit-roundtrip independence passes; explicit-clear independence fails as R-78 |
| New bolt depth sweep | Four accepted geometries; wrong length basis on all four, zero-length failure at a/D = 0.5 |

SQLite skips comprise PostgreSQL-only checks and two optional boto3 request-shape checks. PostgreSQL skips include SQLite-specific checks and the two boto3 checks. The runs exercised local report rendering and the available database migration/restore tests. No live AWS/Bedrock operation or deployment was performed. This is a closure review with broad regression testing, not a certification of every equation, every application state or engineering applicability.

The passing author tests are useful but miss both new cases. In particular, the length test explicitly asserts that bolt and 360° bar bases are equal. Replace that implementation-shaped expectation with geometry/source-derived expectations and test the dimensional endpoints.

## Evidence and reproduction

Preserved evidence: [codex-review-09950-20261028](evidence/codex-review-09950-20261028/), with `summary.json` and `SHA256SUMS.json`. Application sources are unchanged; review artifacts are left uncommitted.

Run the standalone bolt probe against an archived checkout with the application's Python dependencies:

```sh
python3 -B bolt_probe.py /path/to/source /path/to/evidence
```

For the extra browser checks, place `codex-closure-09950.spec.cjs` in the isolated source's `tests/browser/`, with a sibling writable `evidence/` directory, and run that file through the repository's Playwright configuration. One test is expected to fail on 0.99.50 and one to pass. The failure is the independent finding, separate from the original suite.

`probe_backend.py` repeats the earlier 23-request, neutral-value, public-tool and finder probes using source/output-directory arguments; include the preserved `constraint-request.json` in its output directory to also run the original Annex 9H comparison. `independent_sweep.py` uses the sibling `source/` and `evidence/` review layout and records the 55 × 8 matrix.
