# FFS Workbench implementation plan

**Current product direction — 18 October 2026:** the owner expanded the objective to enterprise SaaS for engineering consultancies, with two Professional Engineers supporting validation. The [enterprise objectives](ENTERPRISE_SAAS_OBJECTIVES.md) now govern product priorities and pilot/release gates; the [0.96.0 review](CODEX_ENTERPRISE_REVIEW_0960.md) records current readiness. The full A–F completion criteria below remain in force. Older versions and ownership statements in this historical plan describe their original baseline; current implementation ownership is the active Claude transfer in AGENTS.md.

**Baseline:** 14 October 2026. **Selected assessment standard:** API 579-1 / ASME FFS-1:2021, confirmed by the owner. **Initial scope:** Part 9 and Annexes 9A–9F. **Development environment:** local desktop, browser interface, local calculation service. **Production destination:** cloud, with provider selection deferred until hosting requirements are known.

**Owner-reaffirmed completion target (15 October 2026):** the software must solve all assessment problems covered by Part 9 Annexes 9A–9F of the supplied `API 579-ASME-FFS-1_2021.pdf`, with the Part 9 procedures and referenced dependencies needed to use those annexes. This is the committed first product scope. Cylinder methods, the nine source templates and the current manual-data paths are milestones within it. Completing those milestones does not complete the product scope. “Initial scope” distinguishes this product from future expansion to other parts/codes; it does not limit A–F coverage to selected examples or methods.

**Standing delivery strategy:** Codex owns implementation, verification, documentation and integration end to end. Claude independently reviews completed changes and reports findings for Codex to address. This applies to future increments and supersedes historical split-work assignments; exceptions require the owner's explicit request. See [the project working agreement](../AGENTS.md).

**Current implementation: application 0.13.0 / engine 0.7.0.** The owner supplied the 1,478-page 2021-labelled standard. Its publication status is unknown; qualification remains open. Automatic Table 9.3, selected cylinder domain guards and the indexed unknown-chemistry toughness cap are implemented, with source/fingerprint/report provenance. Claude's review found no numerical/data/provenance defects and closed the prior chart findings. After the browser assertion and catalogue wording fixes, the official full rerun passed **60/60**; Python/JavaScript reruns passed **193/55**. The browser check is closed for this build. Cosmetic narrow-screen axis scrolling and engineering questions remain open. See [the source increment](GOVERNING_SOURCE_INCREMENT.md) and [current browser record](BROWSER_VERIFICATION.md). Historical delivery entries below describe their state at the time; they are not the current release checklist.

The first delivery is an engineering workbench that can reproduce complete, traceable crack-like flaw assessments. Development proceeds from one verified assessment to the Demethanizer case suite, then to the declared Annex A–F solution inventory. Passing a small set of examples is a milestone, not evidence of complete Part 9 coverage.

## 1. Product scope and boundaries

The reference documents identify the initial standard as API 579-1 / ASME FFS-1. “The entire ASME code” is a longer-term portfolio objective: ASME publishes multiple code families, sections, divisions and editions. Model these separately rather than embedding one global ASME version in the application.

The initial product must support:

1. Projects containing equipment, components, flaws and multiple operating conditions.
2. An explicit standard/edition and assessment method on every calculation.
3. Geometry, inspection evidence, corrosion allowance, material and load inputs with units and sources.
4. Method selection based on geometry and applicability, with a clear explanation when a method is unavailable.
5. Base and edge calculations, reference stress, toughness, residual stress interaction, and FAD evaluation.
6. Reproducible calculations with intermediate values, coefficient interpolation details and clause references.
7. Parameter studies and an engineering report that identifies the governing condition and outstanding limitations.
8. Saved revisions, independent engineering review and a release process for validated procedures.

### Annex responsibilities

| Area | Responsibility in the software | Initial implementation order |
|---|---|---|
| Part 9 main procedure | Applicability, flaw characterization, assessment levels, interaction, FAD, acceptance, remaining-life workflow and reporting | Required alongside annex methods |
| 9A | Technical basis and validation; validation records linked to each procedure | Start immediately; grows with every method |
| 9B | Stress intensity solutions, coefficients, weight functions and stress-profile treatment | Longitudinal cylinder surface cracks first; both crack-front positions |
| 9C | Reference stress solutions and their domains | Matching solutions for every supported 9B geometry |
| 9D | Residual stress profiles by weld geometry, orientation, material and heat-treatment condition | Uniform user input first, followed by applicable weld profiles |
| 9E | Crack opening area for applicable through-wall cracks | Separate workflow; do not label surface-flaw SIF work as 9E coverage |
| 9F | Fracture-related material properties and property estimation methods | User-supplied properties first, then selected verified toughness methods |

The annex titles and scope were checked against the [official 2021 contents](https://www.asme.org/getmedia/5726e673-eb65-456e-913d-3d0dce0359ff/asme-ffs-1_2021_toc.pdf). The full PDF is now supplied and the source-identifier inventory is complete. Unnumbered-rule decomposition, publication qualification and implementation review remain ongoing.

### Definition of complete A–F coverage

Maintain a clause-to-capability matrix covering every procedure, equation family, table, figure-based method, applicability rule and required dependency in the declared scope. Record source location, geometry/flaw family, orientation, loading, material/temperature domain, assessment level, inputs/outputs, datasets, implementation status, validation evidence and open interpretations. Classify explanatory or technical-basis clauses explicitly so they are accounted for without inventing a separate calculation requirement. Report coverage against that full inventory, not against the count of examples reproduced.

The A–F product is complete only when:

1. Every in-scope computational procedure and supported physical domain in the source has an implemented, tested workflow. Geometry, flaw type, loading, material and assessment-level branches must be individually accounted for; current software restrictions remain backlog items where the source permits more.
2. Required tables and numerical methods are integrated with traceable data and source-supported interpolation/domain handling. Manual entry remains available for legitimate user-supplied engineering data, but is not a substitute for implementing standard-provided tables and methods.
3. The applicable Part 9 workflow connects characterization and interaction, method selection, stress intensity/reference stress, material and residual-stress treatment, assessment criteria, and remaining-life work where prescribed. Annex 9E crack-opening-area procedures have their own completed workflow.
4. Arbitrary valid user inputs within each method's documented domain can be assessed without depending on a source-example template. Cases outside a method's domain receive the correct explanation or an applicable alternative; the software never extends the standard by silently extrapolating.
5. Each method has source-traceable numerical, boundary, invalid-input and integration evidence, including unit consistency, saved-run reproducibility and reports. Published examples support that evidence; they are not the entire validation set.
6. The scope matrix has no unimplemented in-scope procedure or unresolved qualification needed for release. Source/errata reconciliation, independent engineering validation and complete assessment reporting are recorded separately from passing software tests.

No in-scope item may be dropped merely because it needs a new solver, additional data, specialist interpretation or substantial effort. Record its dependencies and delivery work instead. A deliberate reduction of this completion target requires an explicit owner decision. Level 3 procedures within A–F must be inventoried with their required numerical or external-analysis interfaces; importing results alone is not automatically full procedure coverage. Annexes outside A–F are not independently added to the release, but any mandatory cross-reference must be tracked and resolved for the affected in-scope workflow.

### Dependencies outside 9A–9F

Part 2 supplies the assessment framework. Annexes 2C/2D/2E and Part 3 may supply stress, material or brittle-fracture dependencies. Inventory each actual dependency before implementation. The Demethanizer report includes ASME VIII-2:2023 design calculations, which are separate from its API 579:2021 flaw assessments. Those design calculations are contextual inputs for this release, not an implicit commitment to implement VIII-2 now.

Level 1 and Level 2 workflows belong in the Part 9 roadmap. Level 3 must be decomposed by procedure: importing reviewed FEA results is a distinct feature from building a finite-element solver. PTB-14 Example 9.11 depends on Annex 9G and finite-element work; Example 9.12 uses Annex 9H constraint corrections. Keep those outside the A–F release unless the scope is explicitly extended. Example 9.8 crack growth and the applicable 9F data need a separate remaining-life increment.

## 2. Findings from the supplied files

| File | What it contributes | Implementation consequence |
|---|---|---|
| API_579-2_ASME_PTB-14_2023.pdf | Example problems aligned to the 2021 assessment standard; 12 Part 9 examples | Primary numerical benchmark corpus, with per-step targets and tolerances |
| Demethanizer_Model-low-bound-indexing-method.pdf | Eight flaws, polynomial stresses, inside/outside surfaces, toughness and depth studies | Project/component/flaw hierarchy and a realistic acceptance suite |
| FFSpro User’s Manual.pdf | Project setup, geometry, materials, primary/residual loads, FAD options, charts and reports | Recreate the workflow in an original web interface |
| Sample.pptx | Example 9.5 pressure calculation; both crack positions; Table 9B.12 interpolation; reference to an Excel workbook | First complete vertical slice and table-interpolation work package |

See [source review](SOURCE_REVIEW.md) for exact pages, values, edition differences and unresolved issues. File hashes are recorded in [source-manifest.json](source-manifest.json).

### Source inputs needed next

Update: the governing-labelled PDF and Tables 9.3/9B.12/9B.13 are now available locally. Acquisition is no longer the blocker; issued status/corrections, controlled extraction and procedure validation are. The workbook is optional. The source review identified specific eligibility, pressure-equation and toughness-cap questions; see [the current mapping](GOVERNING_SOURCE_INCREMENT.md).

- Governing API 579-1 / ASME FFS-1:2021 text for Part 9, Annexes 9A–9F and referenced dependencies, including applicable errata.
- Coefficient tables, interaction Table 9.3, material-method data and domain restrictions in a reviewable format.
- The Excel workbook with worksheet TB9.12 mentioned in slide 5. Its lower-bound indexing, interpolation order and boundary conventions must be compared against the standard.
- Demethanizer stress profiles in their original numerical form, coordinate direction, load provenance and material property evidence.
- Engineering explanation for assessments at structural-discontinuity distance zero and for the selected dynamic-initiation/crack-arrest toughness branch.

Continue building independent platform work while resolving these dependencies. Do not fill missing source data with invented values or silently promote example-specific constants into general methods.

## 3. User workflow and interface

Use the FFSpro manual’s task order and information hierarchy as the functional reference. Use original branding, controls and diagrams in the web implementation.

### Navigation

Left: project → equipment → component → flaw → assessment revision. Top: standard/edition, analysis name, unit system, calculation state, save/run/export. Main work area: inputs or results, with a geometry/stress visual and context-sensitive source guidance. Results: FAD, governing point and condition, calculation trace, sensitivity study and report.

### Assessment sequence

1. **Project and basis:** asset, design code/edition, assessment standard/edition, units, level, purpose and author.
2. **Applicability:** geometry, loading, temperature regime, damage mechanism, inspection quality and proximity to discontinuities. Failures produce an explicit unavailable or review-required state.
3. **Geometry and flaws:** nominal/measured/effective thickness, LOSS/FCA, inside/outside surface, flaw dimensions, orientation, uncertainty and interaction rules. Always distinguish `c` from `2c`.
4. **Materials:** temperature-dependent strength, modulus, toughness method and test provenance; distinguish base metal, weld and HAZ where required.
5. **Loads:** operating and startup/shutdown conditions, membrane/bending/polynomial distributions, primary/secondary/residual classification, coordinate origin and crack-face pressure.
6. **Method options:** supported solution pair, safety factors, collapse branch, plane stress/strain choice and FAD cut-off. Do not conceal method-changing defaults.
7. **Run and review:** validity checks, source references, intermediate values, separate base/edge points, governing condition and documented assessment conclusion.
8. **Studies and reporting:** reproducible scenarios, remaining-life work when supported, report revision, reviewer decision and export.

Inputs invalidate current results. Saved revisions remain immutable. The interface must distinguish “input error,” “outside method domain,” “missing data,” “calculated,” and “engineering review complete.” A partial result must never show an equipment acceptance indicator.

## 4. Architecture

Begin with a modular monolith: one deployable application with clear numerical, API and persistence boundaries. This avoids operational overhead while allowing calculation workers and individual services to be separated when measured demand justifies it.

```mermaid
flowchart LR
  UI[Browser workspace] --> API[Versioned application API]
  API --> Projects[Projects and assessment revisions]
  API --> Registry[Procedure registry]
  Registry --> Engine[Deterministic calculation engine]
  Engine --> Data[Versioned engineering datasets]
  Engine --> Trace[Calculation trace and verification evidence]
  API --> Reports[Reports and exports]
  Projects --> DB[(SQLite locally / PostgreSQL in production)]
  API -. future long studies .-> Queue[Job queue and Python workers]
  Reports -. production .-> Objects[(Private object storage)]
```

### Technical choices

| Layer | Initial choice | Evolution |
|---|---|---|
| Web UI | HTML/CSS and browser-native JavaScript modules; no frontend package installation required | Split state, forms and charts into modules as flows grow; adopt TypeScript/component tooling when dependencies can be installed and maintained |
| API | Python 3.11+, FastAPI, Pydantic schemas | Versioned `/api/v1` contracts before external clients; generated client types when frontend tooling is introduced |
| Numerical engine | Pure Python functions, isolated from HTTP and storage | Add NumPy/SciPy only where needed and verify numerical behavior independently |
| Development storage | SQLite snapshots | Repository abstraction and migration to PostgreSQL before multi-user production |
| Engineering data | Source-controlled metadata plus versioned datasets | Immutable data packages with hashes, extraction review and procedure compatibility metadata |
| Reports | JSON snapshots first | HTML/PDF engineering reports with versioned templates and archived inputs |
| Long calculations | Synchronous small calculations | Durable jobs, progress, cancellation and idempotency for sweeps and crack growth |
| Packaging | Same-origin frontend/API and container baseline | Managed container service, managed PostgreSQL and private object storage |

Python stays the source of truth for engineering results. Browser previews must not become a second, divergent calculation implementation.

### Domain model

Production entities: Organization, User, Project, Asset, Component, MaterialSpecification, PropertyEvidence, Flaw, Inspection, LoadCase, AssessmentRevision, ProcedureVersion, DatasetVersion, CalculationRun, Study, Report and ReviewDecision.

An assessment revision points to immutable input snapshots. A run records standard/edition, method IDs, solver version, dataset hashes, normalized inputs, original units, engineering assumptions, numerical tolerances, warnings and trace. Reports point to run IDs and reviewed revisions. Updating the solver never rewrites old results. Re-running on a new solver creates a comparison revision.

The current prototype stores this structure as a smaller request/result JSON snapshot in SQLite. Migration to the full relational model is planned, not claimed as complete.

### Extending to other codes

A procedure descriptor contains `standard_id`, `edition`, `part`, `annex`, `method_id`, input/output schema versions, domain constraints, dependencies, dataset IDs and validation status. Shared services own units, geometry, materials, loads, evidence and reporting. Code modules own rules and applicability. New editions coexist with old ones. No silent fallback to another edition or a similar geometry is permitted.

The next code family should be selected after the first product is validated. Other API 579 assessment parts can reuse much of this foundation. ASME VIII-1, VIII-2 and piping codes require separate procedure inventories and validation programs.

## 5. Numerical implementation and verification

### Units and conventions

The first source-reproduction kernel uses inches and psi internally because the three working sources are US customary examples. SI conversion occurs at the boundary and is tested for equivalent physics. Before broadening the engine, adopt a quantity layer with dimensions and an explicit canonical representation. Preserve original inputs and unit tags; distinguish psi√in, ksi√in and MPa√m. Temperature conversion is affine. Stress polynomials use dimensionless `x/t`; never reinterpret coefficients as powers of dimensional distance.

Define whether each radius/thickness is nominal, measured or adjusted. Apply corrosion allowances once. Document crack-side coordinates and transform outside-surface polynomial data explicitly. Define whether pressure already contributes to the imported stress field and whether crack-face pressure is added by the selected method.

### Table ingestion and interpolation

1. Identify each table, edition, geometry and valid parameter domain.
2. Extract data without losing precision, signs or merged-header meaning.
3. Independently compare extracted data with the source, recording reviewer, source page and hash.
4. Validate node uniqueness, completeness, sorted axes and valid cells. Do not assume every table is rectangular.
5. Verify the standard’s interpolation rule for each table. Only then connect a suitable implementation.
6. Report brackets, corner values, weights and resulting coefficients in the calculation trace.
7. Test exact nodes, all boundary planes, interior values, adjacent cells and rejection outside the domain. No silent extrapolation or clamping.
8. Compare the implementation with the supplied workbook once it is available; resolve disagreements against the governing procedure.

The initial trilinear utility uses synthetic analytic fixtures. Passing those tests verifies the generic interpolation mathematics, not API 579 table compliance.

### Validation hierarchy

- Equation-level tests: dimensional behavior, algebraic limits, sign conventions and physically meaningful monotonicity where applicable.
- Data tests: independent table-entry checks and source hashes.
- Procedure tests: intermediate quantities as well as final results, using the 2023 manual.
- Integration tests: both crack-front positions, input provenance, storage, repeatability and reports.
- Plant benchmarks: all eight Demethanizer flaws and the depth sensitivity curves, after applicability issues are resolved.
- Independent engineering review: approve scope and evidence for each released method.

Select tolerances before implementation from source precision and numerical conditioning. Do not loosen tolerances merely to make a test pass. The current Example 9.5 SIF tolerance is 0.000001 ksi√in; CD1-1 uses 0.00001 ksi√in; AB1-1 uses 0.00003 ksi√in because the report rounds its assessment thickness. Load ratios are compared within 0.00005 of four-decimal published values. Production tolerances may differ by method and must have a recorded basis.

Before full assessment release, add fail-side cases, equality at the FAD boundary/cut-off, stress/strain branch differences, compressive loading treatment, missing-property rejection, interaction cases and sensitivity crossings. Software test success alone does not establish engineering applicability.

## 6. Work packages and completion gates

| ID | Work package | Depends on | Completion evidence |
|---|---|---|---|
| FND-01 | Reference inventory, edition baseline and source hashes | Supplied files | Source map, document roles and edition conflicts recorded; started |
| FND-02 | Web/API/calculation separation and local startup | FND-01 | Reproducible desktop launch; representative UI flow; initial code exists |
| FND-03 | Unit handling and immutable run records | FND-02 | US/SI equivalence and restart persistence checks; initial version passes |
| DATA-01 | Governing clause and applicability register | Full 2021 standard | Every initial procedure lists clauses, domains, dependencies and expected inputs |
| DATA-02 | Reviewed coefficient/interaction datasets | DATA-01, source tables | Data review record and checksums; no unchecked cells in released domain |
| NUM-01 | Table interpolation | DATA-02 | Independent node/boundary/interior comparisons; trace shows interpolation choices |
| P9-01 | Flaw characterization and corrosion treatment | DATA-01 | Explicit a/c/2c conventions, interaction rules and adjustment examples |
| P9-02 | KCSCLE1/RCSCLE1 pressure solution | P9-01, NUM-01 | Example 9.5 base/edge and intermediate values across a declared geometry domain |
| P9-03 | KCSCLE2/RCSCLE2 polynomial solution | P9-01, NUM-01 | Inside/outside conventions, full Gi contributions and matching reference stress |
| P9-04 | 9D residual profiles | DATA-01/02 | Weld/PWHT/orientation selection with applicable profile validations |
| P9-05 | 9F toughness/property methods | DATA-01/02 | Tested selected methods, source evidence, temperatures and domain checks |
| P9-06 | Interaction, FAD and final disposition | P9-02/03/04/05 | Both crack-front branches, cut-off and interaction table verified; full Example 9.5 |
| DEM-01 | Eight Demethanizer flaws | P9-03/04/05/06 | Every intermediate target reproduced or discrepancy adjudicated |
| DEM-02 | Depth sensitivity studies | DEM-01 | Source range/sample points reproduced; invalid points explicitly reported |
| REP-01 | Engineering report and review workflow | P9-06 | Independent reviewer can reconstruct a calculation from the report and snapshot |
| P9-07 | Level 1 screening and other 9B/9C families | DATA-01/02, P9-06 | Per-solution coverage matrix and corresponding benchmarks |
| P9-08 | Annex 9E crack opening area | DATA-01/02 | Applicable cylinder/sphere cases, plasticity correction and units validated |
| P9-09 | Additional 9F methods and remaining life | DATA-01/02, P9-06 | Applicable property branches and crack-growth integration verified |
| PROD-01 | Multi-user platform and PostgreSQL | FND-03, domain model | Organization isolation, access controls, audit history and migration tests |
| PROD-02 | Cloud deployment and operations | PROD-01, REP-01 | Staging, restore test, monitoring, rollback and production acceptance |

### Release gates

**Milestone 0 — local foundation:** run the app on the desktop, review the interface with the owner, reproduce the selected intermediate quantities, save/reload a snapshot, and reject unsupported input. The application 0.5.0 desktop baseline passed all nine Chromium scenarios. Report readability improvements and subsequent feature changes require renewed visual/regression checks; see BROWSER_VERIFICATION.md.

**Milestone 1 — first complete assessment:** Example 9.5 passes the full workflow, including applicability, residual stress, toughness, interaction and final FAD decision. No manually seeded final Kr values are permitted in a computed result. A different supported geometry obtains coefficients from the reviewed table data.

**Milestone 2 — Demethanizer:** all eight flaws and depth studies are reproducible. The reviewer resolves thickness precision, outside-surface stress transformations, toughness selection and proximity to discontinuities. Reports retain the engineering basis for each decision.

**Milestone 3 — A–F scope:** publish a clause/method matrix listing every included solution and explicit exclusions. Complete the agreed inventory for 9B/9C families, 9D profiles, 9E and 9F. Do not label the release complete A–F if any required domain remains unimplemented.

**Milestone 4 — production:** the validated engine and report workflow operate in a secured cloud environment with tested recovery, reviewed access and a controlled release process. New methods remain unavailable until their own validation gate passes.

## 7. Desktop-to-cloud execution

### Local development

One API serves the frontend and calculation endpoints at `127.0.0.1:8787`. SQLite keeps projects, assessment drafts, append-only draft revisions and immutable saved calculation runs. Source publications and temporary extraction outputs remain local; the app serves only the `web` directory. Use the same numerical tests for local and container builds. Keep development/test databases separate from engineering records.

### Production staging

Package the API and frontend in a container; move database storage to managed PostgreSQL. Add a private object store for approved attachments and reports. Use organization-scoped identity, analyst/reviewer/admin permissions and review-state authorization. Add queued workers only when jobs exceed an interactive request’s budget. Run engineering calculations on the backend and pin engine/data versions per run.

AWS, Azure or another managed container provider can host this design. Select the provider after deciding region, organization login, data retention, expected simultaneous users and integration requirements. Do not create cloud accounts or spend on infrastructure during this local foundation stage.

### Production completion requirements

- HTTPS and explicitly configured hostnames; replace local-only host restrictions with the approved deployment hosts.
- Tenant isolation tests, least-privilege access and private storage; no source publications in public assets.
- Managed secrets, dependency/update process and application logging that avoids raw confidential attachments.
- Automated backups, a demonstrated restore, migration rollback and retention policy.
- Versioned release artifacts, engineering benchmark gates in CI and a method-disable mechanism for discovered calculation issues.
- Health checks, error/latency metrics, job status and traceable report generation.
- A deployment checklist with a staging test against the exact production engine and dataset versions.

## 8. Indicative sequencing and staffing

Assume one software engineer with regular access to an FFS engineer who can resolve method interpretation and independently review data and calculations. These are planning ranges, not commitments:

| Increment | Working estimate after required sources are available |
|---|---|
| Foundation hardening and interface review | 1–2 weeks |
| Clause inventory and initial table ingestion | 2–4 weeks |
| Complete Example 9.5 and selected Level 2 domain | 3–5 weeks |
| Demethanizer cases and depth studies | 3–5 weeks |
| Broader A–F procedure inventory | Estimate after DATA-01; potentially several additional months |
| Cloud platform and operations | 3–5 weeks, partly overlapping after domain and run contracts stabilize |

The critical path is source availability → reviewed table data → verified engineering methods → complete assessment → independent review. UI development and storage work can continue independently. Engineering review capacity and coefficient-table quality are more likely to constrain the schedule than web-framework selection.

## 9. Current delivery and next execution steps

Implemented through application v0.2: local application source; projects and assessment drafts with evidence notes; numbered revisions and conflict detection; immutable runs tied to draft revisions; printable calculation records; saved-run comparisons in normalized units; three partial example calculations; unit conversion; JSON export; source references; an analytic-tested interpolation utility; and numerical/API tests. The initial frontend uses original visuals and the manual’s workflow patterns. No full 9D/9E/9F solver, general table library, sensitivity solver, production authentication or complete FFS disposition is implemented.

Next execute DATA-01 and DATA-02 while testing the app in the desktop browser. Application 0.3.0 supports manual A0/A1 and ξ as an interim path and reproduces the Example 9.5 numerical FAD chain. Finish applicability and source-domain verification before expanding the general geometry catalogue. Then close all eight Demethanizer cases, with particular attention to polynomial coordinate conventions and applicability. This sequence produces measurable engineering capability at each milestone while preserving the architecture needed for wider code coverage.


### Workflow increment delivered — application 0.2.0

The numerical engine remains 0.1.0 because no calculation formula or coefficient dataset changed. The API and interface now support the project → draft revision → saved run → report/compare workflow. Draft updates require the expected revision; calculation runs recheck it inside the saving transaction so a concurrent edit cannot attach results to the wrong inputs. Reports render archived values without invoking the current engine.

Basis fields capture equipment identity, author, purpose, loading, material, inspection and applicability evidence. These are notes, not automated applicability screening or approved review records. Draft geometry can be stored outside the current coefficient sets, but calculation remains unavailable for that geometry.

Schema version 2 preserves legacy snapshot payloads and adds projects, drafts, revisions and run linkage. A PostgreSQL adapter, authenticated ownership, independent review, robust deployment migrations and production report archival remain later milestones. Search findings and acquisition routes are recorded in [SOURCE_ACQUISITION.md](SOURCE_ACQUISITION.md).


### Manual-provider increment delivered — application 0.3.0 / engine 0.2.0

The owner authorized manual coefficient entry while the workbook is unavailable. A coefficient-provider boundary now supplies published or manually entered A0/A1 vectors, with method identity, geometry-ratio binding, source and operator records. Geometry changes require a matching coefficient binding. A future reviewed table provider can replace data entry without changing the calculation consumer or rewriting archived runs.

The selected Level 2 numerical chain now includes effective flaw dimensions, Φ0, KJ, X, ξ, Φ, Kr and the Eq. 9.22 envelope/cut-off comparison. Table 9.3 is handled separately: original-case published lookups or manually entered values bound to Lr/X. The source ξ values were not inferred from target Kr. Reports and comparisons include the new inputs and results. The UI shows a current-input FAD and removes stale points on editing.

Automatic pressure reference-stress loading includes P/2 bending for new geometries; the original source simplification remains available under its stated small-bending condition. Manual input does not establish solution applicability. Overall FFS disposition remains unevaluated.

Outstanding engineering work includes the governing applicability clauses; other 9B/9C families and outside-surface stress coordinates; the K-primary ≤ 0 interaction branch with residual driving force; general 9D profiles, 9E crack opening area and 9F property methods; all eight complete Demethanizer cases; sensitivity studies with a valid coefficient set at every geometry; independent validation; and cloud production work. See [MANUAL_COEFFICIENTS.md](MANUAL_COEFFICIENTS.md) for the implemented workflow and replacement contract.


### Material/profile increment delivered — application 0.4.0 / engine 0.3.0

Selected material and stress providers now calculate KIC/KIR indexed toughness from supplied Tref, accept an optional supplied upper-shelf cap, reproduce the Example 9.5 weld attenuation calculation, and accept imported residual/secondary polynomials. Nonuniform profiles use the selected KCSCLE2 influence functions. Combined KSR now drives the interaction chain; primary reference stress remains independent of these profiles.

The Material & stress editor provides source-example presets, evidence fields, resolved-property traces and a stress plot. US/SI conversion includes every new dimensional input. Revisions, immutable runs, fingerprints, reports and comparisons preserve the new methods and effective values. Earlier runs retain their original supplied properties. The provider boundary can accept later reviewed datasets without replacing the assessment workflow.

The source precision discrepancy for AB1-1 toughness is documented rather than fitted away. Source equations, restrictions and the data contract are in [MATERIAL_STRESS_METHODS.md](MATERIAL_STRESS_METHODS.md). This increment does not establish general material or weld applicability, upper-shelf limits, or a full FFS disposition.

Next engineering increments: extend the case catalogue to the remaining Demethanizer flaws; implement a bounded sensitivity workflow requiring valid coefficients and interaction lookups at each trial geometry; expand reviewed 9B/9C and 9D methods; implement the agreed 9E inventory; then complete code applicability and independent validation gates. Governing-source acquisition continues alongside these increments. Cloud deployment follows the production controls described above.


### Applicability and browser-test increment — application 0.5.0 / engine 0.4.0

The initial applicability register now connects declared conditions, automatic input/provider checks, engineering evidence and numerical FAD completion. Explicit incompatible conditions or failed reviews block runs at the API, including standalone saves and draft execution. Evidence bindings include calculation inputs, declarations and engine/register versions; changed scope requires reconfirmation. Reports and immutable runs retain the register result. The register intentionally leaves the unreviewed governing-source requirement open.

Nine Chromium browser scenarios and a temporary-database/server harness cover the three examples, derived material/units, applicability review/staleness, manual coefficients/ξ, project/revision/report/export/comparison workflows, process restart and responsive layout. The owner successfully executed all nine on the desktop after the Node compatibility fix. The saved baseline evidence and report-layout findings are recorded in [BROWSER_VERIFICATION.md](BROWSER_VERIFICATION.md). See also [APPLICABILITY_REGISTER.md](APPLICABILITY_REGISTER.md).

Next engineering gate: acquire/register the full governing clauses and corrections, and have an FFS reviewer complete the source-to-rule mapping for the initial cylinder scope. Only then can the corresponding applicability/release gate be considered for closure. New branch coverage can proceed separately without declaring the whole code implemented.

### Shared scenario study increment

Application 0.6.0 integrates Codex's read-only study service and Claude's Studies interface. Cases have explicit snapshots, bounded batch size, independent failure reporting, manual-data recovery and deterministic export provenance. All 121 Python tests and 17 JavaScript tests pass. Claude's full 16-test Chromium run passed, including the revised report tables. Both affected scenarios passed again after the final integration changes, and the updated report-unit/numerical-table spot check is complete; see [INTEGRATION_REVIEW.md](INTEGRATION_REVIEW.md). The numerical engine and study contract versions are unchanged.

Application 0.7.0 development preview adds immutable saved studies, project linkage, retry protection, editable copies and archive export. Codex integrated Claude's earlier frontend contribution and fixed destination/timing/uncertain-save issues. Verification passes 137 Python and 32 JavaScript tests. The corrected official Chromium run passed all 27 scenarios, with no skipped/flaky/unexpected results and 27 empty browser-error logs. The 0.7.0 release browser check is closed; evidence is archived in [SAVED_STUDIES_INTEGRATION_REVIEW.md](SAVED_STUDIES_INTEGRATION_REVIEW.md). This browser verification does not establish independent code review, engineering acceptance or full Part 9 applicability. Codex owns implementation end to end and Claude independently reviews completed work under the standing agreement.

Unsaved working studies remain in browser memory and are discarded on reload. Immutable saved studies and project linkage are implemented in 0.7.0; the remaining Demethanizer cases and wider reviewed solution coverage follow. The shared implementation sequence is in [NEXT_INCREMENT.md](NEXT_INCREMENT.md).


### Demethanizer case increment — application 0.8.0 / engine 0.5.0

DEM-01 now includes numerical reproductions for CD1-1, CD2-1, AB1-1 and AB2-1. The two new cases use visually checked source coefficient rows and intermediate benchmarks in the existing inside-surface branch. The reference library lists all eight flaws and explicitly marks the four outside-surface cases pending. Source rounding differences are preserved and explained in [DEMETHANIZER_INCREMENT.md](DEMETHANIZER_INCREMENT.md).

Codex completed implementation and local verification: 147 Python tests, 33 JavaScript tests and 32 browser scenarios collected. The official desktop run passed 32/32 and [Claude's independent review](CLAUDE_REVIEW_080.md) found no numerical or integration defects. The browser check is closed for that tested implementation; the documentation and cosmetic follow-up is recorded in [the resolution](DEMETHANIZER_INCREMENT.md#review-findings-resolved). The post-run sidebar line-break removal is syntax-checked but has not been visually rerun; the 0.7.0 baseline remains archived. Engineering equations are unchanged, but engine 0.5.0 identifies the added coefficient/interaction records. Archived results remain immutable.

Next: establish outside-surface stress coordinates, coefficient/reference-stress branches and crack-face pressure convention, then add per-step benchmarks before enabling the remaining four flaws. Depth studies still require valid coefficients and interaction data at every trial geometry. Governing-source applicability, general table ingestion, engineering acceptance and the wider 9A–9F inventory remain separate open work; DEM-01 is not complete.


## Outside report increment — application 0.9.0 / engine 0.6.0

All eight Demethanizer original cases now have numerical reproductions. The four outside cases use separate Table 9B.13 rows, zero crack-face pressure and source-specific ξ; the nozzle outside cases include 9500 psi uniform residual stress. Their physical stress-coordinate origin remains unverified, so geometry and primary polynomial stay fixed even with manual coefficients, and arbitrary secondary/residual profiles are blocked. The new source gate cannot be closed by declarations or review notes. This bounded contract is documented in [OUTSIDE_SURFACE_INCREMENT.md](OUTSIDE_SURFACE_INCREMENT.md); it does not complete DEM-01 or general Part 9 applicability.

Application 0.9.0, engine 0.6.0 and applicability register 0.2.0 identify the new dataset, loading basis and source gate. Manual rows explicitly bind their surface; old unspecified rows default to inside. Study/archive contracts and SQLite schema 3 are unchanged. Current fixtures were regenerated in an isolated database, and 0.4.0/0.5.0 archives remain unchanged on reopening.

The reviewed build passed **162 Python tests, 33 JavaScript tests and 42/42 desktop browser scenarios**. Claude completed source/code review and all-page inspection of both printed reports without finding confirmed numerical, integration or scope-limit defects. Codex verified and archived the full run, with 42 empty browser-error logs; the browser check is closed for the tested implementation. After the presentation fixes, six report/archive checks and JavaScript syntax passed, followed by a **3/3 focused browser run** with clean error logs and verified print/390px layouts. Only the outside diagram at 1440px remains visually unchecked; inspect it during the next normal full run. The focused result is not a full post-fix 42-test run. Its [separate evidence index](evidence/browser-090-focused-20261015.json) preserves that distinction. See [the review resolution](OUTSIDE_SURFACE_INCREMENT.md#review-findings-resolved) and [browser evidence](evidence/browser-090-20261015.json). All original 72 source hashes and the PDF matched before follow-up edits. Earlier browser archives are preserved. Codex owns implementation and Claude reviews; Codex used isolated in-process checks without launching a browser/server or accessing the normal engineering database.

Next: resolve outside physical coordinate/bending conventions and governing solution domains, then support changed outside geometry/profiles and depth studies with valid coefficients/ξ at every point. General tables, engineering applicability, remaining 9A–9F methods and cloud production work remain open.


## Saved-study report increment — application 0.10.0

Saved studies now have a read-only printable report with archived provenance, summary, per-case inputs/results and manual-data evidence. Blocked and incomplete cases remain explicit. The report endpoint matches cases by ID, preserves original units and older engine archives, and never recalculates or writes records. Existing assessment-report HTML remains byte-for-byte identical across all nine current templates after shared rendering code was extracted. Outside study-help wording now correctly describes context-only pressure and fixed geometry; the engine restrictions were already enforced and are unchanged.

Engine 0.6.0, applicability register 0.2.0, study/archive contracts, SQLite schema 3 and existing fixtures are unchanged. **174 Python and 34 JavaScript tests pass**, syntax checks pass, and **45 browser scenarios collect**. Live 0.10.0 execution and new-report print review remain pending; earlier 0.9.0 browser records are preserved. The new outside scenario captures the still-unreviewed desktop diagram using the normal test route.

See [STUDY_REPORTS_INCREMENT.md](STUDY_REPORTS_INCREMENT.md), [the evidence manifest](evidence/study-reports-0100.json) and [Claude's review handoff](CLAUDE_REVIEW_0100_HANDOFF.md). This is a REP-01 reporting increment, not new engineering-method coverage. Outside FEA coordinates, reference-temperature basis, discontinuity applicability, governing tables/domains, DEM-01/02 completion and broader Annexes 9A–9F remain open. Codex implements end to end; Claude reviews completed work.

## Manual study data — application 0.11.0

The case-bound dialog applies manual coefficient rows and ξ directly to a working study, preserving provenance, geometry and full-precision interaction coordinates. Stale previews cannot apply data, and outside geometry restrictions remain enforced. The reviewed build passed 176 Python, 43 JavaScript and seven cross-language checks, plus 51/51 browser scenarios. After the F1 visibility fix, a focused 2/2 browser run confirmed errors and the dialog header at desktop/narrow widths and all 19 pages of the manual-data report. Those checks and the earlier report findings are closed; see [the resolution](STUDY_DATA_INCREMENT.md#review-finding-f1--dialog-error-visibility). The underlying engineering questions remain open.

## Study result plots — application 0.12.0

Current previews and saved studies display recorded Lr and base/edge Kr against case order, assessment pressure, temperature or crack depth. Plot controls are independent of calculation and persistence. Each case retains its ID, exact results, recorded boundaries and missing-data explanation; mixed-unit archives convert only the selected input coordinate for display. Coincident cases remain separately inspectable. There is no interpolation, limit search or inferred result between cases.

The increment passes 176 Python and 54 JavaScript tests, syntax checks and collection of 56 browser scenarios. Desktop rendering and independent review remain pending under [the handoff](CLAUDE_REVIEW_0120_HANDOFF.md). Engine, report template, API contracts, fixtures and database schema are unchanged; older archives use their original recorded values.

This supplies the graphical part of explicit scenario studies. It does not close DEM-02: source depth-grid benchmarks, valid coefficients/ξ at each trial geometry and engineering review are still required. Next engineering work remains the reviewed source/data inventory and wider method coverage, with outside FEA coordinates, reference-temperature basis and discontinuity applicability unresolved. General table ingestion and the cloud production controls remain separate increments.

## Source-driven execution — application 0.13.0 onward

The initial source increment registers the supplied PDF, connects traceable automatic Table 9.3 lookups, supports its zero-primary bypass in the explicit automatic mode, enforces selected 9B dimensional limits and applies the conservative indexed-toughness cap when no override is supplied. Source qualification and complete assessment applicability remain open. [The increment record](GOVERNING_SOURCE_INCREMENT.md) separates implemented rules from source questions.

Next sequence:

0. Delivered in 0.14.0: [complete source inventory](COVERAGE_INVENTORY.md), covering all seven areas with 1,652 identifiers, work packages, current status and validation gaps. Individual equation mappings, unnumbered engineering-rule decomposition and dependency qualification remain ongoing. Use the inventory after every increment.
1. Implemented in 0.14.0: [automatic Tables 9B.12/13](CYLINDER_TABLES_INCREMENT.md), 840 nodes and 11,760 values. Independent review checked all 11,760 values, 840 nodes and 4,000 interpolated points; the reviewed build passed 65/65 browser tests. Inventory/layout review fixes pass 222 Python and 55 JavaScript tests and a full post-fix 65/65 browser run; F1–F3 and lookup spacing are closed. A later print-heading CSS adjustment awaits visual inspection during the next normal report run. Interpolation approval and engineering qualification remain open. Manual/example providers and old records remain intact.
2. Implemented in 0.15.0: full selected inside pressure (9B.187), A1/G1–G4 and paired 9C.5.10 net-section reference stress, with explicit method selection and original reproduction preserved. The new paired mode requires t/Ri < 1 pending heavy-wall alternatives. Independent review of the frozen build passed 69/69 browser tests and source/numerical checks; its three low-severity UI findings were fixed by Claude in 0.15.1 (70/70 browser tests). [Implementation and evidence](PRESSURE_SOLUTION_INCREMENT.md), [review and resolution](CLAUDE_REVIEW_0150.md).
3. Implemented in 0.16.0 (Claude): 9.2.2(a)–(d) blocking declarations and literal 9.4.3.1 → 9.2.2(e)(1) limits with Lmsd, reported but non-blocking because the Level 2 interpretation is unresolved. [Eligibility increment](ELIGIBILITY_INCREMENT.md). Still open: the interpretation itself, flaw characterization (9.3.6), material qualification and Level 1/3 routing.
3a. Implemented in 0.17.0 (Claude): heavy-wall Eq. 9C.124 / Table 9C.2 paired with full 9B.187 for 1 ≤ t/Ri ≤ 3. [Heavy-wall increment](HEAVY_WALL_INCREMENT.md). Still open: Tables 9C.1/9C.3/9C.4, external column, interpolation approval and the t/Ri = 1 method discontinuity.
3b. Implemented in 0.18.0 (Claude): single surface-flaw characterization (9.3.6.2, 9.3.6.3, 9.3.6.6 guidance). [Characterization increment](CHARACTERIZATION_INCREMENT.md). Still open: multiple/branched/embedded flaws and sizing uncertainty.
3c. Implemented in 0.19.0 (Claude): Annex 9D cylinder seam and girth residual profiles for longitudinal flaws, PWHT values and attenuation. [9D increment](RESIDUAL_9D_INCREMENT.md). Still open: other 9D joints, 9D.13 simulation and pressure-test reduction.
3d. Implemented in 0.20.0 (Claude): Annex 9E COA for through-wall longitudinal cylinder cracks. [9E increment](COA_9E_INCREMENT.md). Still open: circumferential/sphere COA, leak rate and LBB.
3e. Implemented in 0.21.0 (Claude): Master Curve toughness (9F.4.3) with Option A T0 and the Option B upper-shelf cap. [Master Curve increment](MASTER_CURVE_INCREMENT.md). Still open: T0 Options B–D, Wallin upper shelf, dynamic/arrest toughness and degradation shifts.
3f. Implemented in 0.22.0 (Claude): Master Curve T0 Options B–D from Charpy and toughness data. [T0 increment](MASTER_CURVE_T0_INCREMENT.md).
3g. Implemented in 0.23.0 (Claude): multiple surface flaws (9.3.6.5) feeding the characterization. [Multiple-flaw increment](MULTIPLE_FLAWS_INCREMENT.md). Still open: subsurface/clad criteria and branched networks.
3h. Implemented in 0.24.0 (Claude): constant-amplitude fatigue crack growth (9F.5.2) with Table 9F.4/9F.5 presets. [Crack growth increment](CRACK_GROWTH_INCREMENT.md). Still open: variable amplitude, environment data, temperature-adjusted laws and the 9.5 remaining-life procedure.
3i. Implemented in 0.25.0 (Claude): 9.5.1.2 STEP 6 numerical comparison in growth results and circumferential through-wall COA (9E.2.2). [0.25.0 increment](REMAINING_LIFE_COA_INCREMENT.md).
3j. Implemented in 0.26.0 (Claude): sphere meridional COA (9E.2.3) with a recorded λ ≤ 8 project limit. [Sphere COA increment](SPHERE_COA_INCREMENT.md).
3k. Implemented in 0.27.0 (Claude): infinite-length longitudinal crack calculator (KCSCLL1/RCSCLL1, Tables 9B.10 and 9C.1) with recorded interpretations. [Infinite crack increment](INFINITE_CRACK_INCREMENT.md).
3l. Implemented in 0.28.0 (Claude): KCSCLL2/RCSCLL2 polynomial stress and residual profiles for the infinite-length crack, chosen after a recorded web search. Next: engine integration of the infinite-length solutions; KCSCLL3 and Tables 9C.3/9C.4 deferred. [Polynomial increment](INFINITE_CRACK_POLYNOMIAL_INCREMENT.md).
3m. Implemented in 0.29.0 (Claude): engine 0.16.0 `crack_length = infinite` for inside templates (KCSCLL1/KCSCLL2 at the deepest point), register 0.11.0 `infinite_length` crack shape, reports, comparison and studies. [Engine integration increment](INFINITE_ENGINE_INCREMENT.md).
3n. Implemented in 0.30.0 (Claude): variable-amplitude fatigue growth with repeated load blocks (9.5.1.1(e)) and Annex 14C.3.1 rainflow counting; infinite-length growth fixed to depth-only. [Load spectrum increment](LOAD_SPECTRUM_INCREMENT.md).
3o. Implemented in 0.31.0 (Claude): Annex 9D.12 repair-weld residual profiles (Eqs. 9D.64/9D.65) with a crack-face quartic fit or uniform upper bound; engine 0.17.0. [Repair weld increment](REPAIR_WELD_INCREMENT.md).
3p. Implemented in 0.32.0 (Claude): 9D.12.1(a) original distribution modified by yield for shallow repairs and flaws opposite the repair; 9D.4.2 recorded as not quantifiable from the source. Engine 0.18.0. [Repair basis increment](REPAIR_BASIS_INCREMENT.md).
3q. Implemented in 0.33.0 (Claude): stateless longitudinal through-wall crack calculator (KCTCL/RCTCL, Tables 9B.6/9B.7) with recategorized-flaw input; engine 0.19.0 (note text). [Through-wall increment](THROUGH_WALL_INCREMENT.md).
3r. Implemented in 0.34.0 (Claude): leak-before-break numerical steps (9.5.2: Eq. 9.21, critical through-wall length, leak area, optional detectability comparison). [LBB increment](LBB_INCREMENT.md).
3s. Implemented in 0.35.0 (Claude): circumferential through-wall cracks (KCTCC1/2, RCTCC1/2, Tables 9B.8/9B.9) in the through-wall tab and circumferential LBB. [Circumferential through-wall increment](CIRC_THROUGH_WALL_INCREMENT.md).
3t. Implemented in 0.36.0 (Claude): engine 0.20.0 `crack_type = through_wall` (KCTCL for inside templates) and optional `lbb` block in surface assessments (STEP 1 from the assessment); register 0.12.0; reports, comparison and studies. [Engine through-wall/LBB increment](THROUGH_WALL_ENGINE_INCREMENT.md).
3u. Implemented in 0.37.0 (Claude): demo-ready product shell — Home, project rename/archive/delete-if-empty (schema 4), grouped navigation, Development & verification area, demo workspace seed and script. [Demo-ready increment](DEMO_READY_INCREMENT.md).
4. Resolve outside FEA coordinate/loading evidence before permitting changed outside geometry or profiles; then reproduce the source depth-study grids with valid data at every point.
5. Extend the reviewed solution inventory across 9B/9C, residual profiles in 9D, separate crack-opening-area procedures in 9E and remaining material methods in 9F. Complete independent engineering validation before assessment release; production identity/storage/deployment milestones remain as planned.

## Full inside-pressure increment — application 0.15.0 / engine 0.9.0

The explicit full Eq. 9B.187 path uses both coefficient rows, includes crack-face pressure once, forces Pm = pRi/t and Pb = p/2, and retains signed pressure terms and paired-reference evidence in immutable reports. Study dialogs follow each captured case’s A1 requirement. Default reproduction results and old archives remain unchanged; nine legacy numerical records match the frozen engine exactly. Eleven inventory equations now have explicit partial mappings without reducing the full A–F scope.

Verification: independent review of 0.15.0 (69/69 browser tests, source chain, independent weight-function oracle, all report pages) is recorded in [CLAUDE_REVIEW_0150.md](CLAUDE_REVIEW_0150.md). Application 0.15.1 fixes its findings: 234 Python, 56 JavaScript, nine contracts and 70/70 browser tests (implementation verification, not independent review). Next implementation is controlled eligibility/characterization mapping and additional paired methods, including heavy-wall reference alternatives, alongside the remaining 9D–9F delivery packages. Engineering acceptance remains separate.
