import copy
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.coefficients import geometry_ratios
from backend.ffs.engine import UnsupportedGeometry, calculate
from backend.ffs.examples import EXAMPLES
from backend.ffs.models import CalculationRequest
from backend.ffs.units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN


def payload(key='sample-9-5', manual=False, fad=True):
    example = EXAMPLES[key]
    request = {'example_id': key, 'inputs': copy.deepcopy(example['inputs'])}
    if manual:
        request['coefficients'] = {'mode': 'manual', 'method': example['method'], 'surface': example['surface'],
                                   'a0': copy.deepcopy(example['a0']), 'a1': copy.deepcopy(example['a1']),
                                   'geometry': geometry_ratios(request['inputs']),
                                   'source': 'Reviewed coefficient worksheet, row 12', 'entered_by': 'Test analyst'}
    if fad:
        request['fad'] = {'base_constraint': 'plane_strain' if key == 'sample-9-5' else 'plane_stress',
                          'edge_constraint': 'plane_stress', 'interaction_mode': 'published_example', 'lr_max': 1}
    return request


def run(data):
    return calculate(CalculationRequest.model_validate(data))


def bind_xi(data, base=1.101218, edge=1.098344):
    data['fad']['interaction_mode'] = 'manual'
    result = run(data)
    for point, xi in zip(result['fad']['points'], (base, edge)):
        data['fad'][point['position']] = {'xi': xi, 'bound_lr': result['lr'], 'bound_x': point['x'], 'source': 'Table 9.3, reviewed lookup'}
    return data


def to_si(data):
    data = copy.deepcopy(data)
    v = data['inputs']
    for key in ('inside_radius', 'thickness', 'depth', 'half_length'):
        v[key] *= 25.4
    for key in ('pressure', 'yield_strength', 'residual_stress'):
        v[key] *= MPA_PER_PSI
    v['primary_stress'] = [x*MPA_PER_PSI for x in v['primary_stress']]
    v['temperature'] = (v['temperature']-32)*5/9
    v['toughness'] *= MPA_ROOT_M_PER_PSI_ROOT_IN
    v['unit_system'] = 'SI'
    return data


class ManualCoefficientTests(unittest.TestCase):
    def test_manual_vectors_reproduce_all_three_examples(self):
        for key in EXAMPLES:
            source, manual = run(payload(key)), run(payload(key, manual=True))
            self.assertEqual(source['points'], manual['points'])
            self.assertEqual(source['lr'], manual['lr'])
            self.assertNotEqual(source['input_hash'], manual['input_hash'])
            self.assertEqual(manual['coefficient_provenance']['verification'], 'user_supplied_not_independently_verified')

    def test_scaled_geometry_obeys_dimensional_scaling_with_same_ratios(self):
        original = payload(manual=True, fad=False)
        original['pressure_reference'] = 'neglect_small_bending'
        scaled = copy.deepcopy(original)
        for key in ('inside_radius', 'thickness', 'depth', 'half_length'):
            scaled['inputs'][key] *= 4
        first, second = run(original), run(scaled)
        self.assertAlmostEqual(first['lr'], second['lr'])
        for a, b in zip(first['points'], second['points']):
            self.assertAlmostEqual(b['kp'], 2*a['kp'])
            self.assertAlmostEqual(b['k_residual'], 2*a['k_residual'])

    def test_new_geometry_and_simple_manual_vector_against_independent_expression(self):
        data = payload(manual=True, fad=False)
        v = data['inputs']
        v.update(inside_radius=50, thickness=1.2, depth=.3, half_length=2)
        data['coefficients']['a0'] = [1, 0, 0, 0, 0, 0, 0]
        data['coefficients']['geometry'] = geometry_ratios(v)
        result = run(data)
        expected = 2*v['pressure']*(51.2**2)/(51.2**2-50**2)*math.sqrt(math.pi*.3/(1+1.464*(.3/2)**1.65))*.001
        self.assertAlmostEqual(result['points'][0]['kp'], expected, places=10)
        self.assertEqual(result['points'][0]['kp'], result['points'][1]['kp'])
        self.assertEqual(result['disposition'], 'not_evaluated')

    def test_new_pressure_geometry_includes_bending_and_rejects_unjustified_neglect(self):
        data = payload(manual=True, fad=False)
        data['inputs']['inside_radius'] = 10
        data['coefficients']['geometry'] = geometry_ratios(data['inputs'])
        result = run(data)
        pb = next(row for row in result['trace'] if row['symbol'] == 'Pb')
        self.assertEqual(pb['value'], data['inputs']['pressure']/2000)
        data['pressure_reference'] = 'neglect_small_bending'
        with self.assertRaisesRegex(ValueError, 'Include bending'):
            run(data)

    def test_explicit_bending_changes_reference_stress_and_invalidates_published_xi(self):
        data = payload()
        baseline = run(data)
        data['pressure_reference'] = 'include_bending'
        changed = run(data)
        self.assertGreater(changed['lr'], baseline['lr'])
        self.assertEqual(changed['points'][0]['kp'], baseline['points'][0]['kp'])
        self.assertFalse(changed['fad']['complete'])

    def test_changed_ratio_refuses_stale_manual_coefficients(self):
        for key, value in (('depth', .21), ('half_length', 1.7), ('thickness', 1.1), ('inside_radius', 61)):
            data = payload(manual=True)
            data['inputs'][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(UnsupportedGeometry, 'different geometry ratios'):
                run(data)

    def test_manual_binding_is_unit_invariant(self):
        data = payload('demethanizer-cd1-1', manual=True)
        us, si = run(data), run(to_si(data))
        self.assertAlmostEqual(us['lr'], si['lr'], places=12)
        self.assertAlmostEqual(us['points'][0]['kp']*1000*MPA_ROOT_M_PER_PSI_ROOT_IN, si['points'][0]['kp'], places=10)

    def test_vector_lengths_finiteness_and_evidence_are_required(self):
        for change in ({'a0': [1]*6}, {'a0': [1]*8}, {'a0': [1,2,3,4,5,6,float('nan')]}, {'source': ' '}, {'entered_by': ''}, {'a0': [1]*6+[float('inf')]}):
            data = payload(manual=True)
            data['coefficients'].update(change)
            with self.subTest(change=change), self.assertRaises(ValidationError):
                CalculationRequest.model_validate(data)

    def test_polynomial_loading_requires_a1_and_matching_method(self):
        data = payload('demethanizer-cd1-1', manual=True)
        data['coefficients']['a1'] = None
        with self.assertRaises(ValidationError):
            run(data)
        data['coefficients']['method'] = 'KCSCLE1'
        with self.assertRaisesRegex(ValueError, 'does not match'):
            run(data)

    def test_negative_terms_allowed_but_nonpositive_endpoint_g_rejected(self):
        run(payload(manual=True))  # Published rows contain several negative A terms.
        for vector in ([0,1,0,0,0,0,0], [1,-2,0,0,0,0,0], [1e308]*7):
            data = payload(manual=True)
            data['coefficients']['a0'] = vector
            with self.assertRaisesRegex(ValueError, 'positive G0/G1'):
                run(data)

    def test_fingerprint_changes_for_coefficient_or_source_change(self):
        original = payload(manual=True)
        initial = run(original)['input_hash']
        for key, value in (('a0', [1,0,0,0,0,0,0]), ('source', 'Different table revision'), ('entered_by', 'Another analyst')):
            changed = copy.deepcopy(original)
            changed['coefficients'][key] = value
            self.assertNotEqual(initial, run(changed)['input_hash'])


class FadTests(unittest.TestCase):
    def test_published_example_fad_points_and_intermediates(self):
        result = run(payload())
        base, edge = result['fad']['points']
        self.assertAlmostEqual(base['effective_length'], .227282, delta=.000001)
        self.assertAlmostEqual(edge['effective_length'], 1.609885, delta=.000001)
        self.assertAlmostEqual(base['phi0'], 1.066025, delta=.000001)
        self.assertAlmostEqual(base['kj'], 29.049380, delta=.000001)
        self.assertAlmostEqual(base['x'], .828796, delta=.000001)
        self.assertAlmostEqual(base['phi'], 1.173925, delta=.000001)
        self.assertAlmostEqual(base['kr'], .8894, delta=.00005)
        self.assertAlmostEqual(edge['kr'], .2963, delta=.00005)
        self.assertAlmostEqual(result['fad']['kr_limit'], .9688, delta=.00005)
        self.assertEqual(result['fad']['governing_position'], 'base')
        self.assertEqual(result['fad']['status'], 'within_envelope')
        self.assertEqual(result['disposition'], 'not_evaluated')

    def test_demethanizer_points_match_published_results(self):
        for key in ('demethanizer-cd1-1', 'demethanizer-ab1-1'):
            result = run(payload(key))
            for point in result['fad']['points']:
                self.assertAlmostEqual(point['kr'], EXAMPLES[key]['expected']['kr_'+point['position']], delta=.00005)

    def test_published_lookup_is_not_reused_after_loading_or_constraint_changes(self):
        for field, value in (('pressure', 280), ('residual_stress', 28000), ('yield_strength', 39000)):
            data = payload()
            data['inputs'][field] = value
            result = run(data)
            self.assertFalse(result['fad']['complete'])
            self.assertTrue(all(p['kr'] is None for p in result['fad']['points']))
        data = payload()
        data['fad']['base_constraint'] = 'plane_stress'
        self.assertFalse(run(data)['fad']['complete'])
        self.assertFalse(run(payload(manual=True))['fad']['complete'])

    def test_manual_xi_completes_chain_and_survives_unit_conversion(self):
        data = bind_xi(payload(manual=True))
        us, si = run(data), run(to_si(data))
        # 0.99.41 (EDR-H82, R-51): manual rows now take the whole crack front; the endpoint-bound manual ξ cannot serve the interior points,
        # which need ξ for the residual K, so the FAD is incomplete while both endpoint chains complete.
        self.assertTrue(all(p['missing'] is None for p in us['fad']['points']))
        self.assertFalse(us['crack_front']['complete'])
        self.assertEqual(us['fad']['status'], 'incomplete')
        for a, b in zip(us['fad']['points'], si['fad']['points']):
            self.assertAlmostEqual(a['kr'], b['kr'], places=12)
            self.assertAlmostEqual(a['x'], b['x'], places=12)
            self.assertAlmostEqual(a['effective_length']*25.4, b['effective_length'], places=10)
        self.assertAlmostEqual(us['fad']['points'][0]['kr'], .8894, delta=.00005)

    def test_stale_xi_binding_produces_missing_input_not_false_acceptance(self):
        data = bind_xi(payload(manual=True))
        data['inputs']['pressure'] = 300
        result = run(data)
        self.assertEqual(result['fad']['status'], 'incomplete')
        self.assertFalse(result['fad']['complete'])
        self.assertIn('different Lr/X pair', result['fad']['points'][0]['missing'])
        self.assertIsNone(result['fad']['points'][0]['kr'])

    def test_xi_requires_value_source_and_coordinate_binding(self):
        for entry in (None, {}, {'xi': 1.1}, {'xi': 1.1, 'source': 'source'}):
            data = payload()
            data['fad'].update(interaction_mode='manual', base=entry, edge=entry)
            self.assertEqual(run(data)['fad']['status'], 'incomplete')

    def test_constraint_changes_effective_flaw_and_invalidates_lookup(self):
        data = bind_xi(payload(manual=True))
        original = run(data)
        data['fad']['base_constraint'] = 'plane_stress'
        updated = run(data)
        self.assertFalse(updated['fad']['complete'])
        old_extra = original['fad']['points'][0]['effective_length']-.2
        new_extra = updated['fad']['points'][0]['effective_length']-.2
        self.assertAlmostEqual(new_extra, 3*old_extra)

    def test_zero_residual_needs_no_table_lookup_including_zero_primary(self):
        data = payload(manual=True)
        data['inputs']['residual_stress'] = 0
        result = run(data)
        for point, primary in zip(result['fad']['points'], result['points']):
            self.assertEqual(point['phi'], 1)
            self.assertAlmostEqual(point['kr'], primary['kp']*1000/data['inputs']['toughness'])
        data['inputs']['pressure'] = 0
        self.assertEqual(run(data)['fad']['points'][0]['kr'], 0)

    def test_zero_primary_with_residual_is_explicitly_incomplete(self):
        data = payload()
        data['inputs']['pressure'] = 0
        result = run(data)
        self.assertIsNone(result['fad']['points'][0]['x'])
        self.assertIn('not implemented', result['fad']['points'][0]['missing'])

    def test_outside_curve_and_cutoff_are_distinct_from_incomplete(self):
        data = payload()
        data['inputs']['toughness'] = 1000
        result = run(data)
        self.assertEqual(result['fad']['status'], 'outside_envelope')
        self.assertFalse(result['fad']['points'][0]['within_envelope'])
        data = payload()
        data['inputs']['pressure'] = 1000
        result = run(data)
        self.assertEqual(result['fad']['status'], 'outside_envelope')
        self.assertIsNone(result['fad']['kr_limit'])
        self.assertFalse(result['fad']['complete'])

    def test_toughness_changes_kr_without_invalidating_xi(self):
        data = bind_xi(payload(manual=True))
        original = run(data)
        data['inputs']['toughness'] *= 2
        updated = run(data)
        self.assertTrue(all(p['missing'] is None for p in updated['fad']['points']))     # the endpoints (the front needs ξ, EDR-H82)
        self.assertAlmostEqual(updated['fad']['points'][0]['kr'], original['fad']['points'][0]['kr']/2)

    def test_nonfinite_xi_invalid_constraint_and_cutoff_rejected(self):
        for change in ({'lr_max': 1.01}, {'lr_max': 0}, {'base_constraint': 'unknown'}, {'base': {'xi': float('nan')}}, {'base': {'xi': -1}}):
            data = payload()
            data['fad'].update(change)
            with self.assertRaises(ValidationError):
                run(data)


class ManualWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = TestClient(create_app(Path(self.tmp.name)/'workflow.sqlite'))

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def test_standalone_save_preserves_manual_configuration_and_report(self):
        data = bind_xi(payload(manual=True))
        response = self.client.post('/api/assessments', json={**data, 'name': 'Manual case'})
        self.assertEqual(response.status_code, 201, response.text)
        saved = response.json()
        self.assertEqual(saved['request']['coefficients'], data['coefficients'])
        self.assertEqual(saved['request']['fad']['base'], data['fad']['base'])
        self.assertTrue(all(p['missing'] is None for p in saved['result']['fad']['points']))
        self.assertFalse(saved['result']['crack_front']['complete'])                     # 0.99.41 (EDR-H82): manual ξ is endpoint-bound
        report = self.client.get(f"/api/assessments/{saved['id']}/report")
        for expected in ('Coefficient input and geometry binding', 'Test analyst', 'Reviewed coefficient worksheet', 'Recorded manual ξ inputs', 'INCOMPLETE', 'acceptance NOT EVALUATED'):
            self.assertIn(expected, report.text)

    def test_draft_revision_retains_manual_inputs_and_old_run(self):
        data = bind_xi(payload(manual=True))
        project = self.client.post('/api/projects', json={'name': 'Manual workflow'}).json()
        draft = self.client.post('/api/drafts', json={'project_id': project['id'], 'title': 'Case A', 'calculation': data}).json()
        run_url = f"/api/drafts/{draft['id']}/runs"
        first = self.client.post(run_url, json={'expected_revision': 1}).json()
        data['inputs']['pressure'] = 300
        changed = self.client.put('/api/drafts/'+draft['id'], json={'title': 'Case A revised', 'calculation': data, 'expected_revision': 1})
        self.assertEqual(changed.status_code, 200, changed.text)
        second = self.client.post(run_url, json={'expected_revision': 2}).json()
        self.assertFalse(second['result']['fad']['complete'])
        self.assertEqual(self.client.get('/api/assessments/'+first['id']).json(), first)

    def test_comparison_includes_kr_and_coefficient_differences(self):
        data = payload(manual=True)
        data['inputs']['residual_stress'] = 0
        first = self.client.post('/api/assessments', json={**data, 'name': 'First'}).json()
        data['coefficients']['a0'][0] += .01
        second = self.client.post('/api/assessments', json={**data, 'name': 'Second'}).json()
        comparison = self.client.post('/api/compare', json={'assessment_ids': [first['id'], second['id']]}).json()
        kr = next(row for row in comparison['results'] if row['label'] == 'Toughness ratio Kr · base')
        self.assertGreater(kr['delta'][1], 0)
        coefficient = next(row for row in comparison['inputs'] if row['label'] == 'A0[0]')
        self.assertAlmostEqual(coefficient['delta'][1], .01)
        self.assertEqual(comparison['runs'][0]['coefficient_mode'], 'manual')

    def test_geometry_mismatch_is_422_and_creates_no_run(self):
        data = payload(manual=True)
        data['inputs']['depth'] = .3
        response = self.client.post('/api/assessments', json={**data, 'name': 'Stale coefficient binding'})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get('/api/assessments').json(), [])


if __name__ == '__main__':
    unittest.main()
