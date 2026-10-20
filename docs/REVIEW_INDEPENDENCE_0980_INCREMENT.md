# Review independence and evidence flags — application 0.98.0

Application **0.98.0**, engine 0.44.0, schema 10 (unchanged), review record 1.1.0, workspace policy 1.1.0, review flags 1.1.0,
coverage inventory 1.79.0 (version only). No change to calculations or stored records. Implementation verification by the
implementing author, not independent review. This is the first increment against enterprise review finding **E-04**
([CODEX_ENTERPRISE_REVIEW_0960.md](CODEX_ENTERPRISE_REVIEW_0960.md)); the finding stays open until the whole
[review and issuance design](REVIEW_ISSUANCE_DESIGN.md) is implemented and independently checked. EDR-H37.

## What changed

| E-04 observation | Change | Regression check |
|---|---|---|
| The approver who saved a record could immediately record `accepted` with no preceding review (HTTP 201 in the probe) | The workspace policy carries a **review independence** rule: `author_approver` (default, also for policy revisions written before 0.98.0): the account that saved the record cannot record `reviewed` or `accepted` on it; `author_checker_approver`: acceptance also needs a prior `reviewed` event by a third account; `none`: single-engineer workspace, self-review allowed and recorded as such. Refusals are 403 and name the rule. The author is the account of the record's `*_saved` audit entry. | `tests/test_review_independence.py`: author refused for `reviewed` and `accepted`, allowed for `submitted`; checker review verified; third-account acceptance verified and printed; the stricter rule refuses before a third account reviews and ignores the approver's own review; `none` records self-acceptance; open workspace and records saved without an account record "not verifiable"; audit entry carries the rule and outcome. Browser `access.spec.cjs`: the signed-in approver who saved a run sees the warning and the inline refusal, and can still submit. |
| All five open evidence flags could be dispositioned `accepted_as_is` with no justification | Every review flag has a **kind**: *evidence* (`residual_not_sourced`, `residual_zero`, `load_evidence_missing`, `toughness_evidence_missing`, `inspection_evidence_missing`: the record lacks a mandatory basis) or *confirmation* (`cutoff_entered`, `cutoff_extended`, `constraint_9h`, `pressure_test_reduction`, `tee_junction_stiffness`: the engineer confirms a recorded choice). An evidence flag cannot be `accepted_as_is` (422); it is `justified` with a note stating the evidence, or `needs_change`. The review card offers only those two for evidence flags. | `test_an_evidence_flag_cannot_be_accepted_as_is`; `ValidationTests` (the 0.82.0 assertion that used `accepted_as_is` on `residual_not_sourced` now uses `justified`, and the new rule is asserted beside it); browser: exactly one `accepted_as_is` option on the example run (the cut-off confirmation flag). |
| No record of who checked what | Every review event records `independence` (rule, verified, author account, checker account under the stricter rule, and a sentence). The engineering report's Engineering Review band prints it; events before 0.98.0 print "Not recorded". `GET /api/reviews/…` returns the rule in force, the saver and whether the signed-in account is the author, so the card warns before the attempt. | Report assertions in the independence tests; `review_version` 1.1.0 on new events. |
| `flags_for_record` returns nothing for tool runs and studies; no issuance; the account approver also administers | **Not changed.** Proposed in [REVIEW_ISSUANCE_DESIGN.md](REVIEW_ISSUANCE_DESIGN.md) §5, §6 and [FIRM_ACCESS_DESIGN.md](FIRM_ACCESS_DESIGN.md) §4, with the decisions the PEs and the platform owner need to take. | — |

Also in this increment, per [ENTERPRISE_START.md](ENTERPRISE_START.md) task 3: the two design documents for the PE and
platform review, [REVIEW_ISSUANCE_DESIGN.md](REVIEW_ISSUANCE_DESIGN.md) (E-04: roles, independence, flag kinds, study/tool flags,
issuance bound to exact record, engine, data, report bytes, review and policy; decisions D-1–D-8) and
[FIRM_ACCESS_DESIGN.md](FIRM_ACCESS_DESIGN.md) (E-02: one deployment per firm for the pilots with the pooled comparison and costs,
project membership, administrator separate from approver, single sign-in from the load balancer identity, break-glass support
access, onboarding and offboarding, migration; decisions P-1–P-4, M-1–M-2).

## Behaviour change to note

A workspace with accounts whose single approver saves and accepts their own records now gets a 403 on acceptance until the
approver sets the policy's independence rule to `none` (Verification & administration → Policy). The hosted PE evaluation
(owner = approver, both PEs = reviewers) is unaffected for records the PEs save: the owner is not their author. Records the owner
saved there need a PE's review and cannot be self-accepted, which is the intended behaviour. Open local workspaces are unchanged
except that review events and reports now say the separation is not verifiable.

## Known limits

- Independence compares accounts. Two accounts used by one person are not detected; that is an organisational control.
- A record saved in an open workspace or before 0.84.0 has no author account; its reviews record "not verifiable" rather than being
  refused, so legacy records remain reviewable.
- Evidence flags can still be closed by a justification note at review (design decision D-1 asks the PEs whether that is acceptable or
  whether they must block acceptance outright). Tool runs and studies still carry no flags (D-4, design §5).
- No issuance, no engineer-authored conclusion, no administrator/approver split yet (design §6 and the firm access design §4).
- The flag classification (evidence vs confirmation) is a project reading of the clauses cited in the design; PE confirmation needed.

## Verification

Manifest `docs/evidence/reviewindep-0980.json`, every count read from a log kept under `.work/verification/reviewindep-0980/`:
Python on SQLite, Python against a local PostgreSQL server (log and hash in the manifest), JavaScript units, API contracts, the full
browser suite (one new test; the browser fixture now accepts a pattern rule so an expected 403 on a review path is not counted as a page error). The coverage inventory was regenerated for the version stamp only (1.79.0; entries unchanged) and its
integrity hash updated; `docs/PART9_GAP_ANALYSIS.md` regenerated. The access matrix is unchanged (no route added or removed).
