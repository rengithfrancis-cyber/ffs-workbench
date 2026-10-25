"""Studies preserve individual calculation behavior and never imply acceptance."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.examples import EXAMPLES
from backend.ffs.models import CalculationRequest
from backend.studies import MAX_CASES, StudyRequest, preview_study
from workspace_db import dump
from test_applicability import check, declared, review
from test_manual_fad import bind_xi, payload, run
from test_properties import convert, curve


def study(*calculations):
    return {'name': 'Explicit operating cases', 'cases': [
        {'id': f'case-{i}', 'label': f'Condition {i}', 'calculation': calculation}
        for i, calculation in enumerate(calculations)
    ]}


def preview(data):
    return preview_study(StudyRequest.model_validate(data))


class StudyTests(unittest.TestCase):
    def test_each_example_matches_standalone_calculation_and_toughness_scaling(self):
        for key in EXAMPLES:
            with self.subTest(example=key):
                first = payload(key)
                second = copy.deepcopy(first)
                second['inputs']['toughness'] *= 2
                response = preview(study(first, second))
                for item, calculation in zip(response['cases'], (first, second)):
                    self.assertEqual(item['result'], run(calculation))
                    self.assertEqual(item['status'], 'calculated')
                    self.assertIsNone(item['error'])
                    self.assertFalse(item['result']['applicability']['assessment_complete'])
                a, b = (case['result']['fad'] for case in response['cases'])
                self.assertEqual(a['lr'], b['lr'])
                for old, new in zip(a['points'], b['points']):
                    self.assertAlmostEqual(old['kr'], 2*new['kr'])
                self.assertEqual(response['summary']['max_kr']['case_id'], 'case-0')
                self.assertEqual(response['summary']['envelope_status'], 'within_envelope')
                self.assertTrue(response['summary']['numerical_complete'])
                self.assertEqual(response['disposition'], 'not_evaluated')

    def test_blocked_geometry_and_missing_interaction_do_not_hide_valid_results(self):
        changed_pressure, changed_depth = payload(), payload()
        changed_pressure['inputs']['pressure'] = 280
        changed_depth['inputs']['depth'] = .21
        data = study(payload(), changed_pressure, changed_depth)
        original = copy.deepcopy(data)
        response = preview(data)
        self.assertEqual(data, original)
        self.assertEqual([c['status'] for c in response['cases']], ['calculated', 'incomplete', 'blocked'])
        self.assertEqual(response['summary']['counts'], {'calculated': 1, 'incomplete': 1, 'blocked': 1})
        self.assertEqual(response['summary']['envelope_status'], 'incomplete')
        self.assertFalse(response['summary']['numerical_complete'])
        incomplete, blocked = response['cases'][1:]
        self.assertIn('manual ξ', incomplete['result']['fad']['points'][0]['missing'])
        self.assertIsNotNone(incomplete['result']['fad']['points'][0]['x'])
        self.assertIsNone(blocked['result'])
        self.assertEqual(blocked['error']['code'], 'calculation_blocked')
        self.assertIn('manual coefficients', blocked['error']['message'])
        self.assertEqual(response['summary']['max_lr']['case_id'], 'case-1')

    def test_manual_geometry_and_xi_bindings_are_preserved_for_each_trial(self):
        baseline = bind_xi(payload(manual=True))
        pressure, depth = copy.deepcopy(baseline), copy.deepcopy(baseline)
        pressure['inputs']['pressure'] = 300
        depth['inputs']['depth'] = .21
        data = study(baseline, pressure, depth)
        response = preview(data)
        # 0.99.41 (EDR-H82, R-51): the baseline's manual rows take the whole front, which endpoint-bound manual ξ leaves incomplete
        self.assertEqual([c['status'] for c in response['cases']], ['incomplete', 'incomplete', 'blocked'])
        self.assertTrue(all(p['missing'] is None for p in response['cases'][0]['result']['fad']['points']))
        self.assertIn('different Lr/X', response['cases'][1]['result']['fad']['points'][0]['missing'])
        self.assertIn('different geometry ratios', response['cases'][2]['error']['message'])
        for supplied, recorded in zip(data['cases'], response['request']['cases']):
            for key in ('coefficients', 'fad'):
                self.assertEqual(supplied['calculation'][key], recorded['calculation'][key])

    def test_omitted_fad_remains_incomplete_and_does_not_invent_kr(self):
        response = preview(study(payload(fad=False), payload(fad=False)))
        self.assertEqual(response['summary']['counts']['incomplete'], 2)
        self.assertEqual(response['summary']['envelope_status'], 'incomplete')
        self.assertIsNone(response['summary']['max_kr'])
        self.assertIsNotNone(response['summary']['max_lr'])

    def test_available_point_in_incomplete_case_is_an_observation_only(self):
        partial = bind_xi(payload(manual=True))
        partial['fad']['edge'] = None
        response = preview(study(payload(fad=False), partial))
        self.assertFalse(response['summary']['numerical_complete'])
        self.assertEqual(response['summary']['envelope_status'], 'incomplete')
        self.assertEqual(response['summary']['max_kr']['case_id'], 'case-1')
        self.assertEqual(response['summary']['max_kr']['position'], 'base')

    def test_known_cutoff_failure_is_not_hidden_by_missing_xi_or_blocked_case(self):
        cutoff, blocked = payload(), payload()
        cutoff['inputs']['pressure'] = 1000
        blocked['inputs']['depth'] = .21
        response = preview(study(payload(), cutoff, blocked))
        self.assertEqual(response['cases'][1]['status'], 'incomplete')
        self.assertEqual(response['cases'][1]['result']['fad']['status'], 'outside_envelope')
        self.assertEqual(response['summary']['envelope_status'], 'outside_envelope')
        self.assertFalse(response['summary']['numerical_complete'])
        self.assertEqual(response['summary']['max_lr']['case_id'], 'case-1')
        self.assertEqual(response['disposition'], 'not_evaluated')

    def test_resolved_outside_curve_is_calculated_but_not_within_envelope(self):
        outside = payload()
        outside['inputs']['toughness'] = 1000
        response = preview(study(payload(), outside))
        self.assertTrue(response['summary']['numerical_complete'])
        self.assertEqual(response['summary']['counts']['calculated'], 2)
        self.assertEqual(response['summary']['envelope_status'], 'outside_envelope')
        self.assertEqual(response['summary']['max_kr']['case_id'], 'case-1')

    def test_all_blocked_cases_return_no_extrema_and_preserve_reasons(self):
        unsupported, overflow = declared(payload()), payload()
        unsupported['applicability']['declarations']['crack_surface'] = 'outside'
        overflow['inputs']['yield_strength'] = 1e-310
        response = preview(study(unsupported, overflow))
        self.assertEqual(response['summary']['counts']['blocked'], 2)
        self.assertIsNone(response['summary']['max_kr'])
        self.assertIsNone(response['summary']['max_lr'])
        self.assertEqual(response['summary']['envelope_status'], 'incomplete')
        self.assertIn('Applicability', response['cases'][0]['error']['message'])
        self.assertIn('numerical range', response['cases'][1]['error']['message'])

    def test_input_reviews_become_stale_and_failed_review_still_blocks(self):
        baseline = review(declared(payload()))
        changed = copy.deepcopy(baseline)
        changed['inputs']['temperature'] += 10
        failed = review(declared(payload()), status='not_satisfied')
        response = preview(study(baseline, changed, failed))
        first, second, third = response['cases']
        self.assertEqual(check(first['result']['applicability'], 'inspection')['status'], 'satisfied')
        self.assertEqual(check(second['result']['applicability'], 'inspection')['status'], 'requires_review')
        self.assertEqual(third['status'], 'blocked')
        self.assertEqual(response['request']['cases'][1]['calculation']['applicability'],
                         CalculationRequest.model_validate(changed).model_dump()['applicability'])

    def test_temperature_provider_and_mixed_units_retain_equivalent_dimensionless_results(self):
        baseline = curve(payload())
        hotter = copy.deepcopy(baseline)
        hotter['inputs']['temperature'] += 10
        si = convert(hotter)
        response = preview(study(baseline, hotter, si))
        a, b, c = [row['result'] for row in response['cases']]
        self.assertGreater(b['material']['toughness'], a['material']['toughness'])
        self.assertLess(b['fad']['points'][0]['kr'], a['fad']['points'][0]['kr'])
        self.assertEqual(b, run(hotter))
        self.assertEqual(c, run(si))
        self.assertAlmostEqual(b['lr'], c['lr'], places=12)
        for us_point, si_point in zip(b['fad']['points'], c['fad']['points']):
            self.assertAlmostEqual(us_point['kr'], si_point['kr'], places=12)
        self.assertEqual(response['request']['cases'][2]['calculation']['inputs']['unit_system'], 'SI')

    def test_hash_is_reproducible_and_covers_full_input_labels_and_order(self):
        data = study(payload(), payload())
        request = StudyRequest.model_validate(data)
        before = request.model_dump()
        original = preview_study(request)
        self.assertEqual(request.model_dump(), before)
        self.assertEqual(original, preview_study(request))
        hashed = {k: v for k, v in original.items() if k != 'study_hash'}
        expected = hashlib.sha256(json.dumps(hashed, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
        self.assertEqual(original['study_hash'], expected)
        changes = [copy.deepcopy(data) for _ in range(4)]
        changes[0]['name'] = 'Different study'
        changes[1]['cases'][0]['label'] = 'Different label'
        changes[2]['cases'][0]['calculation']['inputs']['temperature'] += 10
        changes[3]['cases'].reverse()
        for changed in changes:
            self.assertNotEqual(preview(changed)['study_hash'], original['study_hash'])
        self.assertEqual(original['summary']['max_lr']['case_id'], 'case-0')
        self.assertEqual(original['summary']['max_kr']['case_id'], 'case-0')

    def test_bounds_unique_ids_compatible_cases_and_unknown_fields(self):
        for length in (0, 1, MAX_CASES+1):
            with self.subTest(length=length), self.assertRaises(ValidationError):
                StudyRequest.model_validate(study(*[payload() for _ in range(length)]))
        invalid = []
        duplicate = study(payload(), payload())
        duplicate['cases'][1]['id'] = duplicate['cases'][0]['id']
        invalid.extend([duplicate, study(payload(), payload('demethanizer-cd1-1'))])
        for value in ('', ' ', 'a/b', 'case\n', 'x'*49):
            data = study(payload(), payload())
            data['cases'][0]['id'] = value
            invalid.append(data)
        for target, key, value in [('study', 'name', ' '), ('study', 'name', 'x'*121),
                                   ('case', 'label', ' '), ('case', 'unexpected', 1),
                                   ('study', 'override_applicability', True)]:
            data = study(payload(), payload())
            (data if target == 'study' else data['cases'][0])[key] = value
            invalid.append(data)
        for data in invalid:
            with self.subTest(data=data), self.assertRaises(ValidationError):
                StudyRequest.model_validate(data)
        maximum = preview(study(*[payload() for _ in range(MAX_CASES)]))
        self.assertEqual(maximum['summary']['counts']['calculated'], MAX_CASES)


class StudyApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/'study.sqlite'
        self.client = TestClient(create_app(self.path))

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def database_snapshot(self):
        return dump(self.path)[1]

    def test_preview_is_read_only_and_existing_runs_and_revisions_are_unchanged(self):
        calculation = payload()
        project = self.client.post('/api/projects', json={'name': 'Existing project'}).json()
        draft = self.client.post('/api/drafts', json={
            'project_id': project['id'], 'title': 'Existing draft', 'calculation': calculation,
        }).json()
        archived = self.client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': 1}).json()
        before = self.database_snapshot()
        data = study(calculation, calculation)
        response = self.client.post('/api/studies/preview', json=data)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), preview(data))
        self.assertEqual(self.database_snapshot(), before)
        with TestClient(create_app(self.path)) as restarted:
            self.assertEqual(restarted.get('/api/assessments/'+archived['id']).json(), archived)
            self.assertEqual(restarted.get('/api/drafts/'+draft['id']).json(), draft)
            self.assertEqual(restarted.post('/api/studies/preview', json=data).json(), response.json())

    def test_schema_errors_identify_case_and_nonfinite_values_are_safe_422(self):
        for value in (None, float('nan'), float('inf'), 'not a number'):
            data = study(payload(), payload())
            data['cases'][1]['calculation']['inputs']['pressure'] = value
            response = self.client.post('/api/studies/preview', content=json.dumps(data), headers={'Content-Type': 'application/json'})
            self.assertEqual(response.status_code, 422, response.text)
            if value is None:   # 0.94.0: a blank is refused for the route that uses it, at the calculation level
                self.assertEqual(response.json()['detail'][0]['loc'], ['body', 'cases', 1, 'calculation'])
                self.assertIn('Enter the pressure', response.json()['detail'][0]['msg'])
                continue
            self.assertEqual(response.json()['detail'][0]['loc'], ['body', 'cases', 1, 'calculation', 'inputs', 'pressure'])
            self.assertNotIn('input', response.json()['detail'][0])
        self.assertEqual(self.client.get('/api/assessments').json(), [])

    def test_catalog_and_openapi_expose_study_contract(self):
        self.assertEqual(self.client.get('/api/catalog').json()['study_options'],
                         {'version': '0.1.0', 'min_cases': 2, 'max_cases': 25, 'archive_version': '1.0.0'})
        schema = self.client.get('/openapi.json').json()
        self.assertIn('/api/studies/preview', schema['paths'])
        self.assertEqual(set(schema['paths']['/api/studies']), {'get', 'post'})
        self.assertEqual(set(schema['paths']['/api/studies/{study_id}']), {'get'})
        self.assertIn('200', schema['paths']['/api/studies']['post']['responses'])
        self.assertIn('201', schema['paths']['/api/studies']['post']['responses'])
        cases = schema['components']['schemas']['StudyRequest']['properties']['cases']
        self.assertEqual((cases['minItems'], cases['maxItems']), (2, 25))

    def test_handoff_fixture_exercises_complete_incomplete_and_blocked_cases(self):
        fixture = Path(__file__).resolve().parents[1]/'docs/fixtures/study-preview-request.json'
        response = self.client.post('/api/studies/preview', json=json.loads(fixture.read_text()))
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual([case['status'] for case in response.json()['cases']], ['calculated', 'incomplete', 'blocked'])


if __name__ == '__main__':
    unittest.main()
