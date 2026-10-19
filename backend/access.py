"""Access mode and the public-route allowlist (0.97.0, enterprise review finding E-01, EDR-H35).

Two modes:

- ``accounts`` — every API request needs a signed-in, enabled account, except the short public allowlist below. The first
  administrator is created on the server with ``scripts/create_admin.py``; there is no public first-account registration. This is
  the mode of every deployment: it is forced whenever ``FFS_MODE`` is anything but local development or a hosted database
  (``FFS_DATABASE_URL``) is configured, and the application refuses to start if such a deployment asks for ``local``.
- ``local`` — the single-user workbench on one machine (0.84.0 behaviour): with no account everything is open; once accounts exist,
  changes need a signed-in user and reading stays open. It is never for confidential or multi-user data.

0.97.2 (Codex review R-01): the local mode is loopback-only. It is chosen only when nothing names a network host (FFS_ALLOWED_HOSTS
holds loopback names only), and while it is in force the application answers only requests from a loopback address that no proxy has
forwarded (403 and no content otherwise); requests naming a non-loopback host are already refused (400) by the trusted-host check. A server reachable from a network therefore cannot run open, whatever
FFS_MODE says.

Authorization inside the accounts mode is workspace-wide (every signed-in account reads the workspace's records). Project
membership and firm isolation are E-02; see docs/ACCESS_MATRIX.md.
"""
import ipaddress
import os

ACCESS_VERSION = '1.1.0'
MODES = ('local', 'accounts')
LOCAL_RUN_MODES = ('local-development', 'demo')

# The complete list of API routes an anonymous client may call in the accounts mode. None returns workspace records.
PUBLIC_API = {
    ('GET', '/api/health'): 'Liveness for the load balancer (version, mode and database kind; no records).',
    ('GET', '/api/ready'): 'Readiness for the load balancer (database reachable; no records).',
    ('GET', '/api/auth/session'): 'Who is signed in (nobody, for an anonymous client) and which access mode applies.',
    ('POST', '/api/auth/login'): 'Sign in.',
    ('POST', '/api/auth/logout'): 'Sign out (revokes the session cookie it is given).',
}
SIGN_IN_REQUIRED = 'Sign in required.'
LOCAL_ONLY = ('This workbench runs in the local single-user mode and answers only on this computer. A server reachable from a network '
              'needs accounts (FFS_MODE=production; see docs/DEPLOYMENT.md).')
# Host names that address this computer only. 'testserver' and the client 'testclient' are the in-process test client's names;
# no network connection can carry them as its address.
LOOPBACK_HOSTS = ('localhost', '127.0.0.1', '[::1]', 'testserver')
TEST_CLIENT = 'testclient'


def networked_hosts(environ):
    """The FFS_ALLOWED_HOSTS entries that name a network host (anything but a loopback name; '*' included)."""
    hosts = [h.strip().lower() for h in environ.get('FFS_ALLOWED_HOSTS', '').split(',') if h.strip()]
    return [h for h in hosts if h not in LOOPBACK_HOSTS]


def access_mode(environ=None):
    """The access mode for this process; raises when a deployment would run open."""
    env = os.environ if environ is None else environ
    run_mode = env.get('FFS_MODE', 'local-development')
    requested = (env.get('FFS_ACCESS') or '').strip().lower() or None
    if requested and requested not in MODES:
        raise RuntimeError(f'FFS_ACCESS must be one of {", ".join(MODES)}; got "{requested}".')
    deployed = run_mode not in LOCAL_RUN_MODES or bool(env.get('FFS_DATABASE_URL')) or bool(networked_hosts(env))
    if deployed:
        if requested == 'local':
            raise RuntimeError('FFS_ACCESS=local is refused for a deployment (FFS_MODE other than local-development or demo, a hosted '
                               'database, or FFS_ALLOWED_HOSTS naming a network host). A deployment always requires accounts.')
        return 'accounts'
    return requested or 'local'


def is_public(method, path):
    """True for the allowlisted API routes and for everything outside /api (the static application shell, which holds no records)."""
    if not (path == '/api' or path.startswith('/api/')):
        return True
    method = 'GET' if method == 'HEAD' else method
    return (method, path) in PUBLIC_API


def _loopback_address(host):
    if host == TEST_CLIENT:
        return True
    try:
        address = ipaddress.ip_address((host or '').strip('[]'))
    except ValueError:
        return False
    mapped = getattr(address, 'ipv4_mapped', None)
    return (mapped or address).is_loopback


FORWARDING_HEADERS = ('forwarded', 'x-forwarded-for', 'x-forwarded-host', 'x-real-ip')


def is_local_request(client_host, headers):
    """The local mode answers only a client on this computer (a loopback address) whose request no proxy has forwarded. The Host header
    is checked separately: in the local mode the trusted hosts are loopback names only (networked_hosts() forces accounts otherwise),
    so a request naming any other host is refused with 400 before it reaches the application."""
    return _loopback_address(client_host) and not any(name in headers for name in FORWARDING_HEADERS)
