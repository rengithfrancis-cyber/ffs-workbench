"""Local identity and audit log (0.84.0, EDR-H21): local accounts with a role, password sign-in with a session cookie, and an
append-only audit log of every change to the workspace. A workspace with no account is *open*: every change is allowed and
stamped "open workspace". Once an account exists, changes require a signed-in user. Reading never requires sign-in."""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

ROLES = ('author', 'reviewer', 'approver')
SESSION_COOKIE = 'ffs_session'
SESSION_HOURS = 12
IDENTITY_VERSION = '1.0.0'
_MUTATION_PREFIXES = ('/api/templates', '/api/studies', '/api/assessments', '/api/reviews/', '/api/comments/', '/api/tool-runs', '/api/projects',
                      '/api/drafts', '/api/users', '/api/policy', '/api/library/')
_EXEMPT = ('/api/studies/preview', '/api/auth/login', '/api/auth/logout', '/api/policy/check')
_EXEMPT_SUFFIXES = ('/strength',)


def is_mutation(method, path):
    """A request that changes the workspace (calculations and previews are not mutations)."""
    if method not in ('POST', 'PUT', 'PATCH', 'DELETE') or path in _EXEMPT or path.endswith(_EXEMPT_SUFFIXES):
        return False
    return any(path == p or path.startswith(p.rstrip('/') + '/') or (p.endswith('/') and path.startswith(p)) for p in _MUTATION_PREFIXES)


def hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode('utf-8'), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f'scrypt${salt.hex()}${key.hex()}'


def verify_password(stored, password):
    try:
        scheme, salt, key = stored.split('$')
        if scheme != 'scrypt':
            return False
        return hmac.compare_digest(hash_password(password, bytes.fromhex(salt)).split('$')[2], key)
    except (ValueError, AttributeError):
        return False


def new_token():
    return secrets.token_urlsafe(32)


def token_hash(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def session_expiry(hours=SESSION_HOURS):
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()


def public(user):
    """The account without its password hash."""
    if user is None:
        return None
    return {k: user[k] for k in ('id', 'username', 'display_name', 'role', 'created_at', 'disabled_at') if k in user}


def may_review(role, state):
    """Role rule: anyone submits; reviewers and approvers review or return; only an approver accepts."""
    if state == 'accepted':
        return role == 'approver'
    if state in ('reviewed', 'returned'):
        return role in ('reviewer', 'approver')
    return True


def may_manage_accounts(role):
    return role == 'approver'


def actor_label(actor):
    return f"{actor['display_name']} ({actor['role']})" if actor else 'open workspace'
