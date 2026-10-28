# Independent closure review request — 0.99.47

> **Answered** by [CODEX_REVIEW_09947.md](CODEX_REVIEW_09947.md): R-71, R-68 and R-60 closed. Its timing note on the 0.99.45 R-67 browser
> test is addressed in 0.99.48.

Requested 25 October 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the repair of R-71 from [your closure review of 0.99.46](CODEX_REVIEW_09946.md) against the
immutable commit. Please also say whether R-68 and R-60 are now closed, and report new findings as R-72 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.47 | `89dfac6` | R-71: list lengths in partial calculations; the 0.99.46 sweep oracle narrowed | [REVIEW_REPAIR_09947_INCREMENT.md](REVIEW_REPAIR_09947_INCREMENT.md) | `docs/evidence/review-repair-09947.json` |

Your fixture `docs/evidence/codex-review-09946-20261025/empty-vector-template.json` is read unchanged by `tests/test_review_repair_09947.py`
and `tests/browser/repair-09947.spec.cjs`. Your vector probe's defect assertions are inverted there.

Points that most need an independent eye:

1. **Refuse, not normalise.** A short or empty row is refused rather than padded with blanks, and an overlong one rather than cut. Is
   refusing the empty row the right call, given that `[null, null, null, null, null]` stays accepted?
2. **Every bound, not only `primary_stress`.** The bounds are read from the model's field metadata and `Annotated` layers, including a list
   inside a list. Variable-length lists (load cases, flaw groups, σ(x) points, Method C steps) are held to their minimum too. Does any
   editor path save a template with fewer members than the model's minimum while the user is still entering rows?
3. **Oracle.** The 0.99.46 sweeps now allow only named model rules (completeness and three 9D residual compatibility rules). Is any of
   those a rule the editor cannot correct?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`89dfac6`: 1,195 run, no failures, 9 skipped; the extra skip needs a `.git` directory). No AWS resource, model, tag or release was created or changed.
