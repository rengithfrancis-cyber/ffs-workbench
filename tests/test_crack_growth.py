"""9F.5.2 fatigue crack growth (supplied 2021 PDF 900–905; Tables 9F.4/9F.4M, 9F.5/9F.5M on PDF 919–920)."""
import copy
import math
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.crack_growth import PRESETS, crack_growth, growth_rate, integrate, remaining_life, resolve_law, threshold_value
from backend.ffs.models import CrackGrowthRequest, GrowthSettings
from test_pressure_solution import full_pressure

SIF_SI = 1.0988434


def settings(**values):
    return GrowthSettings.model_validate({'target_cycles': 1e6, **values})


def run_growth(calculation=None, **growth):
    calculation = calculation or full_pressure()
    return crack_growth(CrackGrowthRequest.model_validate({'calculation': calculation, 'growth': {'target_cycles': 1e7, **growth}}))


class IntegratorTests(unittest.TestCase):
    def test_closed_form_paris_life_with_constant_geometry_factor(self):
        # da/dN = C(YΔσ√(πa))^n with c fixed; for n = 3: N = 2(a0^-1/2 − af^-1/2)/(C(YΔσ√π)^3).
        cc, n, k = 3.6e-10, 3.0, 1.12*20*math.sqrt(math.pi)
        rates = lambda a, c: (cc*(k*math.sqrt(a))**n, 0.0, {})
        exact = 2*(0.1**-0.5 - 0.5**-0.5)/(cc*k**3)
        result = integrate((0.1, 1.0), rates, target_cycles=1e9, thickness=1.0, limits=lambda a, c: 'limit' if a > 0.5 else None)
        self.assertEqual(result['stop'], 'limit'); self.assertAlmostEqual(result['a'], 0.5, places=9)
        self.assertAlmostEqual(result['cycles']/exact, 1, delta=2e-4)
        # Target-cycle mode: a(N) from the closed form.
        half = integrate((0.1, 1.0), rates, target_cycles=exact/2, thickness=1.0, limits=lambda a, c: None)
        a_exact = (0.1**-0.5 - cc*k**3*(exact/2)/2)**-2
        self.assertEqual(half['stop'], 'target_cycles'); self.assertAlmostEqual(half['a']/a_exact, 1, delta=2e-4)

    def test_below_threshold_reports_no_growth(self):
        result = integrate((0.1, 1.0), lambda a, c: (0.0, 0.0, {}), target_cycles=1e6, thickness=1.0, limits=lambda a, c: None)
        self.assertEqual(result['stop'], 'below_threshold'); self.assertEqual(result['a'], 0.1)


class LawTests(unittest.TestCase):
    def test_rates_and_thresholds(self):
        paris = settings(preset='custom', law='paris', c=1e-9, n=3, threshold_mode='none')
        self.assertAlmostEqual(growth_rate(paris, 'US', 10, 0.5), 1e-6, places=18)
        threshold = settings(preset='custom', law='paris_threshold', c=1e-9, n=3, threshold_mode='constant', threshold=5)
        self.assertEqual(growth_rate(threshold, 'US', 5, 0), 0.0); self.assertGreater(growth_rate(threshold, 'US', 5.01, 0), 0)
        modified = settings(preset='custom', law='modified_paris', c=1e-9, n=2.75, threshold_mode='constant', threshold=2)
        self.assertAlmostEqual(growth_rate(modified, 'US', 10, 0), 1e-9*(10**2.75-2**2.75), places=18)       # Eq. 9F.140
        walker0 = settings(preset='custom', law='walker', c=1e-9, n=3, walker_m=0, threshold_mode='none')
        self.assertEqual(growth_rate(walker0, 'US', 10, 0.5), growth_rate(paris, 'US', 10, 0.5))              # m = 0 → Paris
        walker = settings(preset='custom', law='walker', c=1e-9, n=3, walker_m=0.4, threshold_mode='none')
        self.assertAlmostEqual(growth_rate(walker, 'US', 10, 0.5), 1e-9*(10/0.5**0.4)**3, places=18)          # Eq. 9F.145
        barsom = settings(threshold_mode='barsom')
        self.assertAlmostEqual(threshold_value(barsom, 'US', 0.5), 6.37*(1-0.425), places=12)
        self.assertAlmostEqual(threshold_value(barsom, 'SI', 0.5), 7.0*(1-0.425), places=12)

    def test_presets_match_printed_tables_and_convert_consistently(self):
        self.assertEqual(PRESETS['barsom_ferritic_pearlitic']['US'], (3.6e-10, 3.0))
        self.assertEqual(PRESETS['welded_upper']['SI'], (2.60e-8, 2.75))
        for key, preset in PRESETS.items():
            (c_us, n), (c_si, _) = preset['US'], preset['SI']
            self.assertAlmostEqual(c_si/(c_us*25.4/SIF_SI**n), 1, delta=0.02, msg=key)              # in → mm, ksi√in → MPa√m
        self.assertAlmostEqual(PRESETS['welded_upper']['threshold']['SI']/(1.82*SIF_SI), 1, delta=0.01)
        # Printed mean-weld threshold pair (2.18 ksi√in, 2.45 MPa√m) differs by 2 % after conversion; each is used as printed.
        self.assertAlmostEqual(PRESETS['welded_mean']['threshold']['SI']/(2.18*SIF_SI), 1.0228, delta=0.001)
        law = resolve_law(settings(preset='welded_upper'), 'SI')
        self.assertEqual((law.c, law.n, law.law, law.threshold_mode, law.threshold), (2.60e-8, 2.75, 'modified_paris', 'constant', 2.00))


class EngineTests(unittest.TestCase):
    def test_initial_delta_k_and_r_follow_the_cycling_model(self):
        result = run_growth(min_load_factor=0.25)
        first = result['history'][0]
        self.assertAlmostEqual(first['delta_k_base'], 0.75*15.582586110802982, places=10)
        kp, ksr = 15.582586110802982, first['delta_k_base']  # placeholder replaced below
        from backend.ffs.engine import calculate
        from backend.ffs.models import CalculationRequest
        point = calculate(CalculationRequest.model_validate(full_pressure()))['points'][0]
        self.assertAlmostEqual(first['r_base'], (0.25*point['kp']+point['k_sr'])/(point['kp']+point['k_sr']), places=12)

    def test_stops_and_step_convergence(self):
        no_fad = full_pressure(); no_fad['fad'] = None
        coarse = run_growth(no_fad, preset='welded_upper', step_fraction=0.02)
        fine = run_growth(no_fad, preset='welded_upper', step_fraction=0.002)
        self.assertEqual(coarse['stop'], 'depth_limit_a_over_t_0.8'); self.assertAlmostEqual(fine['a'], 0.8, places=9)
        self.assertAlmostEqual(coarse['cycles']/fine['cycles'], 1, delta=0.005)
        with_fad = run_growth()
        self.assertEqual(with_fad['stop'], 'fad_outside_envelope')
        self.assertEqual(with_fad['history'][-1]['fad_status'], 'within_envelope')
        quiet = copy.deepcopy(no_fad); quiet['inputs']['pressure'] = 1
        self.assertEqual(run_growth(quiet)['stop'], 'below_threshold')                                     # ΔK below Barsom ΔKth
        short = run_growth(no_fad, target_cycles=1000)
        self.assertEqual(short['stop'], 'target_cycles'); self.assertEqual(short['cycles'], 1000)
        self.assertGreater(short['a'], 0.2)

    def test_refusals(self):
        example = full_pressure(); example['coefficients'] = {'mode': 'example'}; example['pressure_sif'] = 'example_g0'
        with self.assertRaisesRegex(ValueError, 'automatic Table 9B.12'):
            run_growth(example)
        manual = full_pressure(); manual['fad']['interaction_mode'] = 'manual'
        with self.assertRaisesRegex(ValueError, 'automatic Table 9.3'):
            run_growth(manual)
        characterized = full_pressure(); characterized['characterization'] = {'measured_length': 3.2, 'measured_depth': 0.2}
        with self.assertRaisesRegex(ValueError, 'characterization'):
            run_growth(characterized)
        with self.assertRaises(Exception):
            settings(preset='custom', law='paris')
        with self.assertRaises(Exception):
            settings(preset='custom', law='modified_paris', c=1e-9, n=3, threshold_mode='none')

    def test_api(self):
        with tempfile.TemporaryDirectory() as directory:
            with TestClient(create_app(Path(directory)/'test.sqlite')) as client:
                self.assertIn('welded_upper', client.get('/api/crack-growth/presets').json())
                body = {'calculation': full_pressure(), 'growth': {'target_cycles': 5000, 'preset': 'welded_mean'}}
                response = client.post('/api/crack-growth', json=body)
                self.assertEqual(response.status_code, 200); self.assertEqual(response.json()['disposition'], 'not_evaluated')
                self.assertEqual(response.json()['preset_record']['pdf_page'], 920)
                body['calculation']['coefficients'] = {'mode': 'example'}; body['calculation']['pressure_sif'] = 'example_g0'
                self.assertEqual(client.post('/api/crack-growth', json=body).status_code, 422)



class RemainingLifeTests(unittest.TestCase):
    def test_statuses_and_numerical_comparison(self):
        g = lambda **v: settings(required_cycles=1000, life_margin=2, **v)
        reached = remaining_life({'stop': 'fad_outside_envelope', 'cycles': 2500}, g())
        self.assertEqual((reached['status'], reached['comparison']['criterion']), ('limiting_size_reached', 'numerically_met'))
        short = remaining_life({'stop': 'depth_limit_a_over_t_0.8', 'cycles': 1500}, g())
        self.assertEqual(short['comparison']['criterion'], 'not_met'); self.assertIn('through-wall', short['basis'])
        unknown = remaining_life({'stop': 'aspect_limit_a_over_c_1', 'cycles': 9000}, g())
        self.assertEqual((unknown['status'], unknown['comparison']['criterion']), ('indeterminate', 'not_determined'))
        enough = remaining_life({'stop': 'target_cycles', 'cycles': 3000}, g())
        self.assertEqual((enough['status'], enough['comparison']['criterion']), ('not_reached_within_target', 'numerically_met'))
        too_few = remaining_life({'stop': 'target_cycles', 'cycles': 1500}, g())
        self.assertEqual(too_few['comparison']['criterion'], 'not_determined')
        self.assertIsNone(remaining_life({'stop': 'target_cycles', 'cycles': 1}, settings())['comparison'])
        self.assertEqual(reached['disposition'], 'not_evaluated'); self.assertEqual(len(reached['conditions_not_evaluated']), 5)
        with self.assertRaises(Exception):
            settings(required_cycles=10, life_margin=0.5)

    def test_engine_run_reports_remaining_life(self):
        result = run_growth(preset='welded_upper', required_cycles=4000, life_margin=2)
        life = result['remaining_life']
        self.assertEqual(life['status'], 'limiting_size_reached'); self.assertEqual(life['cycles'], result['cycles'])
        self.assertEqual(life['comparison']['required_with_margin'], 8000)


if __name__ == '__main__':
    unittest.main()
