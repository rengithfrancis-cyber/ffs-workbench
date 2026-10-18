"""Primary stress profile builder (9B.2.2.2/9B.2.2.3): least-squares quartic from through-wall points or the Lamé hoop stress."""
import copy
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.engineering_report import render_engineering_report
from backend.ffs.engine import calculate
from backend.ffs.examples import EXAMPLES
from backend.ffs.models import CalculationRequest
from backend.ffs.primary_profile import from_lame, from_points, lame_hoop

DEMETH = [32712, -14551, 31285, -65013, 42991]   # Demethanizer CD1-1 primary polynomial (source report p. 15)


def quartic(c, u):
    return sum(v*u**i for i, v in enumerate(c))


class BuilderTests(unittest.TestCase):
    def test_points_recover_an_exact_quartic_and_report_coverage(self):
        fit = from_points([(n/10, quartic(DEMETH, n/10)) for n in range(11)])
        for got, want in zip(fit['coefficients'], DEMETH):
            self.assertAlmostEqual(got, want, delta=1e-6*abs(want))
        self.assertLess(fit['max_rel_error'], 1e-9)
        five = from_points([(n/4, quartic(DEMETH, n/4)) for n in range(5)])
        self.assertIn('interpolates', ' '.join(five['notes']))
        partial = from_points([(n/20, quartic(DEMETH, n/20)) for n in range(8)])
        self.assertIn('extrapolated', ' '.join(partial['notes']))

    def test_distance_basis_noise_and_validation(self):
        t = 2.6175
        noisy = [(n/10*t, quartic(DEMETH, n/10) + (150 if n % 2 else -150)) for n in range(11)]
        fit = from_points(noisy, thickness=t, x_basis='distance')
        self.assertAlmostEqual(fit['samples'][-1][0], 1.0)
        self.assertGreater(fit['rms_error'], 0)
        self.assertLess(fit['rms_error'], 160)
        for points, kwargs, message in [([(0, 1)]*4, {}, 'between 5'), ([(0, 1), (0, 2), (0.5, 1), (0.5, 3), (1, 2)], {}, 'five distinct'),
                                        ([(n/4, 1) for n in range(4)] + [(1.2, 1)], {}, 'within the wall'),
                                        ([(n, 1) for n in range(5)], {'x_basis': 'distance'}, 'thickness')]:
            with self.subTest(message), self.assertRaisesRegex(ValueError, message):
                from_points(points, **kwargs)

    def test_lame_fit_and_membrane_check(self):
        for ri, t, tolerance in ((120.0625, 2.6175, 1e-8), (36.0, 1.5, 1e-8), (2.0, 2.4, 5e-3)):
            with self.subTest(t_over_ri=t/ri):
                fit = from_lame(500.0, ri, t)
                self.assertLess(fit['max_rel_error'], tolerance)
                exact = lame_hoop(500.0, ri, t)
                self.assertAlmostEqual(quartic(fit['coefficients'], 0.37), exact(0.37), delta=tolerance*exact(0.0))
                check = fit['membrane_check']
                self.assertAlmostEqual(check['pm_fit'], check['p_ri_over_t'], delta=1e-4*check['p_ri_over_t'])


class EngineTests(unittest.TestCase):
    def request(self, **extra):
        inputs = copy.deepcopy(EXAMPLES['demethanizer-cd1-1']['inputs'])
        inputs['primary_stress'] = from_lame(inputs['pressure'], inputs['inside_radius'], inputs['thickness'])['coefficients']
        return {'example_id': 'demethanizer-cd1-1', 'inputs': inputs, 'coefficients': {'mode': 'table_9b'},
                'fad': {'base_constraint': 'plane_stress', 'edge_constraint': 'plane_stress', 'lr_max': 1, 'interaction_mode': 'table_9_3'},
                'primary_profile': {'method': 'lame', 'source': 'Elastic Lamé, design pressure'}, **extra}

    def test_basis_is_rederived_and_mismatch_is_flagged(self):
        result = calculate(CalculationRequest.model_validate(self.request()))
        self.assertTrue(result['primary_profile']['matches_inputs'])
        edited = self.request()
        edited['inputs']['primary_stress'][1] += 50
        stale = calculate(CalculationRequest.model_validate(edited))
        self.assertFalse(stale['primary_profile']['matches_inputs'])
        self.assertIn('does not reproduce', ' '.join(stale['limitations']))
        points = [[n/10, quartic(DEMETH, n/10)] for n in range(11)]
        body = self.request(primary_profile={'method': 'points', 'points': points, 'source': 'FEA SCL'})
        body['inputs']['primary_stress'] = from_points([tuple(p) for p in points])['coefficients']
        self.assertTrue(calculate(CalculationRequest.model_validate(body))['primary_profile']['matches_inputs'])
        plain = calculate(CalculationRequest.model_validate({k: v for k, v in self.request().items() if k != 'primary_profile'}))
        self.assertNotIn('primary_profile', plain)
        self.assertNotEqual(plain['input_hash'], result['input_hash'])

    def test_rules(self):
        with self.assertRaises(ValidationError):
            CalculationRequest.model_validate(self.request(primary_profile={'method': 'points'}))
        with self.assertRaises(ValidationError):
            CalculationRequest.model_validate(self.request(primary_profile={'method': 'lame', 'points': [[0, 1]]}))
        pressure_template = {**self.request(), 'example_id': 'sample-9-5', 'inputs': copy.deepcopy(EXAMPLES['sample-9-5']['inputs'])}
        with self.assertRaisesRegex(ValueError, 'does not use σ0–σ4'):
            calculate(CalculationRequest.model_validate(pressure_template))

    def test_api_and_report(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'w.sqlite')) as client:
            built = client.post('/api/primary-profile', json={'method': 'lame', 'pressure': 500, 'inside_radius': 120.0625, 'thickness': 2.6175})
            self.assertEqual(built.status_code, 200, built.text)
            self.assertEqual(len(built.json()['coefficients']), 5)
            self.assertEqual(client.post('/api/primary-profile', json={'method': 'points', 'points': [[0, 1], [1, 2]]}).status_code, 422)
            self.assertEqual(client.post('/api/primary-profile', json={'method': 'lame', 'pressure': 500}).status_code, 422)
            saved = client.post('/api/assessments', json={**self.request(), 'name': 'Lamé profile'})
            self.assertEqual(saved.status_code, 201, saved.text)
            html = render_engineering_report(saved.json())
        for text in ('Primary Stress Profile Fit, 9B.2.2.3', '9B.2.2.2', 'Elastic Lamé, design pressure', 'worked equations reproduced from the record'):
            self.assertIn(text, html)
        self.assertIn('<span class="ok">Yes</span>', html)


if __name__ == '__main__':
    unittest.main()
