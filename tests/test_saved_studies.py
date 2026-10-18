"""Immutable study archives, safe retries and transactional workspace migration."""
import copy
import hashlib
import json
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
from backend.saved_studies import SaveStudyRequest, save_study
from backend.storage import SCHEMA_VERSION, Store
from backend.studies import StudyRequest, preview_study
from workspace_db import INTEGRITY, dump, raw, sqlite_only

FIXTURES = Path(__file__).resolve().parents[1] / 'docs/fixtures'


def command(data=None, **context):
    study = data if data is not None else json.loads((FIXTURES / 'study-preview-request.json').read_text())
    preview = preview_study(StudyRequest.model_validate(study))
    return {'study': study, 'expected_study_hash': preview['study_hash'],
            'project_id': None, 'source_study_id': None, 'idempotency_key': str(uuid4()), **context}, preview


def snapshot(path):
    return dump(path)


class SavedStudyApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'studies.sqlite'
        self.client = TestClient(create_app(self.path))
        self.body, self.preview = command()

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def save(self, body=None):
        response = self.client.post('/api/studies', json=body or self.body)
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def project(self, name='Unit 100'):
        response = self.client.post('/api/projects', json={'name': name})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_save_exact_partial_preview_and_summary_without_creating_assessment_runs(self):
        record = self.save()
        self.assertEqual(record['record_version'], '1.0.0')
        self.assertTrue(record['saved_to_workspace'])
        self.assertEqual(record['preview'], self.preview)
        fixture_record = json.loads((FIXTURES / 'saved-study-response.json').read_text())
        fixture_command = json.loads((FIXTURES / 'saved-study-request.json').read_text())
        self.assertEqual(fixture_record['preview'], self.preview)
        self.assertEqual(set(fixture_record), set(record))
        self.assertEqual(SaveStudyRequest.model_validate(fixture_command).study.model_dump(), self.preview['request'])
        self.assertEqual([c['status'] for c in record['preview']['cases']], ['calculated', 'incomplete', 'blocked'])
        self.assertEqual(record['preview']['disposition'], 'not_evaluated')
        self.assertIsNone(record['project_id'])
        self.assertIsNone(record['project_name'])
        self.assertIsNone(record['source_study_id'])
        self.assertTrue(record['created_at'].endswith('+00:00'))
        unhashed = {key: value for key, value in record['preview'].items() if key != 'study_hash'}
        self.assertEqual(hashlib.sha256(json.dumps(unhashed, sort_keys=True, separators=(',', ':'),
                                                  allow_nan=False).encode()).hexdigest(), self.preview['study_hash'])
        self.assertEqual(self.client.get('/api/studies/' + record['id']).json(), record)
        page = self.client.get('/api/studies').json()
        self.assertEqual((page['total'], page['limit'], page['offset']), (1, 50, 0))
        item = page['items'][0]
        fixture_item = json.loads((FIXTURES / 'saved-study-list-response.json').read_text())['items'][0]
        self.assertEqual({k: v for k, v in item.items() if k not in ('id', 'created_at')},
                         {k: v for k, v in fixture_item.items() if k not in ('id', 'created_at')})
        self.assertEqual(item['id'], record['id'])
        self.assertEqual(item['example_id'], 'sample-9-5')
        for key in ('summary', 'study_hash', 'study_version', 'engine_version', 'standard', 'edition'):
            self.assertEqual(item[key], self.preview[key])
        self.assertNotIn('preview', item)
        self.assertNotIn('request', item)
        self.assertNotIn('idempotency_key', record)
        self.assertEqual(self.client.get('/api/assessments').json(), [])
        self.assertEqual(self.client.get('/api/drafts').json(), [])

    def test_all_blocked_and_all_complete_studies_can_be_archived(self):
        for case_indices, status in (([0, 0], 'calculated'), ([2, 2], 'blocked')):
            with self.subTest(status=status):
                data = copy.deepcopy(self.body['study'])
                data['cases'] = [copy.deepcopy(data['cases'][i]) for i in case_indices]
                data['cases'][1]['id'] = 'another-case'
                body, expected = command(data)
                record = self.save(body)
                self.assertEqual(record['preview'], expected)
                self.assertEqual(expected['summary']['counts'][status], 2)

    def test_stale_preview_or_changed_name_is_a_conflict_and_writes_nothing(self):
        before = snapshot(self.path)
        for changed in ({**self.body, 'expected_study_hash': '0'*64},
                        {**self.body, 'study': {**self.body['study'], 'name': 'Changed after preview'}}):
            response = self.client.post('/api/studies', json=changed)
            self.assertEqual(response.status_code, 409, response.text)
            self.assertIn('Preview the study again', response.json()['detail'])
            self.assertEqual(snapshot(self.path), before)

    def test_client_results_metadata_invalid_keys_and_nested_inputs_are_rejected(self):
        invalid = []
        for key in ('preview', 'result', 'created_at', 'engine_version', 'id'):
            invalid.append({**self.body, key: 'untrusted'})
        for key, values in (
                ('idempotency_key', ('', 'not-a-uuid', None)),
                ('expected_study_hash', ('0'*63, 'A'*64, '0'*64+'\n', None)),
                ('project_id', ('', ' ', 'x'*101)), ('source_study_id', ('', ' ', 'x'*101))):
            invalid.extend({**self.body, key: value} for value in values)
        nested = copy.deepcopy(self.body)
        nested['study']['cases'][1]['calculation']['inputs']['pressure'] = None
        invalid.append(nested)
        before = snapshot(self.path)
        for data in invalid:
            with self.subTest(data=data):
                response = self.client.post('/api/studies', json=data)
                self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(snapshot(self.path), before)

    def test_project_and_source_links_preserve_original_record_on_edited_copy(self):
        first_project = self.project()
        second_project = self.project('Unit 200')
        data = copy.deepcopy(self.body['study'])
        data['cases'][0]['id'] = 'original-baseline-id'
        body, expected = command(data, project_id=first_project['id'])
        source = self.save(body)
        edited = copy.deepcopy(source['preview']['request'])
        edited['name'] = 'Explicit editable copy'
        edited['cases'][0]['label'] = 'Revised baseline label'
        copy_body, copy_preview = command(edited, project_id=second_project['id'], source_study_id=source['id'])
        copied = self.save(copy_body)
        self.assertNotEqual(copied['id'], source['id'])
        self.assertNotEqual(copied['preview']['study_hash'], source['preview']['study_hash'])
        self.assertEqual(copied['source_study_id'], source['id'])
        self.assertEqual(copied['project_name'], 'Unit 200')
        self.assertEqual(copied['preview'], copy_preview)
        self.assertEqual(copied['preview']['request']['cases'][0]['id'], 'original-baseline-id')
        self.assertEqual(self.client.get('/api/studies/' + source['id']).json(), source)
        self.assertEqual(source['preview'], expected)
        # Names are recorded at save time, even if a future project editor renames it.
        with raw(self.path) as db:
            db.execute('UPDATE projects SET name=? WHERE id=?', ('Renamed', first_project['id']))
        self.assertEqual(self.client.get('/api/studies/' + source['id']).json()['project_name'], 'Unit 100')
        self.assertEqual(self.client.get('/api/studies', params={'project_id': first_project['id']}).json()['items'][0]['project_name'], 'Unit 100')

    def test_missing_references_and_reads_are_404_without_writes(self):
        before = snapshot(self.path)
        for key in ('project_id', 'source_study_id'):
            response = self.client.post('/api/studies', json={**self.body, key: 'missing'})
            self.assertEqual(response.status_code, 404, response.text)
        self.assertEqual(self.client.get('/api/studies/missing').status_code, 404)
        self.assertEqual(self.client.get('/api/studies', params={'project_id': 'missing'}).status_code, 404)
        self.assertEqual(snapshot(self.path), before)
        # A rejected save has not consumed its retry key.
        self.save()

    def test_successful_retry_survives_restart_and_bypasses_new_engine(self):
        record = self.save()
        before = snapshot(self.path)
        with patch('backend.saved_studies.preview_study', side_effect=AssertionError('Do not recalculate')), \
                patch('backend.studies.calculate', side_effect=AssertionError('Do not recalculate')):
            with TestClient(create_app(self.path)) as restarted:
                response = restarted.post('/api/studies', json=self.body)
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(response.json(), record)
                self.assertEqual(restarted.get('/api/studies/' + record['id']).json(), record)
                self.assertEqual(restarted.get('/api/studies').json()['items'][0]['study_hash'], record['preview']['study_hash'])
        self.assertEqual(snapshot(self.path), before)

    def test_retry_digest_normalizes_defaults_and_uuid_spelling(self):
        record = self.save()
        retry = copy.deepcopy(self.body)
        retry.pop('project_id')
        retry.pop('source_study_id')
        retry['idempotency_key'] = retry['idempotency_key'].upper()
        retry['study'] = copy.deepcopy(self.preview['request'])
        response = self.client.post('/api/studies', json=retry)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), record)

    def test_reusing_retry_key_with_changed_content_conflicts_before_calculation(self):
        self.save()
        before = snapshot(self.path)
        changed_study = copy.deepcopy(self.body['study'])
        changed_study['name'] = 'Different name'
        alternatives = [
            {**self.body, 'study': changed_study},
            {**self.body, 'expected_study_hash': '0'*64},
            {**self.body, 'project_id': 'different-project'},
            {**self.body, 'source_study_id': 'different-source'},
        ]
        with patch('backend.saved_studies.preview_study', side_effect=AssertionError('Do not recalculate')):
            for body in alternatives:
                response = self.client.post('/api/studies', json=body)
                self.assertEqual(response.status_code, 409, response.text)
                self.assertIn('retry key', response.json()['detail'])
        self.assertEqual(snapshot(self.path), before)

    def test_distinct_retry_keys_create_distinct_immutable_records_for_same_preview(self):
        first = self.save()
        second = self.save({**self.body, 'idempotency_key': str(uuid4())})
        self.assertNotEqual(first['id'], second['id'])
        self.assertEqual(first['preview'], second['preview'])
        self.assertEqual(self.client.get('/api/studies').json()['total'], 2)

    def test_concurrent_identical_saves_create_one_record(self):
        store = Store(self.path)
        barrier = Barrier(2)

        def synchronized_preview(request):
            barrier.wait(timeout=5)
            return preview_study(request)

        def submit():
            return save_study(store, SaveStudyRequest.model_validate(self.body))

        with patch('backend.saved_studies.preview_study', side_effect=synchronized_preview):
            with ThreadPoolExecutor(max_workers=2) as executor:
                futures = [executor.submit(submit) for _ in range(2)]
                results = [future.result(timeout=10) for future in futures]
        self.assertEqual(sorted(created for _, created in results), [False, True])
        self.assertEqual(results[0][0], results[1][0])
        self.assertEqual(self.client.get('/api/studies').json()['total'], 1)

    def test_list_pagination_project_filter_stable_order_and_empty_pages(self):
        self.assertEqual(self.client.get('/api/studies').json(), {'items': [], 'total': 0, 'limit': 50, 'offset': 0})
        project = self.project()
        empty_project = self.project('Empty project')
        records = []
        with patch('backend.storage.now', return_value='2026-10-15T00:00:00+00:00'):
            for association in (None, project['id'], project['id'], None):
                records.append(self.save({**self.body, 'project_id': association, 'idempotency_key': str(uuid4())}))
        expected_ids = sorted((r['id'] for r in records), reverse=True)
        pages = [self.client.get('/api/studies', params={'limit': 2, 'offset': offset}).json() for offset in (0, 2)]
        self.assertEqual([r['id'] for page in pages for r in page['items']], expected_ids)
        self.assertEqual([page['total'] for page in pages], [4, 4])
        filtered = self.client.get('/api/studies', params={'project_id': project['id'], 'limit': 1, 'offset': 1}).json()
        selected = sorted((r['id'] for r in records if r['project_id'] == project['id']), reverse=True)
        self.assertEqual(filtered['total'], 2)
        self.assertEqual([r['id'] for r in filtered['items']], selected[1:])
        self.assertEqual(self.client.get('/api/studies', params={'offset': 99}).json()['items'], [])
        self.assertEqual(self.client.get('/api/studies', params={'offset': 10**30}).json()['items'], [])
        self.assertEqual(self.client.get('/api/studies', params={'project_id': empty_project['id']}).json()['total'], 0)
        for params in ({'limit': 0}, {'limit': 101}, {'offset': -1}, {'limit': 'x'}, {'project_id': ''}):
            self.assertEqual(self.client.get('/api/studies', params=params).status_code, 422)

    def test_sql_and_api_cannot_overwrite_or_delete_saved_records(self):
        record = self.save()
        before = snapshot(self.path)
        for sql in ('UPDATE studies SET name=? WHERE id=?', 'DELETE FROM studies WHERE id=?'):
            with raw(self.path) as db:
                with self.assertRaisesRegex(INTEGRITY, 'immutable'):
                    db.execute(sql, ('changed', record['id']) if sql.startswith('UPDATE') else (record['id'],))
        for method in ('PUT', 'PATCH', 'DELETE'):
            response = self.client.request(method, '/api/studies/' + record['id'], json={'name': 'changed'})
            self.assertEqual(response.status_code, 405, response.text)
        self.assertEqual(snapshot(self.path), before)
        self.assertEqual(self.client.get('/api/studies/' + record['id']).json(), record)


def create_v2(path):
    """Build the previous schema independently of the current Store migrator."""
    with sqlite3.connect(path) as db:
        db.executescript('''
            CREATE TABLE assessments (id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL,
                payload TEXT NOT NULL, project_id TEXT, draft_id TEXT);
            CREATE TABLE projects (id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE drafts (id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
                revision INTEGER NOT NULL, updated_at TEXT NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE draft_revisions (draft_id TEXT NOT NULL REFERENCES drafts(id), revision INTEGER NOT NULL,
                payload TEXT NOT NULL, PRIMARY KEY (draft_id, revision));
            CREATE INDEX drafts_project_idx ON drafts(project_id);
            CREATE INDEX assessments_draft_idx ON assessments(draft_id);
            PRAGMA user_version = 2;
        ''')
        db.execute('INSERT INTO projects VALUES (?,?,?,?)', ('project', 'Original project', 'Original description', 'old-time'))
        db.execute('INSERT INTO drafts VALUES (?,?,?,?,?)', ('draft', 'project', 2, 'old-time', '{ "id": "draft", "revision": 2 }'))
        db.executemany('INSERT INTO draft_revisions VALUES (?,?,?)', [
            ('draft', 1, '{ "id": "draft", "revision": 1 }'), ('draft', 2, '{ "id": "draft", "revision": 2 }')])
        db.execute('INSERT INTO assessments VALUES (?,?,?,?,?,?)', (
            'run', 'Original run', 'old-time', '{ "id": "run", "result": {"old_engine": true} }', 'project', 'draft'))


@sqlite_only
class StudyMigrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'legacy.sqlite'
        create_v2(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_v2_migration_preserves_all_legacy_columns_and_payload_bytes(self):
        tables = ('assessments', 'projects', 'drafts', 'draft_revisions')
        with sqlite3.connect(self.path) as db:
            before = {table: db.execute('SELECT * FROM ' + table).fetchall() for table in tables}
        store = Store(self.path)
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], SCHEMA_VERSION)
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(), [])
            for table in tables:
                self.assertEqual(db.execute('SELECT * FROM ' + table).fetchall(), before[table])
        body, expected = command(project_id='project')
        record, created = save_study(store, SaveStudyRequest.model_validate(body))
        self.assertTrue(created)
        self.assertEqual(record['preview'], expected)
        migrated = snapshot(self.path)
        reopened = Store(self.path)
        self.assertEqual(reopened.study(record['id']), record)
        self.assertEqual(snapshot(self.path), migrated)

    def test_failed_migration_rolls_back_schema_and_data(self):
        before = snapshot(self.path)
        original_connect = sqlite3.connect

        def failing_connect(*args, **kwargs):
            db = original_connect(*args, **kwargs)
            db.set_authorizer(lambda action, name, *_:
                              sqlite3.SQLITE_DENY if action == sqlite3.SQLITE_CREATE_TRIGGER and name == 'studies_no_delete'
                              else sqlite3.SQLITE_OK)
            return db

        with patch('backend.storage.sqlite3.connect', side_effect=failing_connect):
            with self.assertRaises(sqlite3.DatabaseError):
                Store(self.path)
        self.assertEqual(snapshot(self.path), before)
        # A corrected/retried migration can still succeed after rollback.
        self.assertEqual(Store(self.path).studies()['total'], 0)

    def test_future_schema_is_refused_before_any_changes(self):
        with sqlite3.connect(self.path) as db:
            db.execute('PRAGMA user_version = 99')
        before = snapshot(self.path)
        with self.assertRaisesRegex(RuntimeError, 'newer than supported'):
            Store(self.path)
        self.assertEqual(snapshot(self.path), before)


if __name__ == '__main__':
    unittest.main()
