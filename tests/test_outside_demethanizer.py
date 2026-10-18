"""Printed outside-case targets, provider boundaries and archive regressions.

No fitted coefficients or inferred physical coordinate transformation. See
docs/OUTSIDE_SURFACE_INCREMENT.md for source pages and precision allowances.
"""
import copy
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.coefficients import UnsupportedGeometry, geometry_ratios
from backend.ffs.examples import EXAMPLES
from backend.ffs.outside_examples import OUTSIDE_EXAMPLES
from backend.storage import Store
from test_applicability import check, declared, review
from test_manual_fad import bind_xi, payload, run
from test_properties import convert, curve, polynomial, weld
from test_studies import preview, study


# Independently transcribed from PDF 30–35, 52–57, 75–80, 94–99.
# SIF quantities are psi√in; stresses psi. Gi order is G0…G4.
TARGETS = {
    'cd1-2': dict(pm=28210, pb=3692, ref=29494, q=1.0932, ms=1.0006, lr=.7374, limit=.8597,
                 gi=[[1.1149,.6862,.5272,.4412,.3860],[.5141,.0541,.0146,.0054,.0024]],
                 kp=[16805.54,7796.86], residual=[5176.2,2386.63],
                 length=[.0777,.3987], phi0=[1.0176,1.0007], kj=[5267.36,2388.33],
                 x=[.2311,.2259], xi=[1.1825,1.1826], phi=[1.2033,1.1835], kr=[.8336,.3844]),
    'cd2-2': dict(pm=28053, pb=6754, ref=30427, q=1.0736, ms=1.0006, lr=.7607, limit=.8429,
                 gi=[[1.1177,.6854,.5258,.4395,.3843],[.4717,.0459,.0117,.0041,.0016]],
                 kp=[17091.45,7261.69], residual=[4874.66,2057.37],
                 length=[.0674,.3985], phi0=[1.018,1.0005], kj=[4962.5,2058.46],
                 x=[.2209,.2156], xi=[1.1904,1.1905], phi=[1.2118,1.1911], kr=[.8323,.3515]),
    'ab1-2': dict(pm=24215, pb=14113, ref=29563, q=1.0401, ms=1.0066, lr=.7883, limit=.8207,
                 gi=[[1.1285,.6866,.5248,.4378,.3822],[.3786,.0287,.0059,.0015,.0003]],
                 kp=[17542.68,5978.44], residual=[3952.45,1325.98],
                 length=[.0468,.3983], phi0=[1.0195,1.0002], kj=[4029.34,1326.31],
                 x=[.1811,.1749], xi=[1.2012,1.2016], phi=[1.2246,1.2019], kr=[.7854,.2657]),
    'ab2-2': dict(pm=22764, pb=15668, ref=28763, q=1.0401, ms=1.0066, lr=.7670, limit=.8380,
                 gi=[[1.1285,.6866,.5248,.4378,.3822],[.3786,.0287,.0059,.0015,.0003]],
                 kp=[17490.93,5963.11], residual=[3952.45,1325.98],
                 length=[.0468,.3983], phi0=[1.0195,1.0002], kj=[4029.34,1326.31],
                 x=[.1767,.1706], xi=[1.1943,1.1946], phi=[1.2175,1.1949], kr=[.8073,.2732]),
}


class OutsideBenchmarks(unittest.TestCase):
    def test_reference_stress_and_influence_factors(self):
        for case, target in TARGETS.items():
            with self.subTest(case=case):
                r = run(payload('demethanizer-'+case))
                trace = {row['symbol']: row['value'] for row in r['trace']}
                for symbol, key in [('Pm','pm'),('Pb','pb'),('σref','ref')]:
                    self.assertAlmostEqual(trace[symbol]*1000, target[key], delta=.5)
                for symbol, key in [('Q','q'),('Ms','ms'),('Lr','lr')]:
                    self.assertAlmostEqual(trace[symbol], target[key], delta=.00005)
                for point, expected in zip(r['points'], target['gi']):
                    for actual, printed in zip(point['gi'], expected):
                        self.assertAlmostEqual(actual, printed, delta=.00005)

    def test_primary_residual_and_interaction_chain(self):
        for case, target in TARGETS.items():
            r = run(payload('demethanizer-'+case))
            for i, (p, f) in enumerate(zip(r['points'], r['fad']['points'])):
                with self.subTest(case=case, point=i):
                    # Displayed nozzle thickness 2.2188 vs nominal-FCA 2.21875:
                    # same 0.03 psi√in allowance as the prior nozzle benchmarks.
                    self.assertAlmostEqual(p['kp']*1000, target['kp'][i], delta=.03 if case.startswith('ab') else .005)
                    self.assertAlmostEqual(p['k_residual']*1000, target['residual'][i],
                                           delta=.05 if case=='cd1-2' and i==0 else .005)
                    self.assertEqual(p['k_secondary'], 0)
                    self.assertAlmostEqual(f['effective_length'], target['length'][i], delta=.00005)
                    self.assertAlmostEqual(f['phi0'], target['phi0'][i], delta=.00005)
                    self.assertAlmostEqual(f['kj']*1000, target['kj'][i], delta=.05 if case=='cd2-2' and i==0 else .005)
                    self.assertAlmostEqual(f['x'], target['x'][i], delta=.00005)
                    self.assertEqual(f['xi'], target['xi'][i])
                    # ξ is printed to four decimals; propagate its half digit.
                    self.assertAlmostEqual(f['phi'], target['phi'][i], delta=.00005+f['phi0']*.00005)
                    self.assertAlmostEqual(f['kr'], target['kr'][i], delta=.00005+f['phi0']*.00005*p['k_sr']/(r['material']['toughness']/1000))
            self.assertAlmostEqual(r['fad']['kr_limit'], target['limit'], delta=.00005)

    def test_kir_presets_and_si_preserve_physics(self):
        for key in OUTSIDE_EXAMPLES:
            data = curve(payload(key), 'KIR', -13.3 if '-cd' in key else -12.82)
            us, si = run(data), run(convert(data))
            # Nozzle Tref is printed to 0.01°F; propagate its half-digit
            # through KIR plus the printed Kmat half-digit (0.005 psi√in).
            tolerance = ((us['material']['toughness']-26800)*math.expm1(.0144*.005)+.005 if '-ab' in key else .01)
            self.assertAlmostEqual(us['material']['toughness'], EXAMPLES[key]['inputs']['toughness'], delta=tolerance)
            for a, b in zip(us['fad']['points'], si['fad']['points']):
                self.assertAlmostEqual(a['kr'], b['kr'], places=12)
            self.assertEqual(si['primary_loading']['crack_face_pressure'], 0)
            self.assertEqual(si['primary_loading']['pressure_unit'], 'MPa')
            data['inputs']['temperature'] += 10
            changed = run(data)
            self.assertTrue(changed['fad']['complete'])
            self.assertLess(changed['fad']['points'][0]['kr'], us['fad']['points'][0]['kr'])

    def test_pressure_is_context_only_with_zero_crack_face_loading(self):
        for key in OUTSIDE_EXAMPLES:
            data = payload(key)
            original = run(data)
            for pressure in (0, 800):
                data['inputs']['pressure'] = pressure
                changed = run(data)
                self.assertEqual(changed['points'], original['points'])
                self.assertEqual(changed['lr'], original['lr'])
                self.assertEqual(changed['primary_loading']['crack_face_pressure'], 0)
                # Conservative published-case identity also includes pressure.
                self.assertFalse(changed['fad']['complete'])
                self.assertNotEqual(changed['input_hash'], original['input_hash'])

    def test_geometry_and_primary_polynomial_are_fixed_even_with_manual_rows(self):
        for key in OUTSIDE_EXAMPLES:
            for manual in (False, True):
                for field in ('inside_radius','thickness','depth','half_length'):
                    data = payload(key, manual=manual)
                    data['inputs'][field] *= 1.01
                    if manual:
                        data['coefficients']['geometry'] = geometry_ratios(data['inputs'])
                    with self.subTest(case=key, field=field, manual=manual), self.assertRaisesRegex(UnsupportedGeometry, 'original geometry'):
                        run(data)
                data = payload(key, manual=manual)
                data['inputs']['primary_stress'][0] += 1
                with self.assertRaisesRegex(ValueError, 'original primary polynomial'):
                    run(data)

    def test_surface_binding_blocks_same_geometry_cross_surface_reuse(self):
        # CD1 has identical inside/outside geometry and method, different table.
        data = payload('demethanizer-cd1-1', manual=True)
        data['example_id'] = 'demethanizer-cd1-2'
        with self.assertRaisesRegex(ValueError, 'surface does not match'):
            run(data)
        del data['coefficients']['surface']
        with self.assertRaisesRegex(ValueError, 'surface does not match'):
            run(data)
        data = payload('demethanizer-cd1-2', manual=True)
        data['example_id'] = 'demethanizer-cd1-1'
        with self.assertRaisesRegex(ValueError, 'surface does not match'):
            run(data)

    def test_manual_rows_and_bound_xi_reproduce_then_reject_stale_xi(self):
        for key in OUTSIDE_EXAMPLES:
            target = TARGETS[key.removeprefix('demethanizer-')]
            data = bind_xi(payload(key, manual=True), base=target['xi'][0], edge=target['xi'][1])
            actual, expected = run(data), run(payload(key))
            self.assertEqual(actual['points'], expected['points'])
            self.assertEqual(actual['coefficient_provenance']['table'], '9B.13')
            for a,b in zip(actual['fad']['points'], expected['fad']['points']):
                self.assertEqual(a['kr'], b['kr'])
            data['inputs']['residual_stress'] += 100
            self.assertFalse(run(data)['fad']['complete'])

    def test_changed_yield_residual_or_constraint_requires_new_xi(self):
        for key in OUTSIDE_EXAMPLES:
            for field in ('yield_strength','residual_stress'):
                data = payload(key);data['inputs'][field] += 100
                self.assertFalse(run(data)['fad']['complete'])
            data = payload(key);data['fad']['base_constraint'] = 'plane_strain'
            self.assertTrue(all(p['xi'] is None for p in run(data)['fad']['points']))
            data = payload(key);data['inputs']['residual_stress'] = 0
            self.assertTrue(run(data)['fad']['complete'])

    def test_profiles_and_incompatible_declarations_are_rejected(self):
        for key in OUTSIDE_EXAMPLES:
            for kind in ('residual', 'secondary'):
                data = payload(key)
                data['stress_profiles'] = {kind: polynomial([1000,0,0,0,0])}
                with self.assertRaisesRegex(ValueError, 'uniform residual stress and no secondary'):
                    run(data)
            with self.assertRaisesRegex(ValueError, 'uniform residual stress and no secondary'):
                run(weld(payload(key)))
            for field, value in [('crack_surface','inside'),('stress_coordinate','inside_x_over_t')]:
                data = declared(payload(key));data['applicability']['declarations'][field] = value
                with self.assertRaisesRegex(ValueError, 'Applicability check not satisfied'):
                    run(data)

    def test_declarations_and_reviews_cannot_close_coordinate_source_gate(self):
        data = declared(payload('demethanizer-cd1-2'))
        data = review(data, 'load_classification')
        r = run(data)
        self.assertEqual(check(r['applicability'], 'scope_crack_surface')['status'], 'satisfied')
        self.assertEqual(check(r['applicability'], 'scope_stress_coordinate')['status'], 'satisfied')
        for key in ('outside_coordinate_source','governing_source'):
            self.assertEqual(check(r['applicability'], key)['status'], 'requires_review')
        self.assertFalse(r['applicability']['assessment_complete'])
        self.assertEqual((r['status'], r['disposition']), ('partial','not_evaluated'))


class OutsideWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name)/'outside.sqlite'
        self.client = TestClient(create_app(self.path))

    def tearDown(self):
        self.client.close();self.temp.cleanup()

    def test_direct_api_cannot_bypass_source_bounds_or_inject_coordinate_approval(self):
        data = payload('demethanizer-cd1-2')
        data['inputs']['primary_stress'][1] += 1
        screen = self.client.post('/api/applicability', json=data)
        self.assertEqual(screen.status_code, 200)
        self.assertFalse(screen.json()['calculation_allowed'])
        self.assertIn('property_inputs', screen.json()['blocking_checks'])
        self.assertEqual(self.client.post('/api/calculate', json=data).status_code, 422)
        self.assertEqual(self.client.post('/api/assessments', json={**data, 'name':'Invalid'}).status_code, 422)
        self.assertEqual(self.client.get('/api/assessments').json(), [])
        data = declared(payload('demethanizer-cd1-2'))
        data['applicability']['reviews']['outside_coordinate_source'] = {'status':'satisfied'}
        self.assertEqual(self.client.post('/api/calculate', json=data).status_code, 422)

    def test_project_revisions_compare_and_restart_keep_outside_evidence(self):
        project = self.client.post('/api/projects', json={'name':'Outside review'}).json()
        content = {'title':'CD2-2 review', 'calculation':payload('demethanizer-cd2-2'), 'basis':{'equipment_tag':'V-102'}}
        response = self.client.post('/api/drafts', json={**content,'project_id':project['id']})
        self.assertEqual(response.status_code, 201, response.text)
        draft = response.json();path = '/api/drafts/'+draft['id']
        first = self.client.post(path+'/runs', json={'expected_revision':1}).json()
        content['calculation']['inputs']['toughness'] *= 2
        self.assertEqual(self.client.put(path, json={**content,'expected_revision':1}).status_code, 200)
        response = self.client.post(path+'/runs', json={'expected_revision':2})
        self.assertEqual(response.status_code, 201, response.text)
        second = response.json()
        self.assertEqual(first['result']['primary_loading'], second['result']['primary_loading'])
        self.assertAlmostEqual(first['result']['fad']['points'][0]['kr'], 2*second['result']['fad']['points'][0]['kr'])
        self.assertEqual(self.client.post('/api/compare',json={'assessment_ids':[first['id'],second['id']]}).status_code, 200)
        with TestClient(create_app(self.path)) as restarted, patch('backend.app.calculate', side_effect=AssertionError('recalculated')):
            self.assertEqual(restarted.get('/api/assessments/'+first['id']).json(), first)
            self.assertEqual(restarted.get(path+'/revisions/1').json(), draft)

    def test_archive_report_and_saved_study_preserve_outside_basis_without_recalculation(self):
        for key in OUTSIDE_EXAMPLES:
            data = payload(key)
            response = self.client.post('/api/assessments', json={**data,'name':EXAMPLES[key]['name']})
            self.assertEqual(response.status_code, 201, response.text)
            record = response.json()
            changed = copy.deepcopy(data);changed['inputs']['toughness'] *= 2
            request = study(data, changed);expected = preview(request)
            response = self.client.post('/api/studies', json={'study':request, 'expected_study_hash':expected['study_hash'], 'idempotency_key':str(uuid4())})
            self.assertEqual(response.status_code, 201, response.text)
            archive = response.json()
            with patch('backend.app.calculate', side_effect=AssertionError('recalculated')), patch('backend.saved_studies.preview_study', side_effect=AssertionError('recalculated')):
                self.assertEqual(self.client.get('/api/assessments/'+record['id']).json(), record)
                self.assertEqual(self.client.get('/api/studies/'+archive['id']).json(), archive)
                report = self.client.get('/api/assessments/'+record['id']+'/report').text
                self.assertIn('physical coordinate origin unverified', report)
                self.assertIn('Crack-face pressure is zero', report)
                self.assertIn('9B.13', report)
                self.assertNotIn('All polynomial coordinates start at the inside surface', report)

    def test_study_keeps_calculated_incomplete_and_blocked_cases_distinct(self):
        original = payload('demethanizer-ab1-2')
        missing = copy.deepcopy(original);missing['inputs']['residual_stress'] += 100
        changed = copy.deepcopy(original);changed['inputs']['depth'] += .001
        r = preview(study(original, missing, changed))
        self.assertEqual([c['status'] for c in r['cases']], ['calculated','incomplete','blocked'])
        self.assertFalse(r['summary']['numerical_complete'])

    def test_engine_050_archive_reopens_unchanged(self):
        source = Path(__file__).resolve().parents[1]/'docs/fixtures/engine-050-saved-study-response.json'
        original = json.loads(source.read_text())
        record, _ = Store(self.path).save_study(original['preview'], record_version=original['record_version'],
            project_id=None, source_study_id=None, idempotency_key=str(uuid4()), command_hash='legacy-050')
        with patch('backend.saved_studies.preview_study', side_effect=AssertionError('recalculated')):
            loaded = self.client.get('/api/studies/'+record['id']).json()
        self.assertEqual(loaded['preview'], original['preview'])
        self.assertEqual(loaded['preview']['engine_version'], '0.5.0')
