"""Deployment settings (0.93.0, EDR-H28): database selection, allowed hosts, secure cookies, readiness and response headers."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import create_app, deployment_settings
from backend.db import Row, is_postgres_url, redact, with_password
from backend.identity import hash_password
from backend.storage import Store
from workspace_db import POSTGRES

ROOT = Path(__file__).resolve().parents[1]
KIND = 'postgres' if POSTGRES else 'sqlite'


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/'w.sqlite'

    def tearDown(self):
        self.tmp.cleanup()

    def test_unset_environment_is_the_local_workbench(self):
        with patch.dict(os.environ, {}, clear=True):
            settings = deployment_settings()
        self.assertEqual(Path(settings['database']), ROOT/'data'/'workbench.sqlite')
        self.assertEqual((settings['secure_cookies'], settings['mode'], settings['schema']), (False, 'local-development', None))
        self.assertEqual(settings['allowed_hosts'], ['localhost', '127.0.0.1', '[::1]', 'testserver'])

    def test_database_url_wins_and_a_malformed_one_is_refused(self):
        with patch.dict(os.environ, {'FFS_DATABASE_URL': 'postgresql://u:secret@db/ffs', 'FFS_DB_PATH': str(self.path), 'FFS_DATABASE_SCHEMA': 'ffs'}):
            self.assertEqual((deployment_settings()['database'], deployment_settings()['schema']), ('postgresql://u:secret@db/ffs', 'ffs'))
        for bad in ('postgresql:/db/ffs', 'mysql://db/ffs', 'db/ffs.sqlite'):
            with self.subTest(bad=bad), patch.dict(os.environ, {'FFS_DATABASE_URL': bad}), self.assertRaisesRegex(RuntimeError, 'postgres'):
                deployment_settings()
        self.assertFalse(self.path.exists())

    def test_password_from_its_own_variable_and_wildcard_host(self):
        env = {'FFS_DATABASE_URL': 'postgresql://ffs@db.example.internal:5432/ffs?sslmode=require', 'FFS_DATABASE_PASSWORD': 'p@ss:w/rd%', 'FFS_ALLOWED_HOSTS': '*'}
        with patch.dict(os.environ, env):
            settings = deployment_settings()
        self.assertEqual(settings['database'], 'postgresql://ffs:p%40ss%3Aw%2Frd%25@db.example.internal:5432/ffs?sslmode=require')
        self.assertEqual(settings['allowed_hosts'], ['*'])
        with patch.dict(os.environ, {**env, 'FFS_DATABASE_URL': 'postgresql://ffs:old@db/ffs'}), self.assertRaisesRegex(RuntimeError, 'without a password'):
            deployment_settings()
        with patch.dict(os.environ, {'FFS_ALLOWED_HOSTS': '*'}):
            client = TestClient(create_app(self.path), base_url='http://10.0.1.23:8787')
        self.assertEqual(client.get('/api/ready').status_code, 200)

    def test_migration_downloads_an_https_source(self):
        import io, runpy
        fetch = runpy.run_path(str(ROOT/'scripts/migrate_sqlite_to_postgres.py'))['fetch']
        with patch('urllib.request.urlopen', return_value=io.BytesIO(b'SQLite format 3\x00 body')) as opened:
            path = fetch('https://bucket.s3.amazonaws.com/w.sqlite?X-Amz-Signature=x', self.tmp.name)
        self.assertEqual(path.read_bytes(), b'SQLite format 3\x00 body'); self.assertEqual(opened.call_args.kwargs['timeout'], 300)

    def test_url_helpers(self):
        self.assertTrue(is_postgres_url('postgres://h/db')); self.assertTrue(is_postgres_url('postgresql://h/db'))
        self.assertFalse(is_postgres_url('/tmp/postgresql://x')); self.assertFalse(is_postgres_url(Path('a.sqlite')))
        self.assertEqual(redact('postgresql://ffs:secret@db:5432/ffs'), 'postgresql://ffs@db:5432/ffs')
        self.assertEqual(with_password('postgresql://u@h/d', 'a b'), 'postgresql://u:a%20b@h/d')
        self.assertEqual(redact('postgresql:///ffs?host=/run/pg'), 'postgresql:///ffs?host=/run/pg')
        row = Row(['a', 'b'], (1, 'x'))
        self.assertEqual((row[0], row['b'], dict(row), tuple(row), len(row)), (1, 'x', {'a': 1, 'b': 'x'}, (1, 'x'), 2))

    def test_allowed_hosts_secure_cookie_headers_and_readiness(self):
        env = {'FFS_ALLOWED_HOSTS': 'ffs.example.com, ffs2.example.com', 'FFS_COOKIE_SECURE': '1', 'FFS_MODE': 'production'}
        with patch.dict(os.environ, env):
            client = TestClient(create_app(self.path), base_url='https://ffs.example.com')
        health = client.get('/api/health')
        self.assertEqual(health.status_code, 200)
        self.assertEqual((health.json()['mode'], health.json()['database']), ('production', KIND))
        self.assertEqual(health.headers['strict-transport-security'], 'max-age=31536000')
        self.assertEqual((health.headers['x-content-type-options'], health.headers['referrer-policy']), ('nosniff', 'same-origin'))
        self.assertEqual(client.get('/api/health', headers={'host': 'ffs2.example.com'}).status_code, 200)
        self.assertEqual(client.get('/api/health', headers={'host': 'evil.example.com'}).status_code, 400)
        ready = client.get('/api/ready')
        self.assertEqual((ready.status_code, ready.json()['database'], ready.headers['cache-control']), (200, KIND, 'no-store'))
        # 0.97.0 (E-01): a deployment has no public first-account registration; the administrator is provisioned on the server.
        refused = client.post('/api/users', json={'username': 'approver', 'display_name': 'A', 'role': 'approver', 'password': 'a-long-password-1'})
        self.assertEqual(refused.status_code, 401)
        Store(self.path).create_first_user('approver', 'A', 'approver', hash_password('a-long-password-1'))
        login = client.post('/api/auth/login', json={'username': 'approver', 'password': 'a-long-password-1'})
        self.assertEqual(login.status_code, 200, login.text)
        cookie = login.headers['set-cookie'].lower()
        self.assertIn('secure', cookie); self.assertIn('httponly', cookie); self.assertIn('samesite=strict', cookie)
        self.assertEqual(client.get('/api/workspace').json()['database_kind'], KIND)

    def test_local_cookie_is_not_secure_and_ready_reports_an_unreachable_database(self):
        client = TestClient(create_app(self.path))
        client.post('/api/users', json={'username': 'approver', 'display_name': 'A', 'role': 'approver', 'password': 'a-long-password-1'})
        login = client.post('/api/auth/login', json={'username': 'approver', 'password': 'a-long-password-1'})
        self.assertNotIn('secure', login.headers['set-cookie'].lower())
        self.assertNotIn('strict-transport-security', login.headers)
        with patch('backend.storage.Store.ping', side_effect=OSError('down')):
            ready = client.get('/api/ready')
        self.assertEqual((ready.status_code, ready.json()['status']), (503, 'unavailable'))


if __name__ == '__main__':
    unittest.main()
