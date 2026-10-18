"""Project rename, archive, restore and delete (schema 4); saved engineering records are never removed."""
from pathlib import Path
import sqlite3
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.examples import EXAMPLES
from backend.storage import SCHEMA_VERSION, Store
from workspace_db import INTEGRITY, raw, sqlite_only


class ProjectManagementTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/'workspace.sqlite'
        self.client = TestClient(create_app(self.path))

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def project(self, name='Unit 7 revalidation'):
        response = self.client.post('/api/projects', json={'name': name, 'description': 'Demo'})
        self.assertEqual(response.status_code, 201)
        return response.json()

    def test_create_rename_archive_restore_and_counts(self):
        project = self.project()
        self.assertEqual((project['draft_count'], project['run_count'], project['study_count'], project['archived_at']), (0, 0, 0, None))
        renamed = self.client.patch(f"/api/projects/{project['id']}", json={'name': 'Unit 7 — 2026', 'description': 'Renamed'}).json()
        self.assertEqual(renamed['name'], 'Unit 7 — 2026')
        archived = self.client.post(f"/api/projects/{project['id']}/archive").json()
        self.assertIsNotNone(archived['archived_at'])
        self.assertEqual(self.client.get('/api/projects').json(), [])
        self.assertEqual(len(self.client.get('/api/projects?include_archived=true').json()), 1)
        restored = self.client.post(f"/api/projects/{project['id']}/restore").json()
        self.assertIsNone(restored['archived_at'])
        events = [e['action'] for e in self.client.get(f"/api/projects/{project['id']}/events").json()]
        self.assertEqual(events, ['created', 'updated', 'archived', 'restored'])

    def test_delete_only_when_empty_and_records_are_kept(self):
        empty = self.project('Scratch')
        deleted = self.client.delete(f"/api/projects/{empty['id']}")
        self.assertEqual(deleted.status_code, 200); self.assertTrue(deleted.json()['deleted'])
        self.assertEqual(self.client.get(f"/api/projects/{empty['id']}/events").status_code, 404)
        with raw(self.path) as db:     # the audit event survives the delete
            self.assertEqual(db.execute("SELECT action FROM project_events WHERE project_id=? ORDER BY id", (empty['id'],)).fetchall(),
                             [('created',), ('deleted',)])
        used = self.project('With a run')
        draft = self.client.post('/api/drafts', json={'project_id': used['id'], 'title': 'CD1-1', 'basis': {},
                                                      'calculation': {'example_id': 'sample-9-5', 'inputs': EXAMPLES['sample-9-5']['inputs']}})
        self.assertEqual(draft.status_code, 201, draft.text)
        run = self.client.post(f"/api/drafts/{draft.json()['id']}/runs", json={'expected_revision': 1})
        self.assertEqual(run.status_code, 201, run.text)
        refused = self.client.delete(f"/api/projects/{used['id']}")
        self.assertEqual(refused.status_code, 409); self.assertIn('archive the project instead', refused.json()['detail'])
        self.assertEqual(self.client.get('/api/assessments/'+run.json()['id']).status_code, 200)
        self.assertEqual(self.client.get('/api/projects').json()[0]['run_count'], 1)

    def test_event_log_is_append_only_and_missing_projects(self):
        project = self.project()
        with raw(self.path) as db:
            with self.assertRaises(INTEGRITY):
                db.execute('DELETE FROM project_events')
        for method, url in [('patch', '/api/projects/missing'), ('post', '/api/projects/missing/archive'), ('delete', '/api/projects/missing')]:
            kwargs = {'json': {'name': 'x'}} if method == 'patch' else {}
            self.assertEqual(getattr(self.client, method)(url, **kwargs).status_code, 404)
        self.assertEqual(self.client.patch(f"/api/projects/{project['id']}", json={'name': ''}).status_code, 422)

    @sqlite_only
    def test_schema_3_workspace_migrates_without_changing_records(self):
        legacy = Path(self.tmp.name)/'v3.sqlite'
        Store(legacy)
        with sqlite3.connect(legacy) as db:                      # rebuild as a schema-3 file
            db.execute('DROP TABLE project_archive'); db.execute('DROP TRIGGER project_events_no_update')
            db.execute('DROP TRIGGER project_events_no_delete'); db.execute('DROP TABLE project_events')
            db.execute("INSERT INTO projects VALUES ('p', 'Legacy', 'Kept', '2026-01-01')")
            db.execute('PRAGMA user_version = 3')
            before = db.execute('SELECT * FROM projects').fetchall()
        store = Store(legacy)
        with sqlite3.connect(legacy) as db:
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], SCHEMA_VERSION)
            self.assertEqual(db.execute('SELECT * FROM projects').fetchall(), before)
        self.assertEqual(store.projects()[0]['name'], 'Legacy')
        self.assertEqual(store.archive_project('p', True)['name'], 'Legacy')


if __name__ == '__main__':
    unittest.main()
