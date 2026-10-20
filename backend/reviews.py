"""Engineering review of a saved record (0.82.0, EDR-H19): append-only review events with a state, a named reviewer and a
disposition for every open review flag. Records themselves never change; the latest event is the record's review state.

0.98.0 (enterprise review E-04, EDR-H37): an evidence flag cannot be accepted as is, and the workspace policy's independence rule
is checked on every review and acceptance by a signed-in account — the account that saved a record cannot review or accept it, and
the stricter rule also needs a review by a third account before acceptance. Each event records the outcome of that check.
"""
from datetime import datetime, timezone

from .review_flags import kind_of

STATES = ('submitted', 'reviewed', 'returned', 'accepted')
DISPOSITIONS = ('accepted_as_is', 'justified', 'needs_change')
ROLES = ('author', 'reviewer', 'approver', 'other')
RECORD_TYPES = ('assessment', 'tool_run', 'study')
INDEPENDENCE = ('author_approver', 'author_checker_approver', 'none')
INDEPENDENCE_TITLES = {'author_approver': 'the accepting approver is not the account that saved the record',
                       'author_checker_approver': 'a third account reviews before an approver who did not save the record accepts',
                       'none': 'not required (single-engineer workspace); a review by the author is recorded as such'}
REVIEW_VERSION = '1.1.0'


def validate_review(state, dispositions, flags):
    """Return the normalised dispositions or raise ValueError. `flags` are the record's open review flags."""
    if state not in STATES:
        raise ValueError(f'Review state must be one of {", ".join(STATES)}.')
    codes = {f['code'] for f in flags}
    seen = set()
    cleaned = []
    for d in dispositions or []:
        code, disposition, note = d.get('code', ''), d.get('disposition', ''), (d.get('note') or '').strip()
        if code not in codes:
            raise ValueError(f'Disposition for an unknown or closed flag: {code}.')
        if code in seen:
            raise ValueError(f'Flag {code} has more than one disposition.')
        if disposition not in DISPOSITIONS:
            raise ValueError(f'Disposition for {code} must be one of {", ".join(DISPOSITIONS)}.')
        if disposition in ('justified', 'needs_change') and not note:
            raise ValueError(f'Disposition "{disposition}" for {code} needs a note.')
        if disposition == 'accepted_as_is' and kind_of(code) == 'evidence':
            raise ValueError(f'Flag {code} records a missing mandatory basis; it cannot be accepted as is. State the evidence in a '
                             f'justification note, or return the record.')
        seen.add(code)
        cleaned.append({'code': code, 'disposition': disposition, 'note': note})
    if state == 'accepted':
        missing = sorted(codes - seen)
        if missing:
            raise ValueError('An accepted review must disposition every open flag; missing: ' + ', '.join(missing) + '.')
        if any(d['disposition'] == 'needs_change' for d in cleaned):
            raise ValueError('A record with a "needs change" disposition cannot be accepted; return it.')
    if state in ('submitted', 'reviewed') and any(d['disposition'] == 'needs_change' for d in cleaned):
        raise ValueError('A "needs change" disposition returns the record: set the state to "returned".')
    return cleaned


def check_independence(rule, state, actor, author_user_id, history, policy_name='', author_required=False):
    """The independence record of a review event (0.98.0). `actor` is the signed-in account (None in an open workspace),
    `author_user_id` the account that saved the record (None for an open-workspace save or a record saved before 0.84.0) and
    `history` the record's earlier review events. Raises ValueError when the rule in force refuses the event."""
    if rule not in INDEPENDENCE:
        raise ValueError(f'Unknown independence rule {rule}.')
    out = {'rule': rule, 'verified': False, 'author_user_id': author_user_id,
           'self_review': bool(actor and author_user_id and actor['id'] == author_user_id)}
    if actor is None:
        out['statement'] = 'Not verifiable: open workspace, the reviewer name was typed.'
        return out
    if rule == 'none':
        out['statement'] = ('Not required by the workspace policy; this event is by the account that saved the record.' if out['self_review']
                            else 'Not required by the workspace policy; this event is not by the account that saved the record.')
        return out
    if state not in ('reviewed', 'accepted'):
        out['statement'] = f'Not applicable to a "{state}" event.'
        return out
    if out['self_review']:
        raise ValueError(f'You saved this record; the workspace policy "{policy_name}" requires another engineer to '
                         f'{"accept" if state == "accepted" else "review"} it.')
    if rule == 'author_checker_approver' and state == 'accepted':
        checkers = [h for h in history if h.get('state') == 'reviewed' and h.get('user_id') and h['user_id'] not in (author_user_id, actor['id'])]
        if not checkers:
            raise ValueError(f'The workspace policy "{policy_name}" requires a review by a third engineer (neither the author nor the '
                             f'accepting approver) before acceptance; none is recorded.')
        out['checker_user_id'], out['checker_name'] = checkers[-1]['user_id'], checkers[-1]['reviewer_name']
    if author_user_id is None and author_required:   # 0.98.1 (Codex R-06): fail closed rather than let an unknown author accept
        raise ValueError('This record carries no author attribution although it was saved after accounts existed; it cannot be reviewed or '
                         'accepted. Save it again as a new run.')
    if author_user_id is None:
        out['statement'] = ('Not verifiable: the record was saved without an account, so the separation from its author cannot be checked.'
                            + (f' Reviewed by {out["checker_name"]} before acceptance.' if out.get('checker_name') else ''))
        return out
    out['verified'] = True
    if state == 'reviewed':
        out['statement'] = 'Verified: the reviewer is not the account that saved the record.'
    elif rule == 'author_checker_approver':
        out['statement'] = (f'Verified: author, checker and approver are three accounts (reviewed by {out["checker_name"]}; '
                            f'accepted by an account other than the author and that checker).')
    else:
        out['statement'] = 'Verified: the accepting approver is not the account that saved the record.'
    return out


def unreviewed():
    return {'state': 'unreviewed', 'reviewer_name': None, 'reviewer_role': None, 'created_at': None, 'dispositions': [], 'notes': ''}


def mark(review):
    """Running-footer text for printed reports."""
    state = (review or {}).get('state', 'unreviewed')
    if state == 'accepted':
        return f"ACCEPTED by {review['reviewer_name']} ({review['reviewer_role']}), {review['created_at'][:10]}"
    return {'unreviewed': 'UNREVIEWED — no engineering review recorded', 'submitted': 'SUBMITTED FOR REVIEW — not accepted',
            'reviewed': 'REVIEWED — not accepted', 'returned': 'RETURNED FOR CHANGES'}[state]


def label(state):
    return {'unreviewed': 'Unreviewed', 'submitted': 'Submitted for review', 'reviewed': 'Reviewed, not accepted',
            'returned': 'Returned for changes', 'accepted': 'Accepted'}.get(state, state)


def now():
    return datetime.now(timezone.utc).isoformat()
