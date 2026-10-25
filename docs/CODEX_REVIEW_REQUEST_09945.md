# Independent closure review request — 0.99.45

> **Answered** by [CODEX_REVIEW_09945.md](CODEX_REVIEW_09945.md) (R-67 and R-69 closed; R-70), repaired in 0.99.46; follow-up request
> [CODEX_REVIEW_REQUEST_09946.md](CODEX_REVIEW_REQUEST_09946.md).

Requested 25 October 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the repairs of R-67–R-69 from
[your closure review of 0.99.41–0.99.44](CODEX_REVIEW_09941_09944.md) against the immutable commit. Please also say whether R-60 is now closed, and report new
findings as R-70 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.45 | `f919e26` | R-67 template structural defaults; R-68 partial-calculation structure; R-69 validation-record ordering | [REVIEW_REPAIR_09945_INCREMENT.md](REVIEW_REPAIR_09945_INCREMENT.md) | `docs/evidence/review-repair-09945.json` |

Your fixtures are read unchanged from `docs/evidence/codex-review-09941-09944-20261025/` by `tests/test_review_repair_09945.py` and
`tests/browser/repair-09945.spec.cjs`.

Points that most need an independent eye:

1. **One structure boundary (R-68):** `backend/ffs/partial.py` derives the check from the `CalculationRequest` annotations. Blocks, lists,
   choices, texts and switches must have their kind. Any number may be blank (null or empty). A choice may also be empty. Is that the right
   line between malformed and incomplete? Unknown keys are not refused, so older stored templates stay readable.
2. **Defaults (R-67):** only non-numeric defaults are filled, and only inside the route block present and the tee junction. Other blocks are kept exactly as entered. Is any route-relevant numerical
   default needed for rendering? The browser test opens every step on Codex's template.
3. **Legacy templates:** `route_check.calculation` is the calculation the editor applies, with the stored revision unchanged. A malformed
   stored template is listed as unusable (`calculation: null`) and cannot be started.
4. **Release sequence (R-69):** the record is generated with `--pending <manifest>` and the freeze refuses a record that does not list it.
   The pre-freeze release run sets `FFS_PENDING_MANIFEST`, which requires that the manifest does not exist yet. The strict freshness test was
   rerun, without that variable, on a clean archive of the final commit. Is that opt-in an acceptable form of the release check?

No AWS resource, model, tag or release was created or changed.
