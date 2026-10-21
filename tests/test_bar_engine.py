"""Round bars and bolts in saved assessments, studies and reports (engine 0.29.0)."""
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.engineering_report import derive
from backend.ffs.bar import bar
from backend.ffs.engine import calculate
from backend.ffs.models import BarRequest, CalculationRequest
from backend.studies import StudyRequest, preview_study

US = dict(unit_system='US', inside_radius=30, thickness=2, depth=0.4, half_length=0.4, pressure=0, primary_stress=[0]*5,
          residual_stress=3000, yield_strength=40000, toughness=80000, temperature=70)
SF, KF, LBF = 0.006894757293168361, 0.006894757293168361*0.0254**0.5, 4.4482216152605
FAD = {'interaction_mode': 'table_9_3'}
BRANCHES = {
    'KBSCS': ({'shape': 'straight', 'membrane_stress': 20000, 'bending_stress': 5000, 'stress_source': 'test'}, US),
    'KBSCC': ({'shape': 'semi_circular', 'membrane_stress': 20000, 'bending_stress': 5000, 'stress_source': 'test'}, US),
    'KBSCL': ({'shape': '360', 'membrane_stress': 20000, 'bending_stress': 5000, 'stress_source': 'test'}, US),
    'KBSC': ({'shape': 'bolt', 'loading': 'force_moment', 'axial_force': 50000, 'bending_moment': 8000, 'stress_source': 'test'}, dict(US, depth=0.3)),
}


def body(option, inputs=US, **change):
    return json.loads(json.dumps({'example_id': 'sample-9-5', 'inputs': inputs, 'fad': FAD, 'bar': option, **change}))


def run(option, inputs=US, **change):
    return calculate(CalculationRequest(**body(option, inputs, **change)))


class BarEngineTest(unittest.TestCase):
    def test_engine_reproduces_the_calculator(self):
        for name, (option, inputs) in BRANCHES.items():
            with self.subTest(name=name):
                r = run(option, inputs)
                kw = {k: v for k, v in option.items() if k != 'stress_source'}
                tool = bar(BarRequest(unit_system='US', radius=inputs['thickness']/2, depth=inputs['depth'], residual_stress=3000,
                                      yield_strength=40000, toughness=80000, **kw))
                self.assertAlmostEqual(r['lr'], tool['lr'], places=12)
                self.assertAlmostEqual(r['fad']['points'][0]['kr'], tool['points'][0]['fad']['kr'], places=10)
                self.assertEqual([p['position'] for p in r['fad']['points']], ['base'])
                self.assertEqual((r['method'], r['component_geometry']), (name, 'bar'))

    def test_us_and_si_agree(self):
        for name, (option, inputs) in BRANCHES.items():
            with self.subTest(name=name):
                si_inputs = dict(inputs, unit_system='SI', inside_radius=762, thickness=inputs['thickness']*25.4, depth=inputs['depth']*25.4, half_length=inputs['half_length']*25.4,
                                 residual_stress=3000*SF, yield_strength=40000*SF, toughness=80000*KF, temperature=21)
                si_option = {k: (v*SF if k in ('membrane_stress', 'bending_stress') else v*LBF if k == 'axial_force' else v*LBF*25.4 if k == 'bending_moment' else v)
                             for k, v in option.items()}
                us, si = run(option, inputs), run(si_option, si_inputs)
                self.assertAlmostEqual(us['lr'], si['lr'], places=9)
                self.assertAlmostEqual(us['fad']['points'][0]['kr'], si['fad']['points'][0]['kr'], places=8)

    def test_profiles_and_applicability(self):
        option = BRANCHES['KBSCS'][0]
        sec = run(option, stress_profiles={'residual': {'mode': 'uniform'}, 'secondary': {'mode': 'polynomial', 'coefficients': [2000, 0, 0, 0, 0], 'source': 't'}})
        self.assertGreater(sec['fad']['points'][0]['kr'], run(option)['fad']['points'][0]['kr'])
        with self.assertRaisesRegex(ValueError, 'uniform value'):
            run(option, stress_profiles={'residual': {'mode': 'polynomial', 'coefficients': [3000, -500, 0, 0, 0], 'source': 't'}, 'secondary': {'mode': 'none'}})
        with self.assertRaisesRegex(ValueError, 'Component geometry'):
            run(option, applicability={'declarations': {'component': 'cylinder'}})
        checks = {c['id']: c for c in run(option, applicability={'declarations': {'component': 'bar', 'crack_surface': 'outside', 'crack_shape': 'straight_front'}})['applicability']['checks']}
        for key in ('scope_component', 'scope_crack_shape', 'scope_crack_surface', 'coefficient_binding'):
            self.assertEqual(checks[key]['status'], 'satisfied', key)
        self.assertEqual(checks['level2_bar_scope']['status'], 'requires_review')
        bolt = {c['id']: c for c in run(*BRANCHES['KBSC'], applicability={'declarations': {'component': 'bolt', 'crack_surface': 'outside'}})['applicability']['checks']}
        self.assertEqual(bolt['scope_component']['status'], 'satisfied')
        self.assertNotIn('scope_crack_shape', bolt)

    def test_refused_combinations(self):
        option = BRANCHES['KBSCS'][0]
        rl = {'mechanism': 'fatigue', 'growth': {'preset': 'welded_upper', 'target_cycles': 1e7}, 'data_basis': 'Table 9F.5', 'environment': 'air'}
        for change, message in (({'crack_type': 'through_wall'}, 'bar options'), ({'crack_length': 'infinite'}, 'bar options'),
                                ({'nozzle': {'nozzle_thickness': 0.8, 'nozzle_diameter': 12, 'nominal_stress': 1, 'stress_source': 's'}}, 'carries 2 component blocks'),
                                ({'lbb': {'modulus': 29e6}}, 'Leak-before-break'), ({'remaining_life': rl}, 'remaining-life'),
                                ({'pressure_sif': 'equation_9b_187'}, '9B.187'),
                                ({'stress_profiles': {'residual': {'mode': 'annex_9d', 'weld': 'longitudinal_seam', 'yield_strength': 40000, 'source': 's',
                                                                   'applicability_note': 'n'}}}, 'welded joints')):
            with self.subTest(change=list(change)), self.assertRaisesRegex(ValueError, message):
                run(option, **change)
        with self.assertRaisesRegex(ValueError, '0.0625'):
            run(option, dict(US, depth=0.1))
        with self.assertRaises(ValueError):
            CalculationRequest(**body({'shape': 'straight', 'membrane_stress': 1}))    # stress source required
        self.assertFalse(run(option, fad={'interaction_mode': 'published_example'})['fad']['complete'])

    def test_studies(self):
        cases = [{'id': f'a{n}', 'label': f'a = {d}', 'calculation': body(BRANCHES['KBSCS'][0], dict(US, depth=d, half_length=1.0))} for n, d in enumerate((0.3, 0.4, 0.5))]
        krs = [c['result']['fad']['points'][0]['kr'] for c in preview_study(StudyRequest(name='Depth', cases=cases))['cases']]
        self.assertEqual(krs, sorted(krs))

    def test_saved_runs_and_reports(self):
        figures = {'KBSCS': '9B.31', 'KBSCC': '9B.31', 'KBSCL': '9B.30', 'KBSC': '9B.32'}
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'t.sqlite')) as client:
            for name, (option, inputs) in BRANCHES.items():
                with self.subTest(name=name):
                    saved = client.post('/api/assessments', json={**body(option, inputs), 'name': name})
                    self.assertEqual(saved.status_code, 201, saved.text)
                    record = saved.json()
                    self.assertIsNotNone(derive(record['request'], record['result']), 'worked equations must reproduce the record')
                    report = client.get(f"/api/assessments/{record['id']}/engineering-report").text
                    self.assertIn('worked equations reproduced from the record', report)
                    self.assertIn('Figure ' + figures[name], report)
                    evidence = client.get(f"/api/assessments/{record['id']}/report").text
                    self.assertIn('Round bar or bolt crack solution', evidence)
                    self.assertNotIn('Acceptable', report + evidence)

    def test_tampered_record_and_unchanged_records(self):
        record = json.loads(json.dumps(run(BRANCHES['KBSCS'][0])))
        request = CalculationRequest(**body(BRANCHES['KBSCS'][0])).model_dump()
        self.assertIsNotNone(derive(request, record))
        record['bar_solution']['points'][0]['kp'] *= 1.001
        self.assertIsNone(derive(request, record))
        plain = calculate(CalculationRequest(example_id='sample-9-5', inputs=dict(US, inside_radius=60, thickness=1, depth=0.2, half_length=1.6, pressure=275)))
        self.assertNotIn('bar_solution', plain)
        self.assertNotIn('component_geometry', plain)


if __name__ == '__main__':
    unittest.main()
