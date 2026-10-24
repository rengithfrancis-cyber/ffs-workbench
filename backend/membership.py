"""Project membership and visibility (0.99.31, firm-access design §3, enterprise review E-02 inside a firm, EDR-H70).

The account role (author, reviewer, approver, administrator) says what a person may do anywhere; the project role says where.
Every route that names a project, a draft or a saved record resolves the project and asks `allowed(...)` for one need:

- ``read``    open the record, its report, PDF, comments, reviews, issuances, re-run and events;
- ``write``   create or edit drafts, save runs, tool runs and studies into the project, submit a record for review;
- ``comment`` add a comment;
- ``review``  record reviewed / returned / accepted and issue (the account role and the independence rule still apply);
- ``edit``    rename, archive, restore or delete the project;
- ``manage``  add and remove members and change the visibility.

A project is ``firm``-visible (the default, and every project saved before schema 14) or ``restricted``. A firm-visible project
behaves as before 0.99.31 for every account of the workspace: read, write, comment, review and edit; only its leads and the
administrators manage it. A restricted project is visible to its members only, each with the needs of their project role; to every
other account it does not exist (404), so a list or a guessed identifier reveals nothing. Administrators manage every project, see
restricted projects in the project list so they can manage them, and read their records only as members (adding oneself is audited).

Standalone records (saved without a project) behave as a firm-visible project. The design proposed an "Unfiled" project visible to
administrators and approvers only; that would hide existing standalone records from authors and reviewers on upgrade, which §3's own
"nothing disappears" rule forbids, so it waits for the PEs' decision M-1 (EDR-H70).

Anonymous requests exist only in the local single-user mode (the accounts mode refuses them in the middleware): they keep the 0.84.0
behaviour on firm-visible projects and standalone records and see no restricted project.
"""

MEMBERSHIP_VERSION = '1.0.0'
PROJECT_ROLES = ('lead', 'engineer', 'reviewer', 'reader')
VISIBILITIES = ('firm', 'restricted')
NEEDS = ('read', 'write', 'comment', 'review', 'edit', 'manage')
ROLE_NEEDS = {
    'lead': frozenset(NEEDS),
    'engineer': frozenset({'read', 'write', 'comment'}),
    'reviewer': frozenset({'read', 'comment', 'review'}),
    'reader': frozenset({'read'}),
}
FIRM_NEEDS = frozenset({'read', 'write', 'comment', 'review', 'edit'})
ROLE_TITLES = {
    'lead': 'Lead: everything below, plus members and visibility',
    'engineer': 'Engineer: drafts, saved runs, tool runs and studies, comments, submission',
    'reviewer': 'Reviewer: read, comment, review and return (account role and independence rule apply)',
    'reader': 'Reader: records and reports only',
}
NEED_TITLES = {'read': 'read', 'write': 'add or change records in', 'comment': 'comment on', 'review': 'review or issue records of',
               'edit': 'rename, archive or delete', 'manage': 'manage the members of'}


def needs_of(actor, access, administrator=False):
    """The needs an account (None: anonymous, local mode only) holds on a project with `access` (Store.project_access)."""
    if access is None:                       # a standalone record: as a firm-visible project
        return FIRM_NEEDS
    role = access['members'].get(actor['id']) if actor else None
    held = set(ROLE_NEEDS.get(role, ()))
    if access['visibility'] == 'firm':
        held |= FIRM_NEEDS
    if administrator:
        held.add('manage')
    return frozenset(held)


def can_see(actor, access, administrator=False):
    """Whether the project exists for this account: firm-visible, a member, or an administrator (who manages every project)."""
    return access is None or access['visibility'] == 'firm' or administrator or bool(actor and access['members'].get(actor['id']))


def review_need(state):
    """Submitting a record is the author's step (write); every other review outcome needs review membership."""
    return 'write' if state == 'submitted' else 'review'
