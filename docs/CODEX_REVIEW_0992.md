# Independent closure review of application 0.99.2

20 October 2026. Reviewed commit **d35b58b2ee41593466150b9dcd0f4f78559f281f**, following
`CODEX_REVIEW_REQUEST_0992.md` at e025ffa. Claude remains the implementation owner.

**Nine findings are closed: R-09–R-11 and R-13–R-18. R-12 remains partly open on PostgreSQL.**
The new follow-up below is R-19, continuing the requested numbering. It is a source-confirmed serialization gap; its
PostgreSQL interleaving has not been executed in this restricted review environment.

| Finding | Closure result and independent evidence |
|---|---|
| R-09 | **Closed.** Original probe reproduces inside/outside upper endpoints 215.542864786 / 220.661645244 and midpoints 167.871432393 / 186.980822622. The saved assessment now has Lr 1.119142882620322 and `outside_envelope`. The helper extraction preserves the prior clamp at Ri/t = 20. The semi-elliptical and polynomial interpolation branches were not changed. |
| R-10 | **Closed.** Original numerical probes return 4.97664e-6 and 4.97454048e-6, exactly matching the previously independently read equations. |
| R-11 | **Closed.** The omitted SI yield request returns 422. Explicit 248.211262 MPa gives KJc 127.63555271310484 MPa√m. The focused test also preserves requests that need no shift. |
| R-12 | **Partly fixed; retain open.** One snapshot now supplies binding and rendering. Original SQLite review-return interleaving returns 409 with zero issuance rows; the new comment and policy hooks also pass. PostgreSQL writers do not share issuance's advisory lock: R-19 below. |
| R-13 | **Closed, with a PostgreSQL runtime limitation.** Original two-thread SQLite first-issuance probe yields one 201 and one 409, with only sequence 1 stored. Stale supersession returns 409. Source inspection confirms all `add_issuance` transactions acquire the same PostgreSQL advisory lock and schema 13 adds the unique record/sequence index. No independent PostgreSQL execution was completed. |
| R-14 | **Closed.** A deliberately seeded historical assessment issues with archived engine 0.43.0 while the renderer records installed engine 0.44.0; both print. Tool/study archived version selection and the separate renderer fields were source-checked. The saved record remains the authority for calculation provenance. |
| R-15 | **Closed.** Forced `PdfUnavailable` yields an immediately identical canonical rendition and a matching stored HTML hash. The PDF note remains in the issuance row. |
| R-16 | **Closed.** Original tool and study clock probes both remain identical across a day boundary. These probes use a PDF byte stub; they test HTML identity and control flow, not PDF rendering. |
| R-17 | **Closed.** The alternate saved-run report no longer claims its bytes equal the engineering package; the canonical package comparison remains identical. |
| R-18 | **Closed.** Original orphan probe now returns 403. Additional API checks cover all three record types: post-account orphans return 403 and store no issuance; genuine pre-account records return 201 with `verified=false`. Role separation and normal attributed issuance continue to pass. |

## R-19 — Medium: PostgreSQL review, comment and policy writes bypass the issuance lock

**Locations:** `backend/storage.py:519–534`, `backend/storage.py:298–304`, `backend/storage.py:448–464`,
`backend/storage.py:480–489`, and `backend/db.py:68–76` at d35b58b.

`Store.add_issuance` takes `BEGIN IMMEDIATE`, checks the review, comments, policy and current issuance, then inserts the package.
On PostgreSQL, `BEGIN IMMEDIATE` is translated into `pg_advisory_xact_lock(579000001)`. However, `set_policy`, `add_comment`
and `add_review` do not take that lock, and `Store.connect` does not acquire it automatically. Their ordinary inserts can commit
while the issuance transaction holds the advisory lock. PostgreSQL explicitly requires applications to cooperate in using
[advisory locks](https://www.postgresql.org/docs/current/explicit-locking.html#ADVISORY-LOCKS).

The remaining interval is **after the final eligibility queries, before the issuance insert/commit**. A second connection can
append and commit a returned review, a comment, or a policy revision in that interval. The issuance path then performs no further
eligibility check and has no shared lock preventing that write. This defeats the fix's stated guarantee that the snapshot is
still eligible when committed. The rendered package itself now remains internally consistent; the residual issue is commit-time
freshness, rather than the old mixture of review snapshots.

This is a code-and-database-semantics finding, not a claimed live PostgreSQL reproduction. The new regression hooks in
`test_review_fixes_0992.py` mutate during PDF rendering, **before** `Store.add_issuance` begins, so they cannot exercise this interval.
SQLite's database writer lock protects that interval and the independent SQLite probes pass.

**Fix direction:** make every relevant writer participate in the same transaction-scoped locking protocol before reading its
sequence and writing, or use another database-enforced protocol that provides equivalent atomicity. Cover review, comment,
policy and issuance changes; keep their transaction ordering explicit. Preserve immutable packages and previous evidence.

**Prepared PostgreSQL probe:** `.work/codex-review-0992/postgres-commit-race.py`. It pauses immediately before the issuance sequence
query at line 534, after all eligibility checks, and attempts each competing write through a second API request. It uses unique
disposable schemas and cleans up only those schemas. Its syntax was checked; execution remains pending. At the current code,
the predicted failure is a competing write completing before release and issuance still returning 201. With a correct shared
lock, that write waits until issuance commits; an alternative correct implementation may instead refuse the stale issuance.

Run it from the reviewed checkout with `PYTHONPATH=.:tests` and `FFS_TEST_DATABASE_URL` pointing to a disposable PostgreSQL database.
Do not use the hosted evaluation database. The original reproduction scripts were copied to review scratch before execution.

## Verification and evidence

- **24/24 focused tests passed:** `test_review_fixes_0992`, `test_cylinders2_coverage`, `test_annex9f3_coverage`.
- **5/5 existing issuance tests passed** with an explicit PDF byte stub, plus the original independent issuance probes and six
  additional pre/post-account attribution checks. The clock probes in the copied script now advance one day; their old output
  field name still says `identical_next_minute`.
- Local PostgreSQL startup failed on a sandbox-denied write to
  `/Users/Jackie/Library/Caches/TemporaryItems/python_PostgresServer/.lockfile`. No PostgreSQL concurrency result is claimed.
- No independent live browser or PDF-rendering run was performed. The full 903-test suites were not rerun by Codex for this
  bounded closure review. Claude's logs report 903 run / 898 passed / 5 skipped on SQLite and 903 / 896 / 7 on PostgreSQL, plus
  62 JavaScript tests and 150 browser tests; the inspected log summaries agree. The additional PostgreSQL log SHA-256 matches.
- Of 693 frozen manifest source hashes, **692 match d35b58b**. The sole difference is the regenerated
  `docs/ANNEX9A_VALIDATION_RECORDS.md` evidence list, which now includes the newly frozen manifest. No application-source mismatch
  was found. The frozen manifest was left unchanged.
- GitHub run [39522964905](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/39522964905), independently queried for
  the exact d35b58b SHA: SQLite, PostgreSQL, JavaScript/contracts, Terraform and production-image smoke jobs succeeded; the browser
  job was still running at the last check. A fully green CI run is therefore not yet independently confirmed by this note.

Logs, copied probes, the unexecuted PostgreSQL probe and an evidence index are in `.work/codex-review-0992/`. Runtime checks used
a separate export of d35b58b and disposable databases. Probe changes are limited to the checkout path, expected refusal handling,
revision label and clock interval; the original defect triggers were retained. Use `c117-d35b58b-result.json` for the numerical
anchors; the initial `c117-result.json` retained the prior probe's hard-coded revision label despite executing against d35b58b.

The engineering decisions on interpolation and the Table 9F.2 source inconsistency remain separate from these code-fix closures.
The earlier Annex/UI/template coverage gaps are also unaffected. Re-run affected historical 360-degree pressure assessments
at 1 < Ri/t < 2 as already documented; this review did not inspect the owner's or hosted workspace for affected records.

Only this review note and generated review artifacts were added. Application files, the launch-plan edits, Claude's in-flight
integration-matrix work, saved engineering data, tags, releases and hosted resources were not modified. The note is left
uncommitted for Claude to include with the next fix and project record.
