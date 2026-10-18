# Demethanizer inside-surface increment — application 0.8.0 / engine 0.5.0

**Historical 0.8.0 record.** The subsequent [0.9.0 increment](OUTSIDE_SURFACE_INCREMENT.md) adds four bounded outside report reproductions; its source-coordinate limits and browser status are separate.


CD2-1 and AB2-1 now use the existing KCSCLE2/RCSCLE2 numerical workflow. Four of the eight Demethanizer cases are available, alongside Example 9.5. The reference library lists every case and distinguishes available numerical reproductions from the four pending outside-surface cases. This is a source-case expansion, not a new geometry family or a completed Part 9 assessment.

Codex implements and integrates this increment; Claude independently reviews completed work under [AGENTS.md](../AGENTS.md). The previous 0.7.0 browser baseline remains closed and archived. The official 0.8.0 desktop run passed 32/32 and the browser check is closed for that tested implementation; the small post-review sidebar cleanup is recorded below.

## Source review and inputs

Source: `Demethanizer_Model-low-bound-indexing-method.pdf`, 101 physical pages, SHA-256 `c68a71e5ef2e0762bdaa971a305f1292480ec2e004cb6d3dc10405569e04189c`. Physical PDF page numbers are printed report page + 1. Text was checked against rendered pages 38, 40–46 and 83–89, including both coefficient rows and both crack-front branches. Renders remain in `.work/page-<number>.png`.

| Input / source | CD2-1 | AB2-1 |
|---|---|---|
| Input / property PDF pages | 38 / 40 | 83 / 84 |
| Reference stress / coefficient PDF pages | 41 / 41 | 85 / 86 |
| Influence-factor / SIF PDF pages | 42–43 / 44 | 86–87 / 88 |
| Interaction / final FAD PDF pages | 45 / 46 | 88–89 / 89 |
| Inside radius / assessment thickness, in | 120.0625 / 2.6175 | 4.0625 / 2.2188 |
| Depth / half-length, in | 0.0700 / 0.3981 | 0.0700 / 0.3500 |
| Assessment temperature, °F | −150 | −200 |
| Crack-face pressure, psi | 500 | 500 |
| Primary polynomial coefficients, psi | 35341, −18737, 22045, −42543, 26841 | 42821, −64049, 53568, −26982, 4285 |
| Uniform residual / secondary stress, psi | 10000 / 0 | 0 / 0 |
| Yield strength, psi | 40000 | 37500 |
| Supplied Kmat, psi√in | 28510.57 | 27626.95 |
| Optional KIR preset Tref, °F | −13.3 | −12.82 |
| Printed ξ, base / edge | 1.1905 / 1.1906 | No lookup needed: KSR = 0 |

The input geometry already reflects the report's corrosion treatment; the application does not apply FCA a second time. Stress coefficients multiply powers of dimensionless x/t, starting at the inside surface. Crack-face pressure is added only to the primary SIF. The imported primary polynomial is fixed when pressure changes. Both crack-front constraints are plane stress in the source cases.

The seven-term A0 and A1 rows are transcribed in `backend/ffs/examples.py`. They apply only to each original geometry. Changed geometry requires manually supplied and bound coefficients. CD2-1's published ξ values require unchanged loading, yield strength, coefficients and crack-tip conditions; other Lr/X pairs require manual input. These records do not substitute for TB9.12 or a general Table 9.3 implementation.

## Benchmarks and source precision

`tests/test_demethanizer.py` compares independently transcribed source targets against membrane/bending/reference stress, Q, Ms, all five Gi at both positions, primary/residual/secondary SIF, effective dimensions, Φ0, KJ, X, ξ, Φ, Kr and the FAD ordinate. Expected results are not read from the runtime example record or calculated to generate the tests.

| Result | CD2-1 source | CD2-1 calculated | AB2-1 source | AB2-1 calculated |
|---|---:|---:|---:|---:|
| Reference stress, psi | 30429 | 30428.619571 | 28781 | 28781.167690 |
| Lr | 0.7607 | 0.760715489 | 0.7675 | 0.767497805 |
| Primary K, base, psi√in | 17846.47 | 17846.473287 | 20728 | 20728.014367 |
| Primary K, edge, psi√in | 7943.35 | 7943.346796 | 10216.69 | 10216.688895 |
| Kr, base | 0.8394 | 0.839363595 | 0.7503 | 0.750282401 |
| Kr, edge | 0.3714 | 0.371349592 | 0.3698 | 0.369808788 |

The tests normally allow half of the last printed digit: 0.5 psi for the integer stress targets; 0.00005 for four-decimal dimensionless quantities; 0.005 psi√in for two-decimal SIF/KJ values; and 0.05 psi√in for CD2-1's one-decimal residual SIF. AB2-1's base K uses the existing nozzle-case 0.03 psi√in precision allowance, which is stricter than its integer printed target.

Specific source issues are retained rather than fitted away:

- **CD2-1 edge interaction:** the printed ξ = 1.1906 produces Φ = 1.191332455 and Kr = 0.371349592. The report prints Φ = 1.1914 and Kr = 0.3714. The UI correctly displays the calculated Kr as **0.3713**. Treating the published four-decimal ξ as a rounded value gives a Φ uncertainty of Φ0 × 0.00005 and a Kr uncertainty of Φ0 × 0.00005 × KSR/Kmat. Adding each output's own half-digit gives a Kr comparison tolerance of approximately 0.000053895. Both printed output intervals are consistent with a ξ near the upper part of its printed interval. This is a rounding explanation, not proof of the source software's internal precision. No hidden ξ is inferred or used by the engine; independent engineering review remains open.
- **AB2-1 thickness:** the displayed 2.2188 in is retained, as for AB1-1. Its coefficient-table t/Ri = 0.54615 corresponds to a more precise thickness near 2.21875 in; the runtime ratio from the displayed thickness is 0.546166154. No general table interpolation is claimed, and example bindings use the actual input geometry.
- **AB2-1 yield strength:** use 37,500 psi from Step 7, not the rounded 38 ksi property heading.
- **AB2-1 toughness:** the printed Tref = −12.82°F gives 27,626.8887 psi√in from Eq. 9F.47, about 0.0613 below the supplied 27,626.95. The property preset uses the printed Tref; the default keeps the supplied Kmat. The existing documented nozzle tolerance of 0.1 psi√in applies to this property check.

The report's zero distance to a major structural discontinuity for CD2-1 still requires an applicability decision. Numerical agreement cannot close that question, the governing-source requirement, material eligibility or the report's Part 3 assertions.

## Integration and versioning

- Application, npm metadata and UI are 0.8.0; engine 0.5.0 identifies the new example coefficients and interaction data. Engineering equations are unchanged. Study preview 0.1.0, saved-study record 1.0.0 and SQLite schema 3 are unchanged.
- Both cases are selectable templates and work with US/SI conversion, material presets, manual coefficients/ξ, project runs, reports and immutable saved studies. Tests reopen records without calculation calls.
- The catalogue adds `demethanizer_cases`, an eight-entry source inventory. Pending cases are not selectable and their IDs are rejected by the calculation API. Declaring an outside surface on a supported case remains blocked by the existing applicability checks.
- Current API fixtures were regenerated using an isolated database. The previous saved-study response is retained unchanged as `docs/fixtures/engine-040-saved-study-response.json` and tested as an archive under the new engine. In the pre-existing study response, differences are limited to engine version, scope/input fingerprints and study hash; numerical values are unchanged.
- New previews have new engine-bound hashes. A preview made before the upgrade must be refreshed before a new save. Existing saved records retain their original results, versions and fingerprints.

## Verification and next work

Executed: **147 Python tests pass**, **33 JavaScript tests pass**, changed JavaScript syntax checks pass, and **32 Playwright tests collect**. Python checks used temporary databases with `FFS_DB_PATH` set before importing the app. No engineering database was used. Source extraction/rendering and in-process API checks do not launch a server or browser.

Source snapshots, calculation records and verification counts are indexed in [evidence/demethanizer-080-20261015.json](evidence/demethanizer-080-20261015.json).

The official 0.8.0 Chromium run started **2026-10-15T07:36:23.200Z**, took **50.936 seconds**, and passed **32/32** with zero skipped/flaky/unexpected results, no global/per-test errors and 32 empty browser-error logs. **The 0.8.0 browser check is closed for the tested implementation.** The report and attachments are archived in [evidence/browser-080-20261015.json](evidence/browser-080-20261015.json). All files in the pre-run implementation manifest matched at artifact review before the fixes below. Hashes were checked at review time, not independently at execution time. Earlier 0.7.0 evidence is retained.

[Claude’s independent review](CLAUDE_REVIEW_080.md) found no numerical or integration defects and independently checked the source inputs, all 28 new coefficient values, intermediate targets, rounding intervals and API restrictions. Claude also reran 147 Python and 33 JavaScript tests and reviewed all ten printed-report pages. Codex checked the saved browser counts/logs and inspected the CD2-1, AB2-1 and coverage screenshots. Engineering acceptance and full Part 9 applicability remain open.

### Review findings resolved

- **R1, documentation:** removed the incorrect sign-discrepancy bullet after rechecking PDF page 43. Its G2-edge substitution and general Eq. 9B.278 both use plus. The calculation already used plus and is unchanged.
- **R2, conservative published lookup:** retained the existing pairwise eligibility check. Changing either base or edge crack-tip condition makes both nonzero-KSR published lookups unavailable; manual ξ can be supplied and bound per position. This is now explicit in [MANUAL_COEFFICIENTS.md](MANUAL_COEFFICIENTS.md). It does not imply that the other point’s X changed. Zero KSR continues to require no lookup.
- **R3, sidebar wrapping:** replaced the forced `<br>` with a space so the pending-case note wraps naturally. This single text/markup change postdates the successful run. JavaScript syntax passed; its final wrapping has not been rerun in a browser and can be spot-checked during the next normal desktop run. No engine, dataset, API, storage, test or dependency change was made in this review follow-up.

The existing Python/JavaScript regression evidence remains applicable to the unchanged logic. The exact pre-fix sources and post-review change are recorded in the browser evidence manifest. Claude’s original review note is preserved unchanged.

Next engineering work is the four outside-surface cases: establish the polynomial origin/transformation, matching coefficient and reference-stress branch, crack-face pressure convention, and independent intermediate benchmarks before enabling them. Then expand depth studies with a valid coefficient and interaction record at every geometry. Governing 2021 source acquisition and engineering applicability review remain open across all cases.
