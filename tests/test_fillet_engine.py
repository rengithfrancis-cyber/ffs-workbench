"""Fillet-weld tee-joint cracks in saved assessments, studies and reports (engine 0.31.0)."""
import json
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.engineering_report import derive
from backend.ffs.engine import calculate
from backend.ffs.fillet import fillet
from backend.ffs.models import CalculationRequest, FilletRequest
from backend.studies import StudyRequest, preview_study

US = dict(unit_system='US', inside_radius=60, thickness=1, depth=0.05, half_length=0.3, pressure=0, primary_stress=[0]*5,
          residual_stress=5000, yield_strength=40000, toughness=80000, temperature=70)
SF, KF = 0.006894757293168361, 0.006894757293168361*0.0254**0.5
FAD = {'interaction_mode': 'table_9_3'}
BRANCHES = {
    'shallow pin': ({'weld_toe_radius': 0.03, 'weld_angle_degrees': 45, 'attachment_length': 1.0, 'membrane_stress': 15000,
                     'bending_stress': 5000, 'stress_source': 'test'}, US),
    'deep restrained W': ({'weld_toe_radius': 0.05, 'weld_angle_degrees': 60, 'attachment_length': 2.0, 'half_width': 4.0,
                           'restraint': 'bending_restraint', 'membrane_stress': 15000, 'bending_stress': 5000,
                           'crack_face_pressure': 100, 'stress_source': 'test'}, dict(US, depth=0.3, half_length=0.6)),
}


def body(option, inputs=US, **change):
    return json.loads(json.dumps({'example_id': 'sample-9-5', 'inputs': inputs, 'fad': FAD, 'fillet': option, **change}))


def run(option, inputs=US, **change):
    return calculate(CalculationRequest(**body(option, inputs, **change)))


class FilletEngineTest(unittest.TestCase):
    def test_engine_reproduces_the_calculator(self):
        for name, (option, inputs) in BRANCHES.items():
            with self.subTest(name=name):
                r = run(option, inputs)
                kw = {k: v for k, v in option.items() if k != 'stress_source'}
                tool = fillet(FilletRequest(unit_system='US', thickness=1, depth=inputs['depth'], half_length=inputs['half_length'],
                                            residual_stress=5000, yield_strength=40000, toughness=80000, **kw))
                self.assertAlmostEqual(r['lr'], tool['lr'], places=12)
                self.assertEqual([round(p['kr'], 10) for p in r['fad']['points']], [round(p['fad']['kr'], 10) for p in tool['points']])
                self.assertEqual([p['position'] for p in r['fad']['points']], ['base', 'edge'])
                self.assertEqual((r['method'], r['component_geometry']), ('KFWSCE1', 'fillet'))

    def test_us_and_si_agree(self):
        for name, (option, inputs) in BRANCHES.items():
            with self.subTest(name=name):
                si_inputs = dict(inputs, unit_system='SI', inside_radius=60*25.4, thickness=25.4, depth=inputs['depth']*25.4,
                                 half_length=inputs['half_length']*25.4, residual_stress=5000*SF, yield_strength=40000*SF,
                                 toughness=80000*KF, temperature=21)
                si_option = {k: (v*SF if k in ('membrane_stress', 'bending_stress', 'crack_face_pressure')
                                 else v*25.4 if k in ('weld_toe_radius', 'attachment_length', 'half_width') else v) for k, v in option.items()}
                us, si = run(option, inputs), run(si_option, si_inputs)
                self.assertAlmostEqual(us['lr'], si['lr'], places=9)
                for a, b in zip(us['fad']['points'], si['fad']['points']):
                    self.assertAlmostEqual(a['kr'], b['kr'], places=8)

    def test_profiles_and_applicability(self):
        option = BRANCHES['shallow pin'][0]
        sec = run(option, stress_profiles={'residual': {'mode': 'uniform'}, 'secondary': {'mode': 'polynomial', 'coefficients': [2000, 0, 0, 0, 0], 'source': 't'}})
        self.assertGreater(sec['fad']['points'][0]['kr'], run(option)['fad']['points'][0]['kr'])
        # A through-thickness profile acts through its equivalent membrane and bending (Eqs. 9B.4/9B.5; EDR-C87).
        poly = run(option, stress_profiles={'residual': {'mode': 'polynomial', 'coefficients': [3000, -500, 0, 0, 0], 'source': 't'}, 'secondary': {'mode': 'none'}})
        sol = poly['fillet_solution']
        self.assertAlmostEqual(sol['residual'], 3000 - 250, places=9); self.assertAlmostEqual(sol['residual_bending'], 250, places=9)
        pt = sol['points'][0]
        self.assertAlmostEqual(pt['k_residual'], (pt['mkm']['mk']*pt['mm']*2750 + pt['mkb']['mk']*pt['mb']*250)*math.sqrt(math.pi*0.05/sol['q']), places=6)
        neg = run(option, stress_profiles={'residual': {'mode': 'uniform'}, 'secondary': {'mode': 'polynomial', 'coefficients': [-2000, 0, 0, 0, 0], 'source': 't'}})
        self.assertTrue(all(p['phi'] is not None for p in neg['fad']['points']))     # 0.99.23 (EDR-H62): STEPs 8/9 instead of a refusal
        with self.assertRaisesRegex(ValueError, 'Component geometry'):
            run(option, applicability={'declarations': {'component': 'plate'}})
        checks = {c['id']: c for c in run(option, applicability={'declarations': {'component': 'fillet_tee', 'crack_shape': 'semi_elliptical'}})['applicability']['checks']}
        for key in ('scope_component', 'scope_crack_shape', 'coefficient_binding'):
            self.assertEqual(checks[key]['status'], 'satisfied', key)
        self.assertEqual(checks['level2_discontinuity_distance']['status'], 'not_satisfied')
        self.assertEqual(checks['level2_wall_thickness']['status'], 'satisfied')
        self.assertNotIn('level2_radius_thickness', checks)

    def test_refused_combinations_and_limits(self):
        option = BRANCHES['shallow pin'][0]
        rl = {'mechanism': 'fatigue', 'growth': {'preset': 'welded_upper', 'target_cycles': 1e7}, 'data_basis': 'Table 9F.5', 'environment': 'air'}
        for change, message in (({'crack_type': 'through_wall'}, 'weld toe'), ({'crack_length': 'infinite'}, 'weld toe'),
                                ({'ring': {'ring_area': 4, 'stress_source': 's'}}, 'carries 2 component blocks'),
                                ({'lbb': {'modulus': 29e6}}, 'Leak-before-break'), ({'remaining_life': rl}, 'not implemented'),
                                ({'pressure_sif': 'equation_9b_187'}, '9B.187'),
                                ({'stress_profiles': {'residual': {'mode': 'annex_9d', 'weld': 'longitudinal_seam', 'yield_strength': 40000, 'source': 's',
                                                                   'applicability_note': 'n'}}}, 'tee joint'),
                                ({'stress_profiles': {'residual': {'mode': 'annex_9d', 'weld': 'tee_joint', 'profile_fit': 'crack_face', 'yield_strength': 40000,
                                                                   'source': 's', 'applicability_note': 'n'}}}, 'full-thickness')):
            with self.subTest(change=list(change)), self.assertRaisesRegex(ValueError, message):
                run(option, **change)
        with self.assertRaisesRegex(ValueError, 'rw/t'):
            run({**option, 'weld_toe_radius': 0.005})
        with self.assertRaisesRegex(ValueError, 'α'):
            run({**option, 'weld_angle_degrees': 20})
        with self.assertRaises(ValueError):
            CalculationRequest(**body({'weld_toe_radius': 0.03, 'attachment_length': 1.0, 'membrane_stress': 1}))   # stress source required
        self.assertFalse(run(option, fad={'interaction_mode': 'published_example'})['fad']['complete'])

    def test_studies(self):
        cases = [{'id': f'a{n}', 'label': f'a = {d}', 'calculation': body(BRANCHES['shallow pin'][0], dict(US, depth=d))} for n, d in enumerate((0.04, 0.05, 0.06))]
        krs = [c['result']['fad']['points'][0]['kr'] for c in preview_study(StudyRequest(name='Depth', cases=cases))['cases']]
        self.assertEqual(krs, sorted(krs))

    def test_saved_runs_and_reports(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'t.sqlite')) as client:
            for name, (option, inputs) in BRANCHES.items():
                with self.subTest(name=name):
                    saved = client.post('/api/assessments', json={**body(option, inputs), 'name': name})
                    self.assertEqual(saved.status_code, 201, saved.text)
                    record = saved.json()
                    self.assertIsNotNone(derive(record['request'], record['result']), 'worked equations must reproduce the record')
                    report = client.get(f"/api/assessments/{record['id']}/engineering-report").text
                    self.assertIn('worked equations reproduced from the record', report)
                    self.assertIn('Figure 9B.33', report)
                    evidence = client.get(f"/api/assessments/{record['id']}/report").text
                    self.assertIn('Fillet-weld tee-joint crack solution', evidence)
                    self.assertNotIn('Acceptable', report + evidence)

    def test_tampered_record_and_unchanged_records(self):
        record = json.loads(json.dumps(run(*BRANCHES['shallow pin'])))
        request = CalculationRequest(**body(*BRANCHES['shallow pin'])).model_dump()
        self.assertIsNotNone(derive(request, record))
        record['fillet_solution']['points'][0]['kp'] *= 1.001
        self.assertIsNone(derive(request, record))
        plain = calculate(CalculationRequest(example_id='sample-9-5', inputs=dict(US, inside_radius=60, depth=0.2, half_length=1.6, pressure=275)))
        self.assertNotIn('fillet_solution', plain)
        self.assertNotIn('component_geometry', plain)


if __name__ == '__main__':
    unittest.main()
