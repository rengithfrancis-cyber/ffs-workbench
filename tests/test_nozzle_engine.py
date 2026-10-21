"""Nozzle corner cracks in saved assessments, studies and reports (engine 0.28.0)."""
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.engineering_report import derive
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest, NozzleRequest
from backend.ffs.nozzle import nozzle
from backend.studies import StudyRequest, preview_study

US = dict(unit_system='US', inside_radius=30, thickness=1, depth=0.2, half_length=0.4, pressure=0, primary_stress=[0]*5,
          residual_stress=5000, yield_strength=40000, toughness=80000, temperature=70)
SF, KF = 0.006894757293168361, 0.006894757293168361*0.0254**0.5
FAD = {'interaction_mode': 'table_9_3'}
BRANCHES = {
    'KNCC1 cylinder': {'nozzle_thickness': 0.8, 'nozzle_diameter': 12, 'nominal_stress': 15000, 'scf': 2.5, 'crack_face_pressure': 100, 'stress_source': 'test'},
    'KNCC1 sphere Pm': {'shell': 'sphere', 'nozzle_thickness': 0.8, 'nozzle_diameter': 12, 'nominal_stress': 15000, 'scf': 3.0,
                        'reference_membrane_stress': 12000, 'stress_source': 'test'},
    'KNCC2 plate': {'shell': 'plate', 'loading': 'cubic', 'nozzle_thickness': 0.8, 'nozzle_diameter': 12, 'stress': [30000, -20000, 5000, -1000],
                    'crack_face_pressure': 200, 'stress_source': 'test'},
}


def body(option, inputs=US, **change):
    return json.loads(json.dumps({'example_id': 'sample-9-5', 'inputs': inputs, 'fad': FAD, 'nozzle': option, **change}))


def run(option, **change):
    return calculate(CalculationRequest(**body(option, **change)))


class NozzleEngineTest(unittest.TestCase):
    def test_engine_reproduces_the_calculator(self):
        for name, option in BRANCHES.items():
            with self.subTest(name=name):
                r = run(option)
                kw = {k: v for k, v in option.items() if k != 'stress_source'}
                cubic = option.get('loading') == 'cubic'
                tool = nozzle(NozzleRequest(unit_system='US', thickness=1, depth=0.2, yield_strength=40000, toughness=80000,
                                            **({'residual_profile': [5000, 0, 0, 0]} if cubic else {'residual_stress': 5000}), **kw))
                self.assertAlmostEqual(r['lr'], tool['lr'], places=12)
                self.assertEqual([round(p['kr'], 10) for p in r['fad']['points']], [round(p['fad']['kr'], 10) for p in tool['points']])
                self.assertEqual([p['position'] for p in r['fad']['points']], ['base'] if cubic else ['base', 'edge'])
                self.assertEqual(r['component_geometry'], 'nozzle')
                self.assertEqual(r['method'], 'KNCC2' if cubic else 'KNCC1')

    def test_us_and_si_agree(self):
        si_inputs = dict(US, unit_system='SI', inside_radius=762, thickness=25.4, depth=5.08, half_length=10.16, residual_stress=5000*SF,
                         yield_strength=40000*SF, toughness=80000*KF, temperature=21)
        for name, option in BRANCHES.items():
            with self.subTest(name=name):
                si_option = {k: ([x*SF/25.4**n for n, x in enumerate(v)] if k == 'stress' else
                                 v*SF if k in ('nominal_stress', 'crack_face_pressure', 'reference_membrane_stress') else
                                 v*25.4 if k in ('nozzle_thickness', 'nozzle_diameter') else v) for k, v in option.items()}
                us, si = run(option), run(si_option, inputs=si_inputs)
                self.assertAlmostEqual(us['lr'], si['lr'], places=9)
                for a, b in zip(us['fad']['points'], si['fad']['points']):
                    self.assertAlmostEqual(a['kr'], b['kr'], places=8)

    def test_profiles(self):
        knc1, knc2 = BRANCHES['KNCC1 cylinder'], BRANCHES['KNCC2 plate']
        sec = run(knc1, stress_profiles={'residual': {'mode': 'uniform'}, 'secondary': {'mode': 'polynomial', 'coefficients': [3000, 0, 0, 0, 0], 'source': 't'}})
        self.assertGreater(sec['fad']['points'][1]['kr'], run(knc1)['fad']['points'][1]['kr'])
        with self.assertRaisesRegex(ValueError, 'uniform value'):
            run(knc1, stress_profiles={'residual': {'mode': 'polynomial', 'coefficients': [5000, -1000, 0, 0, 0], 'source': 't'}, 'secondary': {'mode': 'none'}})
        with self.assertRaisesRegex(ValueError, 'fourth-order'):
            run(knc2, stress_profiles={'residual': {'mode': 'polynomial', 'coefficients': [5000, 0, 0, 0, 100], 'source': 't'}, 'secondary': {'mode': 'none'}})
        # A cubic residual profile in x/t is re-expressed along the bisector as σi = Pi/t^i (EDR-C57).
        t2 = dict(US, thickness=2.0, depth=0.4)
        prof = [8000, -4000, 500, 100]
        r = run({**knc2, 'nozzle_thickness': 1.6}, inputs=t2, stress_profiles={'residual': {'mode': 'polynomial', 'coefficients': prof + [0], 'source': 't'}, 'secondary': {'mode': 'none'}})
        tool = nozzle(NozzleRequest(unit_system='US', thickness=2, nozzle_thickness=1.6, nozzle_diameter=12, depth=0.4, loading='cubic', stress=knc2['stress'],
                                    crack_face_pressure=200, residual_profile=[v/2**i for i, v in enumerate(prof)], yield_strength=40000, toughness=80000))
        self.assertAlmostEqual(r['nozzle_solution']['points'][0]['k_residual'], tool['points'][0]['k_residual'], places=8)

    def test_applicability(self):
        option = BRANCHES['KNCC1 cylinder']
        with self.assertRaisesRegex(ValueError, 'Crack surface'):
            run(option, applicability={'declarations': {'crack_surface': 'inside'}})
        declared = {'component': 'nozzle', 'crack_surface': 'corner', 'crack_shape': 'quarter_circular'}
        checks = {c['id']: c for c in run(option, applicability={'declarations': declared})['applicability']['checks']}
        for key in ('scope_component', 'scope_crack_shape', 'scope_crack_surface', 'coefficient_binding'):
            self.assertEqual(checks[key]['status'], 'satisfied', key)
        self.assertEqual(checks['level2_discontinuity_distance']['status'], 'not_satisfied')
        self.assertNotIn('level2_crack_length', checks)
        self.assertNotIn('level2_radius_thickness', {c['id'] for c in run(BRANCHES['KNCC2 plate'])['applicability']['checks']})

    def test_refused_combinations(self):
        option = BRANCHES['KNCC1 cylinder']
        rl = {'mechanism': 'fatigue', 'growth': {'preset': 'welded_upper', 'target_cycles': 1e7}, 'data_basis': 'Table 9F.5', 'environment': 'air'}
        for change, message in (({'crack_type': 'through_wall'}, 'quarter-circular'), ({'crack_length': 'infinite'}, 'quarter-circular'),
                                ({'plate': {'shape': 'through_wall', 'membrane_stress': 1, 'stress_source': 's'}}, 'carries 2 component blocks'),
                                ({'lbb': {'modulus': 29e6}}, 'Leak-before-break'), ({'remaining_life': rl}, 'remaining-life'),
                                ({'pressure_sif': 'equation_9b_187'}, '9B.187'),
                                ({'stress_profiles': {'residual': {'mode': 'annex_9d', 'weld': 'longitudinal_seam', 'yield_strength': 40000, 'source': 's',
                                                                   'applicability_note': 'n'}}}, '9D.10')):
            with self.subTest(change=list(change)), self.assertRaisesRegex(ValueError, message):
                run(option, **change)
        with self.assertRaisesRegex(ValueError, '0.5'):
            run(BRANCHES['KNCC2 plate'], inputs=dict(US, depth=0.45, half_length=0.5))
        with self.assertRaises(ValueError):
            CalculationRequest(**body({'nozzle_thickness': 0.8, 'nozzle_diameter': 12, 'nominal_stress': 1}))   # stress source required
        self.assertFalse(run(option, fad={'interaction_mode': 'published_example'})['fad']['complete'])

    def test_studies(self):
        cases = [{'id': f'a{n}', 'label': f'a = {d}', 'calculation': body(BRANCHES['KNCC1 cylinder'], inputs=dict(US, depth=d))} for n, d in enumerate((0.1, 0.2, 0.3))]
        krs = [c['result']['fad']['points'][1]['kr'] for c in preview_study(StudyRequest(name='Radius', cases=cases))['cases']]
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
                    self.assertIn('Figure 9B.27', report)
                    evidence = client.get(f"/api/assessments/{record['id']}/report").text
                    self.assertIn('Nozzle corner crack solution', evidence)
                    self.assertNotIn('Acceptable', report + evidence)

    def test_tampered_record_and_unchanged_records(self):
        record = json.loads(json.dumps(run(BRANCHES['KNCC1 cylinder'])))
        request = CalculationRequest(**body(BRANCHES['KNCC1 cylinder'])).model_dump()
        self.assertIsNotNone(derive(request, record))
        record['nozzle_solution']['points'][0]['kp'] *= 1.001
        self.assertIsNone(derive(request, record))
        plain = calculate(CalculationRequest(example_id='sample-9-5', inputs=dict(US, inside_radius=60, depth=0.2, half_length=1.6, pressure=275)))
        self.assertNotIn('nozzle_solution', plain)
        self.assertNotIn('component_geometry', plain)


if __name__ == '__main__':
    unittest.main()
