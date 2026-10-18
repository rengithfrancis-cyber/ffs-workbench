"""Plate cracks in saved assessments, studies, remaining life and reports (engine 0.26.0)."""
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.engineering_report import derive
from backend.ffs.applicability import evaluate_applicability
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest, PlateRequest
from backend.ffs.plate import plate
from backend.studies import StudyRequest, preview_study

US = dict(unit_system='US', inside_radius=100, thickness=1, depth=0.3, half_length=1.2, pressure=0, primary_stress=[0]*5,
          residual_stress=10000, yield_strength=40000, toughness=80000, temperature=70)
SF, KF = 0.006894757293168361, 0.006894757293168361*0.0254**0.5
FAD = {'interaction_mode': 'table_9_3'}
BRANCHES = {
    'semi membrane pin': {'shape': 'semi_elliptical', 'membrane_stress': 20000, 'bending_stress': 2000, 'half_width': 8, 'stress_source': 'test'},
    'semi membrane restrained': {'shape': 'semi_elliptical', 'membrane_stress': 20000, 'bending_stress': 2000, 'restraint': 'bending_restraint',
                                 'crack_face_pressure': 300, 'stress_source': 'test'},
    'semi polynomial narrow': {'shape': 'semi_elliptical', 'loading': 'polynomial', 'stress': [20000, -1000, 0, 0, 0], 'half_width': 1.5, 'stress_source': 'test'},
    'infinite polynomial': {'shape': 'infinite', 'loading': 'polynomial', 'stress': [15000, 0, 0, 0, 0], 'stress_source': 'test'},
    'through-wall': {'shape': 'through_wall', 'membrane_stress': 20000, 'bending_stress': 3000, 'half_width': 5, 'stress_source': 'test'},
}
FIGURES = {'semi': '9B.2(a)', 'infinite': '9B.2(b)', 'through-wall': '9B.1'}


def body(option, inputs=US, **change):
    return json.loads(json.dumps({'example_id': 'sample-9-5', 'inputs': inputs, 'fad': FAD, 'plate': option, **change}))


def run(option, **change):
    return calculate(CalculationRequest(**body(option, **change)))


class PlateEngineTest(unittest.TestCase):
    def test_engine_reproduces_the_calculator(self):
        for name, option in BRANCHES.items():
            with self.subTest(name=name):
                r = run(option)
                kw = {k: v for k, v in option.items() if k != 'stress_source'}
                tool = plate(PlateRequest(unit_system='US', thickness=1, depth=None if option['shape'] == 'through_wall' else 0.3,
                                          half_length=None if option['shape'] == 'infinite' else 1.2, residual_profile=[10000, 0, 0, 0, 0],
                                          yield_strength=40000, toughness=80000, **kw))
                self.assertAlmostEqual(r['lr'], tool['lr'], places=12)
                self.assertEqual([round(p['kr'], 10) for p in r['fad']['points']], [round(p['fad']['kr'], 10) for p in tool['points']])
                self.assertEqual(r['component_geometry'], 'plate')

    def test_us_and_si_agree(self):
        si_inputs = dict(US, unit_system='SI', inside_radius=2540, thickness=25.4, depth=7.62, half_length=30.48, residual_stress=10000*SF,
                         yield_strength=40000*SF, toughness=80000*KF, temperature=21)
        for name, option in BRANCHES.items():
            with self.subTest(name=name):
                si_option = {k: ([x*SF for x in v] if k == 'stress' else v*SF if k in ('membrane_stress', 'bending_stress', 'crack_face_pressure')
                                 else v*25.4 if k == 'half_width' else v) for k, v in option.items()}
                us, si = run(option), run(si_option, inputs=si_inputs)
                self.assertAlmostEqual(us['lr'], si['lr'], places=9)
                for a, b in zip(us['fad']['points'], si['fad']['points']):
                    self.assertAlmostEqual(a['kr'], b['kr'], places=8)

    def test_applicability(self):
        with self.assertRaisesRegex(ValueError, 'Component geometry'):
            run(BRANCHES['through-wall'], applicability={'declarations': {'component': 'cylinder'}})
        checks = {c['id']: c for c in run(BRANCHES['through-wall'], applicability={'declarations': {'component': 'plate', 'crack_shape': 'through_wall',
                                                                                                    'crack_surface': 'through_wall'}})['applicability']['checks']}
        for key in ('scope_component', 'scope_crack_shape', 'scope_crack_surface', 'coefficient_binding'):
            self.assertEqual(checks[key]['status'], 'satisfied', key)
        self.assertNotIn('level2_radius_thickness', checks)
        self.assertNotIn('scope_orientation', checks)
        screen = evaluate_applicability(CalculationRequest(**body({**BRANCHES['through-wall'], 'half_width': 1.0})))
        self.assertIn('c/W', next(c for c in screen['checks'] if c['id'] == 'coefficient_binding')['reason'])

    def test_refused_combinations(self):
        option = BRANCHES['semi membrane pin']
        for change, message in (({'crack_type': 'through_wall'}, 'plate options'), ({'crack_length': 'infinite'}, 'plate options'),
                                ({'sphere': {'shape': '360'}}, 'one component'), ({'lbb': {'modulus': 29e6}}, 'Leak-before-break'),
                                ({'pressure_sif': 'equation_9b_187'}, '9B.187'),
                                ({'stress_profiles': {'residual': {'mode': 'annex_9d', 'weld': 'corner_joint', 'corner_direction': 'perpendicular', 'corner_member': 'shell',
                                                                   'corner_joint': 'set_in', 'yield_strength': 40000, 'source': 's', 'applicability_note': 'n'}}}, '9D.10')):
            with self.subTest(change=list(change)), self.assertRaisesRegex(ValueError, message):
                run(option, **change)
        with self.assertRaises(ValueError):
            CalculationRequest(**body({'shape': 'semi_elliptical', 'membrane_stress': 1}))   # stress source required
        self.assertFalse(run(option, fad={'interaction_mode': 'published_example'})['fad']['complete'])

    def test_remaining_life_and_studies(self):
        rl = {'mechanism': 'fatigue', 'growth': {'preset': 'welded_upper', 'target_cycles': 1e7}, 'data_basis': 'Table 9F.5', 'environment': 'air'}
        grown = run(BRANCHES['semi membrane pin'], remaining_life=rl)['remaining_life']
        self.assertGreater(grown['final']['a'], 0.3)
        infinite = run(BRANCHES['infinite polynomial'], remaining_life=rl)['remaining_life']
        self.assertEqual(infinite['final']['c'], 1.2)
        with self.assertRaisesRegex(ValueError, 'through-wall'):
            run(BRANCHES['through-wall'], remaining_life=rl)
        cases = [{'id': f'a{n}', 'label': f'a = {d}', 'calculation': body(BRANCHES['semi membrane pin'], inputs=dict(US, depth=d))} for n, d in enumerate((0.2, 0.3, 0.4))]
        krs = [c['result']['fad']['points'][0]['kr'] for c in preview_study(StudyRequest(name='Depth', cases=cases))['cases']]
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
                    self.assertIn('Figure ' + FIGURES[name.split(' ')[0]], report)
                    evidence = client.get(f"/api/assessments/{record['id']}/report").text
                    self.assertIn('Plate crack solution', evidence)
                    self.assertNotIn('Acceptable', report + evidence)

    def test_tampered_record_and_unchanged_records(self):
        record = json.loads(json.dumps(run(BRANCHES['semi membrane pin'])))
        request = CalculationRequest(**body(BRANCHES['semi membrane pin'])).model_dump()
        self.assertIsNotNone(derive(request, record))
        record['points'][0]['kp'] *= 1.001
        self.assertIsNone(derive(request, record))
        plain = calculate(CalculationRequest(example_id='sample-9-5', inputs=dict(US, inside_radius=60, depth=0.2, half_length=1.6, pressure=275)))
        self.assertNotIn('component_geometry', plain)


if __name__ == '__main__':
    unittest.main()
