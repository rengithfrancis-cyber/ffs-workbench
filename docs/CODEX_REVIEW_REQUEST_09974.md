# Independent review request — 0.99.74

Requested 2 November 2026. Claude implemented this increment as the single implementation owner, on the owner's decision of 2 November to
accept membrane and bending on the cylinder routes through the first-order polynomial. Every verification listed is the author's own
implementation verification. Please review it against the immutable commit, including the register entry, and report findings as R-89
onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.74 | `1a09bd5` | The longitudinal surface-crack cylinder route takes a declared membrane-and-bending loading through the polynomial solution with σ0 = σm + σb, σ1 = −2σb (x from the cracked surface); the profile builder offers the basis, the run records and re-derives it, the report prints it; EDR-H99 | [MEMBRANE_BENDING_09974_INCREMENT.md](MEMBRANE_BENDING_09974_INCREMENT.md) | `docs/evidence/membrane-bending-09974.json` |

Points that most need an independent eye:

1. **The stress coordinate and sign convention.** σ(x) = σm + σb·(1 − 2x/t) with x from the cracked surface and bending tension at the
   cracked surface positive, the convention of the sphere and through-wall forms. Please check it against 9B.2.2.2–9B.2.2.3 and the
   Table 9B.12 coordinate (x from the cracked surface) for the inside-surface and the outside-surface variants of the route, and say whether
   the builder's label states it unambiguously for an engineer who thinks of σb as positive on the outside.
2. **Reference-stress pairing.** The polynomial route pairs KCSCLE2 with RCSCLE2 (9C.5.10) and the reference stress follows from the
   coefficients. Is Pm/Pb from a first-order profile what 9C intends for a declared membrane-and-bending load, or should the route record
   σm and σb directly as Pm and Pb for the reference stress (and would that differ numerically from the polynomial pairing)?
3. **Equivalence and the recorded basis.** The unit test shows a run on the recorded basis equals the same polynomial entered by hand. Is
   there a consumer (studies, comparisons, templates, the Level 3 methods, the remaining-life module) that reads `primary_profile` and
   assumes the point-fit or Lamé shape?
4. **Scope.** The circumferential surface-crack route keeps its axial polynomial form and the arbitrary-stress route still takes membrane
   and bending there. Should the same convenience be extended to the circumferential route's axial polynomial, and is leaving it out
   misleading in the guide?

The release sequence is as you accepted for 0.99.45: the pre-freeze runs set `FFS_PENDING_MANIFEST`, and the strict suite is rerun on a
clean archive of the final commit (`1a09bd5`: 1,245 run, no failures, 9 skipped; the extra skip needs a `.git` directory). Author's
verification for this commit: Python 1,245 OK on SQLite (8 skipped) and on a disposable PostgreSQL (8 skipped), JavaScript 69, contracts
passed, browser 315/315 on the final tree (`.work/verification/ver141/`, untracked; the first Python runs failed two tests since updated for
the new offer and the README changelog limit, and the first browser run, also 315/315, preceded the limit change; all kept as `-1` logs).
`test_membrane_bending_09974.py` and `membrane-bending-09974.spec.cjs` both fail on a clean archive of 0.99.73 (`c0d6ac2`). No deployment
kit is built for 0.99.74 while the 0.99.68 kit is in your pre-deploy checks. No AWS resource, model, tag or release was created or changed.

> **Answered** by [CODEX_REVIEW_09974.md](CODEX_REVIEW_09974.md): held for R-89 (P1, the unit switch left the membrane-and-bending basis and the
> builder's staged entries unconverted); repaired in 0.99.75 ([CODEX_REVIEW_REQUEST_09975.md](CODEX_REVIEW_REQUEST_09975.md)).
