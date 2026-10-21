"""Ring-stiffened cylinders in saved assessments, studies and reports (engine 0.30.0)."""
import json
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.engineering_report import derive
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest, RingRequest
from backend.ffs.ring import ring
from backend.studies import StudyRequest, preview_study

US = dict(unit_system='US', inside_radius=50, thickness=1, depth=0.4, half_length=0.4, pressure=100, primary_stress=[0]*5,
          residual_stress=5000, yield_strength=40000, toughness=80000, temperature=70)
SF, KF = 0.006894757293168361, 0.006894757293168361*0.0254**0.5
FAD = {'interaction_mode': 'table_9_3'}
BRANCHES = {
    'KRCSCCL1': {'cracks': 'one', 'ring_area': 4, 'stress_id': 3000, 'stress_od': 1500, 'stress_source': 'test'},
    'KRCSCCL2': {'cracks': 'both', 'ring_area': 8, 'stress_id': 2000, 'stress_od': 3500, 'stress_source': 'test'},
}


def body(option, inputs=US, **change):
    return json.loads(json.dumps({'example_id': 'sample-9-5', 'inputs': inputs, 'fad': FAD, 'ring': option, **change}))


def run(option, inputs=US, **change):
    return calculate(CalculationRequest(**body(option, inputs, **change)))


class RingEngineTest(unittest.TestCase):
    def test_engine_reproduces_the_calculator(self):
        for name, option in BRANCHES.items():
            with self.subTest(name=name):
                r = run(option)
                kw = {k: v for k, v in option.items() if k != 'stress_source'}
                tool = ring(RingRequest(unit_system='US', inside_radius=50, thickness=1, depth=0.4, pressure=100, residual_stress=5000,
                                        yield_strength=40000, toughness=80000, **kw))
                self.assertAlmostEqual(r['lr'], tool['lr'], places=12)
                self.assertAlmostEqual(r['fad']['points'][0]['kr'], tool['points'][0]['fad']['kr'], places=10)
                self.assertEqual([p['position'] for p in r['fad']['points']], ['base'])
                self.assertEqual((r['method'], r['component_geometry']), (name, 'ring'))

    def test_us_and_si_agree(self):
        si_inputs = dict(US, unit_system='SI', inside_radius=50*25.4, thickness=25.4, depth=0.4*25.4, half_length=0.4*25.4, pressure=100*SF,
                         residual_stress=5000*SF, yield_strength=40000*SF, toughness=80000*KF, temperature=21)
        for name, option in BRANCHES.items():
            with self.subTest(name=name):
                si_option = {**option, 'ring_area': option['ring_area']*645.16, 'stress_id': option['stress_id']*SF, 'stress_od': option['stress_od']*SF}
                us, si = run(option), run(si_option, si_inputs)
                self.assertAlmostEqual(us['lr'], si['lr'], places=9)
                self.assertAlmostEqual(us['fad']['points'][0]['kr'], si['fad']['points'][0]['kr'], places=8)

    def test_profiles_and_applicability(self):
        option = BRANCHES['KRCSCCL1']
        sec = run(option, stress_profiles={'residual': {'mode': 'uniform'}, 'secondary': {'mode': 'polynomial', 'coefficients': [2000, 0, 0, 0, 0], 'source': 't'}})
        self.assertGreater(sec['fad']['points'][0]['kr'], run(option)['fad']['points'][0]['kr'])
        # A through-thickness profile enters through G0–G4 of the 360° crack (EDR-C88).
        poly = run(option, stress_profiles={'residual': {'mode': 'polynomial', 'coefficients': [3000, -500, 0, 0, 0], 'source': 't'}, 'secondary': {'mode': 'none'}})
        pt = poly['ring_solution']['points'][0]
        g, at = pt['g_residual'], poly['ring_solution']['a_over_t']
        self.assertAlmostEqual(pt['k_residual'], (g[0]*3000 - g[1]*500*at)*math.sqrt(math.pi*US['depth']), places=6)
        neg = run(option, stress_profiles={'residual': {'mode': 'uniform'}, 'secondary': {'mode': 'polynomial', 'coefficients': [-2000, 0, 0, 0, 0], 'source': 't'}})
        self.assertTrue(all(p['phi'] is not None for p in neg['fad']['points']))     # 0.99.23 (EDR-H62)
        with self.assertRaisesRegex(ValueError, 'Component geometry'):
            run(option, applicability={'declarations': {'component': 'cylinder'}})
        declared = {'component': 'ring_stiffened', 'crack_surface': 'inside', 'orientation': 'circumferential', 'crack_shape': 'full_circumference'}
        checks = {c['id']: c for c in run(option, applicability={'declarations': declared})['applicability']['checks']}
        for key in ('scope_component', 'scope_crack_shape', 'scope_crack_surface', 'scope_orientation', 'coefficient_binding'):
            self.assertEqual(checks[key]['status'], 'satisfied', key)
        self.assertEqual(checks['level2_crack_length']['status'], 'not_satisfied')
        self.assertEqual(checks['level2_discontinuity_distance']['status'], 'not_satisfied')
        self.assertEqual(checks['level2_radius_thickness']['status'], 'satisfied')

    def test_refused_combinations_and_limits(self):
        option = BRANCHES['KRCSCCL1']
        rl = {'mechanism': 'fatigue', 'growth': {'preset': 'welded_upper', 'target_cycles': 1e7}, 'data_basis': 'Table 9F.5', 'environment': 'air'}
        for change, message in (({'crack_type': 'through_wall'}, '360'), ({'crack_length': 'infinite'}, '360'),
                                ({'bar': {'shape': 'straight', 'membrane_stress': 1, 'stress_source': 's'}}, 'carries 2 component blocks'),
                                ({'lbb': {'modulus': 29e6}}, 'Leak-before-break'), ({'remaining_life': rl}, 'remaining-life'),
                                ({'pressure_sif': 'equation_9b_187'}, '9B.187'),
                                ({'stress_profiles': {'residual': {'mode': 'annex_9d', 'weld': 'longitudinal_seam', 'yield_strength': 40000, 'source': 's',
                                                                   'applicability_note': 'n'}}}, 'tee joint')):
            with self.subTest(change=list(change)), self.assertRaisesRegex(ValueError, message):
                run(option, **change)
        with self.assertRaisesRegex(ValueError, '0.2'):
            run(option, dict(US, depth=0.1))
        with self.assertRaisesRegex(ValueError, 'Ar/t'):
            run({**option, 'ring_area': 0.5})
        with self.assertRaises(ValueError):
            CalculationRequest(**body({'cracks': 'one', 'ring_area': 4}))      # stress source required
        self.assertFalse(run(option, fad={'interaction_mode': 'published_example'})['fad']['complete'])
        # Ri/t below 10: the table is entered at 10 and the limitation says so.
        clamped = run(option, dict(US, inside_radius=6))
        self.assertTrue(any('entered at Ri/t = 10' in n for n in clamped['ring_solution']['notes']))

    def test_studies(self):
        cases = [{'id': f'a{n}', 'label': f'a = {d}', 'calculation': body(BRANCHES['KRCSCCL1'], dict(US, depth=d, half_length=1.0))} for n, d in enumerate((0.3, 0.4, 0.5))]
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
                    self.assertIn('Figure 9B.28(a)', report)
                    self.assertIn('Table 9B.21 Interpolation Corners', report)
                    evidence = client.get(f"/api/assessments/{record['id']}/report").text
                    self.assertIn('Ring-stiffened cylinder crack solution', evidence)
                    self.assertNotIn('Acceptable', report + evidence)

    def test_tampered_record_and_unchanged_records(self):
        record = json.loads(json.dumps(run(BRANCHES['KRCSCCL1'])))
        request = CalculationRequest(**body(BRANCHES['KRCSCCL1'])).model_dump()
        self.assertIsNotNone(derive(request, record))
        record['ring_solution']['points'][0]['kp'] *= 1.001
        self.assertIsNone(derive(request, record))
        plain = calculate(CalculationRequest(example_id='sample-9-5', inputs=dict(US, inside_radius=60, depth=0.2, half_length=1.6, pressure=275)))
        self.assertNotIn('ring_solution', plain)
        self.assertNotIn('component_geometry', plain)


if __name__ == '__main__':
    unittest.main()
