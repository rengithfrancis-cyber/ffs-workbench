# Codex status and focused review of frozen 0.53.0

Requested by the owner while Claude continues development. Claude remains the implementation owner; Codex made no application, test, dependency, engineering-record or shared-plan edits. This note and separate review artifacts are the only additions.

## Target and status

Reviewed [bar-0530.json](evidence/bar-0530.json): application **0.53.0**, engine **0.28.0**, register **0.17.0**, inventory **1.39.0**. All **342 frozen source files** matched their manifest before and after review. Checks ran from a copy in `/private/tmp/ffs-codex-status-review-0j6yvjzo/source`, with disposable databases and `FFS_DB_PATH` set before backend imports. Node dependencies were read through a symlink to the existing installed `node_modules`.

The live workspace is already ahead: engine **0.29.0**, a new bar engine adapter and several edited integration files. These are in progress and were not reviewed or tested. Findings refer to the frozen build, not a claim that every live edit has the same behavior. The latest completed manifest was still 0.53.0 at review end. [The evidence index](evidence/codex-status-review-0530.json) records the exact source and root divergence.

Since 0.15.0, recorded work includes eligibility and flaw characterization, heavy-wall reference stress, weld residual profiles and repair branches, toughness/Master Curve, fatigue and environmental growth, remaining life, COA/LBB, circumferential/through-wall/infinite cracks, sphere/plate/embedded/nozzle methods, bar/bolt tools, richer reports, figures and a demo workspace. This is substantial added numerical capability, with most methods still partial and pending qualification. The frozen inventory has **70 partial named solution IDs, 30 not implemented and one reference alias**; this is not a percentage of complete A–F coverage. See [the current gap analysis](PART9_GAP_ANALYSIS.md).

## Findings

### F1 — Medium: nozzle and embedded integrations grant unsupported compression credit

Locations in frozen source: `backend/ffs/nozzle.py:119`, `backend/ffs/embedded.py:258`, `backend/ffs/engine.py:991` and `backend/ffs/engine.py:1110`. The calculators reject negative primary/residual K, but omit the equivalent check for `k_secondary`. Their adapters add that signed secondary value into `k_sr` and pass it to the shared FAD chain. The cylinder, sphere and plate paths already reject a negative resulting secondary SIF. The engineering decisions register EDR-C51/C56 says these embedded/nozzle methods evaluate **all K ≥ 0**, so this silently exceeds their documented branch.

**Reproduction:** start with `tests/test_nozzle_engine.py`'s KNCC1 cylinder case: Ri = 30 in, t = 1 in, tn = 0.8 in, dn = 12 in, a = 0.2 in, c = 0.4 in, nominal stress 15,000 psi, ktn = 2.5, crack-face pressure 100 psi, yield 40,000 psi. Use residual stress 10,000 psi and toughness 28,000 psi√in. With no secondary stress the edge Kr is **1.0098320238052976**, above **0.9788675876943053**, and the FAD status is `outside_envelope`.

Add a secondary polynomial `[-5000, 0, 0, 0, 0]` with a source note. `/api/calculate` still returns **200** and `complete: true`, with secondary K **−2.761767125604043 / −3.01351255864742 ksi√in**. Edge Kr falls to **0.8939812724270195**, and the status changes to `within_envelope`. The study-preview route also labels this case calculated. Overall disposition still remains `not_evaluated`; the defect concerns the numerical branch and envelope classification, not an issued equipment-acceptance decision.

Confirmed negative-secondary acceptance in **KNCC1, KNCC2, embedded KPECE1 and embedded KPECE2**. The full-pressure cylinder control rejects the same secondary profile with the expected tensile-branch error.

**Expected / proposed fix:** reject a negative resulting secondary SIF at every evaluated crack-front point before the FAD, consistently with the current documented branch. Signed polynomial coefficients with a nonnegative resulting SIF must remain valid. If compression support is intended, introduce its explicitly qualified source treatment and update the branch contract instead of silently taking credit. Add calculation/API/study regression checks, including positive residual plus negative secondary, and examine the in-flight bar adapter for the same omission.

Evidence: `.work/verification/codex-status-review-0530/reproduction-request.json`, `reproduction-results.json` and `reproduce-findings.py`. The scripts' isolated source path is retained above; the request JSON can also be used directly through the normal calculation route.

### F2 — Medium: tool edits leave old numerical results visible

Locations in frozen `web/app.js`: **2337** (`bindBr`), **2400–2401** (`bindNz`) and **2460–2461** (`bindEm`), with the same pattern at **2217–2218** (sphere) and **2280–2281** (plate). Numeric/profile input handlers update the input and set the tool result to null, but never invalidate the rendered result or status. No global input listener subsequently renders those tool panels.

**Reproduction:** calculate a bar case, then change depth or membrane stress without pressing Calculate or switching tabs. The DOM still contains the prior K, FAD chart and `WITHIN ENVELOPE` status alongside the edited inputs, although the internal result state is null. The same omission affects the other listed tools. A frozen-handler execution with a minimal DOM fixture confirms `state.brResult = null`, **zero render calls** and unchanged displayed result HTML. This is code/handler evidence; a fresh live browser reproduction was not run.

**Expected / proposed fix:** immediately remove or clearly mark the displayed result stale on edits, preserving input focus. Invalidate the old status, FAD and any figure that represents old dimensions together. Add browser checks that edit an input after a successful calculation and verify the old result is unavailable before the next calculation, including after a failed calculation. A shared tool invalidation helper would avoid repeating the omission.

Evidence: `.work/verification/codex-status-review-0530/tool-staleness.mjs` and `tool-staleness.json`.

### F3 — Low: release/status metadata has drifted

In the frozen build, `package.json:3` and the lockfile still identify **0.37.0**, and `docs/NEXT_INCREMENT.md:7` calls **0.37.0** the current work with the old demo-readiness next step. The actual application and frozen evidence are **0.53.0**. The npm output therefore labels new checks as 0.37.0, and the current-plan summary directs a reader to an older development state.

Update current-facing metadata/plan pointers for each release while retaining historical sections and manifests. The root README engine discrepancy during active 0.29.0 work is not reported as a completed-build defect here.

## Checks and source spot-checks

- Independently reran **506 Python tests**, all passing (7.926 s), and **59 JavaScript tests**, all passing.
- Independently reran **nine frontend/API contract checks**, all passing. These exercise the earlier manual-data workflows; they do not cover F1 or the tool DOM behavior.
- Inspected the archived browser JSON: **104 passed**, zero skipped/flaky/unexpected results, no global or per-result errors. All **104 inline browser-error attachments** decode to `[]`. This verifies the existing record; it is not a new live browser execution.
- Rendered and visually inspected supplied-standard PDF pages **557, 558, 560, 561, 562, 796, 797, 798 and 799**. The selected nozzle 9B.216–225 / 9C.111–113 and bar/bolt 9B.228–249 / 9C.116–123 formulas match the frozen implementation. No transcription/sign defect was found in this spot-check. The recorded Rth interpretation and equivalent-nozzle-Pm choice remain engineering decisions, not newly approved choices.
- Rendered source PDF SHA-256 matches the frozen record. Source snapshots are unchanged. Standard browser reports and normal workspace records were not used as writable test storage.

Logs, source renders and reproduction artifacts are preserved in `.work/verification/codex-status-review-0530/` and indexed in [the review evidence](evidence/codex-status-review-0530.json).

## Limits and recommended next action

This is a focused independent review of the latest completed build and selected integration paths, **not an exhaustive review of all 38 increments since 0.15.0**. No new live browser/server was launched, and no generated engineering-report PDF or screen layout was visually reviewed in this pass. The nine source pages above are the complete visual inspection scope.

Claude can implement F1/F2 within the existing ownership assignment, add the missing regressions and qualify the fixes against a new stable manifest. Continue the in-flight bar integration with those checks in mind. Resolve the recorded engineering interpretations and remaining method/dependency gaps before claiming full A–F coverage or engineering acceptance. No ownership handback is implied by this review.
