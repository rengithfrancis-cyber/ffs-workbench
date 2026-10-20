# Administrator role separate from engineering approval — application 0.99.1

Application **0.99.1**, engine 0.44.0, schema **12** (no table altered). Second platform increment after the annex coverage plan; the
[firm-access design](FIRM_ACCESS_DESIGN.md) §4 row of its delivery plan. Implementation verification by the implementing author;
independent review requested.

## What changed

- **Four roles.** `administrator` joins author, reviewer and approver. An administrator creates and disables accounts, resets passwords and
  sets the workspace policy, and has no engineering review authority: it cannot record `reviewed` or `accepted` and cannot issue a package
  (403 with a message that says so). The approver keeps acceptance and issuance and no longer administers. An account may hold both
  (`approver,administrator`); the session reports the role set and the engineering role, and every review, comment and issuance stamps the
  engineering role that acted (an administrator alone submits or comments as `other`).
- **Upgrade without lock-out (schema 12).** Opening a workspace of an earlier schema turns every `approver` into `approver,administrator`
  (SQLite and PostgreSQL); approvers created afterwards are approvers only. The first account of a workspace always holds the administrator
  role: `scripts/create_admin.py` provisions `approver,administrator`, and a first local account named approver becomes
  `approver,administrator`. The independence rule compares accounts, not roles, and is unchanged.
- **Access matrix** regenerated: account and policy routes are administrator-only; the review and issuance rules name the approver.
- **Workbench.** The Accounts card offers the four roles and the pair, explains them, and shows administration controls to administrators;
  the Policy card is editable by administrators; identity stamps show the engineering role and the administrator flag.

## Verification

Manifest `docs/evidence/adminrole-0991.json`: Python on SQLite and local PostgreSQL (including the schema 11 → 12 migration), JavaScript
units, API contracts and the full browser suite. `tests/test_administrator_role.py` covers the role rules, the legacy upgrade, the first
local account, and the API split between an administrator-only account, an approver-only account and the principal who holds both.

## Next

Project membership and visibility (firm-access design §3) and the PEs' decisions D-1–D-8 and M-1/M-2.
