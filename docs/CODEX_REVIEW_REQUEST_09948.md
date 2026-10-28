# Independent review request — 0.99.48

Requested 25 October 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the repair of your finder finding ("crack" returns zero results,
`docs/evidence/codex-finder-crack-20261025/`) against the immutable commit, and report new findings as R-72 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.48 | `34929b3` | Finder: generic words alone use the confirmed facts or list the routes; R-67 browser test synchronised | [FINDER_GENERIC_09948_INCREMENT.md](FINDER_GENERIC_09948_INCREMENT.md) | `docs/evidence/review-repair-09948.json` |

Points that most need an independent eye:

1. **Listing every route for "crack" with no facts.** Is a list of every route with the component question better than a prompt with no
   results? Not-implemented routes are listed after the startable ones, labelled unsupported.
2. **Generic set.** "stress" and "assessment" are generic too, so "stress" alone now lists the routes. "weld" is not affected, because it
   expands to specific words (residual, fillet).
3. **Mixed queries.** A generic word with a specific word that matches nothing still finds nothing ("crack xyzzy"). Should that case also
   fall back to the facts?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`34929b3`: 1,198 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Three earlier
full browser runs failed on a machine that slept or had a full disk; they are kept beside the frozen run as `browser-run-slept-*.log`.
No AWS resource, model, tag or release was created or changed.
