"""Applicability is an evidence gate, never an inferred equipment approval."""
import copy
import tempfile
import unittest
from pathlib import Path
from typing import get_args
from unittest.mock import patch

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.applicability import DECLARATION_FIELDS, NUMERIC_DECLARATIONS, REVIEW_RULES, evaluate_applicability, scope_fingerprint
from backend.ffs.models import CalculationRequest, ReviewKey
from backend.ffs.examples import EXAMPLES
from backend.reports import render_report
from scripts.browser_test_server import checked_database
from test_manual_fad import payload, run, to_si
from test_properties import curve, weld


def screened(data, result=None):
    return evaluate_applicability(CalculationRequest.model_validate(data), result)


def check(result, key):
    return next(r for r in result['checks'] if r['id'] == key)


def declared(data):
    data['applicability'] = {'declarations': {d['id']: (EXAMPLES[data['example_id']]['surface' if d['id'] == 'crack_surface' else d['id']] if d.get('supported_by_example') else d['supported']) for d in DECLARATION_FIELDS}, 'reviews': {}}
    # Source-recorded Lmsd for the template (PTB-14 Example 9.5: 30 in), in the input unit system.
    data['applicability']['declarations']['discontinuity_distance'] = 30.0*(25.4 if data['inputs']['unit_system'] == 'SI' else 1)
    return data


def review(data, key='inspection', status='satisfied'):
    scope = screened(data)['scope_fingerprint']
    data['applicability']['reviews'][key] = {'status': status, 'reviewer': 'Review engineer',
                                            'evidence': 'Inspection/calculation package REF-01 reviewed.', 'bound_scope': scope}
    return data


class ApplicabilityTests(unittest.TestCase):
    def test_defaults_are_unconfirmed_but_permit_partial_numerical_work(self):
        data = payload()
        preflight = screened(data)
        self.assertTrue(preflight['calculation_allowed'])
        self.assertFalse(preflight['assessment_complete'])
        self.assertEqual(preflight['status'], 'requires_review')
        self.assertEqual(check(preflight, 'scope_component')['status'], 'requires_review')
        result = run(data)
        self.assertEqual(check(result['applicability'], 'numerical_fad')['status'], 'satisfied')
        self.assertEqual(result['disposition'], 'not_evaluated')

    def test_every_supported_declaration_and_every_review_cannot_close_source_gate(self):
        data = declared(weld(curve(payload())))
        # PTB-14 Example 9.5 inspection: 2c = 3.2 in by MT, a = 0.2 in by UT, normal to the surface.
        data['characterization'] = {'measured_length': 3.2, 'measured_depth': 0.2, 'source': 'PTB-14 Example 9.5 inspection data'}
        for rule in REVIEW_RULES:
            review(data, rule['id'])
        result = run(data)['applicability']
        pending = [r['id'] for r in result['checks'] if r['status'] == 'requires_review']
        self.assertEqual(pending, ['governing_source'])
        self.assertEqual(result['status'], 'requires_review')
        self.assertFalse(result['assessment_complete'])
        self.assertEqual(result['disposition'], 'not_evaluated')

    def test_explicit_unsupported_declarations_block_all_selected_methods(self):
        for key, value in [('assessment_level', 'other'), ('component', 'other'),
                           ('crack_surface', 'outside'), ('crack_surface', 'through_wall'),
                           ('orientation', 'circumferential'), ('crack_shape', 'other')]:
            with self.subTest(key=key, value=value):
                data = declared(payload())
                data['applicability']['declarations'][key] = value
                self.assertFalse(screened(data)['calculation_allowed'])
                with self.assertRaisesRegex(ValueError, 'Applicability check not satisfied'):
                    run(data)

    def test_conditional_material_weld_and_stress_coordinate_checks(self):
        data = declared(payload())
        data['applicability']['declarations'].update(material_family='other', weld_condition='pwht', stress_coordinate='other')
        run(data)  # Inactive declarations do not select a different property method.
        for changed, rule_id in [(curve(copy.deepcopy(data)), 'scope_material_family'),
                                 (weld(copy.deepcopy(data)), 'scope_weld_condition')]:
            self.assertEqual(check(screened(changed), rule_id)['status'], 'not_satisfied')
            with self.assertRaises(ValueError):
                run(changed)
        data = declared(payload('demethanizer-cd1-1'))
        data['applicability']['declarations']['stress_coordinate'] = 'other'
        self.assertFalse(screened(data)['calculation_allowed'])
        data = declared(payload())
        data['stress_profiles'] = {'secondary': {'mode': 'polynomial', 'coefficients': [1000, 0, 0, 0, 0], 'source': 'Profile'}}
        data['applicability']['declarations']['stress_coordinate'] = 'other'
        self.assertEqual(check(screened(data), 'scope_stress_coordinate')['status'], 'not_satisfied')

    def test_known_provider_violations_are_actionable_in_preflight(self):
        data = payload(manual=True)
        data['inputs']['depth'] = .21
        self.assertEqual(check(screened(data), 'coefficient_binding')['status'], 'not_satisfied')
        self.assertFalse(screened(data)['calculation_allowed'])
        data = weld(payload())
        data['stress_profiles']['residual']['distance'] = .9
        self.assertEqual(check(screened(data), 'property_inputs')['status'], 'not_satisfied')
        data = curve(payload())
        data['inputs']['temperature'] = 1e308
        self.assertEqual(check(screened(data), 'property_inputs')['status'], 'not_satisfied')

    def test_satisfied_review_requires_name_evidence_and_current_binding(self):
        for field, value in [('reviewer', ' '), ('evidence', ''), ('bound_scope', None), ('bound_scope', '0'*64)]:
            data = review(declared(payload()))
            data['applicability']['reviews']['inspection'][field] = value
            result = screened(data)
            self.assertEqual(check(result, 'inspection')['status'], 'requires_review')
            self.assertTrue(result['calculation_allowed'])

    def test_review_becomes_stale_after_input_method_declaration_or_units_change(self):
        original = review(declared(payload()))
        variants = []
        data = copy.deepcopy(original);data['inputs']['pressure'] = 280;variants.append(data)
        data = copy.deepcopy(original);data['pressure_reference'] = 'include_bending';variants.append(data)
        data = copy.deepcopy(original);data['pressure_sif'] = 'equation_9b_187';data['coefficients'] = {'mode':'table_9b'};variants.append(data)
        data = copy.deepcopy(original);data['applicability']['declarations']['component'] = 'unknown';variants.append(data)
        variants.append(to_si(original))
        for data in variants:
            row = check(screened(data), 'inspection')
            self.assertEqual(row['status'], 'requires_review')
            self.assertTrue(row['stale'])
        self.assertEqual(check(screened(review(variants[0])), 'inspection')['status'], 'satisfied')

    def test_engine_or_register_update_invalidates_review_binding(self):
        data = review(declared(payload()))
        for field in ('ENGINE_VERSION', 'REGISTER_VERSION'):
            with patch('backend.ffs.applicability.'+field, 'future-version'):
                self.assertTrue(check(screened(data), 'inspection')['stale'])

    def test_review_edits_do_not_invalidate_other_reviews_but_change_run_fingerprint(self):
        data = review(declared(payload()))
        before = screened(data)['scope_fingerprint']
        first = run(data)['input_hash']
        review(data, 'load_classification')
        self.assertEqual(before, screened(data)['scope_fingerprint'])
        self.assertEqual(check(screened(data), 'inspection')['status'], 'satisfied')
        self.assertNotEqual(first, run(data)['input_hash'])

    def test_failed_review_blocks_even_when_unbound_or_stale(self):
        data = review(declared(payload()), status='not_satisfied')
        for binding in (None, '0'*64):
            data['applicability']['reviews']['inspection']['bound_scope'] = binding
            self.assertFalse(screened(data)['calculation_allowed'])
            with self.assertRaises(ValueError):
                run(data)

    def test_missing_or_outside_fad_never_marks_assessment_complete(self):
        data = declared(payload(fad=False))
        result = run(data)['applicability']
        self.assertEqual(check(result, 'numerical_fad')['status'], 'requires_review')
        data = declared(payload())
        data['inputs']['toughness'] = 1000
        result = run(data)['applicability']
        self.assertEqual(check(result, 'numerical_fad')['status'], 'not_satisfied')
        self.assertEqual(result['status'], 'not_satisfied')
        self.assertTrue(result['calculation_allowed'])  # A failed result remains recordable.
        self.assertFalse(result['assessment_complete'])

    def test_clients_cannot_inject_source_approval_or_unknown_checks(self):
        data = declared(payload())
        data['applicability']['reviews']['governing_source'] = {'status': 'satisfied'}
        with self.assertRaises(ValidationError):
            CalculationRequest.model_validate(data)
        data = declared(payload());data['applicability']['assessment_complete'] = True
        with self.assertRaises(ValidationError):
            CalculationRequest.model_validate(data)
        data = review(declared(payload()));data['applicability']['reviews']['inspection']['bound_scope'] = 'invalid'
        with self.assertRaises(ValidationError):
            CalculationRequest.model_validate(data)

    def test_registry_ids_match_the_request_contract(self):
        self.assertEqual({r['id'] for r in REVIEW_RULES}, set(get_args(ReviewKey)))
        self.assertEqual(len({r['id'] for r in REVIEW_RULES}), len(REVIEW_RULES))
        d = CalculationRequest.model_validate(payload()).applicability.declarations
        self.assertEqual(set(type(d).model_fields), {r['id'] for r in DECLARATION_FIELDS+NUMERIC_DECLARATIONS})


class ApplicabilityWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/'test.sqlite'
        self.client = TestClient(create_app(self.path))

    def tearDown(self):
        self.client.close();self.tmp.cleanup()

    def test_check_endpoint_is_read_only_and_matches_saved_result_scope(self):
        data = review(declared(payload()))
        checked = self.client.post('/api/applicability', json=data)
        self.assertEqual(checked.status_code, 200)
        self.assertEqual(self.client.get('/api/assessments').json(), [])
        saved = self.client.post('/api/assessments', json={**data, 'name': 'Screened run'}).json()
        self.assertEqual(saved['result']['applicability']['scope_fingerprint'], checked.json()['scope_fingerprint'])
        self.assertEqual(check(saved['result']['applicability'], 'inspection')['status'], 'satisfied')

    def test_blocked_calculation_and_save_create_no_records(self):
        data = declared(payload())
        data['applicability']['declarations']['crack_surface'] = 'outside'
        self.assertEqual(self.client.post('/api/calculate', json=data).status_code, 422)
        self.assertEqual(self.client.post('/api/assessments', json={**data, 'name': 'Invalid'}).status_code, 422)
        self.assertEqual(self.client.get('/api/assessments').json(), [])

    def test_invalid_declared_scope_can_be_saved_as_draft_but_not_run(self):
        data = declared(payload());data['applicability']['declarations']['component'] = 'other'
        project = self.client.post('/api/projects', json={'name': 'Blocked draft'}).json()
        created = self.client.post('/api/drafts', json={'project_id': project['id'], 'title': 'Draft', 'calculation': data})
        self.assertEqual(created.status_code, 201)
        path = '/api/drafts/'+created.json()['id']
        self.assertEqual(self.client.post(path+'/runs', json={'expected_revision': 1}).status_code, 422)
        self.assertEqual(self.client.get('/api/assessments').json(), [])

    def test_revision_retains_review_and_marks_it_stale_after_edit(self):
        data = review(declared(payload()))
        project = self.client.post('/api/projects', json={'name': 'Evidence'}).json()
        content = {'title': 'Evidence draft', 'calculation': data}
        draft = self.client.post('/api/drafts', json={**content, 'project_id': project['id']}).json()
        path = '/api/drafts/'+draft['id']
        first = self.client.post(path+'/runs', json={'expected_revision': 1}).json()
        data['inputs']['temperature'] = 60
        self.assertEqual(self.client.put(path, json={**content, 'expected_revision': 1}).status_code, 200)
        second = self.client.post(path+'/runs', json={'expected_revision': 2}).json()
        self.assertEqual(check(second['result']['applicability'], 'inspection')['status'], 'requires_review')
        with TestClient(create_app(self.path)) as other:
            self.assertEqual(other.get('/api/assessments/'+first['id']).json(), first)
            self.assertEqual(check(first['result']['applicability'], 'inspection')['status'], 'satisfied')
        compared = self.client.post('/api/compare', json={'assessment_ids': [first['id'], second['id']]}).json()
        self.assertEqual(compared['runs'][0]['applicability_status'], 'requires_review')

    def test_reports_preserve_checks_escape_evidence_and_do_not_recalculate(self):
        data = review(declared(payload()))
        data['applicability']['reviews']['inspection']['evidence'] = '<script>alert(1)</script>'
        saved = self.client.post('/api/assessments', json={**data, 'name': 'Evidence'}).json()
        with patch('backend.app.calculate', side_effect=AssertionError('Must not recalculate')):
            report = self.client.get('/api/assessments/'+saved['id']+'/report')
        self.assertIn('Applicability screening', report.text)
        self.assertIn('&lt;script&gt;', report.text)
        self.assertNotIn('<script>', report.text)
        self.assertIn('not authenticated approval signatures', report.text)
        legacy = copy.deepcopy(saved);legacy['result'].pop('applicability')
        self.assertIn('did not record structured applicability', render_report(legacy))

    def test_server_harness_refuses_normal_engineering_database(self):
        with self.assertRaisesRegex(ValueError, 'isolated'):
            checked_database('data/workbench.sqlite')
        self.assertEqual(checked_database('/private/tmp/ffs-browser-test-fixture/browser.sqlite').name, 'browser.sqlite')

    def test_catalogue_and_frontend_include_the_register_and_icon(self):
        register = self.client.get('/api/catalog').json()['applicability_register']
        self.assertEqual(len(register['reviews']), len(REVIEW_RULES))
        self.assertIn('data-tab="applicability"', self.client.get('/').text)
        self.assertEqual(self.client.get('/favicon.svg').status_code, 200)
