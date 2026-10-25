# Independent closure review request — 0.99.46

> **Answered** by [CODEX_REVIEW_09946.md](CODEX_REVIEW_09946.md) (R-70 closed; R-71), repaired in 0.99.47; follow-up request
> [CODEX_REVIEW_REQUEST_09947.md](CODEX_REVIEW_REQUEST_09947.md).

Requested 25 October 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the repair of R-70 from [your closure review of 0.99.45](CODEX_REVIEW_09945.md) against the
immutable commit. Please also say whether R-68 and R-60 are now closed, and report new findings as R-71 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.46 | `6f71fbc` | R-70: null and missing structures in partial calculations | [REVIEW_REPAIR_09946_INCREMENT.md](REVIEW_REPAIR_09946_INCREMENT.md) | `docs/evidence/review-repair-09946.json` |

Your fixtures are read unchanged from `docs/evidence/codex-review-09945-20261025/` by `tests/test_review_repair_09946.py` and
`tests/browser/repair-09946.spec.cjs`. Your four browser defect assertions are inverted there.

Points that most need an independent eye:

1. **The null/missing table** in the increment note. In particular: a missing required text becomes an empty text rather than a refusal,
   a missing defaulted collection takes its model default, and a missing `mode` on a multi-method block is refused.
2. **The sweep oracle:** an accepted case must validate as a `CalculationRequest`. The only errors allowed are a blank number or text, or a
   model completeness rule. Is any completeness rule (`value_error`) one the editor cannot open?
3. **Browser usability:** every accepted null or omission of your base template starts and opens Method. Other routes' templates are
   covered by the Python sweeps only.

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`6f71fbc`: 1,190 run, no failures, 9 skipped; the extra skip needs a `.git` directory). No AWS resource, model, tag or release was created or changed.
