# Independent review — 0.99.59

Reviewed 1 November 2026 against c28a71b and request 106166e. **Hold 0.99.59 for repair: two reproduced P2 findings.** No AWS changes or implementation edits. Claude remains implementation owner.

## R-85 — P2: reload assurance ignores unsaved tool input

`web/app.js:87–93` checks only pending assessments and dirty saved drafts before saying “Nothing unsaved is open; reloading loses no work.” An independent browser probe opened the standalone Level 1 tool, entered 123 in its first numeric field, injected a differing health-response version and observed that assurance. Clicking Reload now discarded the input; reopening the tool did not restore 123. This is a confirmed false assurance and loss path, not merely absent test coverage.

Repair direction: inventory unsaved tool, study, comment/review/issuance and dialog states; preserve them or explicitly warn that they will be discarded. Do not promise universal preservation based only on `state.pending` and `state.dirty`. Also refresh the notice as editing state changes: currently `renderUpdateBanner` is called only on a newly differing version, and same-version replies return early. Its message and save button can therefore become stale after first detection. Tool loss was dynamically reproduced; other unsaved-state families require regression coverage rather than being claimed reproduced here.

## R-86 — P2: Save-and-reload discards edits made during its save

`web/app.js:93` awaits `saveDraft()` and then unconditionally reloads. `saveDraft` at line 1678 snapshots the outgoing request, then overwrites draft/basis state and clears dirty when its response arrives. The UI remains editable meanwhile.

Independent probe: create a draft, edit equipment tag to V-101, detect the update, hold the PUT after clicking Save the draft and reload, enter V-102 while it is pending, then release the request. The app reloads successfully but revision 2 contains V-101, not V-102. The late edit is lost. The probe asserts this defective outcome and passes, so its green result is reproduction evidence, not acceptance.

Repair direction: bind the save/reload operation to the draft and edit generation. If edits or navigation occur during the save, retain them and do not reload automatically; alternatively explicitly lock the relevant editing surface for the operation. Saving an older snapshot must not clear newer work. Cover same-record late edits and navigation to another record.

## Answers to the request

- Detection: study preview/save/list/open use direct fetch at app.js 4292, 4383, 4419 and 4451, bypassing version observation. A continuously foregrounded study session may miss a change until another wrapped request or visibility transition. Route these replies through a shared observer. Reports/downloads do not need to mutate their content to detect a version; a foreground check helps but is not continuous detection. This is static coverage analysis, not an additional reproduced finding.
- Reload promise: R-85 and R-86 must be fixed before claiming preservation.
- Cache: no-cache permits revalidation, not prohibition of storage. The static policy and three header/version tests passed. Per-load asset revalidation is a reasonable PE-evaluation tradeoff; its latency was not benchmarked. “Every reply” is bounded by the application middleware: upstream Cognito/load-balancer responses and outer trusted-host rejections are not necessarily covered.
- Pre-deploy check: use a disposable staging origin or local reverse proxy, load the old frontend, switch the backend/assets to a distinct new build while keeping that tab open, trigger foreground and wrapped/unwrapped requests, and exercise pending assessment, dirty draft, tool/study forms and pending writes. Verify ETag revalidation and the new frontend version after reload. Injected headers alone do not prove real asset/cache replacement. The supplied 0.99.56-to-0.99.59 limitation is correct.

## Verification and limits

Isolated archive, disposable databases: 15 selected browser tests passed (ten sample batches covering 55 samples, company-checklist workflow, three supplied stale-frontend cases and the tool-loss probe). Separate held-save loss probe passed its defective-outcome assertions. Three Python frontend-version/header tests passed. Full Python/PostgreSQL/258-browser suites and deployment kit contents were not independently rerun or certified. Existing live 0.99.56 remains unchanged.

The shared 0.99.58 walker was exercised by all samples and the company-checklist scenario here; these passes do not independently settle ambiguous Run-click retries or all cutoff fault sequences. Its dedicated closure review remains pending rather than being inferred from these ordinary runs.

Evidence: [codex-review-09959-20261101](evidence/codex-review-09959-20261101/). Exact counterexample sources, logs and browser results included with hashes. Artifacts are uncommitted. Engineering items H91, H92, H94 and H95 are unaffected.
