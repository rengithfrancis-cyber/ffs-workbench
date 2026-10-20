"""Local identity and audit log (0.84.0, EDR-H21): local accounts with a role, password sign-in with a session cookie, and an
append-only audit log of every change to the workspace. A workspace with no account is *open*: every change is allowed and
stamped "open workspace". Once an account exists, changes require a signed-in user. Reading never requires sign-in."""
import hashlib
import hmac
import math
import secrets
import threading
from collections import deque
from datetime import datetime, timedelta, timezone

ROLES = ('author', 'reviewer', 'approver', 'administrator')
ENGINEERING_ROLES = ('author', 'reviewer', 'approver')
ROLE_SETS = ('author', 'reviewer', 'approver', 'administrator', 'approver,administrator')   # 0.99.1 (firm-access design §4): an account may hold both
SESSION_COOKIE = 'ffs_session'
SESSION_HOURS = 12
IDENTITY_VERSION = '1.2.0'  # 1.2.0: administrator role separate from engineering approval (0.99.1)
# 0.97.2 (Codex review R-02): sign-in attempt limits. Five failures for one account name within 15 minutes refuse further attempts on
# that name until the oldest of them is 15 minutes old; twenty failures from one client address within 15 minutes do the same for
# that address. A successful sign-in clears the account count. Refused attempts are audited and do not extend the wait.
SIGN_IN_WINDOW_MINUTES = 15
ACCOUNT_FAILURE_LIMIT = 5
CLIENT_FAILURE_LIMIT = 20
_MUTATION_PREFIXES = ('/api/templates', '/api/studies', '/api/assessments', '/api/reviews/', '/api/comments/', '/api/tool-runs', '/api/projects',
                      '/api/drafts', '/api/users', '/api/policy', '/api/library/', '/api/issuances/')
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


def roles_of(role):
    """The role set of an account: `role` is one role or a comma-joined set ('approver,administrator'); a user dict is accepted too."""
    if isinstance(role, dict):
        role = role.get('role', '')
    return tuple(r for r in str(role or '').split(',') if r)


def engineering_role(role):
    """The role an account acts in on a review, comment or issuance: approver > reviewer > author; an administrator alone acts as 'other'."""
    roles = roles_of(role)
    for candidate in ('approver', 'reviewer', 'author'):
        if candidate in roles:
            return candidate
    return 'other'


def public(user):
    """The account without its password hash, with its role set."""
    if user is None:
        return None
    out = {k: user[k] for k in ('id', 'username', 'display_name', 'role', 'created_at', 'disabled_at') if k in user}
    out['roles'] = list(roles_of(user.get('role')))
    out['engineering_role'] = engineering_role(user.get('role'))
    return out


def may_review(role, state):
    """Role rule: anyone submits; reviewers and approvers review or return; only an approver accepts. An administrator alone has no
    engineering review authority (0.99.1, firm-access design §4)."""
    roles = roles_of(role)
    if state == 'accepted':
        return 'approver' in roles
    if state in ('reviewed', 'returned'):
        return 'reviewer' in roles or 'approver' in roles
    return True


def may_manage_accounts(role):
    """0.99.1: accounts, the policy and (later) project membership are the administrator's; the approver no longer administers."""
    return 'administrator' in roles_of(role)


def actor_label(actor):
    return f"{actor['display_name']} ({actor['role']})" if actor else 'open workspace'


def sign_in_key(username):
    """The name the account limit counts against: case and surrounding space do not make a new name."""
    return (username or '').strip().lower()[:200]


def sign_in_window_start(minutes=SIGN_IN_WINDOW_MINUTES):
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()


def sign_in_client(http):
    """The client address the address limit counts. Behind a proxy it is the last X-Forwarded-For entry, which the proxy next to the
    application appended (the AWS load balancer appends, Caddy replaces), so a caller cannot choose it by sending the header; the
    earlier entries, and the address uvicorn derives with --forwarded-allow-ips '*', can be forged."""
    forwarded = [h.strip() for h in http.headers.get('x-forwarded-for', '').split(',') if h.strip()]
    if forwarded:
        return forwarded[-1][:64]
    return http.client.host if http.client else 'unknown'


class SignInLimiter:
    """The per-account count comes from the audit log (durable and shared by every worker and task); this process adds the attempts
    it is still checking, so simultaneous guesses on one name cannot all pass the count before any is recorded. The per-client count
    and the once-per-lockout audit note are kept in this process with bounded memory (each worker has its own; a secondary bound)."""
    MAX_TRACKED = 10000

    def __init__(self, account_limit=ACCOUNT_FAILURE_LIMIT, client_limit=CLIENT_FAILURE_LIMIT, minutes=SIGN_IN_WINDOW_MINUTES):
        self.account_limit, self.client_limit, self.window = account_limit, client_limit, timedelta(minutes=minutes)
        self._clients, self._pending, self._refused, self._lock = {}, {}, {}, threading.Lock()

    def _wait(self, times, limit, now):
        if len(times) < limit:
            return 0
        return max(1, math.ceil((times[-limit] + self.window - now).total_seconds()))

    def _sweep(self, now):
        # Drop expired entries when the tables grow, then the oldest if they are still too large, so forged keys cannot grow memory.
        if len(self._clients) > self.MAX_TRACKED:
            for client in [c for c, times in self._clients.items() if not times or times[-1] <= now - self.window]:
                del self._clients[client]
            for client in sorted(self._clients, key=lambda c: self._clients[c][-1])[:max(0, len(self._clients) - self.MAX_TRACKED)]:
                del self._clients[client]
        if len(self._refused) > self.MAX_TRACKED:
            for key in [k for k, until in self._refused.items() if until <= now]:
                del self._refused[key]
            for key in sorted(self._refused, key=self._refused.get)[:max(0, len(self._refused) - self.MAX_TRACKED)]:
                del self._refused[key]

    def begin(self, key, account_failures, client):
        """Seconds until another attempt is allowed (0: allowed, and the attempt is counted as in progress until end(key)).
        account_failures: a callable returning the times (ISO text) of this name's failures in the window since its last successful
        sign-in, oldest first. It is called under the lock, so the recorded failures and the in-progress count are read together: an
        attempt that finishes records its failure before it stops counting as in progress."""
        with self._lock:
            now = datetime.now(timezone.utc)
            failures = [datetime.fromisoformat(at) for at in (account_failures() if callable(account_failures) else account_failures)]
            self._sweep(now)
            pending = self._pending.get(key, 0)
            account = self._wait(failures, self.account_limit, now)
            if not account and len(failures) + pending >= self.account_limit:
                account = 1   # the remaining guesses are being checked now; retry when they finish
            times = self._clients.get(client)
            while times and times[0] <= now - self.window:
                times.popleft()
            if times is not None and not times:
                del self._clients[client]
            wait = max(account, self._wait(list(times or ()), self.client_limit, now))
            if not wait:
                self._pending[key] = pending + 1
            return wait

    def end(self, key):
        with self._lock:
            if self._pending.get(key, 0) <= 1:
                self._pending.pop(key, None)
            else:
                self._pending[key] -= 1

    def failed(self, client):
        with self._lock:
            self._clients.setdefault(client, deque()).append(datetime.now(timezone.utc))

    def first_refusal(self, key, wait):
        """True once per name and lockout in this process: the refusal worth an audit entry."""
        now = datetime.now(timezone.utc)
        with self._lock:
            if self._refused.get(key, now) > now:
                return False
            self._refused[key] = now + timedelta(seconds=wait)
            return True
