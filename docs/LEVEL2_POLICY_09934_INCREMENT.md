# Literal Level 2 eligibility (9.4.3.1) — application 0.99.34

Application **0.99.34**, engine 0.62.0 (unchanged), applicability register **0.22.0**, schema 14, coverage inventory **2.0.30**.
Package P1 of [the partial-completion plan](CLAUDE_PARTIAL_COMPLETION_PLAN.md). Register row EDR-H73. Closes the partial entry
`clause:9.4.3.1` (25 partial entries remain). Implementation verification by the implementing author, not independent review.

## Decision

9.4.3.1 (PDF 469 / printed 9-15) says the Level 2 Assessment applies to components and loading conditions satisfying 9.2.2(e)(1),
which 9.2.2(e) introduces as Level 1 limits (PDF 457). The owner decided on 24 October 2026 to apply the cross-reference
**literally**: a component outside any 9.2.2(e)(1) limit is not eligible for a Level 2 Assessment and needs a Level 3 Assessment
(9.4.4). This is a recorded project policy pending PE confirmation, not an issued interpretation; the official 2023 errata does not
address it and the drafted committee inquiry was not sent.

## Behaviour

| Item | Before | Now |
|---|---|---|
| The (e)(1) rows (R/t ≥ 5, t < 1.5 in / 38 mm, 2c ≤ 8 in / 200 mm, Lmsd ≥ 1.8√(Dt), and the route-specific rows) | Kind `source_interpretation`, "interpretation unresolved" | Kind `level_2_eligibility`; a failed row says Level 2 does not apply and Level 3 is required |
| One verdict | None | `level_2_eligibility.state`: **eligible**, **not_eligible** (`required_level: 3`), **indeterminate** (a limit not recorded, e.g. Lmsd) or **not_applicable** (the run carries the Level 3 record, or is declared Level 1 — 9.4.2.3 keeps its own row). A `level2_eligibility` check states it |
| Level outcome | Level 2 criterion only | For a not-eligible Level 2 run: "Level 2 does not apply … a Level 3 Assessment (9.4.4) is required. The Level 2 FAD result is shown for information only", actions "Perform a Level 3 Assessment"; an indeterminate run says eligibility is not established |
| Calculation | Not blocked | Still not blocked: source reproductions such as the Demethanizer Level 2 cases (t > 1.5 in, Lmsd = 0) run and are labelled outside the Level 2 limits |
| Report, UI | "Interpretation unresolved" | The applicability summary lists the verdict ("not eligible; Level 3 required"); the Applicability tab note states the policy |

The limits themselves and their units are unchanged (each unit system uses its printed value: 38 mm vs 1.5 in).

## Tests

`tests/test_eligibility.py::LiteralLevel2PolicyTests`: each limit on both sides and exactly at it drives the verdict and the level
outcome; US and SI agree away from the printed rounding; an unrecorded Lmsd is indeterminate; Level 1 or a Level 3 record takes the
Level 2 verdict out. The Demethanizer reproduction keeps identical numbers and now reports Level 3 required (Python and browser).

## Not done

PE confirmation of the policy; a committee interpretation would supersede it. Stored records keep the register version and wording
they were saved with.
