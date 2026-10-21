"""Circumferential surface cracks in saved assessments, studies and reports (engine 0.23.0)."""
import json
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.engineering_report import derive
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest
from backend.studies import StudyRequest, preview_study

RESIDUAL = [61.80, 12.36, 1520.28, -3457.71, 2172.27]
SI_INPUTS = dict(unit_system='SI', inside_radius=244.47, thickness=9.53, depth=4.0, half_length=7.5, pressure=4.4,
                 primary_stress=[0, 0, 0, 0, 0], residual_stress=0, yield_strength=240, toughness=68.9801, temperature=20)
FAD = dict(base_constraint='plane_strain', edge_constraint='plane_stress', interaction_mode='table_9_3')
PROFILES = dict(residual=dict(mode='polynomial', coefficients=RESIDUAL, source='PTB-14:2023 Examples 9.6/9.7 residual stress'))
# PTB-14:2023 Example 9.7: semi-elliptical outside crack, axial membrane stress polynomial and net-section moment Mx.
EX_9_7 = dict(example_id='sample-9-5', inputs=SI_INPUTS, fad=FAD, stress_profiles=PROFILES,
              circumferential=dict(shape='semi_elliptical', surface='outside', loading='polynomial', moment_x=36.8e6,
                                   axial_stress=[55.3569, 0, 0, 0, 0], stress_source='PTB-14:2023 Example 9.7'))
# PTB-14:2023 Example 9.6: 360° outside crack under pressure and net-section moment.
EX_9_6 = dict(example_id='sample-9-5', inputs=dict(SI_INPUTS, depth=3.0), fad=FAD, stress_profiles=PROFILES,
              circumferential=dict(shape='360', surface='outside', loading='pressure', moment=36.8e6))


def run(body):
    return calculate(CalculationRequest(**json.loads(json.dumps(body))))


def kr(result, position):
    return next(p['kr'] for p in result['fad']['points'] if p['position'] == position)


def to_us(body):
    """The same request in US units (in, psi, lbf·in, psi√in)."""
    b = json.loads(json.dumps(body))
    i, sf = b['inputs'], 0.006894757293168361
    for k in ('inside_radius', 'thickness', 'depth', 'half_length'):
        i[k] /= 25.4
    for k in ('pressure', 'yield_strength', 'residual_stress'):
        i[k] /= sf
    i['toughness'] /= sf*0.0254**0.5
    i['unit_system'], i['temperature'] = 'US', 68
    b['stress_profiles']['residual']['coefficients'] = [v/sf for v in RESIDUAL]
    c = b['circumferential']
    for k in ('moment', 'moment_x', 'moment_y'):
        if c.get(k):
            c[k] /= 4.4482216152605*25.4
    if c.get('axial_stress'):
        c['axial_stress'] = [v/sf for v in c['axial_stress']]
    return b


class CircumferentialEngineTest(unittest.TestCase):
    def test_ptb14_example_9_7_through_the_engine(self):
        r = run(EX_9_7)
        self.assertEqual((r['method'], r['crack_orientation']), ('KCSCCE2', 'circumferential'))
        self.assertAlmostEqual(r['circumferential_solution']['reference_stress']['sigma_ref'], 121.9209, delta=5e-3)
        self.assertAlmostEqual(r['lr'], 121.924/240, places=4)
        base, edge = r['points']
        self.assertAlmostEqual(base['kp'], 8.1403, places=3)
        self.assertAlmostEqual(base['k_residual'], 12.3804, places=3)
        self.assertAlmostEqual(edge['kp'], 7.1117, places=3)
        self.assertAlmostEqual(kr(r, 'base'), 0.3217, places=4)
        self.assertAlmostEqual(kr(r, 'edge'), 0.2154, places=4)
        self.assertEqual(r['circumferential_solution']['edge_tip'], 'tip_0')   # My = 0: the tips are equal; φ = 0 is reported
        tips = {p['position']: p for p in r['circumferential_solution']['points']}
        self.assertAlmostEqual(tips['tip_0']['kp'], tips['tip_pi']['kp'], places=9)
        self.assertEqual(r['disposition'], 'not_evaluated')
        self.assertEqual(r['coefficient_provenance']['table'], '9B.15')
        self.assertIn('circumferential', r['primary_loading']['crack_orientation'])

    def test_ptb14_example_9_6_360_through_the_engine(self):
        r = run(EX_9_6)
        self.assertEqual(r['method'], 'KCSCCL1')
        self.assertEqual([p['position'] for p in r['points']], ['base'])
        self.assertAlmostEqual(r['lr'], 0.4535, places=4)
        self.assertAlmostEqual(r['points'][0]['kp'], 11.5327, delta=2e-4)
        self.assertAlmostEqual(kr(r, 'base'), 0.40245, places=4)

    def test_us_and_si_agree(self):
        for body in (EX_9_7, EX_9_6):
            si, us = run(body), run(to_us(body))
            self.assertAlmostEqual(si['lr'], us['lr'], places=9)
            for p in si['fad']['points']:
                self.assertAlmostEqual(p['kr'], kr(us, p['position']), places=8)

    def test_governing_tip_with_my(self):
        body = json.loads(json.dumps(EX_9_7))
        body['circumferential']['moment_y'] = 20e6
        r = run(body)
        tips = {p['position']: p for p in r['circumferential_solution']['points']}
        self.assertGreater(tips['tip_pi']['kp'], tips['tip_0']['kp'])   # G6 is antisymmetric about the crack centre (EDR-C28)
        self.assertEqual(r['circumferential_solution']['edge_tip'], 'tip_pi')
        self.assertEqual(r['points'][1]['angle'], 180)
        self.assertAlmostEqual(r['points'][1]['kp'], tips['tip_pi']['kp'], places=9)
        body['circumferential']['moment_y'] = -20e6
        r2 = run(body)
        self.assertEqual(r2['circumferential_solution']['edge_tip'], 'tip_0')
        self.assertAlmostEqual(r2['points'][1]['kp'], tips['tip_pi']['kp'], places=9)   # mirror image

    def test_applicability_declarations_follow_the_orientation(self):
        body = json.loads(json.dumps(EX_9_6))
        body['applicability'] = {'declarations': {'orientation': 'longitudinal'}}
        with self.assertRaisesRegex(ValueError, 'Crack orientation'):
            run(body)
        body['applicability'] = {'declarations': {'orientation': 'circumferential', 'crack_shape': 'full_circumference', 'crack_surface': 'outside'}}
        checks = {c['id']: c for c in run(body)['applicability']['checks']}
        for key in ('scope_orientation', 'scope_crack_shape', 'scope_crack_surface', 'coefficient_binding'):
            self.assertEqual(checks[key]['status'], 'satisfied', key)
        self.assertEqual(checks['level2_crack_length']['status'], 'not_satisfied')
        self.assertNotIn('outside_coordinate_source', checks)

    def test_refused_combinations(self):
        cases = [({'crack_type': 'through_wall'}, 'not both'),
                 ({'crack_length': 'infinite'}, '360° shape'),
                 ({'lbb': {'modulus': 200000}}, 'not carried into leak-before-break'),   # 0.99.20: the σ5/σ6 moments of this case
                 ({'pressure_sif': 'equation_9b_187'}, '9B.187'),
                 ({'stress_profiles': {'residual': {'mode': 'annex_9d', 'weld': 'longitudinal_seam', 'yield_strength': 300,
                                                    'source': 's', 'applicability_note': 'n'}}}, 'longitudinal flaw')]
        for change, message in cases:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, message):
                run({**EX_9_7, **change})
        with self.assertRaisesRegex(ValueError, '0.8'):
            run({**EX_9_7, 'inputs': dict(SI_INPUTS, depth=8.0, half_length=9.0)})
        with self.assertRaisesRegex(ValueError, 'source'):
            CalculationRequest(**{**EX_9_7, 'circumferential': {**EX_9_7['circumferential'], 'stress_source': ''}})

    def test_published_xi_is_not_used(self):
        r = run({**EX_9_7, 'fad': {**FAD, 'interaction_mode': 'published_example'}})
        self.assertFalse(r['fad']['complete'])

    def test_longitudinal_records_are_unchanged(self):
        # The default (no circumferential block) is omitted from records, so earlier payloads and hashes are unchanged.
        body = {'example_id': 'sample-9-5', 'inputs': {'unit_system': 'US', 'inside_radius': 60, 'thickness': 1, 'depth': 0.2, 'half_length': 1.6,
                'pressure': 275, 'primary_stress': [16500, 0, 0, 0, 0], 'residual_stress': 29520, 'yield_strength': 38000,
                'toughness': 53523.1, 'temperature': 50}}
        r = calculate(CalculationRequest(**body))
        self.assertNotIn('crack_orientation', r)
        self.assertNotIn('circumferential', CalculationRequest(**body).model_dump(exclude={'circumferential'}))

    def test_study_cases(self):
        cases = [{'id': f'a{n}', 'label': f'a = {d} mm', 'calculation': {**EX_9_7, 'inputs': dict(SI_INPUTS, depth=d)}} for n, d in enumerate((3.0, 4.0, 5.0))]
        study = preview_study(StudyRequest(name='Depth', cases=cases))
        self.assertEqual(study['summary']['counts']['calculated'], 3)
        krs = [c['result']['fad']['points'][0]['kr'] for c in study['cases']]
        self.assertEqual(krs, sorted(krs))

    def test_saved_run_reports(self):
        variants = {'9.7': EX_9_7, '9.6': EX_9_6,
                    '360 polynomial inside': {**EX_9_6, 'circumferential': {'shape': '360', 'surface': 'inside', 'loading': 'polynomial',
                                                                             'axial_stress': [60, -5, 2, 0, 0], 'stress_source': 'test'}},
                    'semi pressure inside US': {'example_id': 'sample-9-5', 'fad': FAD, 'inputs': {'unit_system': 'US', 'inside_radius': 60, 'thickness': 1,
                                                'depth': 0.2, 'half_length': 1.6, 'pressure': 275, 'primary_stress': [0]*5, 'residual_stress': 10000,
                                                'yield_strength': 38000, 'toughness': 53523.1, 'temperature': 50},
                                                'circumferential': {'shape': 'semi_elliptical', 'surface': 'inside', 'loading': 'pressure', 'axial_force': 1e5}}}
        figures = {'9.7': '9B.16', '9.6': '9B.14', '360 polynomial inside': '9B.14', 'semi pressure inside US': '9B.16'}
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'t.sqlite')) as client:
            for name, body in variants.items():
                with self.subTest(name=name):
                    saved = client.post('/api/assessments', json={**body, 'name': name})
                    self.assertEqual(saved.status_code, 201, saved.text)
                    record = saved.json()
                    self.assertIsNotNone(derive(record['request'], record['result']), 'worked equations must reproduce the record')
                    report = client.get(f"/api/assessments/{record['id']}/engineering-report").text
                    self.assertIn('worked equations reproduced from the record', report)
                    self.assertIn(f'Figure {figures[name]}', report)
                    self.assertIn('Circumferential', report)
                    evidence = client.get(f"/api/assessments/{record['id']}/report").text
                    self.assertIn('Circumferential crack influence coefficients', evidence)
                    self.assertNotIn('Acceptable', report + evidence)
            reopened = client.get(f"/api/assessments/{record['id']}").json()
            self.assertEqual(reopened['request']['circumferential']['loading'], 'pressure')

    def test_tampered_record_withholds_equations(self):
        record = json.loads(json.dumps(run(EX_9_7)))
        request = CalculationRequest(**EX_9_7).model_dump()
        self.assertIsNotNone(derive(request, record))
        record['points'][0]['kp'] *= 1.001
        self.assertIsNone(derive(request, record))


if __name__ == '__main__':
    unittest.main()
