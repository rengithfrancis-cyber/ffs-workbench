# Supplied 2021 source — application 0.13.0 / engine 0.7.0

The owner supplied `API 579-ASME-FFS-1_2021.pdf` on 15 October 2026. It contains 1,478 pages and identifies itself as API 579-1/ASME FFS-1, December 2021. Its SHA-256 is `1935bc585d0e1987a73e60b54d98e26b9c1a53c28dd43de99ff5ce16f8545a66` (37,755,195 bytes).

**Publication status is unverified.** Rendered pages carry “FOR ASME COMMITTEE USE ONLY”; the owner confirmed that the publication status is unknown. File identity and acquisition are now recorded, but this is not evidence that the copy is the issued text with all corrections. The source-review gate remains open and cannot be closed by a client attestation. Source PDFs stay local and are excluded from the web app and container.

## Source map

All ranges below are physical PDF pages, counted from one.

| Area | PDF pages | Present implementation / next use |
|---|---|---|
| Part 9 | 455–520 | Eligibility and procedure reconciliation; Table 9.3 now connected |
| Annex 9A | 521–524 | Technical basis/reference inventory; independent validation still required |
| Annex 9B | 525–772 | Selected cylinder SIF equations; coefficient tables ready for extraction/review |
| Annex 9C | 773–818 | Matching reference-stress branch and collapse-factor review |
| Annex 9D | 819–858 | Review existing weld branch and inventory remaining profile families |
| Annex 9E | 859–870 | Separate crack-opening-area implementation still pending |
| Annex 9F | 871–936 | Indexed toughness equations and upper-shelf truncation checked; broader material methods pending |
| Table 9.3 | 487, printed 9-33 | 31 rows × 19 columns: 588 printed numbers and one blank cell |
| Table 9B.12 | 599–615, printed 9B-75–9B-91 | Inside-surface coefficients; not yet an automatic provider |
| Table 9B.13 | 616–632, printed 9B-92–9B-108 | Outside-surface coefficients; not yet an automatic provider |

## Delivered behavior

### Explicit automatic interaction mode

In **Method & coefficients**, select **Automatic Table 9.3 · provisional source**. The request records `fad.interaction_mode = table_9_3`. Existing published-example and manual modes retain their meaning and defaults. Studies capture the selected mode in each case; existing cases can be changed through Open in editor → change mode → Replace with current inputs. No saved calculation is upgraded automatically.

The provider uses nonnegative finite Lr/X, exact nodes or bilinear interpolation between adjacent nodes. Bilinear interpolation is an explicit project implementation choice: page 487 does not itself specify an interpolation algorithm. Its independent review remains open. The labelled **Lr ≥ 2** row and **X ≥ 5** column are terminal bins, not permission for linear extrapolation. They do not increase the application's conservative FAD cut-off, which remains at most 1.

The visually blank cell at **Lr=0, X=0** remains null. Any lookup requiring that corner returns a missing-data explanation and requests reviewed manual ξ. No missing value is inferred. Nonmonotone printed values are preserved, including 1.051 at (0.02, 4.5) and 1.047 at (0.02, ≥5).

With zero combined secondary/residual driving force, the existing no-lookup path remains. In the new automatic mode, **K-primary=0** uses 9.4.3.2(j)(3): Φ=Φ0, with X unavailable and no table lookup. The recorded ξ=1 is the equivalent multiplier, explicitly labelled as a bypass. Legacy/manual zero-primary behavior remains incomplete. Negative-driving-force branches remain outside the implemented scope.

Each actual table lookup records dataset ID/version/SHA-256, source identity/page/publication status, exact requested and evaluated coordinates, terminal-bin use, corners and weights. That evidence contributes to the calculation fingerprint and survives preview, save, reopen, JSON export and printed reports. Inactive manual entries are labelled as unused in reports.

### Source geometry bounds

The coefficient provider now enforces **0 < a/t ≤ 0.8**, **0.03125 ≤ a/c ≤ 1**, **0 < t/Ri ≤ 3** for both example and manual rows. The source bounds appear in 9B.5.10.2(d) (PDF 550), inherited by KCSCLE2 through 9B.5.11.2(a) (PDF 551). The source permits a/c up to 2, but this implementation retains its narrower a/c≤1 branch. The long-flaw extension below 0.03125 and deeper-flaw recharacterization are not implemented. Boundary comparisons allow relative 1e-12 / absolute 1e-14 floating-point unit-conversion tolerance. Entering new coefficient rows does not bypass these limits or the fixed outside geometry/polynomial restrictions.

### Indexed toughness cap

PDF 882, printed 9F-12, 9F.4.2.1(e)(1) and 9F.4.2.2(d) establish truncation of indexed toughness. When no cap override is supplied, the engine now uses **100 ksi√in** for unknown chemistry. It evaluates in the existing US basis and converts that cap consistently to SI (approximately 109.884 MPa√m); the source's rounded SI equivalent is 110 MPa√m. This prevents the former uncapped temperature extrapolation. The result retains the raw curve, effective cap, basis, applied flag and resolved toughness.

Explicit cap overrides remain supported. A higher override requires qualifying chemistry or test-data evidence; the application records a warning and does not verify that basis. Supplied Kmat is unchanged. Existing source-case toughness values are below the default cap and remain unchanged. Earlier archives retain their recorded untruncated values; recalculating an editable copy uses engine 0.7.0 and may change high-temperature results.

## Findings still requiring reconciliation

| Source observation | Current disposition |
|---|---|
| 9.4.3.1 (PDF 469) references 9.2.2(e)(1), including thickness, size and discontinuity conditions on PDF 457 | Reconcile against issued text/corrections and the Demethanizer assessment basis before automating eligibility. Do not import a relaxed interpretation silently. |
| 9.2.2(a)–(d), PDF 457: original design basis, creep, dynamic effects and crack-growth conditions | Full automatic screening is not implemented; existing service/engineering evidence and source gate stay open. |
| Full pressure Eq. 9B.187, PDF 550, includes G1–G4 terms | Existing KCSCLE1 retains the worked-example G0-only approximation, now explicitly labelled in UI/results. A1/full-pressure integration is a separate next increment. |
| 9B.5.10.2 and Tables 9B.12/13 provide coefficients and dimensional domains | Bounds are enforced now; numerical table extraction/interpolation and independent checking remain next. The workbook is no longer a prerequisite. |
| 9B.2.2.3 polynomial and 9C.5.10/11 reference-stress forms, PDFs 527/790 | Located for detailed reconciliation; no outside FEA path definition is supplied by these equations. Outside restrictions stay fixed. |
| Indexed curve equations, PDF 881; truncation, PDF 882 | Default cap implemented. Tref selection, material eligibility, degradation, higher-cap qualification and broader 9F correlations remain open. |
| Table 9.3 has a blank origin and three-decimal values | Blank preserved; results are not fitted to rounded example ξ or Kr. Independent transcription/interpolation review pending. |

The source's Level 2 cross-reference is particularly relevant to nozzle thicknesses and reported discontinuity distances. These are **questions about applicability**, not a new acceptance or rejection decision issued by the workbench. All results remain `disposition: not_evaluated` and `assessment_complete: false`.

The [API corrections page](https://www.api.org/products-and-services/standards/addenda-and-errata) directs readers to the publication's Amendments & Errata section in its store. The search did not establish a complete current correction inventory for this supplied copy. Absence from the public listing is not evidence that no corrections exist.

## Verification and compatibility

The complete Table 9.3 page was rendered and visually inspected. Text-line extraction was compared cell-for-cell with a separate reconstruction from PDF text coordinates: all **588 numbers** agree and the blank origin is preserved. This is a transcription check, not independent engineering validation or publication authentication. Evidence, extraction scripts, page renders and the source snapshot are indexed in [the 0.13.0 manifest](evidence/governing-0130.json).

Tests cover all populated nodes, manually checked interpolation arithmetic, terminal bins, blanks, invalid data, dataset integrity, published lookup rounding, US/SI equivalence, changed-pressure completion, zero-primary behavior, geometry boundaries, default/override caps, saved provenance, reports and old archives. The initial desktop execution and subsequent fixes are recorded below.

Final local verification: **193 Python tests, 55 JavaScript tests, seven frontend/API contract checks and syntax checks pass; 60 browser scenarios collect.** A separate comparison executes the preceding frozen engine and current engine for all nine original templates: published-mode points, Lr, FAD and resolved numerical inputs are identical. Automatic table lookups are recorded separately and are not forced to the published rounded values. No live browser/server or new report visual inspection was performed by Codex.

Engine is **0.7.0**, applicability register **0.3.0**, application **0.13.0**, study report template **1.0.2**. Study/archive envelope versions and SQLite schema 3 are unchanged. Current contract fixtures were regenerated; the original engine-0.6.0 archive is preserved as a separate legacy fixture alongside 0.4.0/0.5.0. The normal engineering database and prior review/browser records are untouched.

## 0.12.0 review follow-up

The official 0.12.0 browser run passed 56/56 at 2026-10-15T16:49:17.546Z in 89.268 seconds. Codex verified all 91 source hashes and 56 empty browser-error logs and archived the standard outputs before edits. Claude found no data-integrity defect; the two chart findings are fixed in this build:

- F1: chart panes scroll horizontally to reveal the selected case without moving the page; the 390px test now asserts that the selected marker is fully visible.
- F2: tick steps use round intervals and a wider left margin separates y-axis titles and labels.
- S1: keyboard activation restores focus to the same case/series marker. The selector remains available; roving tabindex is deferred.

The existing scenario now captures the 1600px two-column layout. The 0.13.0 review below closes these prior chart findings and confirms the wide layout.

## 0.13.0 independent review and fixes

Claude independently checked the supplied source, all 588 table values, interpolation arithmetic, published-value rounding, units, geometry bounds, default/override caps, old archives and lookup provenance; no numerical, data or provenance defect was found. The review includes inspection of all six printed reports and closes the prior plot F1/F2/S1 and wide-layout checks. These are software/source-review findings, not engineering acceptance or approval of bilinear interpolation as the governing method. See [Claude's unchanged review note](CLAUDE_REVIEW_0130.md).

The official run started **2026-10-16T01:27:33.915Z** and finished **59/60**, with no skipped/flaky results, global errors or browser-error entries. Codex verified all 102 file hashes with the scope addendum and preserved the run in [the browser evidence](evidence/browser-0130-20261016.json).

- **F1, test defect:** the outside-depth assertion now checks `readonly`, matching the app and existing outside tests. It previously stopped the test before the 800 psi comparison and a/t = 0.81 rejection. Those browser paths still need the corrected rerun.
- **F2, catalogue wording:** 9D no longer lists ξ as residual-stress data. 9F now states the default 100 ksi√in unknown-chemistry cap and optional override.
- **N1, cosmetic follow-up:** narrow horizontal scrolling can move the y-axis labels out of view. Record this for a future chart presentation improvement; no numerical or marker-selection defect was reported.

After the two fixes, Codex ran **24 focused Python tests**, browser-spec syntax and collection of 60 scenarios, all passing. No numerical/provider, data, storage, contract, dependency or version change was made. [The post-fix manifest](evidence/governing-0130-review-fixes.json) identifies the tested build.

The subsequent official full run at **2026-10-16T01:40:32.679Z** passed **60/60** in **99.600 seconds**, with 60 empty browser-error logs, zero skipped/flaky/unexpected results, no global errors and no retries. Claude reran the unit suites (**193 Python / 55 JavaScript pass**) and confirmed F1/F2 in [review §7](CLAUDE_REVIEW_0130.md#7-follow-up-corrected-build-f1f2). The formerly unreached outside/domain assertions now pass; the new reference-library screenshot shows the corrected coverage descriptions. The other screenshots/PDFs were not re-inspected because their calculation/report/chart code did not change.

Codex verified all 102 source hashes, the source PDF and unchanged normal database, archived the full run, and made only documentation updates to record closure. [The final browser evidence](evidence/browser-0130-final-20261016.json) preserves the successful run and distinguishes its tested source from those documentation updates. **F1/F2 and the 0.13.0 browser check are closed.** N1 remains a cosmetic follow-up; source qualification, interpolation approval, applicability and engineering acceptance remain open. The earlier 59/60 record is retained unchanged.
