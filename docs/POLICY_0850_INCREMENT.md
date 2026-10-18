# Organisation policy layer — application 0.85.0

Application **0.85.0**, engine 0.36.0 (unchanged), **workspace schema 9**, coverage inventory 1.59.0. Phase C of
[PRODUCT_LEVERS_PLAN.md](PRODUCT_LEVERS_PLAN.md) (owner: "go ahead"). The policy closes the three defaults left open by
0.82.0–0.84.0: whether a flagged run may be saved, whether open comments block acceptance, whether an unaccepted report may
print, and whether an open workspace is allowed. Each is now a policy choice, and the default policy keeps the previous behaviour.

## What changed

### Policy document (backend/policy.py, storage schema 9; EDR-H22)

- `policies` is an append-only history (insert-only triggers); the latest revision is in force; no revision means the default
  policy, which requires nothing.
- Rules: `required_basis_fields`; `residual_at_welds` (*any* | *sourced_or_annex_9d*); `toughness` (*any* |
  *annex_9f_or_sourced*); `cutoff_basis` (*any* | *figure_9_19_only*); `save_with_open_flags` (*allow* | *block*);
  `accept_with_open_comments` (*allow* | *block*); `print_unaccepted` (*mark* | *block*); `require_sign_in`; name and notes.
- Evaluation turns the 0.81.0 review flags and the basis into applicability-style rows of kind `policy`, one per rule in force,
  satisfied or not satisfied, each with its reason and reference.
- API: `GET /api/policy` (in force, options, default, revision count), `GET /api/policy/history`, `PUT /api/policy` (approver
  once accounts exist), `POST /api/policy/check` (calculation and basis → checks and the blocking ids).

### Gates

- Saving a standalone run or a draft run is refused (422) when any policy check is not satisfied; the message names the policy
  and the reasons. Drafts themselves always save.
- Accepting a record with open comment threads is refused when the policy says so.
- Printing an unaccepted engineering, run, tool-run, study or project report is refused (409) when the policy says so; the
  project report is refused if any included flaw is unaccepted.
- `require_sign_in` refuses every change in a workspace without accounts except creating the first account.

### Reports and web form

- The Engineering Review band prints a **Workspace policy** row: the policy name and revision, evaluated when the report was
  printed, with the requirements in force and which are not met. Engineering report template 2.15.0.
- Basis & revisions: the Review flags card lists the policy's requirements with ✓/✗ and a BLOCKS SAVE chip; the Applicability
  tab shows them as a *Workspace policy* group (kind `policy`).
- Development → **Policy**: the policy in force, its revision and author; an approver (or an open workspace) edits every rule,
  loads the demo exemplar policy, and saves the next revision.
- The demo seed sets the exemplar policy (required evidence, Annex 9D or sourced residual, Annex 9F or sourced toughness,
  Figure 9.19 cut-off, no save with open flags, no acceptance with open comments, sign-in required).

## Checks (implementation verification — not an independent review)

- `tests/test_policy.py` (3): evaluation under the default and strict policies; the gates end to end (refused and allowed
  saves, draft runs, report row and revision, comments blocking acceptance, blocked printing, history and audit, append-only
  triggers); `require_sign_in`, first-account bootstrap, approver-only edits and option validation.
- Browser `policy.spec.cjs`: default policy, revision 1 from the Policy tab, requirements on the Basis and Applicability tabs,
  a refused save with the policy's message, revision 2.
- Python 649, JavaScript 62, contracts 9, browser 125 on the final tree. See `docs/evidence/policy-0850.json`.

## Next in the plan

Phase D: 0.86.0 materials library (specification values with provenance feeding yield, tensile, modulus, residual yield and the
heat-input class).
