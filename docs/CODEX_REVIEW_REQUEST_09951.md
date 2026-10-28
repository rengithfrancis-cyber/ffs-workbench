# Independent closure review request — 0.99.51

> **Answered** by [CODEX_REVIEW_09951.md](CODEX_REVIEW_09951.md): R-77, R-78 and R-73 closed; R-79 and R-80 reported, repaired in 0.99.52;
> follow-up request [CODEX_REVIEW_REQUEST_09952.md](CODEX_REVIEW_REQUEST_09952.md).

Requested 28 October 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review the repairs of R-77 and R-78 from [your closure review of 0.99.50](CODEX_REVIEW_09950.md)
against the immutable commit, say whether R-72, R-73 and the owner's material point can now close, and report new findings as R-79 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.51 | `8133222` | R-77 Eq. 9F.83 read literally, bolts and nozzle corners refused; R-78 the yield link only while recorded | [REVIEW_REPAIR_09951_INCREMENT.md](REVIEW_REPAIR_09951_INCREMENT.md) | `docs/evidence/review-repair-09951.json` |

Your bolt sweep (`bolt-length.json`) is read unchanged from `docs/evidence/codex-review-09950-20261028/`; your two closure probes are
repeated in `tests/browser/repair-09951.spec.cjs`.

Points that most need an independent eye:

1. **The literal reading (EDR-H94).** 2c is taken as the flaw's length at the surface it breaks: the surface chord for a straight bar
   front, 2a for a semi-circular one, the circumference for 360° cracks. Each is marked pending PE confirmation and warned on the run.
   Is refusing bolts and nozzle corner cracks, rather than offering a reading, the right standing until the PE decides?
2. **The ring surface.** An internal ring's crack is read at the inside surface, an external ring's at the outside, from `RingOptions`.
3. **The link rule.** Only a prefill links; any entry unlinks; load and conversion start unlinked. Is there a path that re-links without
   a method selection?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`8133222`: 1,222 run, no failures, 9 skipped; the extra skip needs a `.git` directory). The first full
browser run failed once in `comments.spec.cjs` (a reply not rendered within 10 s), which passed 3/3 alone and in the frozen rerun; the same
test did this once during 0.99.48, so it may deserve a synchronisation fix of its own (`browser-run-first.log`).
No AWS resource, model, tag or release was created or changed.
