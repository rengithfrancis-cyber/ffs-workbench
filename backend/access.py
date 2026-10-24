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

Inside a workspace, 0.99.32 adds project membership (backend/membership.py, firm-access design §3): every route that names a project,
a draft or a saved record checks the record's project, and lists leave out restricted projects the account is not a member of.
PROJECT_CHECKS below states the check of each such route; tests/test_project_membership.py fails when a route that takes a record or
project identifier, or lists or saves records, has none, and exercises every entry against a restricted project. Firm isolation
stays one deployment per firm (E-02); see docs/ACCESS_MATRIX.md.
"""
import ipaddress
import os

ACCESS_VERSION = '1.2.0'   # 1.2.0: project checks (0.99.32)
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


# 0.99.32: the project check of every route that names a project, draft or record, or lists or saves records. "read", "write",
# "comment", "review", "edit" and "manage" are the needs of backend/membership.py; a restricted project the account cannot see answers 404.
PROJECT_CHECKS = {
    ('GET', '/api/assessments'): 'list: leaves out restricted projects the account is not in',
    ('POST', '/api/assessments'): 'standalone save; a named Level 3 study must be readable',
    ('GET', '/api/assessments/{assessment_id}'): 'read',
    ('GET', '/api/assessments/{assessment_id}/engineering-report'): 'read',
    ('GET', '/api/assessments/{assessment_id}/engineering-report.pdf'): 'read',
    ('GET', '/api/assessments/{assessment_id}/report'): 'read',
    ('GET', '/api/assessments/{assessment_id}/report.pdf'): 'read',
    ('GET', '/api/assessments/{assessment_id}/review-flags'): 'read',
    ('GET', '/api/audit'): 'list: leaves out entries about restricted projects the account is not in and their records',
    ('POST', '/api/compare'): 'read, every compared run',
    ('GET', '/api/comments/{record_type}/{record_id}'): 'read',
    ('POST', '/api/comments/{record_type}/{record_id}'): 'comment',
    ('GET', '/api/drafts'): 'list: read on the named project, or leaves out restricted projects the account is not in',
    ('POST', '/api/drafts'): 'write on the named project',
    ('GET', '/api/drafts/{draft_id}'): 'read',
    ('PUT', '/api/drafts/{draft_id}'): 'write',
    ('GET', '/api/drafts/{draft_id}/revisions'): 'read',
    ('GET', '/api/drafts/{draft_id}/revisions/{revision}'): 'read',
    ('POST', '/api/drafts/{draft_id}/runs'): 'write; a named Level 3 study must be readable',
    ('GET', '/api/issuances/{record_type}/{record_id}'): 'read',
    ('POST', '/api/issuances/{record_type}/{record_id}'): 'review (with the approver account role and the independence rule)',
    ('GET', '/api/issued/{issuance_id}/package.html'): "read on the issued record's project",
    ('GET', '/api/issued/{issuance_id}/package.pdf'): "read on the issued record's project",
    ('GET', '/api/projects'): 'list: leaves out restricted projects the account is not in (administrators see all to manage them)',
    ('POST', '/api/projects'): 'any account; the signed-in creator becomes lead',
    ('PATCH', '/api/projects/{project_id}'): 'edit',
    ('DELETE', '/api/projects/{project_id}'): 'edit',
    ('POST', '/api/projects/{project_id}/archive'): 'edit',
    ('POST', '/api/projects/{project_id}/restore'): 'edit',
    ('GET', '/api/projects/{project_id}/events'): 'read',
    ('GET', '/api/projects/{project_id}/members'): 'read, or manage (administrator)',
    ('POST', '/api/projects/{project_id}/members'): 'manage (project lead or administrator)',
    ('DELETE', '/api/projects/{project_id}/members/{user_id}'): 'manage (project lead or administrator)',
    ('PUT', '/api/projects/{project_id}/visibility'): 'manage (project lead or administrator)',
    ('GET', '/api/projects/{project_id}/report'): 'read',
    ('GET', '/api/projects/{project_id}/report.pdf'): 'read',
    ('GET', '/api/rerun/{record_type}/{record_id}'): 'read',
    ('GET', '/api/rerun/{record_type}/{record_id}/report'): 'read',
    ('GET', '/api/rerun/{record_type}/{record_id}/report.pdf'): 'read',
    ('GET', '/api/reviews/{record_type}/{record_id}'): 'read',
    ('POST', '/api/reviews/{record_type}/{record_id}'): 'write to submit; review to review, return or accept',
    ('GET', '/api/studies'): 'list: read on the named project, or leaves out restricted projects the account is not in',
    ('POST', '/api/studies'): 'write on the named project; read on the source study',
    ('GET', '/api/studies/{study_id}'): 'read',
    ('GET', '/api/studies/{study_id}/report'): 'read',
    ('GET', '/api/studies/{study_id}/report.pdf'): 'read',
    ('GET', '/api/tool-runs'): 'list: read on the named project, or leaves out restricted projects the account is not in',
    ('POST', '/api/tool-runs'): 'write on the named project',
    ('GET', '/api/tool-runs/{run_id}'): 'read',
    ('GET', '/api/tool-runs/{run_id}/report'): 'read',
    ('GET', '/api/tool-runs/{run_id}/report.pdf'): 'read',
}
# Path parameters that name a project, draft or record: a route taking one must have a project check.
RECORD_PARAMETERS = ('{assessment_id}', '{run_id}', '{study_id}', '{project_id}', '{draft_id}', '{record_id}', '{issuance_id}')
