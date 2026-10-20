# Review and issuance design (enterprise review E-04) — for the PE and platform review

19 October 2026. Prepared by Claude as implementation owner for the two Professional Engineers and the owner, per
[ENTERPRISE_START.md](ENTERPRISE_START.md) task 3. It answers finding **E-04** of [the enterprise review](CODEX_ENTERPRISE_REVIEW_0960.md):
"accepted" did not establish independent engineering review. Part of it is implemented in application **0.98.0**
([REVIEW_INDEPENDENCE_0980_INCREMENT.md](REVIEW_INDEPENDENCE_0980_INCREMENT.md), EDR-H37); the rest is a proposal that needs the
PEs' decisions before it is built. Nothing here is PE-approved yet. E-04 stays open until the whole design is implemented and
independently checked.

## 1. Four things the application keeps apart

| Term | Meaning in the Workbench | Who owns it |
|---|---|---|
| **Numerical outcome** | The calculated point against the FAD, the ratios, the governing case. The engine's disposition is always `not_evaluated` (EDR-H03). | The engine (deterministic, fingerprinted) |
| **Engineering review** | Append-only events on an immutable record: submitted, reviewed, returned, accepted, each with a named account, notes and a disposition for every open review flag (0.82.0, EDR-H19). | Checker and approver accounts |
| **Engineering conclusion** | The assessing engineer's statement about the component (fit for service, re-rate, repair, monitor…). **Not implemented**: the Workbench records no conclusion today. | The engineer, under their own professional responsibility |
| **Issuance** | A deliverable sent outside the firm: fixed bytes, bound to an exact record, engine, data, review state and policy revision. **Not implemented**: today every report is a rendition "not an issued deliverable" (0.96.1). | The firm (approver or an issuer role) |

An accepted review is therefore a statement about the *record* (inputs, basis, evidence, method choice), not about the equipment.
The design keeps that rule; a PE seal, a legal electronic signature or equipment acceptance are not claimed anywhere.

## 2. Roles and actions

Account roles today: **author**, **reviewer**, **approver** (0.84.0). The approver also administers accounts and the policy.

| Action | Who may do it | Rule |
|---|---|---|
| Save a run, tool run or study | Any signed-in account | The saver becomes the record's **author** (from the audit log, 0.98.0) |
| Submit for review | Any account | Allowed for the author |
| Review (`reviewed`) or return (`returned`) | reviewer, approver | **Not the author** (0.98.0, unless the policy's rule is `none`) |
| Accept (`accepted`) | approver | **Not the author**; every open flag dispositioned; evidence flags not "as is" (0.98.0) |
| Issue (proposed) | approver, or a separate **issuer** role if the PEs want it | Only an accepted record; see §5 |
| Administer accounts and policy | approver today | Proposed: a separate **administrator** role, so that account administration does not confer engineering acceptance (see [FIRM_ACCESS_DESIGN.md](FIRM_ACCESS_DESIGN.md) §4) |

## 3. Independence — implemented in 0.98.0

The workspace policy carries a **review independence** rule (field `review_independence`, policy revision kept as an append-only history):

| Rule | Meaning | Default |
|---|---|---|
| `author_approver` | The account that saved the record cannot review or accept it. | **Yes** — also for policy revisions written before 0.98.0 and for the default policy |
| `author_checker_approver` | As above, and acceptance needs a prior `reviewed` event by a third account (neither the author nor the accepting approver). | Set by the approver when the firm's procedure requires three signatures |
| `none` | Single-engineer workspace: self-review is allowed and every such event is recorded as "by the account that saved the record". | Explicit choice only |

Every review event records the check it passed (`independence`: rule, verified yes/no, author account, checker account under the
stricter rule, and a sentence), and the engineering report prints it in the Engineering Review band. Three cases are recorded as
**not verifiable** rather than refused: an open workspace (typed reviewer name), a record saved before accounts existed, and a record
saved in an open workspace that later gained accounts. Reports say so. The hosted PE evaluation runs with accounts, so every record
saved there is attributable.

Refusals are HTTP 403 and name the rule: "You saved this record; the workspace policy … requires another engineer to accept it" or
"… requires a review by a third engineer … before acceptance; none is recorded". The review card shows the rule in force and warns
the author before they try.

**Why default-on.** The enterprise review reproduced a self-acceptance on the frozen build (HTTP 201). A default that requires nothing
would leave every new workspace open to the same event. The cost is that a one-person workspace must set `none` deliberately, and
reports then say so.

## 4. Review flags: evidence versus confirmation — implemented in 0.98.0

A flag is the product's reading of what the record still owes before an engineer can rely on it (0.81.0, EDR-H18). From 0.98.0
each flag has a **kind**:

| Code | STEP | Kind | Why | Allowed dispositions |
|---|---|---|---|---|
| `residual_not_sourced` | 2 | evidence | 9.3.4.3(c): residual stress at a weld is determined by Annex 9D or recorded data | justified (state the evidence) · needs change |
| `residual_zero` | 2 | evidence | 9.3.4.3(c): residual stress shall be included unless remote from welds | justified · needs change |
| `load_evidence_missing` | 1 | evidence | 9.3.4: loads and stress analysis basis are not recorded | justified · needs change |
| `toughness_evidence_missing` | 4 | evidence | 9.4.3.2 STEP 4: supplied toughness without its source | justified · needs change |
| `inspection_evidence_missing` | 5 | evidence | 9.3.6 / STEP 5: flaw dimensions without the inspection basis | justified · needs change |
| `cutoff_entered` | 12 | confirmation | Figure 9.19 note 2: an entered cut-off needs a material basis; a conservative entry may be confirmed | accepted as is · justified · needs change |
| `cutoff_extended` | 12 | confirmation | Figure 9.19 note 3 / 9C.2.5.2(b): the engineer confirms the contained-plasticity analysis | as above |
| `constraint_9h` | 4 | confirmation | 9H.1.2: the engineer confirms the limits of the constraint adjustment | as above |
| `pressure_test_reduction` | 2 | confirmation | 9D.4.2: the engineer confirms the quantified factor | as above |
| `tee_junction_stiffness` | 8 | confirmation | 9B.12.2: the stiffness statement | as above |

Rule: an **evidence** flag cannot be dispositioned `accepted_as_is`. The reviewer either states the evidence in a justification note
(an identified, timestamped, append-only statement that becomes part of the record's review history and prints in the report) or
returns the record so the author saves a new run with the basis recorded. A **confirmation** flag may still be accepted as is,
because the record already carries the engineer's choice and the flag only asks for confirmation.

**Decision for the PEs (D-1).** Codex's review of 0.98.0 recommends the stricter reading (a new saved run with the basis recorded) plus a documented exception path if the PEs need one. Is "justified with a note" an acceptable way to supply a missing mandatory basis at review, or must an
evidence flag block acceptance outright so the basis is recorded on a new run? The second is stricter and is a one-line change; it
would also stop the browser example records (which carry flags by design) from ever being accepted without a basis.
**(D-2)** Is `cutoff_entered` rightly a confirmation flag? **(D-3)** Are there missing flags — for example a Level 2 record without a
recorded applicability check, or a Method B/C/D record without a stated toughness temperature basis?

The workspace policy already lets an approver refuse *saving* a run with open flags (`save_with_open_flags: block`), which the
recommended policy does; under that policy the question above does not arise because nothing with an evidence flag is saved.

## 5. Study and tool-run flags — proposed

Today `flags_for_record` returns no flags for tool runs and studies (0.81.0 scope), so they can be accepted with no disposition.

Proposal:

1. **Case-level request flags.** Derive the request-based flags (`residual_*`, `cutoff_*`, `constraint_9h`, `pressure_test_reduction`,
   `tee_junction_stiffness`) for every case of a study and for a tool run's request, reported per case (`case 3 of 12: residual_not_sourced`)
   and dispositioned once per code (one disposition covers every case that raises it), since a study varies one or two inputs and
   the basis is common.
2. **A recorded basis for tool runs and studies.** Neither record type has a basis (load, material, inspection sources) today, so the
   evidence flags cannot be evaluated. Add the optional basis block of the assessment draft to the tool-run and study save requests
   (schema addition, additive) and evaluate the evidence flags against it. Until then the report states "no basis recorded; the
   evidence flags were not evaluated for this record type" instead of implying a clean record.
3. **Study-specific confirmations.** A study whose cases cross a route boundary (for example a case that leaves the Table 9B.12 range)
   already records a per-case note; add a `case_out_of_domain` confirmation flag so the reviewer confirms how the out-of-domain cases
   are used.

**Decision for the PEs (D-4).** Do tool runs (single-calculator records) need the same review as an assessment, or a lighter
"checked" state? Today they take the full state machine.

## 6. Issuance — implemented in 0.99.0 ([ISSUANCE_0990_INCREMENT.md](ISSUANCE_0990_INCREMENT.md), EDR-H39; D-5–D-8 applied provisionally, pending the PEs)

An **issuance** fixes a deliverable. It is an append-only row bound to everything that produced it:

| Bound to | Source today |
|---|---|
| Record identity and calculation fingerprint | record id, `input_hash` |
| Engine and datasets | `engine_version`, governing-source SHA-256 and dataset fingerprints (`development_versions`) |
| Report bytes | SHA-256 of the HTML and of the PDF produced for the issuance; both stored as bytes (new table, size-limited) |
| Renderer | report template versions (engineering, run, study, tool) |
| Review state | the accepting review event's sequence and the full history length at issuance |
| Policy | policy revision in force and the policy check results at issuance (today they are evaluated at print time; the issuance freezes them) |
| Comments | count of threads and that none is open (or the policy allows open threads) |
| Evidence | the basis fields and, later, attached evidence files with their hashes (E2 evidence storage) |
| People | issuer account, issue date, and the firm's own reference number (free text) |
| Conclusion | the engineer-authored conclusion text (free text, printed verbatim) and the explicit statement that it is the engineer's, not the application's |

Rules proposed:

- Only an **accepted** record can be issued; the issuer must be an approver (or the separate issuer role) and, under the independence
  rule, not the author.
- The issued package prints **ISSUED** with the issuance id, hash, issuer and date in the running footer. Any later print of the same
  record is a **rendition** and says whether its bytes match the issued package (same template and policy revision) or differ.
- An issuance is never edited. A new issuance of the same record **supersedes** the earlier one with a stated reason; both stay
  retrievable, and the superseded package prints SUPERSEDED.
- A re-run (0.91.0) of an issued record under a newer engine is a new record; its comparison table references the issued record.
- The application's disposition stays `not_evaluated` in the issued package. The conclusion is the engineer's text.
- Issuances are visible in the audit log and in the project report ("n issued packages").

**Decisions for the PEs (D-5–D-8).** D-5: who issues — the accepting approver, or a distinct issuer? D-6: must the conclusion be
chosen from a fixed list (fit for service / fit with conditions / not fit / further assessment) plus text, or free text only? D-7:
should issuance require that every comment thread is resolved regardless of policy? D-8: retention — how long must issued bytes be
kept and exportable (this feeds the firm offboarding design in [FIRM_ACCESS_DESIGN.md](FIRM_ACCESS_DESIGN.md) §7)?

## 7. What stays the same

Records never change. Reviews, comments, policy revisions, audit entries and (proposed) issuances are append-only. The engine's
disposition is `not_evaluated`. Unaccepted reports print with a mark or are refused by policy (0.85.0). Identity of a typed reviewer
in an open workspace is not verified and the report says so.

## 8. Delivery plan

| Increment | Content | Evidence |
|---|---|---|
| **0.98.0 (done)**, 0.98.1 fixes R-06/R-07 ([REVIEW_FIXES_0981_INCREMENT.md](REVIEW_FIXES_0981_INCREMENT.md)) | Independence rule with three options, default author–approver; evidence flags cannot be accepted as is; independence recorded on every event and printed | `tests/test_review_independence.py`, `tests/test_reviews.py`, browser `access.spec.cjs`; manifest `docs/evidence/reviewindep-0980.json` |
| 0.98.3 | PE decisions D-1–D-4 applied: flag kinds confirmed or changed; study and tool-run flags (§5 items 1–3); optional basis on tool runs and studies (schema 11, additive) | Focused tests per record type; demo exemplar rule unchanged |
| 0.98.4 | Administrator role separate from engineering approver (with [FIRM_ACCESS_DESIGN.md](FIRM_ACCESS_DESIGN.md) §4) | Access matrix regenerated; role tests |
| **0.99.0 (done)** | Issuance (§6) with stored bytes, supersession and the ISSUED / RENDITION / SUPERSEDED marks; project report lists issuances | `tests/test_issuance.py` (byte identity of the served package, rendition after a policy revision, supersession, refusals), browser `issuance.spec.cjs`; manifest `docs/evidence/issuance-0990.json`; independent review requested |

Codex is asked to review each increment; the PEs are asked to confirm D-1–D-8 in the first working session.
