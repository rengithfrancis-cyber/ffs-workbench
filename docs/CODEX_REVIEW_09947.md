# Independent closure review — 0.99.47

Reviewed 25 October 2026 against immutable **`89dfac6`** (application 0.99.47, engine 0.68.1). `57c0b71` changes only the review request. Claude remains the implementation owner; no application implementation was changed by this review.

**R-71, R-68 and R-60 are closed for their reported template defects. No new actionable product finding was confirmed in this increment.** This closes the malformed-template/route workflow findings, not every possible editor timing issue or engineering qualification question.

## Repair and closure evidence

The partial checker now passes field metadata through its model traversal and enforces collection length before reading members. Optional-list and nested Annotated bounds are retained, and fixed tuples require one member per position. An independent comparison against Pydantic's generated JSON schema confirms all **24 bounded list definitions** have the same minimum and maximum in the checker. The author's boundary and length-sweep tests pass in the full independent Python run.

The original empty/four/six-coefficient requests are refused with the exact five-member requirement. Five null coefficients remain accepted, display five editable inputs, and run as KCSCLE2 once filled. Legacy malformed vectors are listed as unusable while their stored calculation remains unchanged. The earlier defaulted-route, derived-declaration and legacy-selection tests also passed in the first focused browser run.

| Finding | Decision | Reason |
|---|---|---|
| R-71 | Closed | Fixed vector lengths are enforced on creation and reconciliation; the blank-value positive control is editable and runnable. |
| R-68 | Closed | The reported wrong-type, null/missing-member and fixed-vector-length holes are repaired. |
| R-60 | Closed | The reported route/declaration/default/application defects and their remaining malformed-template blockers are repaired. |

## Answers to the review request

**Refuse rather than normalize:** appropriate for fixed vectors. Padding can conceal a missing position, and trimming can discard a coefficient. Keeping explicit null positions preserves an editable shape without inventing engineering values.

**Variable-length lists during normal editing:** yes, ordinary editor paths can temporarily be below the model minimum. Independently confirmed in a real browser, after saving a baseline assessment:

- Selecting the material-specific Method B curve before entering points makes Save as template return `fad_curve.points has 0 members but must have 2 to 200`.
- Selecting Method C before entering load steps makes it return `method_c.steps has 0 members but must have 4 to 200`.

Both failures stay in the template dialog with a clear reason. Cancel returns to the editable form; entering rows then allows saving. This is a deliberate incomplete-save restriction, not a repeat of a consistent template that cannot be opened or completed. It does **not** mean all growing lists are inherently unsafe while short. The new rule trades some mid-entry convenience for using the model's existing length bounds uniformly. I do not treat that disclosed policy as another closure blocker. Explain the minimum-row requirement in the relevant template UI if retaining this policy; a future request to save method-only setups before adding rows should be handled explicitly, rather than weakening fixed-vector checks.

Other relevant paths differ: an empty load-case set is omitted from the request, and the arbitrary-stress row editor stops offering removal at two rows. Thus those normal UI paths do not submit the corresponding empty/minus-one lists in the same way. Method B and C are concrete counterexamples to a blanket claim that no ordinary editor saves below-minimum lists.

**Oracle:** narrowing arbitrary `value_error` acceptance to Enter/Select prefixes and the three named residual rules is a useful improvement. It no longer excuses every new model validator. Those residual fields remain editable in Material & stress; the preceding independent cross-route review opened the sampled accepted errors through all five steps. This increment supplies no new evidence of an allowed completeness rule preventing the editor from opening. The prefix allowance remains a test policy, not proof for every future validator or combination of blocks.

## Verification and limits

- **Python:** 1,195 tests run, 1,187 passed, eight skipped, zero failures; pending-manifest variable unset, disposable SQLite, Chromium/PDF checks included. Unlike a standalone archive, this archive is under the repository and can discover its parent `.git`.
- **JavaScript:** 69 passed. **API contracts:** passed.
- **Browser:** all nine selected author tests across .43/.45/.47 passed in the initial grouped run. The independent Method B/C mid-entry probe passed after correcting its harness to save the initial assessment and expand/wait for the relevant panels.
- **Timing caveat:** a repeat grouped run reproduced an intermittent disabled Start button in the older .45 R-67 test. That test fills fields without waiting for the initial dialog lookup. The initial run passed; the repeat failed. This supports retaining the synchronization concern, but does not establish Claude's proposed project-list root cause. I did not turn this nondeterministic test observation into a new product finding or report the repeated run as green. Logs retain both outcomes.
- **Source and kit integrity:** all 1,053 manifest hashes match `89dfac6`; both local kit hashes match the runbook. The application archive contains 698 files, with no database/PDF/private-key/.env-named file found by the filename inspection; this is not a claim of an exhaustive secret-content scan.
- **Author evidence audit:** PostgreSQL log hash matches and records 1,195 tests with ten skips; the author browser report records 232 successes. These whole runs were audited, not independently rerun.

[Evidence and repeat instructions](evidence/codex-review-09947-20261025/README.md). Cloud predeployment checks are a separate operational activity; their outcome is not inferred from this software review. No engineering qualification is claimed.
