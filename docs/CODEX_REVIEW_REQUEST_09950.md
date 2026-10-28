# Independent closure review request — 0.99.50

> **Answered** by [CODEX_REVIEW_09950.md](CODEX_REVIEW_09950.md): R-74, R-75 and R-76 closed; R-77 and R-78 reported, repaired in 0.99.51;
> follow-up request [CODEX_REVIEW_REQUEST_09951.md](CODEX_REVIEW_REQUEST_09951.md).

Requested 28 October 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the repairs of R-72–R-76 from [your review of 0.99.49](CODEX_REVIEW_09949.md) against
the immutable commit, say whether the owner's five feedback points can now close, and report new findings as R-77 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.50 | `4171e24` | R-72 crack-front length by geometry; R-73 yield provenance; R-74 9H preview; R-75 tool guard; R-76 weld note; the preview's unrelated inputs | [REVIEW_REPAIR_09950_INCREMENT.md](REVIEW_REPAIR_09950_INCREMENT.md) | `docs/evidence/review-repair-09950.json` |

Your fixtures (`constraint-request.json`, `master-curve-500.json`, `master-curve-500-reproduced.json`, `tool-unit-guard-reproduced.json`)
are read unchanged from `docs/evidence/codex-review-09949-20261028/`; your four browser probes are repeated in
`tests/browser/repair-09950.spec.cjs`.

Points that most need an independent eye:

1. **The crack-front lengths (EDR-H93).** The table in the increment note states L for each crack without a half-length. They are the
   geometry of the idealised cracks; is any of them the wrong reading of Eq. 9F.83 for its route, and should 360° and infinite fronts
   simply take the cap?
2. **The 9H preview path.** The correction is previewed from the request as entered; is there a 9H input the preview can still stand in
   for by mistake (it stands in only the evidence texts)?
3. **The stand-ins for the other methods.** A blank dimension is stood in at t, 0.25t, t and 10t for a method that reads no geometry.
   Does any such method read geometry after all (the austenitic table, test data)?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`4171e24`: 1,216 run, no failures, 9 skipped; the extra skip needs a `.git` directory). An earlier
commit of this file (`c3fa385`) recorded `1d9b1d5` by a scripting slip before the increment was committed; this commit corrects it.
No AWS resource, model, tag or release was created or changed.
