"""Embedded cracks in saved assessments, studies and reports (engine 0.27.0)."""
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.engineering_report import derive
from backend.ffs.engine import calculate
from backend.ffs.embedded import embedded
from backend.ffs.models import CalculationRequest, EmbeddedRequest
from backend.studies import StudyRequest, preview_study

US = dict(unit_system='US', inside_radius=20, thickness=1, depth=0.1, half_length=0.4, pressure=0, primary_stress=[0]*5,
          residual_stress=5000, yield_strength=40000, toughness=80000, temperature=70)
SF, KF = 0.006894757293168361, 0.006894757293168361*0.0254**0.5
FAD = {'interaction_mode': 'table_9_3'}
BRANCHES = {
    'plate KPECE1': {'component': 'plate', 'd1': 0.35, 'membrane_stress': 10000, 'bending_stress': 2000, 'half_width': 4, 'stress_source': 'test'},
    'plate KPECE1 reversed': {'component': 'plate', 'd1': 0.65, 'membrane_stress': 10000, 'bending_stress': -2000, 'crack_face_pressure': 200, 'stress_source': 'test'},
    'plate KPECE2 reversed': {'component': 'plate', 'd1': 0.65, 'loading': 'polynomial', 'stress': [8000, 4000, 0, 0, 0], 'stress_source': 'test'},
    'plate KPECL': {'component': 'plate', 'shape': 'infinite', 'loading': 'polynomial', 'd1': 0.3, 'stress': [10000, -2000, 0, 0, 0], 'stress_source': 'test'},
    'cylinder KCECCL': {'component': 'cylinder', 'orientation': 'circumferential', 'shape': 'infinite', 'loading': 'polynomial', 'd1': 0.4,
                        'stress': [10000, 0, 0, 0, 0], 'stress_source': 'test'},
    'cylinder KCECLE': {'component': 'cylinder', 'loading': 'polynomial', 'd1': 0.5, 'stress': [10000, 0, 0, 0, 0], 'stress_source': 'test'},
    'sphere KSECCE': {'component': 'sphere', 'd1': 0.4, 'loading': 'polynomial', 'stress': [10000, 500, 0, 0, 0], 'stress_source': 'test'},
}


def body(option, inputs=US, **change):
    return json.loads(json.dumps({'example_id': 'sample-9-5', 'inputs': inputs, 'fad': FAD, 'embedded': option, **change}))


def run(option, **change):
    return calculate(CalculationRequest(**body(option, **change)))


class EmbeddedEngineTest(unittest.TestCase):
    def test_engine_reproduces_the_calculator(self):
        for name, option in BRANCHES.items():
            with self.subTest(name=name):
                r = run(option)
                kw = {k: v for k, v in option.items() if k != 'stress_source'}
                ell = option.get('shape', 'elliptical') == 'elliptical'
                tool = embedded(EmbeddedRequest(unit_system='US', thickness=1, depth=0.1, half_length=0.4 if ell else None,
                                                inside_radius=None if option['component'] == 'plate' else 20, residual_profile=[5000, 0, 0, 0, 0],
                                                yield_strength=40000, toughness=80000, **kw))
                self.assertAlmostEqual(r['lr'], tool['lr'], places=12)
                krs = {p['position']: p['fad']['kr'] for p in tool['points']}
                base = r['embedded_solution']['base_tip']
                self.assertEqual(base, max(('A', 'B'), key=lambda k: krs[k]))
                self.assertEqual([round(p['kr'], 10) for p in r['fad']['points']], [round(krs[k], 10) for k in [base] + (['C'] if ell else [])])
                self.assertEqual(r['component_geometry'], 'embedded')
                self.assertEqual(r['method'], tool['solution'].split(' / ')[0])

    def test_us_and_si_agree(self):
        si_inputs = dict(US, unit_system='SI', inside_radius=508, thickness=25.4, depth=2.54, half_length=10.16, residual_stress=5000*SF,
                         yield_strength=40000*SF, toughness=80000*KF, temperature=21)
        for name, option in BRANCHES.items():
            with self.subTest(name=name):
                si_option = {k: ([x*SF for x in v] if k == 'stress' else v*SF if k in ('membrane_stress', 'bending_stress', 'crack_face_pressure')
                                 else v*25.4 if k in ('half_width', 'd1') else v) for k, v in option.items()}
                us, si = run(option), run(si_option, inputs=si_inputs)
                self.assertAlmostEqual(us['lr'], si['lr'], places=9)
                for a, b in zip(us['fad']['points'], si['fad']['points']):
                    self.assertAlmostEqual(a['kr'], b['kr'], places=8)

    def test_secondary_profile_and_applicability(self):
        option = BRANCHES['plate KPECE1']
        plain = run(option)
        secondary = run(option, stress_profiles={'residual': {'mode': 'uniform'}, 'secondary': {'mode': 'polynomial', 'coefficients': [3000, 1000, 0, 0, 0], 'source': 't'}})
        self.assertTrue(all(p['k_secondary'] > 0 for p in secondary['embedded_solution']['points']))
        self.assertGreater(secondary['fad']['points'][0]['kr'], plain['fad']['points'][0]['kr'])
        with self.assertRaisesRegex(ValueError, 'Crack surface'):
            run(option, applicability={'declarations': {'crack_surface': 'inside'}})
        declared = {'component': 'plate', 'crack_surface': 'embedded', 'crack_shape': 'elliptical'}
        checks = {c['id']: c for c in run(option, applicability={'declarations': declared})['applicability']['checks']}
        for key in ('scope_component', 'scope_crack_shape', 'scope_crack_surface', 'coefficient_binding'):
            self.assertEqual(checks[key]['status'], 'satisfied', key)
        cyl = {c['id']: c for c in run(BRANCHES['cylinder KCECCL'], applicability={'declarations': {
            'component': 'cylinder', 'crack_surface': 'embedded', 'crack_shape': 'infinite_length', 'orientation': 'circumferential'}})['applicability']['checks']}
        self.assertEqual(cyl['scope_orientation']['status'], 'satisfied')

    def test_refused_combinations(self):
        option = BRANCHES['plate KPECE1']
        rl = {'mechanism': 'fatigue', 'growth': {'preset': 'welded_upper', 'target_cycles': 1e7}, 'data_basis': 'Table 9F.5', 'environment': 'air'}
        for change, message in (({'crack_type': 'through_wall'}, 'embedded options'), ({'crack_length': 'infinite'}, 'embedded options'),
                                ({'plate': {'shape': 'through_wall', 'membrane_stress': 1, 'stress_source': 's'}}, 'carries 2 component blocks'),
                                ({'lbb': {'modulus': 29e6}}, 'Leak-before-break'), ({'remaining_life': rl}, 'remaining-life'),
                                ({'pressure_sif': 'equation_9b_187'}, '9B.187'),
                                ({'stress_profiles': {'residual': {'mode': 'annex_9d', 'weld': 'repair', 'repair_depth': 0.2, 'yield_strength': 40000, 'source': 's',
                                                                   'applicability_note': 'n'}}}, 'whole thickness')):
            with self.subTest(change=list(change)), self.assertRaisesRegex(ValueError, message):
                run(option, **change)
        with self.assertRaisesRegex(ValueError, 'Ri/t'):
            run(BRANCHES['cylinder KCECLE'], inputs=dict(US, inside_radius=4))
        with self.assertRaises(ValueError):
            CalculationRequest(**body({'component': 'plate', 'd1': 0.4, 'membrane_stress': 1}))    # stress source required
        with self.assertRaises(ValueError):
            CalculationRequest(**body({**BRANCHES['cylinder KCECCL'], 'half_width': 3}))          # W is a plate input
        self.assertFalse(run(option, fad={'interaction_mode': 'published_example'})['fad']['complete'])

    def test_studies(self):
        cases = [{'id': f'a{n}', 'label': f'a = {d}', 'calculation': body(BRANCHES['plate KPECE1'], inputs=dict(US, depth=d))} for n, d in enumerate((0.08, 0.1, 0.12))]
        krs = [c['result']['fad']['points'][0]['kr'] for c in preview_study(StudyRequest(name='Height', cases=cases))['cases']]
        self.assertEqual(krs, sorted(krs))

    def test_saved_runs_and_reports(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'t.sqlite')) as client:
            for name, option in BRANCHES.items():
                with self.subTest(name=name):
                    saved = client.post('/api/assessments', json={**body(option), 'name': name})
                    self.assertEqual(saved.status_code, 201, saved.text)
                    record = saved.json()
                    self.assertIsNotNone(derive(record['request'], record['result']), 'worked equations must reproduce the record')
                    report = client.get(f"/api/assessments/{record['id']}/engineering-report").text
                    self.assertIn('worked equations reproduced from the record', report)
                    # 0.98.9: cylinders carry Figures 9B.17–9B.20 (9B.5.16.2–9B.5.19.2 note (a)); plates and spheres keep Figure 9B.3.
                    expected = ({'circumferential': 'Figure 9B.18', 'longitudinal': 'Figure 9B.17'}[option.get('orientation', 'longitudinal')] if option.get('shape') == 'infinite'
                                else {'circumferential': 'Figure 9B.20', 'longitudinal': 'Figure 9B.19'}[option.get('orientation', 'longitudinal')]) if option['component'] == 'cylinder' \
                        else ('Figure 9B.24' if option.get('shape') == 'infinite' else 'Figure 9B.25') if option['component'] == 'sphere' \
                        else 'Figure 9B.3(' + ('b' if option.get('shape') == 'infinite' else 'a') + ')'   # 0.98.10: spheres carry Figures 9B.24/9B.25
                    self.assertIn(expected, report)
                    evidence = client.get(f"/api/assessments/{record['id']}/report").text
                    self.assertIn('Embedded crack solution', evidence)
                    self.assertNotIn('Acceptable', report + evidence)

    def test_tampered_record_and_unchanged_records(self):
        record = json.loads(json.dumps(run(BRANCHES['plate KPECE1'])))
        request = CalculationRequest(**body(BRANCHES['plate KPECE1'])).model_dump()
        self.assertIsNotNone(derive(request, record))
        record['embedded_solution']['points'][0]['kp'] *= 1.001
        self.assertIsNone(derive(request, record))
        plain = calculate(CalculationRequest(example_id='sample-9-5', inputs=dict(US, inside_radius=60, depth=0.2, half_length=1.6, pressure=275)))
        self.assertNotIn('component_geometry', plain)
        self.assertNotIn('embedded_solution', plain)


if __name__ == '__main__':
    unittest.main()
