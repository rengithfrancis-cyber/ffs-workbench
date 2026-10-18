# Local identity and audit log — application 0.84.0

Application **0.84.0**, engine 0.36.0 (unchanged), **workspace schema 8**, coverage inventory 1.58.0. Fourth increment of
[PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md) and the end of its phase B. It replaces the typed reviewer and author names of
0.82.0 and 0.83.0 with accounts, and gives every change a line in an audit log. Default taken because the owner did not choose:
a workspace with no account stays open (changes allowed, logged as "open workspace") so that existing local use and the test
suites keep working; the first account closes it.

## What changed

### Accounts, sessions and the audit log (backend/identity.py, storage schema 8; EDR-H21)

- `users` (username, display name, role *author* / *reviewer* / *approver*, scrypt password hash, disabled stamp), `sessions`
  (hashed token, 12-hour expiry, revocation) and an append-only `audit_log` (who, when, action, record type and id, detail).
- Middleware resolves the signed-in user from the `ffs_session` cookie on every request. Once an account exists, a change
  without a user is refused with 401; reading, calculating and printing never need a user.
- API: `GET /api/auth/session`, `POST /api/auth/login`, `POST /api/auth/logout`; `GET/POST /api/users`,
  `POST /api/users/{id}/disable`, `POST /api/users/{id}/password`; `GET /api/audit` (newest first, filter by record).
- Rules: the first account must be an approver (no sign-in needed); later accounts are created, disabled and reset by an
  approver; a user changes their own password with the current one (sessions are revoked); nobody disables themself.
- Role rule for reviews: anyone submits; reviewers and approvers review or return; only an approver accepts (403 otherwise).
- Stamps: a signed-in user's display name and role replace the typed fields on reviews and comments and the event carries the
  user id. The record payload is untouched. Audit actions: project created/updated/archived/restored/deleted, draft
  created/saved, run saved, tool run saved, study saved, review recorded, comment added, sign-in, sign-in failed, sign-out,
  account created/disabled, password changed.

### Reports

The Engineering Review band opens with a **Saved by** row (actor and time from the audit log); the run, tool-run and study
reports add "Saved by …" to the review line. Records saved before 0.84.0 have no entry and print nothing.
Templates: engineering report 2.14.0, tool-run report 1.2.1, study report 1.1.1.

### Web form

- Sidebar identity block: *Open workspace · Create the first account*, *Not signed in · Sign in*, or the account with *Sign out*.
  A 401 from any change opens the sign-in dialog.
- Review and comment forms show the account instead of typed name and role fields when signed in.
- Development gains **Audit log** (newest first, labelled actions) and **Accounts** (list; create, disable and reset for an
  approver; change-your-password for everyone).
- The demo workspace seeds three accounts (`demo.approver`, `demo.reviewer`, `demo.engineer`; passwords in
  [DEMO_SCRIPT.md](DEMO_SCRIPT.md)) and saves its records as the demo engineer.

## Checks (implementation verification — not an independent review)

- `tests/test_identity.py` (3): hashing, the mutation predicate and the role rule; an open workspace (changes allowed, audited
  as "open workspace", the saved-by line); accounts end to end (first-account rule, 401 without a user, failed and successful
  sign-in, approver-only account management, 403 for an author or reviewer accepting, stamps from the account, acceptance by
  an approver printed with the saver, password rules, sign-out, disabling, the user list without hashes, audit actions, the
  append-only triggers).
- Browser `identity.spec.cjs`: first account from the sidebar, stamped review and comment forms, audit log and accounts tabs,
  sign-out closes the workspace to changes, the sign-in dialog on a refused save with a wrong and then a right password.
- Python 646, JavaScript 62, contracts 9, browser 124 on the final tree. See `docs/evidence/identity-0840.json`.

## Next in the plan

Phase C: 0.85.0 organisation policy layer (required evidence, allowed residual and toughness routes, whether a record with open
flags or open comments may be saved, accepted or printed; whether an open workspace is allowed).
