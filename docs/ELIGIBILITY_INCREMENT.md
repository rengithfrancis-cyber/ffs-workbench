# Part 9 eligibility screening — application 0.16.0

Application **0.16.0**, applicability register **0.6.0**, study report template **1.0.6**, coverage inventory **1.2.0**. The engine stays at **0.9.0**: no stress-intensity, reference-stress, FAD or material calculation changed. SQLite schema 3 and the study/archive envelopes are unchanged.

Implemented by Claude as the temporary development owner (see [AGENTS.md](../AGENTS.md)). The checks below are **implementation verification by the author**, not independent review. Engineering acceptance remains separate.

## Source

Supplied `API 579-ASME-FFS-1_2021.pdf`, SHA-256 `1935bc585d0e1987a73e60b54d98e26b9c1a53c28dd43de99ff5ce16f8545a66`; publication status unverified.

| Clause | PDF | Text (paraphrased) |
|---|---|---|
| 9.2.2(a)–(d) | 457 | Level 1 **and** Level 2 apply only if (a) the original design criteria follow Part 2, 2.2.3; (b) the component is not in the creep range (Part 4, 4.2.3); (c) dynamic loading effects are not significant; (d) loading and environment will not cause crack growth. A flaw expected to grow should be evaluated with Level 3 and the remaining-life procedures of 9.5. |
| 9.2.2(e) | 457–458 | "The following limiting conditions are satisfied for a **Level 1** Assessment": (1) geometry — (i) plate, cylinder or sphere; (ii) R/t ≥ 5 with R the inside radius; (iii) thickness at the flaw < 38 mm (1.5 in); (iv) surface or through-thickness flaw, length ≤ 200 mm (8 in); (v) axial or circumferential orientation and distance ≥ 1.8√(Dt) from any major structural discontinuity, D the inside diameter; (2) loads; (3) material. |
| 9.4.3.1 | 469 | "The Level 2 Assessment is applicable to components and loading conditions that satisfy the conditions given in paragraph 9.2.2(e)(1)." |

### The unresolved cross-reference

Read literally, 9.4.3.1 limits **Level 2** to the 9.2.2(e)(1) geometry limits that 9.2.2(e) introduces for **Level 1**. That reading conflicts with:

- Level 2 solution domains in the same edition, for example Table 9B.12 to t/Ri = 3, whereas R/t ≥ 5 means t/Ri ≤ 0.2;
- the supplied Demethanizer report, which performs Level 2 assessments with t = 2.6175 in (> 1.5 in) and Lmsd = 0 (CD cases) or Lmsd ≈ 4.6 in at a nozzle barrel with R/t ≈ 1.8 (AB cases);
- PTB-14:2023 Example 9.5 (PDF 369–370), which checks 9.2.2(e) only under "Additional conditions on the applicability of the Level 1 Procedures".

No applicable correction has been identified. The project therefore **does not choose** between the literal and the narrower reading. It reports the literal check and leaves the interpretation as an explicit open question for engineering/source qualification.

## Implemented behaviour

### 9.2.2(a)–(d): blocking declarations

Four new declarations under **Applicability → Part 9 Level 1/2 conditions**: `design_basis`, `creep_range`, `dynamic_loading`, `crack_growth`.

- `unknown` (default) → *requires review*; partial numerical work continues.
- The supported value → *satisfied*, labelled as a user declaration whose evidence the application does not verify.
- The failing value → *not satisfied* and **blocks** calculation, saved runs, draft runs and study cases, in the same way as the existing scope declarations. The reason names the unimplemented route (Level 3, 9.5 remaining life, Part 4 creep).

### 9.2.2(e)(1) through 9.4.3.1: literal, non-blocking limits

Rows of a new kind, `source_interpretation`, computed from the inputs and a new optional declaration **Lmsd** (`discontinuity_distance`, in the input length unit):

| Row | Limit | Unit handling |
|---|---|---|
| `level2_radius_thickness` | R/t ≥ 5 (R inside radius, t assessment thickness) | ratio |
| `level2_wall_thickness` | t < 1.5 in (US) / t < 38 mm (SI) | each unit system uses its printed value |
| `level2_crack_length` | 2c ≤ 8 in / 200 mm | as above |
| `level2_discontinuity_distance` | Lmsd ≥ 1.8√(Dt), D = 2R | Lmsd in the input unit; missing → requires review |

(e)(1)(i) and the orientation part of (v) are covered by the existing component and orientation declarations. The Level 1 depth limits referenced by (iv) are not applied; (e)(2) loads and (e)(3) material limits are Level 1 only and are not implemented.

- Met → *satisfied* (met under either reading).
- Not met → *not satisfied*, kind `source_interpretation`. **These rows never block calculation**, are excluded from `blocking_checks`, and **cannot be closed by any engineering review**. The overall register status becomes `not_satisfied`, so the failure stays visible on screen, in saved runs and in printed reports.
- The metric and US printed limits differ slightly (38 mm = 1.496 in); each unit system uses its own printed value, so a 38.02 mm wall is not met in SI but its US equivalent 1.4969 in is. This is recorded, not hidden.

The register result has a new summary:

```json
"level_2_eligibility": {"part_9_2_2_a_to_d": "met | not_met | incomplete",
                        "literal_9_4_3_1_cross_reference": "met | not_met | incomplete",
                        "interpretation": "unresolved", "note": "…"}
```

### Source-recorded context

The catalog now gives each template an `eligibility_context` (`backend/ffs/eligibility_context.py`): the source's recorded Lmsd and, for Example 9.5, PTB-14's four 9.2.2 statements. It is shown as guidance and copied only by **Use source-example conditions** (converted to mm for SI). The Demethanizer report records Lmsd but not the 9.2.2(a)–(d) conditions, so those stay undeclared.

| Template | Source Lmsd | Source |
|---|---|---|
| Example 9.5 | 30 in (1.8√(Dt) = 19.718 in) | PTB-14:2023 PDF 369–370 |
| CD1-1, CD1-2, CD2-1, CD2-2 | 0 in | Demethanizer printed pp. 15, 26, 37, 48 |
| AB1-1, AB1-2, AB2-2 | 4.6019 in | printed pp. 62, 72, 91 |
| AB2-1 | 4.65 in | printed p. 82 |

### Reports, archives and fingerprints

- Assessment and study reports add three summary rows (9.2.2(a)–(d) state, literal limits state, interpretation note) and the individual rows. Registers before 0.6.0 recorded no summary; nothing is inferred for them.
- New declarations and Lmsd are part of the request and the review scope fingerprint, so changing them makes existing reviews stale. New calculation fingerprints change because the register version changed.
- Saved records keep their own register version. The previous current fixture is preserved as `docs/fixtures/engine-090-register-050-saved-study-response.json`; it reopens and prints without recalculation and without eligibility rows.

## Inventory 1.2.0

Clauses 9.2.2 and 9.4.3.1 are now `partial`, each mapped to `backend/ffs/applicability.py`; 9.2.1 and 9.2.3 remain `not_implemented`. Following review suggestion S3, equations 9B.267–9B.280 (endpoint M/N, polynomial superposition and G2–G4) are `partial`, mapped to `engine.py` with the independent weight-function evidence. Counts: **869 not implemented, 59 partial, 697 mapping pending, 24 reference only, 3 implemented pending review**; 1,652 identifiers, 722 equations, 101 named methods retained.

## Verification (implementation verification)

Recorded in [evidence/eligibility-0160.json](evidence/eligibility-0160.json) with logs in `.work/verification/eligibility-0160/`.

- `tests/test_eligibility.py` (13 tests): the PTB-14 benchmark, inclusive/strict boundaries in US and SI, the US/SI printed-limit difference, missing Lmsd, non-blocking literal failure with identical numbers, reviews unable to close literal rows, blocking 9.2.2(a)–(d) declarations through calculate/save/study, scope staleness, catalog context, report rows and the preserved register-0.5.0 archive.
- `tests/browser/eligibility.spec.cjs` (2 scenarios): copying source conditions, SI conversion of Lmsd, a blocking growth declaration, and a visible non-blocking failure on CD1-1 at 390 px.

### Checks actually run

- `FFS_DB_PATH=<temp> python3 -m unittest discover -s tests -v`: **247 tests, OK**.
- `npm run test:unit`: **56 pass, 0 fail**; `npm run test:study-data-api`: **passed**; `node --check web/app.js`: passes.
- `bash scripts/verify-browser.sh` (default reporters), final run: start **2026-10-16T04:16:12.844Z**, 113.7 s, **72 passed**, 0 skipped/unexpected/flaky, **72 empty browser-error logs**.
- Earlier runs in this increment are kept, not hidden: run 1 (04:08:06Z) had one failure because the inventory dataset was regenerated before its integrity pin was updated while the suite was running (`/api/catalog` returned 500 for one test's server); run 2 (04:10:34Z) had one failure from a browser assertion that still expected 9.4.3.1 to be unmapped, corrected with the matching Python test. Run 3 (04:13:08Z) passed 72/72; a print-only column-width fix and shorter choice labels followed, and the final run above covers them.
- Printed reports: all eight PDFs keep every previous number (compared with the 0.15.0 review run after removing IDs/hashes); the only removed value is the register version 0.5.0 → 0.6.0. Each case adds the three summary rows and the eligibility rows. Page 2 of `calculation-report.pdf` was visually checked after the column fix.

## Open

- Interpretation of 9.4.3.1 → 9.2.2(e)(1) for Level 2 (engineering/source qualification; applicable corrections).
- Evidence behind the 9.2.2(a)–(d) declarations, including the Part 2 / Part 4 dependencies.
- Level 1 procedure, its load and material limits (9.2.2(e)(2)–(3)), and 9.2.3 Level 3 routing.
- Flaw characterization (9.3.6), which is the next eligibility-adjacent package.
