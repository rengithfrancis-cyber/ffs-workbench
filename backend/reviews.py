"""Engineering review of a saved record (0.82.0, EDR-H19): append-only review events with a state, a named reviewer and a
disposition for every open review flag. Records themselves never change; the latest event is the record's review state.
"""
from datetime import datetime, timezone

STATES = ('submitted', 'reviewed', 'returned', 'accepted')
DISPOSITIONS = ('accepted_as_is', 'justified', 'needs_change')
ROLES = ('author', 'reviewer', 'approver', 'other')
RECORD_TYPES = ('assessment', 'tool_run', 'study')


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
