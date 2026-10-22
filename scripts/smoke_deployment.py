"""Post-deployment edge checks for one stage (0.99.26, EDR-H65; called by .github/actions/deploy-stage).

    python3 scripts/smoke_deployment.py https://beta.ffs.example.com --edge cognito --expect-version 0.99.26

--edge cognito: the stage has the invitation-only Cognito sign-in in front, so an anonymous request for any path, health included,
must be redirected to that stage's Cognito domain and never answered by the application; plain HTTP must redirect to HTTPS.
--edge none: the application answers directly, so readiness must pass, /api/health must report the expected application version
in production mode on PostgreSQL, and anonymous record access must be refused (401).

The pipeline separately confirms that the ECS service runs exactly the promoted image. Standard library only; no credentials.
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

PATHS = ('/', '/api/health', '/api/ready', '/api/projects', '/api/auth/session')


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url, timeout=20):
    """(status, headers, body) without following redirects."""
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(urllib.request.Request(url, headers={'User-Agent': 'ffs-smoke'}), timeout=timeout) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read(65536)
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read(65536)


def check(base, edge, expect_version, get=fetch, database='postgres'):
    """List of failures (empty when every check passes)."""
    base = base.rstrip('/')
    host = urllib.parse.urlsplit(base).hostname
    failures = []
    if urllib.parse.urlsplit(base).scheme != 'https':
        return [f'{base}: the stage URL must be https']
    status, headers, _ = get('http://' + host + '/api/health')
    target = urllib.parse.urlsplit(headers.get('location', ''))
    if status not in (301, 302, 307, 308) or target.scheme != 'https' or target.hostname != host:
        failures.append(f'http://{host}: expected a redirect to HTTPS on the same host, got {status} {headers.get("location", "")}')
    if edge == 'cognito':
        for path in PATHS:
            status, headers, _ = get(base + path)
            target = urllib.parse.urlsplit(headers.get('location', ''))
            if status != 302 or target.scheme != 'https' or not (target.hostname or '').endswith('.amazoncognito.com'):
                failures.append(f'{path}: expected a 302 to the Cognito sign-in, got {status} {headers.get("location", "")}')
        return failures
    status, _, _ = get(base + '/api/ready')
    if status != 200:
        failures.append(f'/api/ready: expected 200, got {status}')
    status, _, body = get(base + '/api/health')
    try:
        health = json.loads(body) if status == 200 else {}
    except ValueError:
        health = {}
    for key, want in (('version', expect_version), ('mode', 'production'), ('database', database)):
        if health.get(key) != want:
            failures.append(f'/api/health: {key} is {health.get(key)!r}, expected {want!r}')
    status, _, _ = get(base + '/api/projects')
    if status != 401:
        failures.append(f'/api/projects: anonymous access must be refused with 401, got {status}')
    return failures


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('url')
    parser.add_argument('--edge', choices=('cognito', 'none'), required=True)
    parser.add_argument('--expect-version', required=True)
    parser.add_argument('--attempts', type=int, default=6, help='retries 20 s apart while DNS and targets settle')
    args = parser.parse_args(argv)
    for attempt in range(1, args.attempts + 1):
        try:
            failures = check(args.url, args.edge, args.expect_version)
        except OSError as e:
            failures = [f'connection: {e}']
        if not failures:
            print(f'Edge checks passed for {args.url} ({args.edge}).')
            return 0
        print(f'Attempt {attempt}: ' + '; '.join(failures), file=sys.stderr)
        if attempt < args.attempts:
            time.sleep(20)
    return 1


if __name__ == '__main__':
    sys.exit(main())
