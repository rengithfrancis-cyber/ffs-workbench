# Sign-in limit race — application 0.97.3

Application **0.97.3**, engine 0.44.0, schema 10, coverage inventory 1.78.0 (version only). No change to calculations, records,
reports or the limits themselves. Implementation verification by the implementing author.

## What GitHub CI found on 0.97.2

`test_simultaneous_guesses_on_one_name_stay_within_the_limit` failed on the GitHub SQLite job (it had passed locally): 16
simultaneous wrong guesses on one name gave six 401s instead of at most five. The other five jobs passed.

**Cause.** `login` read the name's recorded failures from the audit log *before* taking the limiter's lock, then added the attempts
still in progress under the lock. A request could read the count, be delayed, and meanwhile other attempts recorded their failures
and stopped counting as in progress; the delayed request then saw neither and was allowed a sixth guess.

**Fix.** `SignInLimiter.begin` takes a callable and reads the recorded failures under its lock, so the recorded failures and the
in-progress count are read together. An attempt records its failure before it stops counting as in progress (`end` runs in
`finally`), so every completed guess is in one of the two. The bound per worker is now exact; across N workers in all it remains at
most 5 × N simultaneous guesses on one name (ACCESS_REVIEW_FIXES_0972_INCREMENT.md, known limits).

## Verification

- The race test ran 30 times in a row locally without a failure after the fix.
- Whole suites: `docs/evidence/signinrace-0973.json` (Python on SQLite and on a local PostgreSQL server with retained log, JavaScript,
  contracts, browser).
