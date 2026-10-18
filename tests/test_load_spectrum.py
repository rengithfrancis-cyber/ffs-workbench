"""Variable-amplitude crack growth (9.5.1.1(e), PDF 475) and Annex 14C.3.1 rainflow counting (PDF 1449–1450)."""
from collections import Counter
from pathlib import Path
import random
import tempfile
import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.crack_growth import crack_growth, resolve_law, tip_rate
from backend.ffs.models import CrackGrowthRequest, GrowthSettings
from backend.ffs.rainflow import count, rainflow, reorder, reversals
from test_pressure_solution import full_pressure

PARIS = {'preset': 'custom', 'law': 'paris', 'c': 3.6e-10, 'n': 3.0, 'threshold_mode': 'none'}


def stack_rainflow(values):
    """Independent ASTM E1049 four-point stack count of the same reordered, periodic reversal sequence."""
    stack, cycles = [], []
    for v in reversals(reorder(list(values))):
        stack.append(v)
        while len(stack) >= 4:
            inner = abs(stack[-2]-stack[-3])
            if inner <= abs(stack[-1]-stack[-2]) and inner <= abs(stack[-3]-stack[-4]):
                cycles.append((min(stack[-2], stack[-3]), max(stack[-2], stack[-3])))
                del stack[-3:-1]
            else:
                break
    while len(stack) >= 3:          # closing pass for the periodic history (starts and ends at the absolute maximum)
        cycles.append((min(stack[-2], stack[-1]), max(stack[-2], stack[-1])))
        del stack[-2:]
    return Counter(c for c in cycles if c[0] != c[1])


def run(calculation=None, **growth):
    return crack_growth(CrackGrowthRequest.model_validate({'calculation': calculation or full_pressure(),
                                                           'growth': {'target_cycles': 1e8, **growth}}))


class RainflowTests(unittest.TestCase):
    def test_astm_repeating_history_example(self):
        # ASTM E1049 simplified rainflow for repeating histories: peaks −2, 1, −3, 5, −1, 3, −4, 4, −2.
        cycles = count([-2, 1, -3, 5, -1, 3, -4, 4, -2])
        self.assertEqual(sorted(c['range'] for c in cycles), [3, 4, 7, 9])
        self.assertEqual(sorted((c['low'], c['high']) for c in cycles), [(-4, 5), (-3, 4), (-2, 1), (-1, 3)])

    def test_matches_independent_four_point_count_on_random_histories(self):
        rng = random.Random(579)
        for _ in range(300):
            values = [round(rng.uniform(0, 1), 3) for _ in range(rng.randint(2, 40))]
            counted = Counter((c['low'], c['high']) for c in count(values) if c['range'] > 0)
            self.assertEqual(counted, stack_rainflow(values), values)

    def test_constant_amplitude_and_intermediate_points(self):
        result = rainflow([0, 0.5, 1, 0.2, 0, 1, 1, 0, 1, 0])
        self.assertEqual(result['block'], [{'cycles': 3, 'min_factor': 0.0, 'max_factor': 1.0}])
        with self.assertRaisesRegex(ValueError, 'at least two'):
            count([1])


class SpectrumRateTests(unittest.TestCase):
    def test_block_rate_is_cycle_weighted_mean(self):
        spec = GrowthSettings.model_validate({'target_cycles': 1, **PARIS})
        kp = 30.0
        _, _, constant = tip_rate(spec, 'US', [(1, 0.0, 1.0)], kp, 0.0)
        self.assertAlmostEqual(constant, 3.6e-10*kp**3, places=20)
        delta, r, mean = tip_rate(spec, 'US', [(10, 0.0, 1.0), (90, 0.2, 0.7)], kp, 5.0)
        self.assertAlmostEqual(mean, (10*3.6e-10*kp**3 + 90*3.6e-10*(0.5*kp)**3)/100, places=20)
        self.assertEqual(delta, kp); self.assertAlmostEqual(r, 5/(kp+5), places=14)        # governing step and its R
        # Barsom threshold uses each step's own R.
        barsom = resolve_law(GrowthSettings.model_validate({'target_cycles': 1}), 'US')
        _, _, below = tip_rate(barsom, 'US', [(5, 0.97, 1.0)], kp, 0.0)   # ΔK 0.9 < 6.37(1 − 0.85·0.97) = 1.118
        self.assertEqual(below, 0.0)

    def test_validation(self):
        with self.assertRaises(ValidationError):
            GrowthSettings.model_validate({'target_cycles': 1, 'blocks': [{'cycles': 1, 'min_factor': 0.5, 'max_factor': 0.5}]})
        with self.assertRaisesRegex(ValidationError, 'leave the constant-amplitude minimum'):
            GrowthSettings.model_validate({'target_cycles': 1, 'min_load_factor': 0.1, 'blocks': [{'cycles': 1, 'min_factor': 0, 'max_factor': 1}]})
        with self.assertRaises(ValidationError):
            GrowthSettings.model_validate({'target_cycles': 1, 'blocks': [{'cycles': 1, 'min_factor': 0, 'max_factor': 1.2}]})


class EngineSpectrumTests(unittest.TestCase):
    def test_single_step_block_reproduces_constant_amplitude(self):
        constant = run(**PARIS, min_load_factor=0.2)
        block = run(**PARIS, blocks=[{'cycles': 1, 'min_factor': 0.2, 'max_factor': 1}])
        self.assertEqual(constant['stop'], block['stop'])
        self.assertAlmostEqual(block['cycles'], constant['cycles'], delta=1e-9*constant['cycles'])
        self.assertEqual(block['loading']['mode'], 'variable_amplitude_block'); self.assertEqual(constant['loading']['mode'], 'constant_amplitude')

    def test_scaled_spectrum_life_without_threshold(self):
        # Paris without threshold and zero residual stress: every step rate scales with (Δf)^n, so the life
        # scales by Σn / Σ n·Δf^n relative to constant amplitude 0 → 1.
        calculation = full_pressure()
        calculation['stress_profiles'] = {'residual': {'mode': 'uniform'}, 'secondary': {'mode': 'none'}}
        calculation['inputs'] = {**calculation['inputs'], 'residual_stress': 0}
        constant = run(calculation, **PARIS)
        steps = [{'cycles': 10, 'min_factor': 0, 'max_factor': 1}, {'cycles': 90, 'min_factor': 0.25, 'max_factor': 0.75}]
        spectrum = run(calculation, **PARIS, blocks=steps)
        self.assertEqual(constant['stop'], spectrum['stop'])
        factor = 100/(10 + 90*0.5**3)
        self.assertAlmostEqual(spectrum['cycles']/(constant['cycles']*factor), 1, delta=1e-6)
        self.assertAlmostEqual(spectrum['loading']['blocks_completed'], spectrum['cycles']/100, places=9)

    def test_infinite_length_crack_grows_in_depth_only(self):
        calculation = full_pressure()
        calculation.update(crack_length='infinite', pressure_sif='example_g0')
        calculation['inputs'] = {**calculation['inputs'], 'residual_stress': 5000}   # starts inside the envelope
        start = run(calculation, **PARIS, target_cycles=1)
        self.assertEqual(start['history'][0]['fad_status'], 'within_envelope')
        result = run(calculation, **PARIS)
        self.assertEqual(result['crack_length'], 'infinite')
        self.assertEqual(result['c'], calculation['inputs']['half_length'])
        self.assertGreater(result['a'], calculation['inputs']['depth'])
        self.assertIsNone(result['history'][0]['delta_k_edge'])
        self.assertIn(result['stop'], ('fad_outside_envelope', 'depth_limit_a_over_t_0.8'))

    def test_rainflow_api(self):
        with tempfile.TemporaryDirectory() as directory:
            with TestClient(create_app(Path(directory)/'test.sqlite')) as client:
                ok = client.post('/api/rainflow', json={'values': [0, 1, 0.3, 0.8, 0, 1]})
                self.assertEqual(ok.status_code, 200)
                self.assertEqual(ok.json()['block'], [{'cycles': 2, 'min_factor': 0.0, 'max_factor': 1.0},
                                                      {'cycles': 1, 'min_factor': 0.3, 'max_factor': 0.8}])
                self.assertEqual(client.post('/api/rainflow', json={'values': [1]}).status_code, 422)


if __name__ == '__main__':
    unittest.main()
