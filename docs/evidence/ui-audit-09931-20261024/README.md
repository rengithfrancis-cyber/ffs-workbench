# Evidence for the 0.99.31 UI and applicability review

Start with the [consolidated review](../../CODEX_UI_APPLICABILITY_REVIEW_09931.md), [Claude action plan](../../CLAUDE_UI_REMEDIATION_PLAN.md), [structured findings](findings.json) and [hash/execution index](index.json).

This is read-only review evidence against commit `e374af9154a0f992927b7959a21456dc32836af6`, application 0.99.31. Claude's in-flight 0.99.32 application edits were excluded. No production database or private user-template records were inspected. Browser fixtures created disposable local data. Three parallel reviewers covered applicability, controls/workflows and navigation/templates; the navigation reviewer subsequently corroborated the principal numerical findings independently of their original author.

## Reading the artifacts

| Files | Meaning |
|---|---|
| `applicability-review.md`, `applicability-findings.json`, `applicability-results.json` | Six findings, 3,712 guide declarations and four engine reproductions; includes source-page references and scope limits. |
| `controls-review.md`, `controls-ui-results.json`, `controls-numeric-results.json` | Eleven findings; actual extracted UI handlers, request serialization, backend refusals and numerical consequences. |
| `navigation-review.md`, `navigation-results.json`, `catalog-inventory.json` | Seven confirmed defects plus two navigation recommendations; nine source cases, 55 samples and template model inspection. |
| `independent-crosscheck.md`, `independent-crosscheck.json` | Full-engine confirmation of unit, plate-load, component and ring risks; explicit corrections to overbroad fixture interpretations. |
| `browser-runs.json` | Four successive audit runs. Text attachments are retained as base64; image/trace bodies are omitted from this summary. Failed harness assumptions remain recorded. |
| `browser-details/` | Decoded attachments and 18 screenshots from the latest successful reproduction of each of 15 distinct probes. Each folder includes original run provenance. “Passed” means the anomaly was reproduced, not that the product was correct. |
| `finder-objective-query-results.json` | Direct finder results distinguishing unsupported objective advertising from ordinary-word/exact-ID search collision. |
| `findings.json` | Stable UI-001–026 IDs, severity, reviewer mapping, evidence method and proposed implementation package. All remain unclosed against the in-flight live revision. |

The consolidated report supersedes preliminary wording where it is more precise. In particular: hole→Example 9.5 is blocked before calculation; the invalid outside-template action is offered after copying a source reproduction into a draft; the combined material-reference fixture can be rejected even though isolated affected material cases complete; and the alternate-neutral-value probe is not a normal production default.

## What ran

The final completed probe set is the **union of four targeted runs**, not one clean full-suite execution:

| Run | Reproductions passed | Initial harness failures | Resolution |
|---|---:|---:|---|
| `browser-evidence-initial` | 7 | 2 | Hole example was blocked before the expected calculation request; outside source example first needed copying into a draft. |
| `browser-evidence-second` | 11 | 1 | Component controls were on Material & stress, not Assessment. |
| `browser-targeted-initial` | 3 | 1 | Searching `ring` exposed a second finder defect; the route ID isolated objective availability. |
| `browser-finder-final` | 1 | 0 | Confirmed both the offered unsupported objective and ordinary-word search collision. |

All 15 unique final probes completed across these runs. The generic-property-preset probe intentionally expects its specific uncaught page error; other completed probes require no unexpected page errors or HTTP 5xx responses. Correct backend 422 refusals are expected in certain negative cases.

Three existing targeted browser regression tests also passed: `tests/browser/input-relevance.spec.cjs` and `tests/browser/pe-comments-09931.spec.cjs`, using the frozen snapshot. Initial attempts failed because the repository virtual environment lacked uvicorn, then because the sandbox blocked localhost. The completed run used approved execution and `/usr/local/bin/python3`, whose installed dependencies matched the fixture's required FastAPI/uvicorn/Pydantic versions. Environment/harness failures are not counted as additional product defects.

No complete application regression suite, exhaustive numerical qualification, production permission audit, Safari/Firefox execution or new print/PDF layout review was performed. The two Home screenshots cover desktop and 390px width; they are not a comprehensive mobile usability certification. Required source pages were inspected as described in the applicability review.

## Reproduction layout and preservation

Original audit workspace:

```text
.work/ui-audit-20261024-u02oevvp/
  baseline.tar
  baseline.json
  snapshot/                 # git archive of the frozen commit
  applicability/
  controls-workflows/
  templates-navigation/
  browser-probes/audit.spec.cjs
  browser.config.cjs
  browser-evidence-initial/
  browser-evidence-second/
  browser-targeted-initial/
  browser-finder-final/
  browser-smoke-authorized/
  visuals/
```

The script copies here preserve original harness conventions, including relative `../snapshot` imports, peer-output filenames, and one absolute snapshot path. **They are evidence copies, not a ready-to-run package in this directory.** Run from a fresh replica of the original layout or adapt copies in a new audit directory. Never overwrite the recorded outputs. The frozen Git revision and indexed archive hash identify the implementation under review.

| Evidence copy | Original relative to audit workspace |
|---|---|
| `applicability-probe.py` | `applicability/probe.py` |
| `controls-probe.mjs` | `controls-workflows/probe.mjs` |
| `controls-numeric-probe.py` | `controls-workflows/probe.py` |
| `controls-ui-results.json` / `controls-numeric-results.json` | `controls-workflows/probe.json` / `controls-workflows/numeric.json` |
| `navigation-probe.cjs` | `templates-navigation/probe.cjs` |
| `catalog-probe.py` | `templates-navigation/inventory.py` |
| `independent-crosscheck.py` | `templates-navigation/crosscheck.py` |
| `browser-probes.spec.cjs` | `browser-probes/audit.spec.cjs` |
| `browser-config-final.cjs` | `browser.config.cjs` |

The final browser config intentionally selects only the finder probe; earlier runs exercised the other tests. To run all final probes later, use a **new** config with the full selection and fresh output/report paths. The spec contains defect-reproduction assertions, so fixed behavior should fail those old expectations; use separate implementation regression tests for the corrected contract.

Python numerical probes import model/engine modules without importing `backend.app`. Browser probes reuse the frozen repository fixture, which establishes disposable database/server paths. Preserve that isolation. The copied Python/JavaScript sources were syntax-checked during packaging; syntax checks do not add new behavioral verification.
