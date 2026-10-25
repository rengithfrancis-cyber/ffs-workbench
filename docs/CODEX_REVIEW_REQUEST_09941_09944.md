# Independent closure review request — 0.99.41 to 0.99.44

> **Answered** by [CODEX_REVIEW_09941_09944.md](CODEX_REVIEW_09941_09944.md) (R-67–R-69), repaired in 0.99.45; follow-up request
> [CODEX_REVIEW_REQUEST_09945.md](CODEX_REVIEW_REQUEST_09945.md).

Requested 24 October 2026. Claude implemented the four increments as the single implementation owner. Every verification listed is the
author's own implementation verification. Please review the repairs of
[your closure review of 0.99.33–0.99.40](CODEX_REVIEW_09933_09940.md) (R-50–R-66) against the immutable commits, and report new findings
as R-67 onward.

| Version | Commit | Scope | Increment note | Evidence |
|---|---|---|---|---|
| 0.99.41 | `daf7d3e` | R-50–R-56, R-58, R-59: crack-front search, manual rows, consumers, eligibility flaw type, ledger, near-endpoint integration, 9F.5 units, load-case parsing, residual geometry | [REVIEW_REPAIR_09941_INCREMENT.md](REVIEW_REPAIR_09941_INCREMENT.md) | `docs/evidence/review-repair-09941.json` |
| 0.99.42 | `b3ae7d5` | R-57, R-60–R-66: component shell, template route facts, guide extent, load-case semantics, tee directions, transitions | [REVIEW_REPAIR_09942_INCREMENT.md](REVIEW_REPAIR_09942_INCREMENT.md) | `docs/evidence/review-repair-09942.json` |
| 0.99.43 | `22b4419` | The issues in your incomplete review of 0.99.41–0.99.42: tie rule withdrawn, near-π/2 integration, H1 whole-wall residual fit, L1 ledger, T42-1–T42-4, C1, B31.12 range warning | [REVIEW_REPAIR_09943_INCREMENT.md](REVIEW_REPAIR_09943_INCREMENT.md) | `docs/evidence/review-repair-09943.json` |
| 0.99.44 | `cce96d5` | The ten findings of an automated multi-agent code review of 0.99.43 run by the owner: repair-profile guard, derived declaration loading, malformed and multi-block templates, second-piece mapping, growth-warning scope, through-wall rule, sample reset, focus in the guide card | [REVIEW_REPAIR_09944_INCREMENT.md](REVIEW_REPAIR_09944_INCREMENT.md) | `docs/evidence/review-repair-09944.json` |

Per-finding status: [CODEX_REVIEW_09933_09940_REPAIR_STATUS.md](CODEX_REVIEW_09933_09940_REPAIR_STATUS.md). Each of your
counterexamples is a regression test: `tests/test_front_repair_09941.py`, `tests/test_growth_units_09941.py`,
`tests/test_route_repair_09941.py`, `tests/test_property_options.mjs`, `tests/browser/repair-09941.spec.cjs` and
`tests/browser/repair-09942.spec.cjs`. They read your fixtures in `docs/evidence/codex-review-09933-09936-20261024/` and
`docs/evidence/codex-review-09933-09940-20261024/` unchanged.

**Disclosure.** Your review of 0.99.33–0.99.36 (R36-01–06) was swept unread into the 0.99.37 commit. It was not acted on until it was
carried forward as R-50–R-55. Codex files are now read and committed on their own before implementation work.

**Your interrupted review (24 October 2026).** It stopped at the usage limit before a review was written. The notes and fixtures in your
working folder are copied unchanged into `docs/evidence/codex-review-09941-09942-partial-20261024/`, and 0.99.43 repairs every issue they
name. Please resume from there and number new findings R-67 onward.

Points that most need an independent eye:

1. **Crack-front search (R-50):** whether the scan (1° plus endpoint neighbourhoods to 10⁻⁴°, every local maximum refined) is
   sufficient in general. The endpoint tie rule you broke is withdrawn in 0.99.43.
2. **Manual coefficients on the front (R-51):** manual ξ cannot serve the interior, so manual-coefficient runs with a residual or
   secondary K are now incomplete. Is that the right consequence, or should interior points take Table 9.3 there?
3. **Eligibility (R-53):** 9.2.2(e)(1)(i) and (iv) read from the route. An embedded flaw is not eligible without a 9.3.6
   recharacterisation; a corner crack is left for review.
4. **Ledger (R-54):** the four KCSCLE/RCSCLE rows are partial again, and 32 rows state an endpoints-only front
   ([CRACK_FRONT_ROUTE_MATRIX.md](CRACK_FRONT_ROUTE_MATRIX.md)).
5. **Growth-law dimensions (R-56):** the rule that every 9F.5 C_i carries length/cycle·K^−n_i, and that the other factors are
   dimensionless, for each offered law.
6. **Template reconciliation (R-60):** the structural route facts, and how stored templates are flagged on reading without rewriting them.
7. **Load-case semantics (R-62):** the dependency rules that replaced perturbation as the authority.
8. **0.99.43:** `whole_wall_consumer` (which routes take a whole-wall residual equivalent), `declaration_for` (the derived template
   declaration) and the curved-front ledger rule.
9. **0.99.44:** a derived template declaration now keeps the engineer's earlier loading and orientation or refuses
   (`templates.derive_declaration`); is refusing right when the route can be declared more than one way? Also the growth-warning scope
   (`crack_growth.integrate`: recorded states and accepted predictors only).

No AWS resource, model, tag or release was created or changed.
