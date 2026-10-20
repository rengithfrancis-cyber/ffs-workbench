# Review fixes for 0.98.0 — application 0.98.1

Application **0.98.1**, engine 0.44.0, schema 10 (unchanged), coverage inventory 1.80.0 (version only). No change to calculations,
stored records, reports or the review rules of 0.98.0. Implementation verification by the implementing author, not independent
review. The fixes answer Codex's independent review of 0.98.0 (commit `2fa915e`), reported on 19 October 2026 by message (no
review note file was written); Codex confirmed the eight focused independence tests pass, that the browser fixture admits only the
expected 403, and that its earlier confirmation of R-01–R-05 stands. E-04 remains open as recorded.

| Finding | Fix | Regression check |
|---|---|---|
| **R-06** (Medium, confirmed by reproduction) — a save committed before its `*_saved` audit entry; if that audit write failed the record stayed with no known author, and the same signed-in author could accept it under the default rule (201 after a simulated audit failure). The same order applied to studies and tool runs. | Two layers. (1) **Atomic attribution:** every save (`POST /api/assessments`, draft runs, studies, tool runs) now writes its `*_saved` audit entry **inside the save's own transaction** (`Store._save_audit`, called by `save`, `save_draft_run`, `save_study` and `save_tool_run` with an `audit` argument the routes supply); a failed audit write rolls the record back, so no record exists without its author. Retried idempotent saves that return the stored record write no entry, as before. (2) **Fail closed:** a record saved after the first account existed (`record.created_at ≥ first account's created_at`) that nevertheless carries no author cannot be reviewed or accepted under the `author_approver` and `author_checker_approver` rules (403: "no author attribution … save it again as a new run"); `submitted` stays allowed and the `none` rule does not require attribution. Records saved before the first account keep the 0.98.0 behaviour ("not verifiable", reviewable). | `AttributionTests.test_a_failed_audit_write_leaves_no_record`: with the audit insert made to fail, an assessment, a tool run and a study save all fail and leave no record and no audit row; a normal save writes the record and its entry together. `test_a_record_without_attribution_saved_after_accounts_fails_closed`: a record inserted without an entry is refused for `reviewed` and `accepted`, allowed for `submitted`, and reviewable under `none`. `LegacyRecordTests`: a record saved before the first account is still reviewable and marked not verifiable. |
| **R-07** (design correction, before single sign-in is built) — [FIRM_ACCESS_DESIGN.md](FIRM_ACCESS_DESIGN.md) said the `x-amzn-oidc-data` header is verified with Cognito's public keys and that logout calls an ALB `/oauth2/logout` endpoint. | The load balancer signs that header, not Cognito: the design now verifies it with the ALB regional public key named by the JWT `kid` (`public-keys.auth.elb.<region>.amazonaws.com/<kid>`) and checks the `signer` ARN against the configured ALB, `exp` and the issuer. Logout now expires the ALB authentication session cookies and redirects to Cognito's `/logout` endpoint; there is no ALB-side logout endpoint. Decision P-3 and the 0.98.x delivery row were reworded. Nothing is implemented; the hosted evaluation still has the recorded two-login/logout gap. | Documentation only; source is [AWS ALB authentication guidance](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/listener-authenticate-users.html). |

**R-08** (Low, design only, Codex review of 0.98.2 on 19 October 2026): the logout step named only cookie shards `-0` and `-1`. The design now expires the configured cookie name with all four possible shards `-0`–`-3`. Codex also confirmed R-06 closed (16 focused tests, PostgreSQL log hashes for 0.98.1 and 0.98.2 match their manifests).

## Pilot rollout note (from the review)

The hosted PE evaluation (0.97.1) has one approver — the owner — and two PE reviewer accounts. After an upgrade to 0.98.x a PE can
review a record the owner saved, but neither PE can accept it and the owner cannot self-accept it. **Before upgrading, add a
qualified second approver** if those records need acceptance, or set the policy's independence rule deliberately. The review did not
deploy anything; the hosted demo remains on 0.97.1.

## D-1 (from the review)

Codex recommends that a missing mandatory basis be supplied in a new saved run before acceptance (the stricter reading of D-1), and
that the PEs be asked whether they need a documented exception path. The decision stays with the PEs; it is recorded in
[REVIEW_ISSUANCE_DESIGN.md](REVIEW_ISSUANCE_DESIGN.md) §4. The default author–approver rule suits the multi-person pilot; the
three-account rule is available once a firm confirms its procedure.

## Plan renumbering

0.98.1 is this fix (0.98.2 became a CI-found screen fix). The designs' delivery rows now read: 0.98.3 PE decisions and study/tool-run flags; 0.98.4
administrator role; 0.98.5 project membership; 0.98.6 single sign-in and three-layer logout; 0.99.0 issuance.

## Verification

Manifest `docs/evidence/reviewfixes-0981.json`, every count read from a log kept under `.work/verification/reviewfixes-0981/`:
Python on SQLite, Python against a local PostgreSQL server (log and hash in the manifest), JavaScript units, API contracts, the full
browser suite. The coverage inventory was regenerated for the version stamp only (1.80.0) with its integrity hash updated;
`docs/PART9_GAP_ANALYSIS.md` regenerated; access matrix unchanged.
