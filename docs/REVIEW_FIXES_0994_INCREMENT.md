# Codex closure finding R-19 — application 0.99.4

Application **0.99.4**, engine 0.44.0, schema 13 (unchanged), coverage inventory 2.0.2 (unchanged). One fix for the single new finding of
Codex's closure review of 0.99.2 ([CODEX_REVIEW_0992.md](CODEX_REVIEW_0992.md), R-09–R-18 closed, R-19 Medium raised). Implementation
verification by the implementing author; independent closure is requested in [CODEX_REVIEW_REQUEST_0994.md](CODEX_REVIEW_REQUEST_0994.md).

## The finding

`Store.add_issuance` checks the record's latest review, its comment count, the policy sequence and the current issuance under
`BEGIN IMMEDIATE`, then inserts the package. On PostgreSQL that statement is translated into `pg_advisory_xact_lock`, which holds back only
writers that also take the lock. `add_review`, `add_comment` and `set_policy` did not, so a returned review, a comment or a policy revision
could commit in the interval after the eligibility queries and before the issuance commit; the issuance then committed against a snapshot
that was no longer current. SQLite's database writer lock serialized these writers, so the 0.99.2 interleaving tests (which mutate during
PDF rendering, before `add_issuance` begins) passed on both databases and could not see the interval.

Reproduced before the fix with Codex's prepared probe (`.work/codex-review-0992/postgres-commit-race.py`) against a local PostgreSQL
server at commit c91c270: review, comment and policy writers each finished while the issuance was paused after its checks, and the
issuance still returned 201 (`stale_commit_observed: true` for all three).

## The fix

The review, comment, policy and library-revision writers take the same transaction-scoped writer lock (`BEGIN IMMEDIATE`) before
reading their next sequence (`backend/storage.py`: `add_review`, `add_comment`, `set_policy`, `add_library_item`). They now wait for an
issuance that has passed its checks to commit, and then append after it; the issuance's snapshot is therefore still current at commit.
The same lock also removes a second defect the regression test exposed on PostgreSQL: two concurrent comments (or reviews, policies,
library revisions) could read the same next sequence, since the `MAX(sequence) + 1` read was not serialized (observed `[1, 1, 1, 1, 2, 2]`
for six concurrent comments before the fix). No schema change; stored packages, review and comment rows are unchanged.

| Finding | Fix | Regression |
|---|---|---|
| R-19 Medium — PostgreSQL writers bypass the issuance lock | Review, comment, policy and library writers take the writer lock before reading their sequence. | `tests/test_review_fixes_0994.py::CommitWindowTests` — pauses the issuance inside its transaction after the checks and inserts (on its own audit row), then shows a review, a comment and a policy revision each wait for the release, the issuance commits (201) against its snapshot and the writer's row follows; and six concurrent comments receive sequences 1–6. Both tests fail on PostgreSQL without the fix (the writer commits during the pause; sequences collide) and pass on SQLite before and after. Codex's probe rerun after the fix: `writer_finished_before_issuance_release: false` for all three, `R-19_stale_commit_observed: false`. |

Register row EDR-H43. Project versions: application 0.99.4; issuance, review and storage formats unchanged.

## Verification

Manifest `docs/evidence/reviewfixes-0994.json`: Python on SQLite and local PostgreSQL (the R-19 tests run in both; the PostgreSQL run is
the one that exercised the defect), JavaScript units, API contracts and the full browser suite. Implementation verification by the author,
not independent review.

## Next

0.99.5: outside-surface longitudinal cylinder cases as normal templates ([COVERAGE_INTEGRATION_PLAN.md](COVERAGE_INTEGRATION_PLAN.md)).
