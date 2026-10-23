"""Post-deployment edge checks for one stage (0.99.26, EDR-H65; 0.99.28, Codex review R-43; called by .github/actions/deploy-stage).

    python3 scripts/smoke_deployment.py https://beta.ffs.example.com --edge cognito --expect-version 0.99.28 \
        --cognito-domain ffs-beta-0a1b2c3d.auth.us-east-2.amazoncognito.com --cognito-client-id 1example23456789 \
        --listener-rules rules.json --target-group <arn> --load-balancer-dns <name>

--edge cognito: the stage has the invitation-only Cognito sign-in in front, so an anonymous request for any path, health included,
must be redirected to that stage's own Cognito authorization endpoint (exact domain and client) with the stage's own callback, and
never answered by the application; plain HTTP must redirect to HTTPS.
--edge none: the application answers directly, so readiness must pass, /api/health must report the expected application version
in production mode on PostgreSQL, and anonymous record access must be refused (401).

Binding (when --listener-rules is given): the URL is that of the service being deployed. Exactly one HTTPS listener rule of the
service's load balancer (the output of `aws elbv2 describe-rules`) must forward the URL's host to the service's target group, with
the expected Cognito pool domain and client when --edge cognito, and the host must resolve to that load balancer.

The pipeline separately confirms that the ECS service runs exactly the promoted image. Standard library only; no credentials.
"""
import argparse
import json
import socket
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


def _sign_in_redirect(location, host, cognito_domain, cognito_client_id):
    """Why a Location header is not this stage's Cognito authorization request ('' when it is)."""
    target = urllib.parse.urlsplit(location)
    query = urllib.parse.parse_qs(target.query)
    expected = {'client_id': cognito_client_id, 'redirect_uri': f'https://{host}/oauth2/idpresponse', 'response_type': 'code'}
    if target.scheme != 'https' or target.hostname != cognito_domain or target.path != '/oauth2/authorize':
        return f'not the authorization endpoint of {cognito_domain}'
    for key, want in expected.items():
        if query.get(key) != [want]:
            return f'{key} is {",".join(query.get(key, [])) or "missing"}, expected {want}'
    return ''


def check(base, edge, expect_version, get=fetch, database='postgres', cognito_domain='', cognito_client_id=''):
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
        if not (cognito_domain and cognito_client_id):
            return failures + ['--edge cognito needs the expected Cognito domain and client']
        for path in PATHS:
            status, headers, _ = get(base + path)
            why = _sign_in_redirect(headers.get('location', ''), host, cognito_domain, cognito_client_id) if status == 302 else 'not a 302'
            if why:
                failures.append(f'{path}: expected a 302 to this stage\'s Cognito sign-in ({why}), got {status} {headers.get("location", "")}')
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


def _hosts(rule):
    return {v for c in rule.get('Conditions', []) if c.get('Field') == 'host-header'
            for v in (c.get('HostHeaderConfig') or {}).get('Values', c.get('Values', []))}


def _forwards_to(rule, target_group):
    for action in rule.get('Actions', []):
        if action.get('Type') == 'forward':
            arns = {action.get('TargetGroupArn')} | {t.get('TargetGroupArn') for t in (action.get('ForwardConfig') or {}).get('TargetGroups', [])}
            if target_group in arns:
                return True
    return False


def check_binding(base, edge, rules, target_group, cognito_domain='', cognito_client_id=''):
    """Failures binding the URL to the deployed service: its listener rules (describe-rules output) and expected sign-in."""
    host = urllib.parse.urlsplit(base).hostname
    matching = [r for r in rules if host in _hosts(r) and _forwards_to(r, target_group)]
    if len(matching) != 1:
        return [f'{host}: expected exactly one listener rule forwarding it to this service\'s target group, found {len(matching)}']
    auth = [a.get('AuthenticateCognitoConfig') or {} for a in matching[0].get('Actions', []) if a.get('Type') == 'authenticate-cognito']
    if edge == 'none':
        return [f'{host}: EDGE_SIGN_IN is none but the listener rule authenticates with Cognito'] if auth else []
    if len(auth) != 1:
        return [f'{host}: the listener rule does not authenticate with Cognito']
    failures = []
    if auth[0].get('UserPoolClientId') != cognito_client_id:
        failures.append(f'{host}: the listener rule uses Cognito client {auth[0].get("UserPoolClientId")}, expected {cognito_client_id}')
    if auth[0].get('UserPoolDomain') != cognito_domain.split('.')[0]:
        failures.append(f'{host}: the listener rule uses Cognito domain {auth[0].get("UserPoolDomain")}, expected {cognito_domain}')
    return failures


def resolve(name):
    return {info[4][0] for info in socket.getaddrinfo(name, 443, proto=socket.IPPROTO_TCP)}


def check_dns(base, load_balancer_dns, resolve=resolve):
    """The URL's host must resolve to the service's load balancer (shared addresses; works for alias and CNAME records)."""
    host = urllib.parse.urlsplit(base).hostname
    if not resolve(host) & resolve(load_balancer_dns):
        return [f'{host} does not resolve to this service\'s load balancer {load_balancer_dns}']
    return []


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('url')
    parser.add_argument('--edge', choices=('cognito', 'none'), required=True)
    parser.add_argument('--expect-version', required=True)
    parser.add_argument('--cognito-domain', default='', help='full host of the stage\'s Cognito domain (required with --edge cognito)')
    parser.add_argument('--cognito-client-id', default='')
    parser.add_argument('--listener-rules', help='JSON file: the Rules of the load balancer\'s HTTPS listener')
    parser.add_argument('--target-group', help='the ECS service\'s target group ARN (with --listener-rules)')
    parser.add_argument('--load-balancer-dns', help='the service\'s load balancer DNS name (with --listener-rules)')
    parser.add_argument('--attempts', type=int, default=6, help='retries 20 s apart while DNS and targets settle')
    args = parser.parse_args(argv)
    if args.listener_rules:
        if not (args.target_group and args.load_balancer_dns):
            parser.error('--listener-rules needs --target-group and --load-balancer-dns')
        with open(args.listener_rules) as f:
            rules = json.load(f)
        failures = check_binding(args.url, args.edge, rules, args.target_group, args.cognito_domain, args.cognito_client_id)
        if failures:                                     # configuration, not settling: no retry
            print('Binding: ' + '; '.join(failures), file=sys.stderr)
            return 1
    for attempt in range(1, args.attempts + 1):
        try:
            failures = check(args.url, args.edge, args.expect_version, cognito_domain=args.cognito_domain, cognito_client_id=args.cognito_client_id)
            if not failures and args.load_balancer_dns:
                failures = check_dns(args.url, args.load_balancer_dns)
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
