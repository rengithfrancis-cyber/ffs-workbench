"""Access control (0.97.0, enterprise review finding E-01, EDR-H35).

In the accounts mode an anonymous client can call only the public allowlist; every other route (records, reports, PDFs,
exports, comparisons, re-runs, calculations, accounts and audit) answers 401 without workspace content. The first administrator is
provisioned on the server, never by a public request. A deployment cannot run in the open local mode.
"""
import os
from pathlib import Path
import re
import tempfile
import threading
import unittest
from unittest import mock

from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from backend.access import LOCAL_ONLY, PUBLIC_API, SIGN_IN_REQUIRED, access_mode, is_public
from backend.app import create_app
from backend.identity import hash_password
from backend.storage import Store
from test_pressure_solution import full_pressure
from test_saved_studies import command as study_command
from test_tool_runs import ENDPOINTS, PAYLOADS, save_body

ROOT = Path(__file__).resolve().parents[1]
PASSWORD = 'synthetic-admin-password-1'
SECRET_NAME = 'Synthetic confidential project 7f3a'


def provision(database, username='admin.one', password=PASSWORD):
    import runpy
    module = runpy.run_path(str(ROOT/'scripts/create_admin.py'))
    with mock.patch.dict(os.environ, {'FFS_ADMIN_PASSWORD': password}):
        return module['main'](['--username', username, '--display-name', 'Admin One', '--database', str(database)])


class ModeTests(unittest.TestCase):
    def test_deployments_always_require_accounts(self):
        self.assertEqual(access_mode({}), 'local')
        self.assertEqual(access_mode({'FFS_MODE': 'demo'}), 'local')
        self.assertEqual(access_mode({'FFS_ACCESS': 'accounts'}), 'accounts')
        self.assertEqual(access_mode({'FFS_MODE': 'production'}), 'accounts')
        self.assertEqual(access_mode({'FFS_MODE': 'staging'}), 'accounts')
        self.assertEqual(access_mode({'FFS_DATABASE_URL': 'postgresql://db/ffs'}), 'accounts')
        for env in ({'FFS_MODE': 'production', 'FFS_ACCESS': 'local'}, {'FFS_DATABASE_URL': 'postgresql://db/ffs', 'FFS_ACCESS': 'local'},
                    {'FFS_ACCESS': 'open'}):
            with self.assertRaises(RuntimeError, msg=env):
                access_mode(env)

    def test_the_production_image_starts_in_accounts_mode(self):
        self.assertIn('FFS_MODE=production', (ROOT/'Dockerfile').read_text())
        # The deployment guide runs scripts/create_admin.py inside the container, so the image must ship it.
        self.assertIn('scripts/create_admin.py', (ROOT/'Dockerfile').read_text())
        self.assertIn('!scripts/create_admin.py', (ROOT/'.dockerignore').read_text().splitlines())
        with tempfile.TemporaryDirectory() as directory, mock.patch.dict(os.environ, {'FFS_MODE': 'production'}):
            with TestClient(create_app(Path(directory)/'w.sqlite')) as client:
                self.assertEqual(client.get('/api/projects').status_code, 401)
                self.assertEqual(client.get('/api/auth/session').json()['access'], 'accounts')
            with mock.patch.dict(os.environ, {'FFS_ACCESS': 'local'}), self.assertRaises(RuntimeError):
                create_app(Path(directory)/'w2.sqlite')

    def test_the_aws_first_administrator_password_is_a_secret_reference(self):
        # Codex review R-03 (0.97.2): no literal password in a task override, command or committed example.
        guide = (ROOT/'docs/DEPLOYMENT.md').read_text()
        self.assertNotIn('"name":"FFS_ADMIN_PASSWORD","value"', guide.replace(' ', ''))
        self.assertNotIn('<temporary password>', guide)
        bootstrap = (ROOT/'deploy/aws/modules/stage/admin_bootstrap.tf').read_text()
        self.assertRegex(bootstrap, r'name = "FFS_ADMIN_PASSWORD", valueFrom = aws_secretsmanager_secret\.admin_bootstrap\[0\]\.arn')
        self.assertNotIn('aws_secretsmanager_secret_version', bootstrap)   # the value never enters Terraform state
        self.assertIn('recovery_window_in_days = 0', bootstrap)

    def test_public_allowlist(self):
        self.assertTrue(is_public('GET', '/'))
        self.assertTrue(is_public('GET', '/app.js'))
        self.assertTrue(is_public('HEAD', '/api/health'))
        self.assertFalse(is_public('GET', '/api/projects'))
        self.assertFalse(is_public('POST', '/api/health'))
        self.assertFalse(is_public('GET', '/api'))
        self.assertEqual(len(PUBLIC_API), 5)


class AccountsModeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = Path(self.tmp.name)/'accounts.sqlite'
        self.app = create_app(self.database, access='accounts')
        self.owner = TestClient(self.app)
        self.anonymous = TestClient(self.app)

    def tearDown(self):
        self.owner.close()
        self.anonymous.close()
        self.tmp.cleanup()

    def sign_in(self, client=None, username='admin.one', password=PASSWORD):
        response = (client or self.owner).post('/api/auth/login', json={'username': username, 'password': password})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def assert_refused(self, response, what):
        self.assertEqual(response.status_code, 401, f'{what}: {response.status_code} {response.text[:120]}')
        self.assertEqual(response.json(), {'detail': SIGN_IN_REQUIRED}, what)
        self.assertEqual(response.headers.get('cache-control'), 'no-store', what)

    def test_every_route_refuses_an_anonymous_client_except_the_allowlist(self):
        provision(self.database)
        pairs = sorted({(m, r.path) for r in self.app.routes if isinstance(r, APIRoute) for m in r.methods})
        self.assertGreater(len(pairs), 100)
        public = 0
        for method, path in pairs:
            url = re.sub(r'\{[^}]+\}', 'x', path)
            response = self.anonymous.request(method, url, json={})
            if (method, path) in PUBLIC_API:
                public += 1
                self.assertNotEqual(response.status_code, 401, f'{method} {path} is public')
            else:
                self.assert_refused(response, f'{method} {path}')
                if method == 'GET':
                    self.assertEqual(self.anonymous.head(url).status_code, 401, f'HEAD {path}')
        self.assertEqual(public, len(PUBLIC_API))
        for path in ('/docs', '/redoc', '/openapi.json'):
            self.assertEqual(self.anonymous.get(path).status_code, 404, path)
        self.assertEqual(self.anonymous.get('/').status_code, 200)   # the application shell, which holds no records

    def test_records_reports_and_evidence_need_a_signed_in_account(self):
        provision(self.database)
        self.sign_in()
        project = self.owner.post('/api/projects', json={'name': SECRET_NAME}).json()
        run = self.owner.post('/api/assessments', json={**full_pressure(), 'name': SECRET_NAME + ' run'}).json()
        result = self.owner.post(ENDPOINTS['plate'], json=PAYLOADS['plate']).json()
        tool = self.owner.post('/api/tool-runs', json=save_body('plate', result, project['id'])).json()
        study_body, _ = study_command(project_id=project['id'])
        study = self.owner.post('/api/studies', json=study_body).json()
        self.owner.post(f"/api/comments/assessment/{run['id']}", json={'body': 'confidential remark', 'author_name': 'x'})
        urls = ['/api/projects', f"/api/projects/{project['id']}", f"/api/projects/{project['id']}/report",
                f"/api/projects/{project['id']}/report.pdf", '/api/assessments', f"/api/assessments/{run['id']}",
                f"/api/assessments/{run['id']}/report", f"/api/assessments/{run['id']}/engineering-report",
                f"/api/assessments/{run['id']}/engineering-report.pdf", f"/api/assessments/{run['id']}/review-flags",
                '/api/tool-runs', f"/api/tool-runs/{tool['id']}", f"/api/tool-runs/{tool['id']}/report",
                f"/api/tool-runs/{tool['id']}/report.pdf", '/api/studies', f"/api/studies/{study['id']}",
                f"/api/studies/{study['id']}/report", f"/api/studies/{study['id']}/report.pdf",
                f"/api/rerun/assessment/{run['id']}", f"/api/rerun/assessment/{run['id']}/report",
                f"/api/comments/assessment/{run['id']}", f"/api/reviews/assessment/{run['id']}",
                '/api/users', '/api/audit', '/api/workspace', '/api/drafts', '/api/policy', '/api/policy/history',
                '/api/development', '/api/coverage/export', '/api/catalog', '/api/journey', '/api/finder']
        for url in urls:
            signed = self.owner.get(url)
            self.assertNotIn(signed.status_code, (401, 403), f'signed-in {url}')
            refused = self.anonymous.get(url)
            self.assert_refused(refused, url)
            self.assertNotIn(SECRET_NAME, refused.text)
        self.assert_refused(self.anonymous.post('/api/compare', json={'run_ids': [run['id'], run['id']]}), 'compare')
        self.assert_refused(self.anonymous.post('/api/calculate', json=full_pressure()), 'calculate')
        forged = TestClient(self.app, cookies={'ffs_session': 'forged-token'})
        self.assert_refused(forged.get('/api/projects'), 'forged session')
        forged.close()

    def test_sign_in_sign_out_and_disabled_accounts(self):
        provision(self.database)
        bad = self.anonymous.post('/api/auth/login', json={'username': 'admin.one', 'password': 'wrong-password-123'})
        unknown = self.anonymous.post('/api/auth/login', json={'username': 'nobody', 'password': 'wrong-password-123'})
        self.assertEqual((bad.status_code, unknown.status_code), (401, 401))
        self.assertEqual(bad.json(), unknown.json())   # the reply does not reveal which accounts exist
        self.sign_in()
        self.assertEqual(self.owner.get('/api/auth/session').json()['user']['username'], 'admin.one')
        created = self.owner.post('/api/users', json={'username': 'eng.two', 'display_name': 'Eng Two', 'role': 'author', 'password': 'engineer-password-2'})
        self.assertEqual(created.status_code, 201, created.text)
        engineer = TestClient(self.app)
        self.sign_in(engineer, 'eng.two', 'engineer-password-2')
        self.assertEqual(engineer.get('/api/projects').status_code, 200)
        self.assertEqual(engineer.post('/api/users', json={'username': 'x.y', 'display_name': 'X', 'role': 'author', 'password': 'another-password-3'}).status_code, 403)
        self.assertEqual(self.owner.post(f"/api/users/{created.json()['id']}/disable").status_code, 200)
        self.assert_refused(engineer.get('/api/projects'), 'disabled account session')
        self.assertEqual(engineer.post('/api/auth/login', json={'username': 'eng.two', 'password': 'engineer-password-2'}).status_code, 401)
        self.assertEqual(self.owner.post('/api/auth/logout').status_code, 200)
        self.assert_refused(self.owner.get('/api/projects'), 'after sign-out')
        actions = [entry['action'] for entry in Store(self.database).audit_log()['items']]
        for action in ('administrator_provisioned', 'login_failed', 'login', 'user_created', 'user_disabled', 'logout'):
            self.assertIn(action, actions)
        engineer.close()

    def test_first_administrator_only_through_the_server_command(self):
        account = {'username': 'first.admin', 'display_name': 'First', 'role': 'approver', 'password': 'first-admin-password'}
        self.assert_refused(self.anonymous.post('/api/users', json=account), 'public first-account registration')
        self.assert_refused(self.anonymous.get('/api/projects'), 'empty deployment read')
        self.assert_refused(self.anonymous.post('/api/projects', json={'name': 'x'}), 'empty deployment write')
        self.assertFalse(Store(self.database).has_users())
        provision(self.database)
        with self.assertRaises(SystemExit):
            provision(self.database, username='second.admin')
        with self.assertRaises(SystemExit):
            provision(Path(self.tmp.name)/'short.sqlite', password='short')
        self.assertEqual([u['username'] for u in Store(self.database).users()], ['admin.one'])

    def test_concurrent_first_accounts_create_exactly_one(self):
        store = Store(Path(self.tmp.name)/'race.sqlite')
        outcomes, barrier = [], threading.Barrier(8)
        digest = hash_password('race-password-123')

        def attempt(n):
            barrier.wait()
            try:
                store.create_first_user(f'admin.{n}', f'Admin {n}', 'approver', digest)
                outcomes.append('created')
            except ValueError:
                outcomes.append('refused')
        threads = [threading.Thread(target=attempt, args=(n,)) for n in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sorted(outcomes), ['created'] + ['refused']*7)
        self.assertEqual(len(store.users()), 1)

    def test_enterprise_review_probe_is_refused(self):
        # The enterprise review's anonymous-read probe (E-01), now expecting refusals.
        provision(self.database)
        self.sign_in()
        self.owner.post('/api/projects', json={'name': SECRET_NAME})
        rid = self.owner.post('/api/assessments', json={**full_pressure(), 'name': 'Synthetic confidential assessment'}).json()['id']
        for path in ['/api/projects', '/api/users', '/api/audit', f'/api/assessments/{rid}', f'/api/assessments/{rid}/engineering-report']:
            self.assert_refused(self.anonymous.get(path), path)
        self.assert_refused(self.anonymous.post('/api/projects', json={'name': 'unauthenticated mutation'}), 'write')


class LocalModeTests(unittest.TestCase):
    def test_local_mode_keeps_the_single_user_behaviour(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'local.sqlite', access='local')) as client:
            self.assertEqual(client.get('/api/auth/session').json()['access'], 'local')
            self.assertEqual(client.post('/api/projects', json={'name': 'open'}).status_code, 201)
            first = client.post('/api/users', json={'username': 'a.b', 'display_name': 'A', 'role': 'approver', 'password': 'local-password-12'})
            self.assertEqual(first.status_code, 201, first.text)
            again = client.post('/api/users', json={'username': 'c.d', 'display_name': 'C', 'role': 'approver', 'password': 'local-password-12'})
            self.assertEqual(again.status_code, 401)   # once an account exists, changes need a signed-in user
            self.assertEqual(client.get('/api/projects').status_code, 200)        # reading stays open locally
            self.assertEqual(client.post('/api/projects', json={'name': 'x'}).status_code, 401)


class NetworkedLocalModeTests(unittest.TestCase):
    """Codex review R-01 (0.97.2): a SQLite server reachable from a network never runs open."""

    def test_a_networked_host_forces_accounts(self):
        self.assertEqual(access_mode({'FFS_ALLOWED_HOSTS': 'demo.example.com'}), 'accounts')
        self.assertEqual(access_mode({'FFS_ALLOWED_HOSTS': '*'}), 'accounts')
        self.assertEqual(access_mode({'FFS_MODE': 'demo', 'FFS_ALLOWED_HOSTS': 'localhost, demo.example.com'}), 'accounts')
        self.assertEqual(access_mode({'FFS_ALLOWED_HOSTS': 'localhost,127.0.0.1'}), 'local')
        with self.assertRaises(RuntimeError):
            access_mode({'FFS_ALLOWED_HOSTS': 'demo.example.com', 'FFS_ACCESS': 'local'})

    def test_reviewed_configuration_refuses_anonymous_reads_and_writes(self):
        # The configuration Codex reproduced: SQLite, FFS_MODE left at its default, an external allowed host.
        with tempfile.TemporaryDirectory() as directory, mock.patch.dict(os.environ, {'FFS_ALLOWED_HOSTS': 'demo.example.com'}):
            os.environ.pop('FFS_MODE', None)
            os.environ.pop('FFS_ACCESS', None)
            app = create_app(Path(directory)/'networked.sqlite')
            with TestClient(app, base_url='http://demo.example.com', client=('203.0.113.7', 50000)) as client:
                self.assertEqual(client.get('/api/auth/session').json()['access'], 'accounts')
                self.assertEqual(client.post('/api/projects', json={'name': SECRET_NAME}).status_code, 401)
                self.assertEqual(client.get('/api/projects').status_code, 401)
            self.assertEqual(Store(Path(directory)/'networked.sqlite').projects(), [])

    def test_the_local_mode_answers_only_this_computer(self):
        with tempfile.TemporaryDirectory() as directory:
            app = create_app(Path(directory)/'local.sqlite', access='local')
            for client in (('127.0.0.1', 50000), ('::1', 50000)):
                with TestClient(app, base_url='http://127.0.0.1:8787', client=client) as local:
                    self.assertEqual(local.post('/api/projects', json={'name': 'local'}).status_code, 201, client)
            for client, headers in ((('192.168.1.20', 50000), {}), (('203.0.113.7', 50000), {}),
                                    (('127.0.0.1', 50000), {'X-Forwarded-For': '203.0.113.7'}),
                                    (('127.0.0.1', 50000), {'Forwarded': 'for=203.0.113.7'}), (('127.0.0.1', 50000), {'X-Real-IP': '203.0.113.7'})):
                with TestClient(app, base_url='http://127.0.0.1:8787', client=client, headers=headers) as remote:
                    for method, path in (('GET', '/api/projects'), ('POST', '/api/projects'), ('GET', '/'), ('GET', '/api/health')):
                        response = remote.request(method, path, json={'name': 'remote'} if method == 'POST' else None)
                        self.assertEqual(response.status_code, 403, f'{client} {headers} {method} {path}')
                        self.assertEqual(response.json(), {'detail': LOCAL_ONLY})
                        self.assertEqual(response.headers.get('x-content-type-options'), 'nosniff')
                        self.assertNotIn('"name"', response.text)
            with TestClient(app, base_url='http://demo.example.com', client=('127.0.0.1', 50000)) as proxied:
                self.assertEqual(proxied.get('/api/projects').status_code, 400)   # a non-loopback host name is not trusted locally
            with TestClient(app) as test_client:
                self.assertEqual([p['name'] for p in test_client.get('/api/projects').json()], ['local', 'local'])


class SignInLimitTests(unittest.TestCase):
    """Codex review R-02 (0.97.2): failed sign-ins are bounded per account name and per client address."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = Path(self.tmp.name)/'limits.sqlite'
        self.app = create_app(self.database, access='accounts')
        provision(self.database)

    def tearDown(self):
        self.tmp.cleanup()

    def attempt(self, username, password, client=('198.51.100.1', 50000)):
        with TestClient(self.app, client=client) as http:
            return http.post('/api/auth/login', json={'username': username, 'password': password})

    def test_an_account_name_is_refused_after_five_failures_known_or_unknown(self):
        for username in ('admin.one', 'nobody.here'):
            for n in range(5):
                self.assertEqual(self.attempt(username, f'wrong-password-{n}', ('198.51.100.%d' % n, 50000)).status_code, 401, (username, n))
            refused = self.attempt(username, PASSWORD if username == 'admin.one' else 'x', ('198.51.100.99', 50000))
            self.assertEqual(refused.status_code, 429, username)   # even the right password, from another address
            self.assertGreater(int(refused.headers['retry-after']), 0)
            self.assertEqual(refused.headers['cache-control'], 'no-store')
            self.assertIn('Too many sign-in attempts', refused.json()['detail'])
            self.assertEqual(self.attempt(username.upper(), 'x').status_code, 429)   # case does not make a new name
        self.assertEqual(self.attempt('nobody.here', 'x').json(), self.attempt('admin.one', 'x').json())
        actions = [e['action'] for e in Store(self.database).audit_log(limit=500)['items']]
        self.assertEqual(actions.count('login_failed'), 10)
        self.assertEqual(actions.count('login_throttled'), 2)   # one entry per name and lockout, however often it is retried

    def test_the_wait_ends_and_a_success_clears_the_count(self):
        for n in range(4):
            self.assertEqual(self.attempt('admin.one', 'wrong-password').status_code, 401)
        self.assertEqual(self.attempt('admin.one', PASSWORD).status_code, 200)
        for n in range(4):
            self.assertEqual(self.attempt('admin.one', 'wrong-password').status_code, 401, n)
        self.assertEqual(self.attempt('admin.one', 'wrong-password').status_code, 401)
        self.assertEqual(self.attempt('admin.one', PASSWORD).status_code, 429)
        # Recovery: once the failures are older than the window, the account signs in again.
        later = '9999-01-01T00:00:00+00:00'
        with mock.patch('backend.app.sign_in_window_start', return_value=later):
            self.assertEqual(self.attempt('admin.one', PASSWORD).status_code, 200)

    def test_simultaneous_guesses_on_one_name_stay_within_the_limit(self):
        from concurrent.futures import ThreadPoolExecutor
        def guess(n):
            with TestClient(self.app, client=('198.51.100.%d' % n, 50000)) as http:
                return http.post('/api/auth/login', json={'username': 'admin.one', 'password': f'wrong-{n}'}).status_code
        with ThreadPoolExecutor(max_workers=16) as pool:
            codes = list(pool.map(guess, range(16)))
        self.assertLessEqual(codes.count(401), 5, codes)   # at most the limit is checked, however many arrive together
        self.assertEqual(codes.count(401) + codes.count(429), 16, codes)
        failures = [e for e in Store(self.database).audit_log(limit=500)['items'] if e['action'] == 'login_failed']
        self.assertLessEqual(len(failures), 5)

    def test_the_client_address_is_the_proxy_appended_entry(self):
        self.app.state.sign_in_limiter.client_limit = 3
        with TestClient(self.app, client=('10.0.1.5', 50000)) as alb:   # every request arrives from the load balancer
            for n in range(3):
                forged = {'X-Forwarded-For': f'192.0.2.{n}, 203.0.113.9'}   # the caller's forged entry, then the proxy's
                self.assertEqual(alb.post('/api/auth/login', json={'username': f'u{n}', 'password': 'x'}, headers=forged).status_code, 401)
            refused = alb.post('/api/auth/login', json={'username': 'admin.one', 'password': PASSWORD},
                               headers={'X-Forwarded-For': '192.0.2.77, 203.0.113.9'})
            self.assertEqual(refused.status_code, 429)   # a new forged first entry does not make a new client
            other = alb.post('/api/auth/login', json={'username': 'admin.one', 'password': PASSWORD},
                             headers={'X-Forwarded-For': '203.0.113.9, 198.51.100.4'})
            self.assertEqual(other.status_code, 200)   # a forged victim address in front does not lock the real client out
        clients = {e['detail'].get('client') for e in Store(self.database).audit_log(limit=500)['items'] if e['action'] == 'login_failed'}
        self.assertEqual(clients, {'203.0.113.9'})

    def test_the_limiter_memory_is_bounded(self):
        from backend.identity import SignInLimiter
        limiter = SignInLimiter()
        limiter.MAX_TRACKED = 50
        for n in range(500):
            limiter.failed(f'forged-{n}')
            limiter.first_refusal(f'name-{n}', 60)
            limiter.begin(f'name-{n}', [], f'forged-{n}')
            limiter.end(f'name-{n}')
        self.assertLessEqual(len(limiter._clients), 51)
        self.assertLessEqual(len(limiter._refused), 51)
        self.assertEqual(limiter._pending, {})

    def test_one_client_address_is_bounded_across_names(self):
        self.app.state.sign_in_limiter.client_limit = 3
        for n in range(3):
            self.assertEqual(self.attempt(f'user.{n}', 'wrong-password').status_code, 401)
        self.assertEqual(self.attempt('admin.one', PASSWORD).status_code, 429)
        self.assertEqual(self.attempt('admin.one', PASSWORD, ('198.51.100.2', 50000)).status_code, 200)

class MatrixTests(unittest.TestCase):
    def test_the_committed_access_matrix_is_current(self):
        import runpy
        module = runpy.run_path(str(ROOT/'scripts/build_access_matrix.py'))
        self.assertEqual((ROOT/'docs/ACCESS_MATRIX.md').read_text(), module['render'](),
                         'Regenerate docs/ACCESS_MATRIX.md with python3 scripts/build_access_matrix.py')


if __name__ == '__main__':
    unittest.main()
