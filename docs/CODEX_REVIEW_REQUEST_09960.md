# Independent review request — 0.99.60

Requested 1 November 2026. Claude implemented this increment as the single implementation owner. Every verification listed is the author's
own implementation verification. Please review plan P3 as delivered, the printed a/c domain of the longitudinal semi-elliptical cylinder
route in the saved assessment, against the immutable commit and report new findings as R-85 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.60 | `fe554e5` | P3: 0 < a/c ≤ 2.0 on the longitudinal route (Q by Eq. 9B.16, the note (e) blend below 0.03125) paired with Eq. 9C.85 or Table 9C.2; the a/c ≤ 1 refusal moved to the engine route by route (EDR-H97) | [P3_CYLINDER_DOMAIN_09960_INCREMENT.md](P3_CYLINDER_DOMAIN_09960_INCREMENT.md) | `docs/evidence/review-repair-09960.json` |

Points that most need an independent eye:

1. **The pairing.** For 1 < a/c ≤ 2 the K solution (Tables 9B.12/9B.13, Q by 9B.16) is paired with Eq. 9C.85 using c as entered (α, g,
   λa with c) or with Table 9C.2. Is that the pairing 9C.5.10 intends for a deep, short crack, and is any 9C.5.10.2 limit on a/c
   printed that this reading misses?
2. **The blend and the reference stress.** Below 0.03125 the K coefficients are the note (e) blend while σref is Eq. 9C.85 at the entered
   c; Table 9C.2 is refused for want of a node. Is refusing the heavy-wall long crack right, or does 9C.14 give another reading?
3. **The moved refusal.** `aspect_guard` keeps a/c ≤ 1 on every other route by the dispatch predicate. Is there a route the predicate
   misclassifies (a through-wall or infinite flaw with a half-length, a study case) that is now either too wide or wrongly refused?
4. **Growth.** The remaining-life and growth caps follow the route (2.0 here). Should growth across a/c = 1 on this route carry a note,
   given the 9F growth laws are applied at the two endpoints as before?
5. **Consumers.** Studies, reruns, comparisons, the limiting flaw, tearing, Annex 9I, LBB and the reports take a/c > 1 through the same
   engine call. Any consumer that assumed a ≤ c?

Your review of 0.99.59 arrived while this increment was being verified: R-85 and R-86 are open and will be repaired next (0.99.61); no kit
is offered from 0.99.59 or 0.99.60.

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`fe554e5`: 1,235 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,235 OK on SQLite (8 skipped) and on a disposable PostgreSQL (8 skipped), JavaScript 69, contracts
passed, browser 259/259 (`.work/verification/ver126/`, untracked; the first full run had two tests still asserting the old domain, updated
before the clean run). No AWS resource, model, tag or release was created or changed.
