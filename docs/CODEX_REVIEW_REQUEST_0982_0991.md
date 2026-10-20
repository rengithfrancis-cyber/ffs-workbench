# Review request for Codex: 0.98.2–0.99.1 (annex coverage plan and the first two platform increments)

20 October 2026. Requested by the owner. Claude implemented these changes and verified them (implementation verification by the
author, not independent review); they need an independent review. Report findings with IDs (continue the R-nn series after R-08) in a
review note; Claude remains the implementation owner and will fix confirmed findings. Codex's last review covered 0.98.0 (R-06/R-07,
fixed in 0.98.1) and the firm-access design (R-08, fixed in `151ef35`).

## Scope

- Commits `56a0c0b..3f6678e` on `main` (`7b24b79` and `151ef35` between them are the owner's strategy document and the Codex R-08 design fix, no review needed) (one commit per increment, each with a frozen manifest under `docs/evidence/` and logs,
  snapshots and patches under `.work/verification/<name>/`):

| Version | Commit | Increment note | Manifest | Register |
|---|---|---|---|---|
| 0.98.2 | `56a0c0b` | [TEMPLATES_REFRESH_0982_INCREMENT.md](TEMPLATES_REFRESH_0982_INCREMENT.md) | templatesrefresh-0982.json | — |
| 0.98.3 | `fa28908` | [ANNEX9E_COVERAGE_0983_INCREMENT.md](ANNEX9E_COVERAGE_0983_INCREMENT.md) | annex9e-0983.json | EDR-H38, C104, C105 |
| 0.98.4 | `1ca90ba` | [STRESS_ANALYSIS_0984_INCREMENT.md](STRESS_ANALYSIS_0984_INCREMENT.md) | stressanalysis-0984.json | EDR-C106–C108 |
| 0.98.5 | `720dbcf` | [PLATES_0985_INCREMENT.md](PLATES_0985_INCREMENT.md) | plates-0985.json | EDR-C109–C113 |
| 0.98.6 | `0dcae01` | [HOLES_0986_INCREMENT.md](HOLES_0986_INCREMENT.md) | holes-0986.json | EDR-C114 |
| 0.98.7 | `31b8879` | [CYLINDERS1_0987_INCREMENT.md](CYLINDERS1_0987_INCREMENT.md) | cylinders1-0987.json | EDR-C115 |
| 0.98.8 | `fa5bdc2` | [CYLINDERS2A_0988_INCREMENT.md](CYLINDERS2A_0988_INCREMENT.md) | cylinders2a-0988.json | EDR-C116, C117 |
| 0.98.9 | `a31582b` | [CYLINDERS2B_0989_INCREMENT.md](CYLINDERS2B_0989_INCREMENT.md) | cylinders2b-0989.json | EDR-C118–C120 |
| 0.98.10 | `d552f6b` | [SPHERES_09810_INCREMENT.md](SPHERES_09810_INCREMENT.md) | spheres-09810.json | EDR-C121 |
| 0.98.11 | `0aea0d8` | [ATTACHMENTS_09811_INCREMENT.md](ATTACHMENTS_09811_INCREMENT.md) | attachments-09811.json | EDR-C122 |
| 0.98.12 | `a32fc64` | [WEIGHTFN_09812_INCREMENT.md](WEIGHTFN_09812_INCREMENT.md) | weightfn-09812.json | EDR-C123 |
| 0.98.13 | `9e645a6` | [ANNEX9D1_09813_INCREMENT.md](ANNEX9D1_09813_INCREMENT.md) | annex9d1-09813.json | EDR-C124 |
| 0.98.14 | `3a678ef` | [ANNEX9D2_09814_INCREMENT.md](ANNEX9D2_09814_INCREMENT.md) | annex9d2-09814.json | EDR-C125 |
| 0.98.15 | `5156d72` | [ANNEX9F1_09815_INCREMENT.md](ANNEX9F1_09815_INCREMENT.md) | annex9f1-09815.json | EDR-C126 |
| 0.98.16 | `0d1d7a4` | [ANNEX9F2_09816_INCREMENT.md](ANNEX9F2_09816_INCREMENT.md) | annex9f2-09816.json | EDR-C127 |
| 0.98.17 | `1745013` | [ANNEX9F3_09817_INCREMENT.md](ANNEX9F3_09817_INCREMENT.md) | annex9f3-09817.json | EDR-C128 |
| 0.98.18 | `f3b454a` | [ANNEX9A_09818_INCREMENT.md](ANNEX9A_09818_INCREMENT.md) | annex9a-09818.json | EDR-C129 |
| 0.99.0 | `555380b` | [ISSUANCE_0990_INCREMENT.md](ISSUANCE_0990_INCREMENT.md) | issuance-0990.json | EDR-H39 |
| 0.99.1 | `3f6678e` | [ADMIN_ROLE_0991_INCREMENT.md](ADMIN_ROLE_0991_INCREMENT.md) | adminrole-0991.json | EDR-H40 |

- Plans and records: [ANNEX_COVERAGE_PLAN.md](ANNEX_COVERAGE_PLAN.md) (closed), [ANNEX9A_VALIDATION_RECORDS.md](ANNEX9A_VALIDATION_RECORDS.md)
  (generated), [PART9_GAP_ANALYSIS.md](PART9_GAP_ANALYSIS.md), [ACCESS_MATRIX.md](ACCESS_MATRIX.md), the register
  [ENGINEERING_DECISIONS_REGISTER.md](ENGINEERING_DECISIONS_REGISTER.md) (EDR-C104–C129, H38–H40) and the two designs
  [REVIEW_ISSUANCE_DESIGN.md](REVIEW_ISSUANCE_DESIGN.md) §6 and [FIRM_ACCESS_DESIGN.md](FIRM_ACCESS_DESIGN.md) §4, now marked implemented.
- GitHub CI: every push ran the six jobs; `f3b454a` (0.98.18) failed on one stale generated page (the validation records were generated
  before the manifest freeze) and `555380b` regenerates it. The run for `555380b` (id 39449852328) passed all six jobs; the run for `3f6678e` (id 39452876019) was in progress when this note was written — confirm it is green.
- Out of scope: Part 9 open items (102, listed in the gap analysis), project membership (design §3), MFA/SSO, the PE decisions D-1–D-8 and
  M-1/M-2, and any engineering qualification.

## Part A — annex coverage (0.98.3–0.98.18): what to check

The claim under review is narrow and should be tested as such: every Annex 9A–9F inventory item (`backend/ffs/data/coverage_2021.json`,
version 2.0.0) is now `implemented_pending_review` or `reference_only`, each with a **coverage mode** (EDR-H38) naming the files and tests
that reproduce it (`backend/ffs/coverage_map.py`, checked by `tests/test_coverage_map.py`). Nothing claims qualification.

1. **Coverage modes are honest.** Sample the map: for items declared `calculation`, confirm the named test re-evaluates the printed equation
   by hand (not merely that the code runs); for `guidance`, confirm the statement is printed with the result and records the engineer's
   declaration; for `data`, confirm the transcription against the rendered source page; for `figure`, confirm the drawn chart is the
   printed figure's quantity. Suggested samples: Eqs. 9B.187/9B.188 (0.98.9), Table 9B.18 long-crack blend (0.98.10), Eqs. 9D.28–9D.65
   (0.98.14), Eqs. 9F.5–9F.13 and 9F.30–9F.35 (0.98.15), Eqs. 9F.48–9F.53 and 9F.122–9F.133 (0.98.16), Eqs. 9F.152–9F.170 and Tables
   9F.6–9F.10 (0.98.17).
2. **Source readings recorded as findings** — each needs an independent reading of the rendered PDF pages (`API 579-ASME-FFS-1_2021.pdf`,
   page numbers in the register rows):
   - EDR-C123: the printed 9B.14.4 crack-front forms are not self-consistent (identities off by 15–34 %); shipped as a diagnostic outside
     the FAD, 9B.14.4 left `partial`. Confirm or refute the discrepancy.
   - EDR-C126: the Part 9 Table 9.2 reference temperatures are **not** reproduced by Eqs. 9F.30–9F.35 with the shelves the clause text
     cites (9F.61, 9F.64–9F.67); they are reproduced within 0.5 °F by the exemption-curve lower shelf (9F.24/9F.25) and the 73.8 ft·lb
     (100 J) upper shelf. Both values are printed side by side (`backend/ffs/charpy_9f.py:exemption_block`). Check the arithmetic and the
     reading of the clause.
   - EDR-C127: the 9F.84/9F.85 scale and the median-derived K0 differ by ~0.3 %; 9F.4.4.2 Option B prints X̄ ≤ 15 / J ≤ 150 where
     9F.4.2.1(e) prints 12 / 120; Table 9F.2 dJ/da columns transcribed (page 917).
   - EDR-C128: the factor `a` in the printed Collipriest equation 9F.155 is undefined in the nomenclature and is an input defaulting to 1;
     Table 9F.6 US/SI comment difference; Table 9F.9 "1.51-11" read as 1.51E-11.
   - EDR-C119/C120/C121/C116/C117: interpolation and heavy-wall choices for cylinders and spheres.
3. **The assessment engine is unchanged.** The new stateless tools (longitudinal, Charpy & toughness, toughness estimation, crack growth
   laws) reuse `master_curve.py`, `t0_shifts.py`, `properties.py`, `crack_growth.py` functions but do not change the saved-assessment routes.
   Confirm every pre-existing numerical record still reproduces: the nine source templates and the saved fixtures must give identical
   results (`tests/test_pressure_solution.py`, `tests/test_demethanizer.py`, the rerun comparison `GET /api/rerun/...`).
4. **Validation records (0.98.18).** `scripts/build_validation_records.py` derives `docs/ANNEX9A_VALIDATION_RECORDS.md` from the inventory and the
   register. Check that it claims nothing beyond the inventory (statuses, modes, evidence tests) and that the Annex 9A.1 statement is the
   source's validation, clearly separated from the product's.
5. **Inventory metadata.** `inventory_status` changed to `annexes_9a_to_9f_mapped_pending_independent_review_part_9_mapping_in_progress`;
   `qualification_status` is unchanged. Confirm `tests/test_coverage.py` still pins the Part 9 pending items and that no annex item was
   closed by relabelling rather than by code and tests (the six "Tables"/"Figures" headings and 9A.1/9A.2 are `reference_only` by decision
   EDR-C129).

## Part B — issuance (0.99.0): what to check

6. **Binding and immutability.** `backend/issuance.py`, `backend/storage.py` (schema 11: `issuances`, `issuance_files`, append-only triggers
   on SQLite and PostgreSQL, additive migration from schema 10). Confirm the row binds everything the design §6 table lists, that the stored
   HTML bytes are served unchanged (`GET /api/issued/{id}/package.html`, hash in `X-Issuance-SHA256`), and that nothing can edit or delete
   an issuance or its bytes (try UPDATE/DELETE/TRUNCATE on both databases).
7. **Byte identity.** The rendition check re-renders the package with the stored issuance payload and compares SHA-256 with the stored
   bytes (`issuance_for` in `backend/app.py`). Confirm it is sound: a report whose template, policy revision or data changed must print
   "differs"; an unchanged one "identical". Look for anything that could make the render nondeterministic (timestamps: the qualification
   band's generation time is fixed to the issuance time; the hash is not printed inside the bytes it hashes).
8. **Rules and bypasses.** Only an accepted record; issuer is an approver who did not save the record under the independence rule;
   open comment threads block when the policy blocks acceptance with them; superseding needs the earlier id and a reason; a second
   issuance without `supersedes` is refused. Try the usual bypasses: an author or reviewer account, an open workspace with a typed
   issuer (recorded as not verifiable), a record of another type, an issuance id of another record in `?issuance=`.
9. **PDF.** Stored only when a Chromium renderer is available at issuance; the CI browser job has one, the PostgreSQL job may not. Confirm
   the 404 for a missing PDF says so and that the PDF hash matches the served bytes.
10. **Reports.** The ISSUED / RENDITION / SUPERSEDED marks in the engineering, run, tool and study reports and the "issued package(s)" count on
    the project report cover; the application's disposition stays "not evaluated" in every issued package.

## Part C — administrator role (0.99.1): what to check

11. **Role split.** `backend/identity.py` (`roles_of`, `engineering_role`, `may_review`, `may_manage_accounts`): an administrator alone cannot
    record `reviewed`/`accepted` or issue; an approver alone cannot create/disable accounts, reset another password or set the policy.
    `tests/test_administrator_role.py` and the regenerated access matrix. Try: an administrator calling the review and issuance routes
    directly; an approver calling the account and policy routes; the principal holding both.
12. **Upgrade without lock-out.** Schema 12 alters no table; every `approver` of an earlier workspace becomes `approver,administrator` on
    the first open (SQLite `PRAGMA user_version < 12`; PostgreSQL migration from 10 or 11). Confirm on a copy of a real pre-0.99.1 workspace
    (the owner's `data/workbench.sqlite` **read-only on a copy**) and that approvers created afterwards stay approvers only.
13. **First account.** `scripts/create_admin.py` provisions `approver,administrator`; a first local account named approver becomes
    `approver,administrator`. Is the principal holding both roles acceptable for the hosted PE evaluation, or should the bootstrap be
    administrator-only (the design's wording) with a separate approver? This is an owner decision; state the trade-off.
14. **Stamps.** Reviews, comments and issuances record the engineering role that acted (`engineering_role`); audit entries print the role
    set. Confirm no report prints the raw set where a single role is expected.

## Test changes (were any assertions weakened?)

15. `tests/test_identity.py`: the first-account audit label now reads `(approver,administrator)`.
    `tests/test_postgres.py`: the copy test seeds an issuance at the store (complete payload) and the append-only helper updates `sha256`
    for `issuance_files`; `scripts/migrate_sqlite_to_postgres.py` hashes binary columns by hex. `tests/test_coverage.py` pending/partial
    lists and version pins changed with each annex increment; confirm each change tracks a real status change and that nothing pending in
    Part 9 was dropped. Browser specs: the tool tab count rose 18 → 21; `charpy.spec.cjs` checks the Table 9.2 reproduction difference.

## How to run

- Use disposable data only. Set `FFS_DB_PATH` to a temporary file before importing the application. Never open `data/workbench.sqlite`
  except as a read-only copy.
- Python: `FFS_DB_PATH=$(mktemp -d)/b.sqlite python3 -m unittest discover -s tests` (895 tests).
- PostgreSQL: `FFS_TEST_DATABASE_URL=… python3 scripts/run_tests_postgres.py` (also exercises the 10 → 12 migrations when the database
  persists between runs).
- Browser: `bash scripts/verify-browser.sh` (151 tests; PDF issuance needs a Chromium).
- Regenerated pages (a test fails when stale): `python3 scripts/build_coverage_inventory.py`, `build_gap_analysis.py`,
  `build_access_matrix.py`, `build_validation_records.py` (after a manifest freeze).
- Rendered source pages used for the readings are in the author's scratch space, not the repository; render your own from the registered PDF.
