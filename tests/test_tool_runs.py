"""Immutable tool-run records (P1-4): fingerprints, server-verified saves, reopening without
recalculation, immutability, migration and project-delete protection."""
import html as html_module
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from uuid import uuid4

from fastapi.testclient import TestClient

import test_circumferential
import test_fillet
import test_lbb
import test_level1
from test_pressure_solution import full_pressure

from backend import display
from backend.app import create_app
from backend.storage import SCHEMA_VERSION, Store
from backend.tool_report import TOOL_REPORT_VERSION, scalar_text
from backend.tool_runs import TOOL_RUN_VERSION, tool_fingerprint
from workspace_db import INTEGRITY, raw, sqlite_only

ENDPOINTS = {
    'coa': '/api/crack-opening-area', 'infinite': '/api/infinite-crack', 'growth': '/api/crack-growth',
    'through_wall': '/api/through-wall', 'lbb': '/api/leak-before-break',
    'circumferential': '/api/circumferential-crack', 'sphere': '/api/sphere-crack', 'plate': '/api/plate-crack',
    'embedded': '/api/embedded-crack', 'nozzle': '/api/nozzle-crack', 'bar': '/api/bar-crack',
    'ring': '/api/ring-crack', 'fillet': '/api/fillet-crack', 'weight_function': '/api/weight-function',
    'hole': '/api/hole-crack', 'level1': '/api/level1',
}

PAYLOADS = {
    'coa': {'unit_system': 'US', 'inside_radius': 60, 'thickness': 1, 'half_length': 1.6, 'modulus': 29e6, 'pressure': 275},
    'infinite': {'unit_system': 'US', 'inside_radius': 60, 'thickness': 1, 'depth': 0.2, 'pressure': 275,
                 'yield_strength': 38000, 'toughness': 53523.1},
    'growth': {'calculation': full_pressure(), 'growth': {'target_cycles': 5000, 'preset': 'welded_mean'}},
    'through_wall': {'unit_system': 'US', 'inside_radius': 100, 'thickness': 1, 'half_length': 2, 'pressure': 300,
                     'yield_strength': 40000, 'toughness': 100000},
    'lbb': dict(test_lbb.BASE),
    'circumferential': dict(test_circumferential.EX_9_7),
    'sphere': {'unit_system': 'US', 'inside_radius': 100, 'thickness': 2, 'pressure': 300, 'yield_strength': 40000,
               'toughness': 100000, 'shape': 'through_wall', 'half_length': 3},
    'plate': {'unit_system': 'US', 'thickness': 1, 'yield_strength': 40000, 'toughness': 80000,
              'shape': 'semi_elliptical', 'depth': 0.3, 'half_length': 1.2, 'membrane_stress': 20000},
    'embedded': {'unit_system': 'US', 'thickness': 1, 'yield_strength': 40000, 'toughness': 80000,
                 'shape': 'elliptical', 'depth': 0.1, 'd1': 0.35, 'half_length': 0.4, 'membrane_stress': 10000},
    'nozzle': {'unit_system': 'US', 'thickness': 1, 'nozzle_thickness': 0.8, 'nozzle_diameter': 12,
               'yield_strength': 40000, 'toughness': 80000, 'depth': 0.2, 'nominal_stress': 15000, 'scf': 2.5,
               'residual_stress': 5000},
    'bar': {'unit_system': 'US', 'radius': 1, 'yield_strength': 40000, 'toughness': 80000, 'shape': 'straight',
            'depth': 0.3, 'membrane_stress': 20000, 'bending_stress': 5000},
    'ring': {'unit_system': 'US', 'inside_radius': 50, 'thickness': 1, 'depth': 0.4, 'ring_area': 4, 'pressure': 100,
             'stress_id': 3000, 'stress_od': 1500, 'yield_strength': 40000, 'toughness': 80000, 'cracks': 'one'},
    'fillet': {**test_fillet.BASE, 'depth': 0.2, 'membrane_stress': 15000, 'bending_stress': 5000},
    'weight_function': {'unit_system': 'US', 'family': 'plate_semi', 'thickness': 1, 'depth': 0.25, 'half_length': 0.8,
                        'yield_strength': 40000, 'toughness': 80000, 'stress_points': [[0, 10000], [1, 10000]]},
    'hole': {'unit_system': 'US', 'kind': 'sc2', 'cracks': 'two', 'thickness': 1, 'hole_radius': 1,
             'half_length': 0.4, 'depth': 0.3, 'membrane_stress': 15000, 'bending_stress': 3000,
             'yield_strength': 40000, 'toughness': 80000},
    'level1': dict(test_level1.EX_9_1),
}


def leaves(value, path=()):
    """Every scalar leaf of a stored JSON payload with its key path."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield from leaves(item, path + (key,))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from leaves(item, path + (index,))
    else:
        yield path, value


def printed(value):
    # Reports print through the display rules (0.96.0, EDR-H33); the stored record keeps the original text.
    return display.clean(html_module.escape(scalar_text(value), quote=True))


def save_body(tool, result, project_id, **overrides):
    return {'tool': tool, 'request': PAYLOADS[tool], 'title': f'{tool} check run', 'project_id': project_id,
            'expected_fingerprint': result['fingerprint'], 'idempotency_key': str(uuid4()), **overrides}


class ToolRunTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.db = Path(self.directory.name)/'tool-runs.sqlite'
        self.client = TestClient(create_app(self.db))
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.project = self.client.post('/api/projects', json={'name': 'Tool runs'}).json()

    def calculate(self, tool):
        response = self.client.post(ENDPOINTS[tool], json=PAYLOADS[tool])
        self.assertEqual(response.status_code, 200, f'{tool}: {response.text[:300]}')
        return response.json()

    def test_every_tool_response_carries_a_deterministic_fingerprint(self):
        for tool in ENDPOINTS:
            with self.subTest(tool=tool):
                first, second = self.calculate(tool), self.calculate(tool)
                self.assertEqual(first['tool'], tool)
                self.assertRegex(first['fingerprint'], r'^[0-9a-f]{64}$')
                self.assertEqual(first['fingerprint'], second['fingerprint'])
                self.assertEqual(first['fingerprint'], tool_fingerprint(tool, first))

    def test_save_reopen_and_report_for_every_tool(self):
        for tool in ENDPOINTS:
            with self.subTest(tool=tool):
                result = self.calculate(tool)
                saved = self.client.post('/api/tool-runs', json=save_body(tool, result, self.project['id']))
                self.assertEqual(saved.status_code, 201, saved.text[:300])
                record = saved.json()
                self.assertEqual(record['record_version'], TOOL_RUN_VERSION)
                self.assertEqual(record['project_name'], 'Tool runs')
                self.assertEqual(record['disposition'], 'not_evaluated')
                self.assertEqual(record['fingerprint'], result['fingerprint'])
                self.assertTrue(record['calculator_versions'])
                reopened = self.client.get(f"/api/tool-runs/{record['id']}")
                self.assertEqual(reopened.status_code, 200)
                self.assertEqual(reopened.json(), record)   # the stored record verbatim
                self.assertEqual(reopened.json()['result'], result)
                report = self.client.get(f"/api/tool-runs/{record['id']}/report")
                self.assertEqual(report.status_code, 200)
                self.assertIn('not a fitness-for-service assessment, an applicability determination or an engineering approval',
                              report.text.replace('\n', ' '))
                self.assertIn(record['fingerprint'], report.text)

    def test_retry_is_idempotent_and_a_reused_key_with_new_content_is_refused(self):
        result = self.calculate('ring')
        body = save_body('ring', result, self.project['id'])
        first = self.client.post('/api/tool-runs', json=body)
        self.assertEqual(first.status_code, 201)
        retry = self.client.post('/api/tool-runs', json=body)
        self.assertEqual(retry.status_code, 200)            # identical retry: no second record
        self.assertEqual(retry.json(), first.json())
        reused = self.client.post('/api/tool-runs', json={**body, 'title': 'Different content'})
        self.assertEqual(reused.status_code, 409)
        listing = self.client.get('/api/tool-runs', params={'project_id': self.project['id']}).json()
        self.assertEqual(listing['total'], 1)

    def test_stale_fingerprint_and_unknowns_are_refused(self):
        result = self.calculate('hole')
        stale = save_body('hole', result, self.project['id'],
                          expected_fingerprint='0'*64)
        response = self.client.post('/api/tool-runs', json=stale)
        self.assertEqual(response.status_code, 409)
        self.assertIn('Calculate again', response.json()['detail'])
        missing = self.client.post('/api/tool-runs', json=save_body('hole', result, 'no-such-project'))
        self.assertEqual(missing.status_code, 404)
        unknown = self.client.post('/api/tool-runs', json={**save_body('hole', result, self.project['id']),
                                                           'tool': 'unknown'})
        self.assertEqual(unknown.status_code, 422)
        invalid = self.client.post('/api/tool-runs', json={**save_body('hole', result, self.project['id']),
                                                           'request': {**PAYLOADS['hole'], 'depth': -1}})
        self.assertIn(invalid.status_code, (409, 422))      # the tool's own validation refuses before any save
        self.assertEqual(self.client.get('/api/tool-runs').json()['total'], 0)

    def test_reopening_never_recalculates_even_when_the_calculator_fails(self):
        result = self.calculate('hole')
        record = self.client.post('/api/tool-runs', json=save_body('hole', result, self.project['id'])).json()
        with mock.patch('backend.ffs.hole.hole', side_effect=AssertionError('reopen must not recalculate')):
            reopened = self.client.get(f"/api/tool-runs/{record['id']}")
            self.assertEqual(reopened.status_code, 200)
            self.assertEqual(reopened.json()['result']['points'], result['points'])
            self.assertEqual(self.client.get(f"/api/tool-runs/{record['id']}/report").status_code, 200)

    def test_saved_tool_runs_are_immutable_in_sqlite(self):
        result = self.calculate('ring')
        self.client.post('/api/tool-runs', json=save_body('ring', result, self.project['id']))
        with raw(self.db) as db:
            with self.assertRaises(INTEGRITY):
                db.execute("UPDATE tool_runs SET title='edited'")
            with self.assertRaises(INTEGRITY):
                db.execute('DELETE FROM tool_runs')

    def test_project_delete_is_blocked_by_a_saved_tool_run_but_archive_works(self):
        result = self.calculate('ring')
        self.client.post('/api/tool-runs', json=save_body('ring', result, self.project['id']))
        deleted = self.client.delete(f"/api/projects/{self.project['id']}")
        self.assertEqual(deleted.status_code, 409)
        self.assertIn('tool run', deleted.json()['detail'])
        self.assertEqual(self.client.post(f"/api/projects/{self.project['id']}/archive").status_code, 200)
        project = next(p for p in self.client.get('/api/projects', params={'include_archived': True}).json()
                       if p['id'] == self.project['id'])
        self.assertEqual(project['tool_run_count'], 1)

    def test_listing_filters_and_pages(self):
        other = self.client.post('/api/projects', json={'name': 'Other'}).json()
        for tool, project in (('ring', self.project), ('hole', self.project), ('plate', other)):
            result = self.calculate(tool)
            self.assertEqual(self.client.post('/api/tool-runs', json=save_body(tool, result, project['id'])).status_code, 201)
        everything = self.client.get('/api/tool-runs').json()
        self.assertEqual(everything['total'], 3)
        mine = self.client.get('/api/tool-runs', params={'project_id': self.project['id'], 'limit': 1}).json()
        self.assertEqual((mine['total'], len(mine['items'])), (2, 1))
        summary = mine['items'][0]
        self.assertEqual(set(summary) >= {'id', 'tool', 'tool_name', 'title', 'created_at', 'project_id',
                                          'project_name', 'fingerprint', 'fad_status'}, True)
        self.assertEqual(self.client.get('/api/tool-runs', params={'project_id': 'missing'}).status_code, 404)

    # ---- printable report completeness (0.74.0, Codex review 0.68–0.73 finding F2)

    def test_report_prints_every_stored_request_and_result_value_for_every_tool(self):
        for tool in ENDPOINTS:
            with self.subTest(tool=tool):
                result = self.calculate(tool)
                record = self.client.post('/api/tool-runs', json=save_body(tool, result, self.project['id'])).json()
                text = self.client.get(f"/api/tool-runs/{record['id']}/report").text
                self.assertIn(f'template {TOOL_REPORT_VERSION}', text)
                self.assertIn('Request (complete, as validated and recalculated at save)', text)
                self.assertNotIn('Request (exact', text)
                missing = [(path, value) for path, value in leaves(record['request']) if value is not None and printed(value) not in text]
                self.assertEqual(missing, [], f'{tool}: request values absent from the report')
                missing = [(path, value) for path, value in leaves(record['result'])
                           if value is not None and path[0] not in ('fad_svg', 'fingerprint', 'tool') and printed(value) not in text]
                self.assertEqual(missing, [], f'{tool}: result values absent from the report')
                keys = {part for path, _ in leaves({'request': record['request'], 'result': record['result']})
                        for part in path if isinstance(part, str)} - {'fad_svg', 'fingerprint', 'tool'}
                self.assertEqual([k for k in keys if html_module.escape(k) not in text], [], f'{tool}: keys absent')

    def test_growth_and_weight_function_reports_reproduce_their_nested_inputs_and_evidence(self):
        growth = self.calculate('growth')
        record = self.client.post('/api/tool-runs', json=save_body('growth', growth, self.project['id'])).json()
        text = self.client.get(f"/api/tool-runs/{record['id']}/report").text
        flat = text.replace('\n', '')
        # Nested request: the original calculation inputs and the growth settings, with their stored values.
        for fragment in ('<th>target_cycles</th><td>5000.0</td>', '<th>preset</th><td>welded_mean</td>',
                         '<th>yield_strength</th><td>38000.0</td>', '<th>half_length</th><td>1.6</td>',
                         '<th>primary_stress</th><td>16500.0, 0.0, 0.0, 0.0, 0.0</td>', '<th>interaction_mode</th><td>table_9_3</td>'):
            self.assertIn(fragment, flat)
        # Growth history as a full-width table with every step, and the remaining-life block.
        self.assertIn('<th colspan="2" class="wide-key">history</th>', flat)
        for column in ('cycles', 'a', 'c', 'delta_k_base', 'delta_k_edge', 'r_base', 'r_edge', 'lr', 'fad_status', 'kr_base', 'kr_edge'):
            self.assertIn(f'<th>{column}</th>', flat)
        for step in record['result']['history']:
            self.assertIn(f'<td>{printed(step["a"])}</td><td>{printed(step["c"])}</td>', flat)
        self.assertIn('<th>remaining_life</th>', flat)
        self.assertIn(printed(record['result']['remaining_life']['basis']), flat)
        self.assertIn('<th>conditions_not_evaluated</th>', flat)

        wf = self.calculate('weight_function')
        record = self.client.post('/api/tool-runs', json=save_body('weight_function', wf, self.project['id'])).json()
        text = self.client.get(f"/api/tool-runs/{record['id']}/report").text.replace('\n', '')
        # The applied stress profile prints as a two-column table in BOTH the request and the stored result.
        row_table = ('<th>#</th><th>Position (distance from the cracked surface)</th><th>Stress</th></tr>'
                     '<tr><td>1</td><td>0.0</td><td>10000.0</td></tr><tr><td>2</td><td>1.0</td><td>10000.0</td></tr>')
        self.assertEqual(text.count(row_table), 2)
        self.assertIn('<th colspan="2" class="wide-key">stress_points</th>', text)

    def test_report_prints_floats_exactly_not_rounded(self):
        payload = {'unit_system': 'SI', 'inside_radius': 1270.0, 'thickness': 25.4, 'depth': 10.16, 'ring_area': 2580.64,
                   'pressure': 0.6894757293168361, 'stress_id': 20.684271879505083, 'stress_od': 10.342135939752541,
                   'yield_strength': 275.79029172673444, 'toughness': 87.89334783025963, 'cracks': 'one'}
        result = self.client.post('/api/ring-crack', json=payload).json()
        body = {'tool': 'ring', 'request': payload, 'title': 'SI ring report', 'project_id': self.project['id'],
                'expected_fingerprint': result['fingerprint'], 'idempotency_key': str(uuid4())}
        record = self.client.post('/api/tool-runs', json=body).json()
        text = self.client.get(f"/api/tool-runs/{record['id']}/report").text
        for key in ('pressure', 'stress_id', 'stress_od', 'yield_strength', 'toughness'):
            self.assertIn(f'<th>{key}</th><td>{repr(payload[key])}</td>', text)
        self.assertIn(f'<th>sigma_ref</th><td>{repr(record["result"]["reference_stress"]["sigma_ref"])}</td>', text)
        self.assertNotIn(f'{payload["pressure"]:g}</td>', text.replace(repr(payload['pressure']), ''))

    def test_si_round_trip_is_stored_exactly(self):
        payload = {'unit_system': 'SI', 'inside_radius': 1270.0, 'thickness': 25.4, 'depth': 10.16, 'ring_area': 2580.64,
                   'pressure': 0.6894757293168361, 'stress_id': 20.684271879505083, 'stress_od': 10.342135939752541,
                   'yield_strength': 275.79029172673444, 'toughness': 87.89334783025963, 'cracks': 'one'}
        result = self.client.post('/api/ring-crack', json=payload).json()
        body = {'tool': 'ring', 'request': payload, 'title': 'SI ring', 'project_id': self.project['id'],
                'expected_fingerprint': result['fingerprint'], 'idempotency_key': str(uuid4())}
        record = self.client.post('/api/tool-runs', json=body).json()
        for key, value in payload.items():
            self.assertEqual(record['request'][key], value)
        self.assertEqual(record['result']['reference_stress'], result['reference_stress'])


@sqlite_only
class MigrationTests(unittest.TestCase):
    def test_schema_4_database_gains_tool_runs_without_touching_existing_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'legacy.sqlite'
            # A realistic schema-4 workspace: build it with the current code, then wind the version back
            # and drop the schema-5 objects so opening it exercises the 4 -> 5 migration.
            store = Store(path)
            project = store.create_project({'name': 'Legacy', 'description': ''})
            with sqlite3.connect(path) as db:
                db.execute('DROP TRIGGER tool_runs_no_update')
                db.execute('DROP TRIGGER tool_runs_no_delete')
                db.execute('DROP TABLE tool_runs')
                db.execute('PRAGMA user_version = 4')
            before_projects = None
            with sqlite3.connect(path) as db:
                before_projects = db.execute('SELECT * FROM projects').fetchall()
                self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], 4)
            Store(path)   # reopening migrates
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], SCHEMA_VERSION)
                self.assertEqual(db.execute('SELECT * FROM projects').fetchall(), before_projects)
                self.assertEqual(db.execute('SELECT COUNT(*) FROM tool_runs').fetchone()[0], 0)
            client = TestClient(create_app(path))
            with client:
                result = client.post(ENDPOINTS['ring'], json=PAYLOADS['ring'])
                self.assertEqual(result.status_code, 200)
                saved = client.post('/api/tool-runs', json=save_body('ring', result.json(), project['id']))
                self.assertEqual(saved.status_code, 201, saved.text[:300])


if __name__ == '__main__':
    unittest.main()
