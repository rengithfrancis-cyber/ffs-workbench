"""Sphere cracks in saved assessments, studies, remaining life and reports (engine 0.25.0)."""
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.engineering_report import derive
from backend.ffs.applicability import evaluate_applicability
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest, SphereRequest
from backend.ffs.sphere import sphere
from backend.studies import StudyRequest, preview_study

US = dict(unit_system='US', inside_radius=100, thickness=2, depth=0.5, half_length=2, pressure=300, primary_stress=[0]*5,
          residual_stress=10000, yield_strength=40000, toughness=100000, temperature=70)
SF, KF = 0.006894757293168361, 0.006894757293168361*0.0254**0.5
SI = dict(unit_system='SI', inside_radius=2540.0, thickness=50.8, depth=12.7, half_length=50.8, pressure=300*SF, primary_stress=[0]*5,
          residual_stress=10000*SF, yield_strength=40000*SF, toughness=100000*KF, temperature=21)
FAD = {'interaction_mode': 'table_9_3'}
BRANCHES = {
    'semi pressure inside': {'shape': 'semi_elliptical', 'surface': 'inside'},
    'semi polynomial outside': {'shape': 'semi_elliptical', 'surface': 'outside', 'loading': 'polynomial', 'stress': [7500, -200, 50, 0, 0], 'stress_source': 'FEA'},
    '360 pressure outside': {'shape': '360', 'surface': 'outside'},
    '360 polynomial inside': {'shape': '360', 'loading': 'polynomial', 'stress': [7500, -100, 0, 0, 0], 'stress_source': 'FEA'},
    'through-wall pressure': {'shape': 'through_wall'},
    'through-wall membrane': {'shape': 'through_wall', 'loading': 'membrane_bending', 'membrane_stress': 7000, 'bending_stress': 500, 'stress_source': 'FEA'},
}


def body(option, inputs=US, **change):
    tw = option['shape'] == 'through_wall'
    data = {'example_id': 'sample-9-5', 'inputs': dict(inputs, half_length=3 if tw and inputs is US else inputs['half_length']), 'fad': FAD, 'sphere': option}
    return json.loads(json.dumps({**data, **change}))


def run(option, **change):
    return calculate(CalculationRequest(**body(option, **change)))


class SphereEngineTest(unittest.TestCase):
    def test_engine_reproduces_the_calculator(self):
        for name, option in BRANCHES.items():
            with self.subTest(name=name):
                r = run(option)
                tw = option['shape'] == 'through_wall'
                stress_form = option.get('loading', 'pressure') != 'pressure'
                tool = sphere(SphereRequest(unit_system='US', shape=option['shape'], surface=option.get('surface', 'inside'), loading=option.get('loading', 'pressure'),
                                            inside_radius=100, thickness=2, depth=None if tw else 0.5, half_length=None if option['shape'] == '360' else (3 if tw else 2),
                                            pressure=0 if stress_form else 300, stress=option.get('stress'), membrane_stress=option.get('membrane_stress', 0),
                                            bending_stress=option.get('bending_stress', 0), crack_face_pressure=300 if stress_form and (tw or option.get('surface', 'inside') == 'inside') else 0,
                                            residual_profile=[10000, 0, 0, 0, 0], yield_strength=40000, toughness=100000, tip_constraint='plane_stress'))
                self.assertAlmostEqual(r['lr'], tool['lr'], places=12)
                self.assertEqual([round(p['kr'], 10) for p in r['fad']['points']], [round(p['fad']['kr'], 10) for p in tool['points']])
                self.assertEqual(r['component_geometry'], 'sphere')
                self.assertEqual(r['disposition'], 'not_evaluated')

    def test_us_and_si_agree(self):
        for name, option in BRANCHES.items():
            if option.get('loading', 'pressure') != 'pressure':
                continue
            with self.subTest(name=name):
                us, si = run(option), run(option, inputs=dict(SI, half_length=76.2 if option['shape'] == 'through_wall' else 50.8))
                self.assertAlmostEqual(us['lr'], si['lr'], places=9)
                for a, b in zip(us['fad']['points'], si['fad']['points']):
                    self.assertAlmostEqual(a['kr'], b['kr'], places=8)

    def test_applicability(self):
        option = BRANCHES['360 pressure outside']
        with self.assertRaisesRegex(ValueError, 'Component geometry'):
            run(option, applicability={'declarations': {'component': 'cylinder'}})
        decl = {'component': 'sphere', 'crack_surface': 'outside', 'crack_shape': 'full_circumference', 'orientation': 'circumferential'}
        checks = {c['id']: c for c in run(option, applicability={'declarations': decl})['applicability']['checks']}
        for key in ('scope_component', 'scope_crack_surface', 'scope_crack_shape', 'scope_orientation', 'coefficient_binding'):
            self.assertEqual(checks[key]['status'], 'satisfied', key)
        self.assertEqual(checks['level2_crack_length']['status'], 'not_satisfied')
        tw = {c['id']: c for c in run(BRANCHES['through-wall pressure'])['applicability']['checks']}
        self.assertNotIn('scope_orientation', tw)
        self.assertEqual(tw['coefficient_binding']['status'], 'satisfied')
        screen = evaluate_applicability(CalculationRequest(**body(BRANCHES['through-wall pressure'], inputs=dict(US, half_length=50))))
        self.assertIn('project limit', next(c for c in screen['checks'] if c['id'] == 'coefficient_binding')['reason'])

    def test_refused_combinations(self):
        option = BRANCHES['semi pressure inside']
        cases = [({'crack_type': 'through_wall'}, 'sphere options'),
                 ({'crack_length': 'infinite'}, '360° shape'),
                 ({'circumferential': {'shape': '360'}}, 'carries 2 component blocks'),
                 ({'lbb': {'modulus': 29e6}}, 'Leak-before-break'),
                 ({'coefficients': {'mode': 'manual', 'method': 'KCSCLE1', 'surface': 'inside', 'a0': [1]*7, 'a1': None,
                                    'geometry': {'t_over_ri': 0.02, 'a_over_c': 0.25, 'a_over_t': 0.25}, 'source': 's', 'entered_by': 'e'}}, 'Manual A0/A1'),
                 ({'pressure_sif': 'equation_9b_187'}, '9B.187'),
                 ({'stress_profiles': {'residual': {'mode': 'annex_9d', 'weld': 'longitudinal_seam', 'yield_strength': 40000, 'source': 's', 'applicability_note': 'n'}}}, '9D.7')]
        for change, message in cases:
            with self.subTest(change=list(change)), self.assertRaisesRegex(ValueError, message):
                run(option, **change)
        with self.assertRaisesRegex(ValueError, 'source'):
            CalculationRequest(**body({'shape': '360', 'loading': 'polynomial', 'stress': [1, 0, 0, 0, 0]}))
        self.assertFalse(run(option, fad={'interaction_mode': 'published_example'})['fad']['complete'])

    def test_remaining_life_and_studies(self):
        rl = {'mechanism': 'fatigue', 'growth': {'preset': 'welded_upper', 'target_cycles': 1e7}, 'data_basis': 'Table 9F.5', 'environment': 'air'}
        grown = run(BRANCHES['semi pressure inside'], remaining_life=rl)['remaining_life']
        self.assertGreater(grown['final']['a'], 0.5)
        ring = run(BRANCHES['360 pressure outside'], remaining_life=rl)['remaining_life']
        self.assertEqual(ring['final']['c'], 2)                       # 360°: depth only
        with self.assertRaisesRegex(ValueError, 'through-wall'):
            run(BRANCHES['through-wall pressure'], remaining_life=rl)
        cases = [{'id': f'a{n}', 'label': f'a = {d}', 'calculation': body(BRANCHES['semi pressure inside'], inputs=dict(US, depth=d))} for n, d in enumerate((0.3, 0.5, 0.7))]
        study = preview_study(StudyRequest(name='Depth', cases=cases))
        krs = [c['result']['fad']['points'][0]['kr'] for c in study['cases']]
        self.assertEqual(krs, sorted(krs))

    def test_saved_runs_and_reports(self):
        figures = {'semi': '9B.23', '360': '9B.22', 'through': '9B.21'}
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'t.sqlite')) as client:
            for name, option in BRANCHES.items():
                with self.subTest(name=name):
                    saved = client.post('/api/assessments', json={**body(option), 'name': name})
                    self.assertEqual(saved.status_code, 201, saved.text)
                    record = saved.json()
                    self.assertIsNotNone(derive(record['request'], record['result']), 'worked equations must reproduce the record')
                    report = client.get(f"/api/assessments/{record['id']}/engineering-report").text
                    self.assertIn('worked equations reproduced from the record', report)
                    self.assertIn('Figure ' + figures[name.split(' ')[0].replace('through-wall', 'through')], report)
                    evidence = client.get(f"/api/assessments/{record['id']}/report").text
                    self.assertIn('Sphere crack influence coefficients', evidence)
                    self.assertNotIn('Acceptable', report + evidence)
            reopened = client.get(f"/api/assessments/{record['id']}").json()
            self.assertEqual(reopened['request']['sphere']['loading'], 'membrane_bending')

    def test_tampered_record_and_unchanged_records(self):
        record = json.loads(json.dumps(run(BRANCHES['semi pressure inside'])))
        request = CalculationRequest(**body(BRANCHES['semi pressure inside'])).model_dump()
        self.assertIsNotNone(derive(request, record))
        record['points'][1]['kp'] *= 1.001
        self.assertIsNone(derive(request, record))
        plain = calculate(CalculationRequest(example_id='sample-9-5', inputs=dict(US, depth=0.2, half_length=1.6, inside_radius=60, thickness=1)))
        self.assertNotIn('component_geometry', plain)


if __name__ == '__main__':
    unittest.main()
