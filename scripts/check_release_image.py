"""Exercise the actual release image against disposable PostgreSQL, with no AWS access.

Used by CI and by Deploy after ECR publication, before any cell can receive the image.
Only the containers, network and volumes created by this invocation are removed.
"""
import argparse
import json
import os
import secrets
import subprocess
import time
import urllib.error
import urllib.request
import uuid


def docker(*args, env=None, check=True):
    result = subprocess.run(['docker', *args], env=env, check=False, capture_output=True, text=True)
    if check and result.returncode:
        # Arguments may carry environment keys, but never their values. Logs can contain connection strings.
        raise RuntimeError(f'docker {args[0]} failed (exit {result.returncode})')
    return result.stdout.strip()


def wait_until(probe, timeout=90):
    deadline = time.monotonic() + timeout
    while True:
        try:
            if probe():
                return
        except (OSError, ValueError, RuntimeError):
            pass
        if time.monotonic() >= deadline:
            raise RuntimeError('Release image readiness timed out')
        time.sleep(1)


def request(opener, base, path, data=None):
    req = urllib.request.Request(base + path, data=json.dumps(data).encode() if data is not None else None,
                                 headers={'Content-Type': 'application/json', 'X-Forwarded-Proto': 'https'})
    try:
        with opener.open(req, timeout=30) as response:
            return response.status, response.headers, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.headers, error.read()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def verify_http(base, version, admin_password, create_admin):
    anonymous = urllib.request.build_opener()
    wait_until(lambda: request(anonymous, base, '/api/ready')[0] == 200)
    status, _, body = request(anonymous, base, '/api/health')
    health = json.loads(body)
    require(status == 200 and health.get('version') == version, 'Image version mismatch')
    require(health.get('database') == 'postgres' and health.get('mode') == 'production', 'Production PostgreSQL required')
    for path in ('/api/projects', '/api/pdf/status'):
        require(request(anonymous, base, path)[0] == 401, f'Anonymous access accepted: {path}')
    create_admin()
    # Verify the Secure attribute, then carry the session explicitly over this loopback-only HTTP transport.
    status, headers, _ = request(anonymous, base, '/api/auth/login', {'username': 'ci.admin', 'password': admin_password})
    require(status == 200, 'Administrator sign-in failed')
    cookie = headers.get('Set-Cookie', '')
    require('secure' in cookie.lower() and 'httponly' in cookie.lower(), 'Session cookie attributes missing')
    signed_in = urllib.request.build_opener()
    signed_in.addheaders = [('Cookie', cookie.split(';', 1)[0])]
    status, _, body = request(signed_in, base, '/api/projects', {'name': 'Release image smoke'})
    require(status == 201, 'Project save failed')
    project_id = json.loads(body)['id']
    status, _, body = request(signed_in, base, f'/api/projects/{project_id}/report.pdf')
    require(status == 200 and body.startswith(b'%PDF'), 'Report render failed')
    require(request(anonymous, base, f'/api/projects/{project_id}/report.pdf')[0] == 401, 'Anonymous report accepted')
    require(request(signed_in, base, '/api/auth/logout', {})[0] == 200, 'Logout failed')
    require(request(signed_in, base, '/api/projects')[0] == 401, 'Session survived logout')
    return {'version': version, 'database': health['database'], 'mode': health['mode'], 'pdf_bytes': len(body)}


def run(image, version):
    name = 'ffs-release-' + uuid.uuid4().hex[:12]
    db, app = name + '-db', name + '-app'
    env = dict(os.environ, POSTGRES_USER='ffs', POSTGRES_DB='ffs', POSTGRES_PASSWORD=secrets.token_hex(24),
               FFS_ADMIN_PASSWORD=secrets.token_hex(24), FFS_COOKIE_SECURE='1')
    env['FFS_DATABASE_URL'] = f"postgresql://ffs:{env['POSTGRES_PASSWORD']}@{db}:5432/ffs"
    try:
        docker('network', 'create', name)
        docker('run', '-d', '--name', db, '--network', name, '-e', 'POSTGRES_USER', '-e', 'POSTGRES_PASSWORD',
               '-e', 'POSTGRES_DB', 'postgres:16.4-bookworm', env=env)
        wait_until(lambda: docker('exec', db, 'pg_isready', '-U', 'ffs', '-d', 'ffs') != '')
        docker('run', '-d', '--name', app, '--network', name, '-p', '127.0.0.1::8787',
               '-e', 'FFS_DATABASE_URL', '-e', 'FFS_COOKIE_SECURE', image, env=env)
        port = docker('port', app, '8787/tcp').rsplit(':', 1)[1]
        require(docker('exec', app, 'id', '-u') == '10001', 'Image must run as the unprivileged application user')
        def create_admin():
            docker('exec', '-e', 'FFS_ADMIN_PASSWORD', app, 'python', 'scripts/create_admin.py',
                   '--username', 'ci.admin', '--display-name', 'CI smoke', env=env)
        result = verify_http(f'http://127.0.0.1:{port}', version, env['FFS_ADMIN_PASSWORD'], create_admin)
        print(json.dumps({'release_image_check': 'PASS', 'image': image, **result}))
    finally:
        docker('rm', '-f', '-v', app, db, check=False)
        docker('network', 'rm', name, check=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image')
    parser.add_argument('--expect-version', required=True)
    args = parser.parse_args()
    run(args.image, args.expect_version)
