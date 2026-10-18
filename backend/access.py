"""Access mode and the public-route allowlist (0.97.0, enterprise review finding E-01, EDR-H35).

Two modes:

- ``accounts`` — every API request needs a signed-in, enabled account, except the short public allowlist below. The first
  administrator is created on the server with ``scripts/create_admin.py``; there is no public first-account registration. This is
  the mode of every deployment: it is forced whenever ``FFS_MODE`` is anything but local development or a hosted database
  (``FFS_DATABASE_URL``) is configured, and the application refuses to start if such a deployment asks for ``local``.
- ``local`` — the single-user workbench on one machine (0.84.0 behaviour): with no account everything is open; once accounts exist,
  changes need a signed-in user and reading stays open. It is never for confidential or multi-user data.

Authorization inside the accounts mode is workspace-wide (every signed-in account reads the workspace's records). Project
membership and firm isolation are E-02; see docs/ACCESS_MATRIX.md.
"""
import os

ACCESS_VERSION = '1.0.0'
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


def access_mode(environ=None):
    """The access mode for this process; raises when a deployment would run open."""
    env = os.environ if environ is None else environ
    run_mode = env.get('FFS_MODE', 'local-development')
    requested = (env.get('FFS_ACCESS') or '').strip().lower() or None
    if requested and requested not in MODES:
        raise RuntimeError(f'FFS_ACCESS must be one of {", ".join(MODES)}; got "{requested}".')
    deployed = run_mode not in LOCAL_RUN_MODES or bool(env.get('FFS_DATABASE_URL'))
    if deployed:
        if requested == 'local':
            raise RuntimeError('FFS_ACCESS=local is refused for a deployment (FFS_MODE other than local-development or demo, or a hosted '
                               'database). A deployment always requires accounts.')
        return 'accounts'
    return requested or 'local'


def is_public(method, path):
    """True for the allowlisted API routes and for everything outside /api (the static application shell, which holds no records)."""
    if not (path == '/api' or path.startswith('/api/')):
        return True
    method = 'GET' if method == 'HEAD' else method
    return (method, path) in PUBLIC_API
