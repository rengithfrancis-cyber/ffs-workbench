"""Multiple load cases (0.87.0, EDR-C98): every case re-runs the solution; the governing case has the highest FAD utilisation;
blocked cases are reported, the base case stays the record's STEP tables, and the report prints the Load Cases table."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.engine import calculate, ray_utilisation
from backend.ffs.fad import fad_ordinate
from backend.ffs.models import CalculationRequest
from test_pressure_solution import full_pressure


def with_cases(*cases, basis='Operating envelope per the process data sheet (demo)'):
    return {**full_pressure(), 'load_cases': {'basis': basis, 'cases': list(cases)}}


class EngineTests(unittest.TestCase):
    def test_ray_utilisation_is_one_on_the_curve_and_scales_linearly(self):
        lr = 0.6; kr = fad_ordinate(lr)
        self.assertAlmostEqual(ray_utilisation(lr, kr, 1.0), 1.0, places=6)
        self.assertAlmostEqual(ray_utilisation(lr/2, kr/2, 1.0), 0.5, places=6)
        self.assertAlmostEqual(ray_utilisation(1.2, 0.05, 1.0), 1.2, places=6)   # cut-off governs
        self.assertEqual(ray_utilisation(0, 0, 1.0), 0.0)

    def test_cases_run_governing_and_blocked(self):
        body = with_cases({'label': 'Upset', 'pressure': full_pressure()['inputs']['pressure']*1.5, 'note': '150 % design'},
                          {'label': 'Reduced residual', 'residual_stress': 0.0},
                          {'label': 'Secondary bending', 'secondary_coefficients': [0, 5000, 0, 0, 0]},
                          {'label': 'Impossible', 'temperature': -1000})
        r = calculate(CalculationRequest.model_validate(body))
        lc = r['load_cases']
        labels = [c['label'] for c in lc['cases']]
        self.assertEqual(labels, ['Base case (entered inputs)', 'Upset', 'Reduced residual', 'Secondary bending', 'Impossible'])
        base, upset, reduced, secondary, bad = lc['cases']
        self.assertGreater(upset['utilisation'], base['utilisation']); self.assertLess(reduced['utilisation'], base['utilisation'])
        self.assertGreater(secondary['kr'], base['kr']); self.assertEqual(secondary['overrides'], {'secondary_coefficients': [0, 5000, 0, 0, 0]})
        self.assertEqual(bad['status'], 'blocked'); self.assertIn('absolute zero', bad['blocked']); self.assertEqual(lc['blocked'], ['Impossible'])
        self.assertEqual(lc['governing']['label'], 'Upset'); self.assertEqual(upset['status'], 'outside_envelope')
        self.assertTrue(any('governs' in n for n in r['limitations'])); self.assertTrue(any('Blocked load cases' in n for n in r['limitations']))
        self.assertAlmostEqual(r['lr'], base['lr'])   # the record's own STEPs stay the base case
        self.assertEqual(base['utilisation'], ray_utilisation(base['lr'], base['kr'], r['fad']['lr_max_assessment']))
        self.assertIsNone(calculate(CalculationRequest.model_validate(full_pressure())).get('load_cases'))


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = TestClient(create_app(Path(self.tmp.name)/'cases.sqlite'))

    def tearDown(self):
        self.client.close(); self.tmp.cleanup()

    def test_saved_run_and_report_carry_the_load_cases(self):
        body = {**with_cases({'label': 'Upset', 'pressure': 400}, {'label': 'Cold', 'temperature': -20}), 'name': 'cases'}
        saved = self.client.post('/api/assessments', json=body)
        self.assertEqual(saved.status_code, 201, saved.text); rec = saved.json()
        self.assertEqual(rec['request']['load_cases']['basis'], body['load_cases']['basis'])
        self.assertEqual(rec['result']['load_cases']['governing']['label'], 'Upset')
        html = self.client.get(f"/api/assessments/{rec['id']}/engineering-report").text
        self.assertIn('Load Cases (9.4.3.2 STEP 1)', html); self.assertIn('Upset', html); self.assertIn('governing', html); self.assertIn('Operating envelope', html)
        self.assertEqual(self.client.post('/api/assessments', json={**full_pressure(), 'name': 'x', 'load_cases': {'basis': 'b', 'cases': []}}).status_code, 422)
        bare = self.client.post('/api/assessments', json={**full_pressure(), 'name': 'bare'}).json()
        self.assertIsNone(bare['request'].get('load_cases')); self.assertNotIn('load_cases', bare['result'])


if __name__ == '__main__':
    unittest.main()
