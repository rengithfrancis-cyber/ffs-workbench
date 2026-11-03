# Independent review request — 0.99.74

Requested 2 November 2026. Claude implemented this increment as the single implementation owner, on the owner's decision of 2 November to
accept membrane and bending on the cylinder routes through the first-order polynomial. Every verification listed is the author's own
implementation verification. Please review it against the immutable commit, including the register entry, and report findings as R-89
onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.74 | recorded below | The longitudinal surface-crack cylinder route takes a declared membrane-and-bending loading through the polynomial solution with σ0 = σm + σb, σ1 = −2σb (x from the cracked surface); the profile builder offers the basis, the run records and re-derives it, the report prints it; EDR-H99 | [MEMBRANE_BENDING_09974_INCREMENT.md](MEMBRANE_BENDING_09974_INCREMENT.md) | `docs/evidence/membrane-bending-09974.json` |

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
clean archive of the final commit. Author's verification and the commit are recorded below once frozen. No deployment kit is built for
0.99.74 while the 0.99.68 kit is in your pre-deploy checks. No AWS resource, model, tag or release was created or changed.
