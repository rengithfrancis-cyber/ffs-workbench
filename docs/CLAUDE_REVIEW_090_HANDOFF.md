# Independent review request — 0.9.0 outside report reproductions

**Completed:** [Claude's review](CLAUDE_REVIEW_090.md) records 42/42 browser passes and no confirmed numerical, integration or scope-limit defects. Codex verified and archived the run in [the evidence index](evidence/browser-090-20261015.json). The original request below is retained as historical scope; its pending-run statements refer to the initial handoff. [The resolution](OUTSIDE_SURFACE_INCREMENT.md#review-findings-resolved) records the three implemented presentation suggestions, the Lmsd clarification and the subsequent **3/3 focused browser run**. Print and 390px checks passed; only the outside diagram at 1440px remains for visual inspection during the next normal full run. [Focused evidence](evidence/browser-090-focused-20261015.json) is archived separately from the original 42/42 run. Claude remains the independent reviewer; Codex owns changes.

Codex completed implementation; Claude independently reviews under [AGENTS.md](../AGENTS.md). Do not edit implementation, tests, fixtures, dependencies or shared engineering records. Record findings and verification evidence in `docs/CLAUDE_REVIEW_090.md`; Codex handles corrections. Review is advisory and does not confer engineering acceptance.

## Scope and stable evidence

Review [OUTSIDE_SURFACE_INCREMENT.md](OUTSIDE_SURFACE_INCREMENT.md) and [evidence/outside-090.json](evidence/outside-090.json). The evidence manifest identifies source hashes and final source snapshots under `.work/verification/outside-090/`. Application 0.9.0 / engine 0.6.0 / applicability register 0.2.0; storage schema and study contracts are unchanged. Codex's local checks: 162 Python tests, 33 JS tests, syntax checks and 42 browser scenarios collected. **No 0.9.0 live browser run is claimed.** The earlier 0.8.0 official 32/32 report remains in the standard output folders and its archive.

Changed implementation: `backend/ffs/{outside_examples,examples,models,coefficients,properties,applicability,engine,fad,__init__}.py`, `backend/{app,reports}.py`, `web/{app.js,property-options.mjs,index.html}` and version metadata. Changed/new tests and contract fixtures are in the manifest. Existing Claude review notes are untouched.

## Review priorities

1. Independently read the PDF's outside cases, especially coefficient rows on physical pages 30, 52, 76 and 95; primary/residual SIF substitutions on 33, 55, 78 and 97; interaction on 34, 56, 79 and 98. Verify dimensions, length-to-half-length conversion, property presets, 9,500 psi nozzle residual stress, 37,500 psi nozzle yield and all eight ξ values. Compare intermediate targets independently of the runtime example dictionaries.
2. Assess the **bounded reproduction** contract. The report's polynomial substitutions are reproduced unchanged, with zero crack-face pressure; physical coordinate origin remains explicitly unverified. Geometry and primary polynomial changes are blocked even with manual rows. Outside profile providers permit only uniform residual/no secondary. Neither source declaration nor review text closes the outside-coordinate or governing-source gates. Look for any API, study, draft or report route that bypasses or misstates these limits.
3. Check manual surface binding: absent surface defaults to inside for old requests; inside Table 9B.12 and outside Table 9B.13 rows cannot be reused across surfaces merely because ratios match. Manual rows at the original outside geometry and correctly bound manual ξ remain usable.
4. Verify pressure semantics. Outside pressure is labelled context-only; editing it leaves SIF/Lr unchanged. Published ξ eligibility conservatively requires original pressure and both constraints. Manual ξ remains bound to actual Lr/X. Inside pressure behavior must be unchanged.
5. Review source precision without fitting results: all four supplied-Kmat Kr pairs match the printed four decimals. CD1-2 edge Φ and CD2-2 base Φ use the recorded ξ precision interval. AB1-2 KIR from displayed Tref is 28498.787662 versus printed 28498.91; the bound is derived from ±.005°F Tref and ±.005 psi√in output precision.
6. Inspect regenerated current fixtures against the retained engine 0.5.0 fixture. Existing numerical values remain unchanged; new loading metadata, pc trace, provider surface/table, register references/versions and fingerprints are expected. Old archives must remain raw and must not acquire new numerical values or engineering approvals on opening.

## Desktop execution and visual review

Use the normal desktop environment, preserving the previous standard reports before replacement. The agent-side browser/loopback restriction remains in force; do not work around it through another browser route. If the desktop run is available:

```bash
bash scripts/verify-browser.sh
```

Expected: **42 tests**, zero skipped/flaky/unexpected, empty unexpected-browser-error logs. Existing deliberate 422 and saved-study failure allowances remain unchanged. Collect JSON/HTML reports and screenshots; visually inspect all pages of both `calculation-report.pdf` and the new `outside-report.pdf`. Check that no report asserts an established outside coordinate origin or adds 500 psi to the outside crack face. Inspect the outside schematic and 390px layout, the nine-template navigation, all-eight coverage inventory, disabled unsupported profile options and fixed input fields. Check temperature units, table alignment and unbroken numbers/fingerprints.

Supplied-default Kr pairs: CD1-2 **.8336 / .3844**, CD2-2 **.8323 / .3515**, AB1-2 **.7854 / .2657**, AB2-2 **.8073 / .2732**. Property-method tests intentionally use calculated Kmat and may differ slightly. Inside CD2-1 continues to display **.8394 / .3713**.

Return severity, file/line, observed/expected behavior and reproduction evidence for each finding. Separate confirmed defects, suggestions and engineering questions. Record run start/version/counts and whether source files matched the manifest. If nothing actionable is found, say so explicitly. Browser success cannot resolve the physical-coordinate question, source table/domain availability, proximity to discontinuities, engineering acceptance or full Part 9 applicability.
