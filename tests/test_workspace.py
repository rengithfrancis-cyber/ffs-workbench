"""Persistence, concurrency and report contracts for the local workspace."""
import copy
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.examples import EXAMPLES
from backend.ffs.models import CalculationRequest
from backend.ffs.units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN
from backend.storage import SCHEMA_VERSION, Store
from workspace_db import sqlite_only


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'workspace.sqlite'
        self.client = TestClient(create_app(self.path))
        self.calculation = {'example_id': 'sample-9-5', 'inputs': copy.deepcopy(EXAMPLES['sample-9-5']['inputs'])}
        response = self.client.post('/api/projects', json={'name': '  Unit 100  ', 'description': 'Vessel assessments'})
        self.assertEqual(response.status_code, 201)
        self.project = response.json()
        self.content = {'title': 'Vessel A', 'basis': {'equipment_tag': 'V-101', 'author': 'Analyst'}, 'calculation': self.calculation}

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def create_draft(self, content=None):
        response = self.client.post('/api/drafts', json={**(content or self.content), 'project_id': self.project['id']})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def run_draft(self, draft):
        response = self.client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_draft_revisions_runs_and_restart_preserve_evidence(self):
        draft = self.create_draft()
        run = self.run_draft(draft)
        self.assertEqual(run['context']['draft_revision'], 1)
        self.assertEqual(run['context']['project_name'], 'Unit 100')
        self.assertEqual(run['context']['basis']['equipment_tag'], 'V-101')
        revised = copy.deepcopy(self.content)
        revised['calculation']['inputs']['pressure'] = 550
        revised['basis']['equipment_tag'] = 'V-102'
        response = self.client.put('/api/drafts/'+draft['id'], json={**revised, 'expected_revision': 1})
        self.assertEqual(response.status_code, 200)
        second = self.run_draft(response.json())
        self.assertEqual(second['context']['draft_revision'], 2)
        self.assertAlmostEqual(second['result']['points'][0]['kp'], 2*run['result']['points'][0]['kp'])
        with TestClient(create_app(self.path)) as restarted:
            self.assertEqual(restarted.get('/api/assessments/'+run['id']).json(), run)
            self.assertEqual(restarted.get(f"/api/drafts/{draft['id']}/revisions/1").json(), draft)
            self.assertEqual([r['revision'] for r in restarted.get(f"/api/drafts/{draft['id']}/revisions").json()], [2, 1])
            self.assertEqual(restarted.get('/api/projects').json()[0]['draft_count'], 1)
            self.assertEqual(len(restarted.get('/api/drafts', params={'project_id': self.project['id']}).json()), 1)

    def test_stale_editor_cannot_overwrite_or_run_new_revision(self):
        draft = self.create_draft()
        path = '/api/drafts/'+draft['id']
        with TestClient(create_app(self.path)) as other:
            first = self.client.put(path, json={**self.content, 'title': 'First editor', 'expected_revision': 1})
            self.assertEqual(first.status_code, 200)
            stale = other.put(path, json={**self.content, 'title': 'Stale editor', 'expected_revision': 1})
            self.assertEqual(stale.status_code, 409)
            self.assertEqual(other.post(path+'/runs', json={'expected_revision': 1}).status_code, 409)
        self.assertEqual(self.client.get(path).json()['title'], 'First editor')
        self.assertEqual(len(self.client.get(path+'/revisions').json()), 2)
        self.assertEqual(self.client.get('/api/assessments').json(), [])

    def test_revision_change_during_calculation_cannot_save_mismatched_run(self):
        draft = self.create_draft()
        def concurrent_change(request):
            Store(self.path).update_draft(draft['id'], 1, {**self.content, 'title': 'Concurrent change'})
            return calculate(request)
        with patch('backend.app.calculate', side_effect=concurrent_change):
            response = self.client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': 1})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.client.get('/api/assessments').json(), [])

    def test_unsupported_geometry_is_saved_as_draft_but_cannot_produce_run(self):
        content = copy.deepcopy(self.content)
        content['calculation']['inputs']['depth'] = .3
        draft = self.create_draft(content)
        response = self.client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': 1})
        self.assertEqual(response.status_code, 422)
        self.assertIn('automatic cylinder tables or manual coefficients', response.text)
        self.assertEqual(self.client.get('/api/assessments').json(), [])
        self.assertEqual(self.client.get('/api/drafts/'+draft['id']).json()['revision'], 1)

    def test_invalid_save_is_atomic_and_validated(self):
        draft = self.create_draft()
        for change in ({'title': '  '}, {'basis': {'unknown_field': 'x'}}, {'expected_revision': 0}):
            response = self.client.put('/api/drafts/'+draft['id'], json={**self.content, 'expected_revision': 1, **change})
            self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get('/api/drafts/'+draft['id']).json(), draft)
        self.assertEqual(self.client.post('/api/projects', json={'name': '  '}).status_code, 422)
        self.assertEqual(self.client.post('/api/drafts', json={**self.content, 'project_id': 'missing'}).status_code, 404)

    def test_missing_resources(self):
        for path in ('/api/drafts/missing', '/api/drafts/missing/revisions', '/api/drafts/missing/revisions/1', '/api/assessments/missing/report', '/api/drafts?project_id=missing'):
            self.assertEqual(self.client.get(path).status_code, 404, path)
        self.assertEqual(self.client.put('/api/drafts/missing', json={**self.content, 'expected_revision': 1}).status_code, 404)
        self.assertEqual(self.client.post('/api/drafts/missing/runs', json={'expected_revision': 1}).status_code, 404)

    def test_report_uses_saved_snapshot_and_escapes_all_user_text(self):
        content = copy.deepcopy(self.content)
        content['title'] = '<script>alert(1)</script>'
        content['basis']['purpose'] = '<img src=x onerror=alert(2)> & "evidence"'
        run = self.run_draft(self.create_draft(content))
        with patch('backend.app.calculate', side_effect=AssertionError('Reports must not recalculate')):
            response = self.client.get(f"/api/assessments/{run['id']}/report")
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/html', response.headers['content-type'])
        self.assertIn("default-src 'none'", response.headers['content-security-policy'])
        self.assertNotIn('<script>', response.text)
        self.assertNotIn('<img ', response.text)
        self.assertIn('&lt;script&gt;', response.text)
        self.assertIn('&amp; &quot;evidence&quot;', response.text)
        self.assertIn('acceptance NOT EVALUATED', response.text)
        self.assertIn(run['result']['input_hash'], response.text)
        self.assertIn('V-101', response.text)
        self.assertIn('psi√in', response.text)
        self.assertIn('ksi√in', response.text)
        for trace in run['result']['trace']:
            self.assertIn(trace['name'], response.text)

    def standalone(self, calculation):
        response = self.client.post('/api/assessments', json={**calculation, 'name': 'Comparison run'})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_comparison_normalizes_si_inputs_and_outputs(self):
        us = self.standalone(self.calculation)
        si = copy.deepcopy(self.calculation)
        v = si['inputs']
        v['unit_system'] = 'SI'
        for key in ('inside_radius', 'thickness', 'depth', 'half_length'):
            v[key] *= 25.4
        for key in ('pressure', 'yield_strength', 'residual_stress'):
            v[key] *= MPA_PER_PSI
        v['primary_stress'] = [x*MPA_PER_PSI for x in v['primary_stress']]
        v['temperature'] = (v['temperature']-32)*5/9
        v['toughness'] *= MPA_ROOT_M_PER_PSI_ROOT_IN
        metric = self.standalone(si)
        response = self.client.post('/api/compare', json={'assessment_ids': [us['id'], metric['id']]})
        self.assertEqual(response.status_code, 200)
        comparison = response.json()
        self.assertEqual(comparison['baseline_id'], us['id'])
        for row in comparison['results']+comparison['inputs']:
            self.assertAlmostEqual(row['delta'][1], 0, places=8, msg=row['label'])
        self.assertEqual(comparison['disposition'], 'not_evaluated')
        changed = copy.deepcopy(self.calculation)
        changed['inputs']['pressure'] *= 2
        run = self.standalone(changed)
        rows = self.client.post('/api/compare', json={'assessment_ids': [us['id'], run['id']]}).json()['results']
        self.assertAlmostEqual(rows[0]['delta'][1], us['result']['points'][0]['kp'])
        self.assertEqual(rows[1]['delta'][1], 0)

    def test_comparison_refuses_duplicates_missing_and_different_examples(self):
        first = self.standalone(self.calculation)
        other = self.standalone({'example_id': 'demethanizer-cd1-1', 'inputs': EXAMPLES['demethanizer-cd1-1']['inputs']})
        for ids, code in (([first['id']], 422), ([first['id'], first['id']], 422), ([first['id'], 'missing'], 404), ([first['id'], other['id']], 422), ([first['id']]*5, 422)):
            self.assertEqual(self.client.post('/api/compare', json={'assessment_ids': ids}).status_code, code)

    def test_comparison_overflow_is_rejected_without_server_error(self):
        first = copy.deepcopy(self.calculation)
        second = copy.deepcopy(self.calculation)
        # The pressure-only calculation records but does not use this polynomial.
        first['inputs']['primary_stress'] = [1e308]*5
        second['inputs']['primary_stress'] = [-1e308]*5
        a, b = self.standalone(first), self.standalone(second)
        response = self.client.post('/api/compare', json={'assessment_ids': [a['id'], b['id']]})
        self.assertEqual(response.status_code, 422)
        self.assertIn('numerical range', response.text)

    def test_standalone_snapshot_rejects_blank_name(self):
        self.assertEqual(self.client.post('/api/assessments', json={**self.calculation, 'name': '  '}).status_code, 422)
        self.assertEqual(self.client.get('/api/assessments').json(), [])

    @sqlite_only
    def test_legacy_database_migration_preserves_exact_payload(self):
        legacy_path = Path(self.tmp.name) / 'legacy.sqlite'
        legacy = {'id': 'original', 'name': 'Original run', 'created_at': '2026-10-14', 'request': self.calculation,
                  'result': calculate(CalculationRequest.model_validate(self.calculation))}
        original_payload = json.dumps(legacy)
        with sqlite3.connect(legacy_path) as db:
            db.execute('CREATE TABLE assessments (id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL, payload TEXT NOT NULL)')
            db.execute('INSERT INTO assessments VALUES (?,?,?,?)', ('original', 'Original run', '2026-10-14', original_payload))
        with TestClient(create_app(legacy_path)) as client:
            self.assertEqual(client.get('/api/assessments/original').json(), legacy)
            self.assertEqual(client.get('/api/assessments/original/report').status_code, 200)
            self.assertEqual(client.post('/api/projects', json={'name': 'Migrated project'}).status_code, 201)
        with sqlite3.connect(legacy_path) as db:
            self.assertEqual(db.execute('SELECT payload FROM assessments').fetchone()[0], original_payload)
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], SCHEMA_VERSION)


if __name__ == '__main__':
    unittest.main()
