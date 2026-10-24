"""PostgreSQL workspace (0.93.0, EDR-H28): schema parity with SQLite, append-only enforcement, writer serialisation, and the
verified SQLite-to-PostgreSQL copy. Runs only when FFS_TEST_DATABASE_URL names a PostgreSQL database (CI provides one)."""
import re
import hashlib
import os
import runpy
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.storage import APPEND_ONLY, SCHEMA_VERSION, RevisionConflict, Store

ROOT = Path(__file__).resolve().parents[1]
URL = os.environ.get('FFS_TEST_DATABASE_URL')


def sqlite_store(path):
    """A real SQLite store, even under scripts/run_tests_postgres.py (which redirects path-based stores to PostgreSQL)."""
    init = getattr(Store.__init__, '__wrapped__', Store.__init__)
    store = Store.__new__(Store)
    init(store, path)
    return store


@unittest.skipUnless(URL, 'set FFS_TEST_DATABASE_URL to run the PostgreSQL tests')
class PostgresTests(unittest.TestCase):
    def setUp(self):
        self.schema = 'tp_' + uuid4().hex[:16]
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        with Store(URL).connect() as db:
            db.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')
        self.tmp.cleanup()

    def store(self):
        return Store(URL, schema=self.schema)

    def test_schema_matches_sqlite_table_for_table(self):
        lite = sqlite_store(Path(self.tmp.name)/'w.sqlite')
        with lite.connect() as db:
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
            expected = {t: {r[1] for r in db.execute(f'PRAGMA table_info({t})')} for t in tables}
        with self.store().connect() as db:
            found = {}
            for table, column in db.execute('SELECT table_name, column_name FROM information_schema.columns WHERE table_schema=?', (self.schema,)):
                found.setdefault(table, set()).add(column)
            version = db.execute("SELECT value FROM ffs_meta WHERE key='schema_version'").fetchone()[0]
        self.assertEqual(found.pop('ffs_meta'), {'key', 'value'})
        self.assertEqual(found, expected)
        self.assertEqual(int(version), SCHEMA_VERSION)

    def assert_append_only(self, store, tables):
        import psycopg
        for table in tables:
            message = APPEND_ONLY[table].rstrip('.')
            column = 'at' if table in ('project_events', 'audit_log', 'project_members', 'project_visibility') else 'sha256' if table == 'issuance_files' else 'created_at'
            for sql in (f'UPDATE {table} SET {column} = {column}', f'DELETE FROM {table}', f'TRUNCATE {table} CASCADE'):
                with self.subTest(sql=sql), self.assertRaisesRegex(psycopg.IntegrityError, message):
                    with store.connect() as db:
                        db.execute(sql)

    def test_append_only_tables_refuse_truncate_even_when_empty(self):
        import psycopg
        store = self.store()
        for table, message in APPEND_ONLY.items():
            with self.subTest(table=table), self.assertRaisesRegex(psycopg.IntegrityError, message.rstrip('.')):
                with store.connect() as db:
                    db.execute(f'TRUNCATE {table} CASCADE')

    def test_future_schema_is_refused(self):
        store = self.store()
        with store.connect() as db:
            db.execute("UPDATE ffs_meta SET value='99' WHERE key='schema_version'")
        with self.assertRaisesRegex(RuntimeError, 'newer than supported'):
            self.store()

    def test_writers_are_serialised_like_sqlite(self):
        store = self.store()
        project = store.create_project({'name': 'P', 'description': ''})
        draft = store.create_draft(project['id'], {'title': 'D', 'basis': {}, 'calculation': {}})
        barrier = Barrier(6)

        def edit(n):
            barrier.wait()
            try:
                return store.update_draft(draft['id'], 1, {'title': f'edit {n}'})['revision']
            except RevisionConflict:
                return None
        with ThreadPoolExecutor(6) as pool:
            outcomes = list(pool.map(edit, range(6)))
        self.assertEqual(sorted(o for o in outcomes if o), [2])
        self.assertEqual([r['revision'] for r in store.revisions(draft['id'])], [2, 1])

    def test_sqlite_workspace_copies_exactly_and_reads_the_same(self):
        source = Path(self.tmp.name)/'demo.sqlite'
        seed = runpy.run_path(str(ROOT/'scripts/seed_demo_workspace.py'))['seed']
        with patch.object(Store, '__init__', getattr(Store.__init__, '__wrapped__', Store.__init__)):
            seed(source)
            # The demo has no review, comment or tool run; add one of each so every append-only table travels.
            from test_tool_runs import ENDPOINTS, PAYLOADS, save_body
            with TestClient(create_app(source)) as client:
                client.post('/api/auth/login', json={'username': 'demo.approver', 'password': 'demo-approver-2026'})
                run = client.get('/api/assessments').json()[0]
                for path, body in ((f"/api/reviews/assessment/{run['id']}", {'state': 'submitted', 'reviewer_name': 'A', 'reviewer_role': 'author'}),
                                   (f"/api/comments/assessment/{run['id']}", {'body': 'Check STEP 2', 'author_name': 'A', 'anchor_step': 2}),
                                   ('/api/tool-runs', save_body('ring', client.post(ENDPOINTS['ring'], json=PAYLOADS['ring']).json(), run['project_id']))):
                    response = client.post(path, json=body)
                    self.assertEqual(response.status_code, 201, response.text)
            # 0.99.0: an issuance with its stored package bytes, so the schema-11 tables travel too (written at the store with a complete
            # payload; no acceptance is needed for the copy).
            from backend.issuance import independence_statement, payload as issuance_payload
            from backend.app import development_versions
            body = issuance_payload(record_type='assessment', record_id=run['id'], record_label=run['name'], fingerprint=run.get('input_hash') or run['id'],
                                    versions=development_versions(), template_version='test', acceptance={'accepted_sequence': 1, 'accepted_at': 'x', 'accepted_by': 'A',
                                    'accepted_user_id': None, 'history_length': 1, 'independence': None}, policy_record={'policy': {'name': 'p'}, 'sequence': 1},
                                    policy_checks=[], comments_summary={'count': 0, 'threads': 0, 'open': 0}, basis={}, actor=None, issuer_name='A', firm_reference='',
                                    conclusion='other', conclusion_text='copy test', independence=independence_statement(None, None, 'none'))
            body['pdf_note'] = None
            Store(source).add_issuance('assessment', run['id'], body, {'html': b'<html>issued package bytes for the copy test</html>', 'pdf': b'%PDF-1.4 test'})
            # 0.99.31: a visibility change, so the schema-14 tables travel too (the demo projects' creator is their lead; back to firm-visible).
            Store(source).set_project_visibility(run['project_id'], 'restricted', None, 'copy test')
            Store(source).set_project_visibility(run['project_id'], 'firm', None, 'copy test')
        fingerprint = hashlib.sha256(source.read_bytes()).hexdigest()
        migrate = runpy.run_path(str(ROOT/'scripts/migrate_sqlite_to_postgres.py'))['migrate']
        report = migrate(source, URL, self.schema)
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), fingerprint, 'the source must not change')
        with sqlite3.connect(source) as db:
            for table, copied in report['tables'].items():
                self.assertEqual(copied['rows'], db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0], table)
        self.assertGreater(report['tables']['assessments']['rows'], 0); self.assertGreater(report['tables']['audit_log']['rows'], 0)
        with self.assertRaisesRegex(SystemExit, 'not empty'):
            migrate(source, URL, self.schema)

        with patch.object(Store, '__init__', getattr(Store.__init__, '__wrapped__', Store.__init__)):
            lite = TestClient(create_app(source))
        with patch.dict(os.environ, {'FFS_DATABASE_URL': URL, 'FFS_DATABASE_SCHEMA': self.schema}):
            # 0.97.0 (E-01): a hosted database is a deployment and requires accounts; an anonymous read is refused.
            with TestClient(create_app()) as deployed:
                self.assertEqual(deployed.get('/api/projects').status_code, 401)
            # The copy comparison reads both workspaces the same way, so the PostgreSQL app is built in the local mode explicitly.
            pg = TestClient(create_app(access='local'))
        self.assertEqual(pg.get('/api/ready').json()['database'], 'postgres')
        paths = ['/api/projects?include_archived=true', '/api/drafts', '/api/studies', '/api/tool-runs', '/api/audit?limit=100',
                 '/api/policy', '/api/policy/history', '/api/library/materials', '/api/library/weld-procedures', '/api/users']
        for project in lite.get('/api/projects').json():
            paths += [f"/api/projects/{project['id']}/events", f"/api/projects/{project['id']}/report"]
        for run in lite.get('/api/assessments').json():
            paths += [f"/api/assessments/{run['id']}", f"/api/assessments/{run['id']}/report",
                      f"/api/assessments/{run['id']}/engineering-report", f"/api/comments/assessment/{run['id']}",
                      f"/api/reviews/assessment/{run['id']}"]
        for tool in lite.get('/api/tool-runs').json()['items']:
            paths += [f"/api/tool-runs/{tool['id']}", f"/api/tool-runs/{tool['id']}/report"]
        for study in lite.get('/api/studies').json()['items']:
            paths += [f"/api/studies/{study['id']}", f"/api/studies/{study['id']}/report"]
        for path in paths:
            with self.subTest(path=path):
                a, b = lite.get(path), pg.get(path)
                self.assertEqual(a.status_code, b.status_code)
                # A rendered report states the minute it was generated; the two renders may straddle a minute boundary (0.99.10).
                generated = re.compile(rb'Generated \d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC')
                self.assertEqual(generated.sub(b'Generated <time>', a.content), generated.sub(b'Generated <time>', b.content))
        # Identity counters continue after the copied rows.
        before = pg.get('/api/audit?limit=1').json()['items'][0]['id']
        self.assertEqual(pg.post('/api/auth/login', json={'username': 'demo.approver', 'password': 'demo-approver-2026'}).status_code, 200)
        self.assertEqual(pg.get('/api/audit?limit=1').json()['items'][0]['id'], before + 1)
        lite.close(); pg.close()
        # Every append-only table of the copied workspace holds rows, and none of them can be changed.
        populated = [t for t, c in report['tables'].items() if t in APPEND_ONLY and c['rows']]
        self.assertEqual(sorted(populated), sorted(APPEND_ONLY))
        self.assert_append_only(self.store(), populated)


if __name__ == '__main__':
    unittest.main()
