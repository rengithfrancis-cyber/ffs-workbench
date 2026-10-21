"""Source benchmarks and invariants for material and stress-profile providers."""
import copy
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.comparison import compare_runs
from backend.reports import render_report
from backend.ffs.units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN
from test_manual_fad import payload, run, bind_xi, to_si


def curve(data, name='KIC', tref=51):
    data['material'] = {'mode': 'indexed_curve', 'curve': name, 'reference_temperature': tref,
                        'reference_source': 'Worked example Tref', 'applicability_note': 'Source-case reproduction',
                        'upper_shelf_toughness': None}
    return data


def weld(data):
    data['stress_profiles'] = {'residual': {'mode': 'weld_9_5', 'weld_yield_strength': 38000,
        'weld_width': 1, 'distance': 1.5, 'source': 'PTB-14 pp. 9-16–17',
        'applicability_note': 'Parallel flaw, full penetration longitudinal seam; no PWHT.'}}
    return data


def polynomial(values):
    return {'mode': 'polynomial', 'coefficients': values, 'source': 'Inside-surface stress fit, x/t'}


def convert(data):
    converted = to_si(data)
    m = converted.get('material', {})
    if m.get('mode') == 'indexed_curve':
        m['reference_temperature'] = (m['reference_temperature']-32)*5/9
        if m.get('upper_shelf_toughness') is not None:
            m['upper_shelf_toughness'] *= MPA_ROOT_M_PER_PSI_ROOT_IN
    for p in converted.get('stress_profiles', {}).values():
        if p['mode'] == 'polynomial':
            p['coefficients'] = [v*MPA_PER_PSI for v in p['coefficients']]
        if p['mode'] == 'weld_9_5':
            p['weld_yield_strength'] *= MPA_PER_PSI
            p['weld_width'] *= 25.4
            p['distance'] *= 25.4
    return converted


class PropertyBenchmarks(unittest.TestCase):
    def test_kic_source_examples(self):
        # PTB-14 physical pp. 373 / 441, printed 9-17 / 9-85.
        for temperature, tref, expected in [(50, 51, 53523.1), (40, 51.1, 49805.9)]:
            data = curve(payload(), tref=tref)
            data['inputs']['temperature'] = temperature
            result = run(data)
            self.assertAlmostEqual(result['material']['toughness'], expected, delta=.05)
            self.assertEqual(result['material']['upper_shelf_toughness'], 100000)
            self.assertFalse(result['material']['cap_applied'])
            self.assertIn('unknown-chemistry rule', ' '.join(result['limitations']))
            self.assertEqual(result['disposition'], 'not_evaluated')

    def test_kir_demethanizer_examples(self):
        # Printed report pp. 17, 39 and 63. Values transcribed, not calculated here.
        for key, temp, tref, expected in [('demethanizer-cd1-1', -200, -13.3, 27632.62),
                                         ('demethanizer-cd1-1', -150, -13.3, 28510.57),
                                         ('demethanizer-ab1-1', -200, -12.82, 27626.95)]:
            data = curve(payload(key), 'KIR', tref)
            data['inputs']['temperature'] = temp
            result = run(data)
            # AB1-1 printed Tref yields 0.0613 psi√in below the reported Kmat.
            # Keep the source input; allow 0.1 psi√in for this documented discrepancy.
            tolerance = .1 if key == 'demethanizer-ab1-1' else .01
            self.assertAlmostEqual(result['material']['toughness'], expected, delta=tolerance)
            self.assertTrue(result['fad']['complete'])

    def test_derived_weld_and_toughness_reproduce_example_fad(self):
        result = run(weld(curve(payload())))
        p = result['stress_profiles']['residual']
        self.assertEqual(p['residual_yield_strength'], 48000)
        self.assertEqual(p['maximum_stress'], 59040)
        self.assertEqual(p['attenuation'], .5)
        self.assertEqual(p['coefficients'], [29520, 0, 0, 0, 0])
        self.assertAlmostEqual(result['fad']['points'][0]['kr'], .8894, delta=.00005)
        self.assertAlmostEqual(result['fad']['points'][1]['kr'], .2963, delta=.00005)

    def test_weld_attenuation_endpoints_and_unsupported_distance(self):
        data = weld(payload())
        for distance, expected in [(1, 59040), (1.25, 44280), (2, 0)]:
            data['stress_profiles']['residual']['distance'] = distance
            self.assertEqual(run(data)['stress_profiles']['residual']['coefficients'][0], expected)
        for distance in (.99, 2.01):
            data['stress_profiles']['residual']['distance'] = distance
            with self.assertRaisesRegex(ValueError, 'between 1 and 2'):
                run(data)

    def test_cap_is_applied_to_fad_and_inactive_scalar_is_not_used(self):
        data = curve(payload())
        uncapped = run(data)
        data['material']['upper_shelf_toughness'] = 45000
        data['inputs']['toughness'] = 1  # Stored fallback must not override active provider.
        capped = run(data)
        self.assertEqual(capped['material']['toughness'], 45000)
        self.assertTrue(capped['material']['cap_applied'])
        self.assertAlmostEqual(capped['fad']['points'][0]['kr']/uncapped['fad']['points'][0]['kr'],
                               uncapped['material']['toughness']/45000)
        data['material']['upper_shelf_toughness'] = 60000
        self.assertFalse(run(data)['material']['cap_applied'])
        self.assertEqual(run(data)['material']['toughness'], uncapped['material']['toughness'])

    def test_inactive_uniform_residual_does_not_drive_weld_result_or_xi(self):
        data = weld(payload())
        before = run(data)
        data['inputs']['residual_stress'] = 0
        after = run(data)
        self.assertEqual(before['points'], after['points'])
        self.assertEqual(before['fad'], after['fad'])
        self.assertNotEqual(before['input_hash'], after['input_hash'])

    def test_temperature_changes_toughness_and_kr_but_not_stress_or_lookup(self):
        data = curve(payload())
        first = run(data)
        data['inputs']['temperature'] = 60
        second = run(data)
        self.assertGreater(second['material']['toughness'], first['material']['toughness'])
        self.assertEqual(first['points'], second['points'])
        self.assertEqual(first['lr'], second['lr'])
        self.assertEqual(first['fad']['points'][0]['xi'], second['fad']['points'][0]['xi'])
        self.assertLess(second['fad']['points'][0]['kr'], first['fad']['points'][0]['kr'])

    def test_derived_values_and_fad_are_unit_invariant(self):
        data = weld(curve(payload()))
        data['material']['upper_shelf_toughness'] = 50000
        us, si = run(data), run(convert(data))
        self.assertAlmostEqual(us['material']['toughness']*MPA_ROOT_M_PER_PSI_ROOT_IN, si['material']['toughness'])
        self.assertAlmostEqual(us['stress_profiles']['residual']['coefficients'][0]*MPA_PER_PSI,
                               si['stress_profiles']['residual']['coefficients'][0])
        for a, b in zip(us['fad']['points'], si['fad']['points']):
            self.assertAlmostEqual(a['kr'], b['kr'], places=12)
            self.assertAlmostEqual(a['x'], b['x'], places=12)

    def test_sources_and_method_choices_change_fingerprint(self):
        data = weld(curve(payload()))
        initial = run(data)['input_hash']
        for group, key, value in [('material', 'reference_source', 'Other report'), ('material', 'curve', 'KIR')]:
            changed = copy.deepcopy(data)
            changed[group][key] = value
            self.assertNotEqual(initial, run(changed)['input_hash'])
        data['stress_profiles']['residual']['source'] = 'Revised weld evidence'
        self.assertNotEqual(initial, run(data)['input_hash'])

    def test_material_validation_rejects_missing_evidence_and_invalid_values(self):
        for key, value in [('reference_source', ' '), ('applicability_note', ''), ('curve', 'invented'),
                           ('reference_temperature', float('nan')), ('upper_shelf_toughness', 0)]:
            data = curve(payload())
            data['material'][key] = value
            with self.assertRaises(ValidationError):
                run(data)
        data = curve(payload(), tref=-460)
        with self.assertRaisesRegex(ValueError, 'absolute zero'):
            run(data)
        data = curve(payload())
        data['inputs']['temperature'] = 1e308
        with self.assertRaises(ValueError):
            run(data)


class StressProfileTests(unittest.TestCase):
    def test_uniform_polynomial_matches_uniform_provider(self):
        for key in ('sample-9-5', 'demethanizer-cd1-1'):
            data = payload(key)
            reference = run(data)
            data['stress_profiles'] = {'residual': polynomial([data['inputs']['residual_stress'], 0, 0, 0, 0])}
            result = run(data)
            self.assertEqual(reference['points'], result['points'])
            self.assertEqual(reference['fad'], result['fad'])

    def test_linear_profile_matches_source_g0_g1_and_has_no_pressure_term(self):
        data = payload('demethanizer-cd1-1')
        data['stress_profiles'] = {'residual': polynomial([10000, -5000, 0, 0, 0]),
                                   'secondary': polynomial([2000, 3000, 0, 0, 0])}
        result = run(data)
        # Independently transcribed edge G0 and G1 (the source A0[0], A1[0]).
        a, t, c = .075, 2.6175, .3981
        root = math.sqrt(math.pi*a/(1+1.464*(a/c)**1.65))
        edge = result['points'][1]
        self.assertAlmostEqual(edge['k_residual'], (.51364728*10000-.05408014*5000*a/t)*root*.001)
        self.assertAlmostEqual(edge['k_secondary'], (.51364728*2000+.05408014*3000*a/t)*root*.001)
        self.assertAlmostEqual(edge['k_sr'], edge['k_residual']+edge['k_secondary'])
        self.assertEqual(result['lr'], run(payload('demethanizer-cd1-1'))['lr'])
        self.assertFalse(result['fad']['complete'])
        data['inputs']['pressure'] = 2000
        updated = run(data)
        self.assertEqual(edge['k_sr'], updated['points'][1]['k_sr'])
        self.assertNotEqual(edge['kp'], updated['points'][1]['kp'])

    def test_fourth_order_profile_superposition_and_manual_interaction(self):
        data = payload('demethanizer-cd1-1')
        stress = data['inputs']['primary_stress']
        data['stress_profiles'] = {'residual': polynomial([v*.3 for v in stress]),
                                   'secondary': polynomial([v*.7 for v in stress])}
        result = run(bind_xi(data, 1.1, 1.1))
        for point in result['points']:
            # Identical stress fields: KSR equals primary K less its pressure-only term.
            root = math.sqrt(math.pi*.075/(1+1.464*(.075/.3981)**1.65))
            self.assertAlmostEqual(point['k_sr'], point['kp']-500*point['gi'][0]*root*.001)
            self.assertAlmostEqual(point['k_secondary']/point['k_residual'], 7/3)
        self.assertTrue(result['fad']['complete'])
        si = run(convert(data))
        for a, b in zip(result['fad']['points'], si['fad']['points']):
            self.assertAlmostEqual(a['kr'], b['kr'], places=12)
        data['stress_profiles']['secondary']['coefficients'][0] += 1000
        changed = run(data)
        self.assertFalse(changed['fad']['complete'])
        self.assertIn('different Lr/X', changed['fad']['points'][0]['missing'])

    def test_secondary_alone_enters_interaction(self):
        data = payload('demethanizer-ab1-1')
        self.assertTrue(run(data)['fad']['complete'])
        data['stress_profiles'] = {'secondary': polynomial([5000, 0, 0, 0, 0])}
        result = run(data)
        self.assertFalse(result['fad']['complete'])
        self.assertGreater(result['fad']['points'][0]['phi0'], 1)
        self.assertGreater(result['fad']['points'][0]['x'], 0)
        self.assertTrue(run(bind_xi(data))['fad']['complete'])

    def test_pressure_branch_rejects_nonuniform_profiles(self):
        for kind in ('residual', 'secondary'):
            data = payload()
            data['stress_profiles'] = {kind: polynomial([1000, 1, 0, 0, 0])}
            with self.assertRaisesRegex(ValueError, 'KCSCLE2'):
                run(data)

    def test_signed_coefficients_allowed_negative_sif_rejected(self):
        data = payload('demethanizer-cd1-1')
        data['stress_profiles'] = {'secondary': polynomial([1000, -500, 0, 0, 0])}
        run(data)
        data['stress_profiles']['secondary']['coefficients'] = [-1000, 0, 0, 0, 0]
        result = run(data)                     # 0.99.23 (EDR-H62): STEP 9 uses the combined K_I^SR; here residual + secondary stays positive
        for p in result['points']:
            self.assertLess(p['k_secondary'], 0); self.assertGreater(p['k_residual'] + p['k_secondary'], 0)
        self.assertTrue(all('step_8_9' not in p for p in result['fad']['points']))

    def test_profile_validation_and_overflow(self):
        for values in ([1]*4, [1]*6, [math.inf, 0, 0, 0, 0]):
            data = payload('demethanizer-cd1-1')
            data['stress_profiles'] = {'residual': polynomial(values)}
            with self.assertRaises(ValidationError):
                run(data)
        data = payload('demethanizer-cd1-1')
        data['stress_profiles'] = {'secondary': polynomial([1e308]*5)}
        data = to_si(data)  # A finite SI input overflows when converted to psi.
        with self.assertRaises(ValueError):
            run(data)


class PropertyWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/'test.sqlite'
        self.client = TestClient(create_app(self.path))

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def save(self, data, name):
        response = self.client.post('/api/assessments', json={**data, 'name': name})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_snapshot_report_restart_and_escaped_evidence(self):
        data = weld(curve(payload()))
        data['material']['reference_source'] = '<script>alert(1)</script>'
        saved = self.save(data, 'Derived material')
        with patch('backend.app.calculate', side_effect=AssertionError('Must not rerun archived data')):
            report = self.client.get('/api/assessments/'+saved['id']+'/report')
        self.assertEqual(report.status_code, 200)
        self.assertIn('Resolved toughness method', report.text)
        self.assertIn('<td>Reference temperature</td><td>51 °F</td>', report.text)
        self.assertIn('<td>Assessment temperature</td><td>50 °F</td>', report.text)
        self.assertIn('29520', report.text)
        self.assertIn('stored, unused by active method', report.text)
        self.assertIn('&lt;script&gt;', report.text)
        self.assertNotIn('<script>', report.text)
        with TestClient(create_app(self.path)) as restarted:
            self.assertEqual(restarted.get('/api/assessments/'+saved['id']).json(), saved)
        si = self.save(convert(data), 'Derived material in SI')
        si_report = self.client.get('/api/assessments/'+si['id']+'/report').text
        self.assertIn('<td>Reference temperature</td><td>10.5555556 °C</td>', si_report)
        self.assertIn('<td>Assessment temperature</td><td>10 °C</td>', si_report)

    def test_comparison_uses_resolved_values_across_units_and_legacy(self):
        data = weld(curve(payload()))
        us = self.save(data, 'US')
        si = self.save(convert(data), 'SI')
        compared = compare_runs([us, si])
        for row in compared['results']+compared['inputs']:
            self.assertAlmostEqual(row['delta'][1], 0, delta=1e-8)
        old = copy.deepcopy(us)
        old['result'].pop('resolved_inputs_us')
        old['result'].pop('material')
        old['result'].pop('stress_profiles')
        old['request'].pop('material')
        old['request'].pop('stress_profiles')
        for p in old['result']['points']:
            p.pop('k_secondary')
            p.pop('k_sr')
        compared = compare_runs([old, us])
        row = next(r for r in compared['results'] if r['label']=='Resolved fracture toughness Kmat')
        self.assertEqual(row['values'][0], 53523.1)
        self.assertEqual(row['values'][1], us['result']['material']['toughness'])
        self.assertIn('Legacy runs', render_report(old))

    def test_invalid_method_returns_422_without_saving(self):
        data = weld(curve(payload()))
        data['stress_profiles']['residual']['distance'] = 3
        response = self.client.post('/api/assessments', json={**data, 'name': 'Invalid'})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get('/api/assessments').json(), [])
        data = curve(payload())
        data['inputs']['temperature'] = 1e308
        self.assertEqual(self.client.post('/api/calculate', json=data).status_code, 422)
        data = convert(curve(payload()))
        data['material']['upper_shelf_toughness'] = 1e308
        self.assertEqual(self.client.post('/api/calculate', json=data).status_code, 422)

    def test_property_editor_module_is_served_as_javascript(self):
        response = self.client.get('/property-options.mjs')
        self.assertEqual(response.status_code, 200)
        self.assertIn('javascript', response.headers['content-type'])
        self.assertIn('convertAssessmentUnits', response.text)
        self.assertIn('data-tab="properties"', self.client.get('/').text)

    def test_revision_retains_active_methods_and_old_run(self):
        data = weld(curve(payload()))
        project = self.client.post('/api/projects', json={'name': 'Property tests'}).json()
        content = {'title': 'Weld', 'basis': {}, 'calculation': data}
        draft = self.client.post('/api/drafts', json={**content, 'project_id': project['id']}).json()
        path = '/api/drafts/'+draft['id']
        first = self.client.post(path+'/runs', json={'expected_revision': 1}).json()
        data['inputs']['temperature'] = 60
        update = self.client.put(path, json={**content, 'expected_revision': 1})
        self.assertEqual(update.status_code, 200)
        second = self.client.post(path+'/runs', json={'expected_revision': 2}).json()
        self.assertNotEqual(first['result']['material']['toughness'], second['result']['material']['toughness'])
        self.assertEqual(self.client.get('/api/assessments/'+first['id']).json(), first)
        self.assertEqual(self.client.get(path+'/revisions/1').json()['calculation']['material']['curve'], 'KIC')
