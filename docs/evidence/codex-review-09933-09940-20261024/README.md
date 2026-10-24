# Independent review evidence: 0.99.33–0.99.40

Main handoff: [CODEX_REVIEW_09933_09940.md](../../CODEX_REVIEW_09933_09940.md).

Frozen application revision: `d65bd9e` (full hash and original archive location in `baseline.json`). Review request: documentation-only `ed798b2`. Implementation owner: Claude; independent reviewer: Codex and three review agents. No implementation changes or production data access.

## Evidence map

| Artifact | Purpose |
| --- | --- |
| `findings.json`, `closure-ledger.json` | R-50–R-66 and dispositions for all 26 UI findings plus IA-01/02 |
| `index.json` | SHA-256 hashes for delivered review artifacts, baseline code and source/render provenance |
| `engineering-recheck.log`, `carried-findings-source-comparison.json` | Reproduction of all six previous R36 findings against 0.99.40 and unchanged relevant source |
| `controls/FINDINGS.md`, `probe.mjs`, `probe.py`, `probe.json`, `numeric.json`, `life.json` | Units, load cases, component applicability, and numerical consequences |
| `applicability/FINDINGS.md`, `findings.json`, `probe.py/json`, `api_probe.py`, `api-probe.json` | Capability sweep, actual route runs, contradictory extent and residual profile HTTP evidence |
| `transitions/closure.md`, `probe.cjs`, `probe.py`, `probe-node.json`, `probe-python.json` | Template, sample, FAD default and control transitions |
| `transitions/reference-fad-all.json` | Nine reference-example numerical comparisons; rounding-scale differences, no status flips |
| `browser-runs.json`, `browser-details/` | Browser outcomes and decoded request/result/screenshot/error attachments |
| `browser-author.log` | 18 released browser regression tests independently passed |
| `browser-independent.log`, `browser-extra.log` | Ten independent defect reproductions and one visual check; the first temperature probe had a wrong review selector, corrected in the targeted rerun |
| `browser-focused.log` | Initial sandbox attempt could not bind temporary localhost servers; it does not describe product regressions |
| `python-full.log`, `pdf-recheck.log` | 1,116-test run and successful rerun of its three sandbox-blocked PDF tests |
| `javascript.log`, `contracts.log` | Independent 66-test JavaScript run and real API contract check |
| `release-evidence-verification.json` | Author raw-log/source-hash audit for 0.99.37–0.99.40; full PostgreSQL/browser suites were not rerun |

The browser counterexample tests deliberately assert the **defective observed behavior**. Their passes confirm a reproduction, not acceptance of a fix. The visual test captured Home, Learn, Reference and Tools at desktop/mobile sizes; all eight images were inspected. Reviewer-generated code remains outside the implementation tree.

## Rerun safely

The original audit workspace remains at `/Users/Jackie/Documents/ASME software/.work/review-09940-p9loztjm`, with a sibling `snapshot/` beside `controls/`, `applicability/` and `transitions/`. The copied harnesses preserve that layout and some original audit paths. Run from a fresh disposable copy of the audit workspace if new outputs are needed; do not overwrite these historical records. No harness should point to `data/workbench.sqlite`.

For the earlier six engineering findings, the portable reproducer needs only the existing frozen source and explicit fixtures:

```bash
FFS_REVIEW_SNAPSHOT='/Users/Jackie/Documents/ASME software/.work/review-09940-p9loztjm/snapshot' /usr/local/bin/python3 -B docs/evidence/codex-review-09933-09936-20261024/reproduce_findings.py
```

The original targeted browser configs record test discovery, viewport, timeouts and output paths. `browser-author.config.cjs` selects the five released UI test files. `browser-independent.config.cjs` selects reviewer probes and the visual capture. `browser-extra.config.cjs` selects only the malformed-load and corrected capped-temperature tests. They use the frozen suite's isolated server fixture, which assigns a fresh database before importing the application. Localhost binding/browser processes require the relevant execution permission in this environment.

Raw Playwright result files and their hashes are recorded in `browser-runs.json`; this package extracts supported attachments into readable files instead of repeating inline base64 data. Original failed-run traces remain in the audit workspace. Source PDF page renders remain there too; source PDFs and databases are not copied into this package.

## Verification distinctions

Independent: full SQLite-oriented Python discovery plus three targeted PDF reruns, 66 JS tests, API contract check, 18 released browser cases, ten new browser counterexamples, visual inspection, numerical/model/HTTP probes, and source checks recorded in the report. Initial environment/harness failures remain documented.

Author evidence audited: all eight release manifests across this and the earlier review; application/test hashes checked against commits; raw test totals and PostgreSQL log hashes checked. Auditing these logs is not independent execution of the full PostgreSQL or browser suites.

Neither role grants engineering acceptance. Formula adoption, literal Level 2 policy, source-publication limitations, broader numerical domains and PE confirmation remain separately tracked.
