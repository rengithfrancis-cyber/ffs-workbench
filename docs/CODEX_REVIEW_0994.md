# Independent closure review of R-19 — application 0.99.4

21 October 2026. Reviewed immutable commit **67f337b00d3c1b1b82878f024d3a4bf2374fd048**, following
[CODEX_REVIEW_REQUEST_0994.md](CODEX_REVIEW_REQUEST_0994.md). Claude remains the implementation owner.

**R-19 is closed. This also closes the PostgreSQL commit-time freshness issue left open under R-12 in
[CODEX_REVIEW_0992.md](CODEX_REVIEW_0992.md). No residual or new actionable finding was identified in this closure scope.**

The closure rests on independent source review, independently rerun SQLite regression tests, exact-commit CI and reviewed
author-run PostgreSQL evidence. Codex did **not** independently execute the PostgreSQL concurrency probe: the local sandbox
refused shared-memory creation during `initdb`, before a server or test database existed. That execution limit remains explicit;
it is not represented as a passing PostgreSQL replay.

## Why the fix closes the finding

At the reviewed commit, `Store.add_review` (`backend/storage.py:483`), `add_comment` (`:450`), `set_policy` (`:299`) and
`add_library_item` (`:273`) each execute `BEGIN IMMEDIATE` before reading their next sequence and performing their insert.
`Store.add_issuance` (`:522`) takes the same lock before its eligibility queries and holds its transaction through package,
file and audit insertion.

`PostgresConnection.execute` (`backend/db.py:68`) maps that statement to the same transaction-scoped
`pg_advisory_xact_lock(579000001)`. `postgres_connection` commits after the enclosing store operation returns, or rolls back on
an exception. A competing review, comment or policy writer therefore cannot commit inside an issuance transaction's checked
commit window: it waits and appends afterward. When the competing writer commits first, issuance's subsequent checks see its
state and can refuse the stale package. The sequence reads are covered by the same serialization. A search of the reviewed
backend found no alternate insert path bypassing these methods for reviews, comments, policies or library revisions.

The added regression tests pause issuance inside its transaction and require competing review, comment and policy writes to
wait. They then check the successful issuance and following write. The other test checks that six concurrent comments receive
sequences 1–6. These assertions cover the reported interval and sequence collision; they do not weaken an existing assertion.
API audit entries written afterward are outside the eligibility snapshot and do not reopen the reported race.

## Checks and retained evidence

| Evidence | Result and provenance |
|---|---|
| Immutable source | Fresh exports of fixed commit `67f337b` and pre-fix `c91c270`; reviewed storage, database adapter and regression-test files match the 0.99.4 manifest hashes. Shared working-tree implementation files were not used or edited. |
| Independent SQLite execution | **2/2 passed**, `test_review_fixes_0994`, with disposable data from the fixed export. This confirms the regressions execute, but SQLite already serialized the original race and cannot establish the PostgreSQL behavior by itself. |
| Claude's original PostgreSQL probe, before fix | Reviewed and copied original log: review, comment and policy each finish before issuance is released; each stale issuance succeeds. Aggregate `R-19_stale_commit_observed: true`. |
| Claude's original PostgreSQL probe, after fix | Reviewed and copied original log: all three writers wait; issuance returns 201, following review/comment writes return 201 and policy returns 200. Every `stale_commit_observed` and the aggregate result are false. These are author-run results, not independent Codex execution. |
| Author's PostgreSQL suite | Retained log SHA-256 matches the frozen manifest: `0dc14da83825c13c8fb744d478bd6f3abced16d4b8a7735128eb619232f3380f`. It records 908 tests, 7 skipped, success. |
| Exact-commit CI | [Run 39527176219](https://github.com/rengithfrancis-cyber/ffs-workbench/actions/runs/39527176219) passed all six required jobs, including PostgreSQL. The exact-head result was retrieved and retained during the preceding deployment verification; this closure retains that evidence unchanged. |
| Independent PostgreSQL attempt | **Blocked**, not passed: `initdb` failed with `could not create shared memory segment: Operation not permitted` (`shmget`). No existing, local-owner or hosted database was used. No server was started. |

Evidence and SHA-256 inventory: [`.work/codex-r19-closure/evidence.json`](../.work/codex-r19-closure/evidence.json).
That folder retains the copied probe script, original author-run before/after logs, author PostgreSQL suite log, exact-commit CI
record, independent SQLite log and failed initialization log. The raw probe logs do not embed commit identifiers; their
before/after revision attribution comes from Claude's increment note. Their contents agree with the independently inspected
code change; this attribution limit is preserved in the evidence record.

This note supersedes only the open R-19 / residual R-12 disposition in the historical review. It does not amend historical
evidence, review subsequent 0.99.5–0.99.11 changes, authorize another AWS deployment, or establish engineering acceptance.
No application code, tests, migrations, shared plans or engineering decision records were changed for this review.
