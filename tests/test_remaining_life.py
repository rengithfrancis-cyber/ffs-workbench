"""9.5.1.2 remaining-life workflow in saved assessments (engine 0.24.0)."""
import json
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.crack_growth import crack_growth
from backend.ffs.engine import calculate
from backend.ffs.examples import EXAMPLES
from backend.ffs.models import CalculationRequest, CrackGrowthRequest
from backend.ffs.remaining_life import comparison

BASE = {'example_id': 'sample-9-5', 'inputs': dict(EXAMPLES['sample-9-5']['inputs'], depth=0.1),
        'coefficients': {'mode': 'table_9b'}, 'fad': {'interaction_mode': 'table_9_3'}}
TEXT = {'data_basis': 'Test data (unit test)', 'environment': 'Test environment'}


def run(remaining_life, **change):
    return calculate(CalculationRequest(**json.loads(json.dumps({**BASE, **change, 'remaining_life': {**TEXT, **remaining_life}}))))['remaining_life']


class RemainingLifeTest(unittest.TestCase):
    def test_eq_9f172_matches_the_closed_form(self):
        # da/dt = D2·t^n2 with t = t0 + τ: a(T) = a0 + D2[(t0 + T)^(n2+1) − t0^(n2+1)]/(n2 + 1), for both depth and length.
        d, n, t0, period = 1e-4, -0.5, 1000.0, 1e5
        rl = run({'mechanism': 'scc', 'time_law': {'equation': '9F.172', 'd': d, 'n': n, 'elapsed_hours': t0}, 'target_hours': period})
        growth = d*((t0 + period)**(n + 1) - t0**(n + 1))/(n + 1)
        self.assertEqual(rl['stop'], 'target_cycles')
        self.assertAlmostEqual(rl['final']['a'], 0.1 + growth, delta=2e-3*growth)    # Heun, default 1 % blocks
        self.assertAlmostEqual(rl['final']['c'], 1.6 + growth, delta=2e-3*growth)
        fine = run({'mechanism': 'scc', 'time_law': {'equation': '9F.172', 'd': d, 'n': n, 'elapsed_hours': t0}, 'target_hours': period,
                    'step_fraction': 0.001})
        self.assertLess(abs(fine['final']['a'] - 0.1 - growth), abs(rl['final']['a'] - 0.1 - growth)/10)   # second-order convergence
        self.assertEqual(rl['steps']['step_6']['status'], 'not_reached_within_target')

    def test_eq_9f173_constant_rate_and_threshold(self):
        rl = run({'mechanism': 'scc', 'time_law': {'equation': '9F.173', 'd': 2e-7}, 'target_hours': 1e5})
        self.assertAlmostEqual(rl['final']['a'], 0.1 + 2e-2, places=9)
        # Below the threshold nothing grows (K < K_ISCC at both points).
        rl = run({'mechanism': 'scc', 'time_law': {'equation': '9F.171', 'd': 1e-6, 'n': 2, 'k_threshold': 500}, 'target_hours': 1e5})
        self.assertEqual(rl['stop'], 'below_threshold')
        self.assertEqual(rl['final']['a'], 0.1)

    def test_eq_9f171_with_n_zero_equals_9f173(self):
        a = run({'mechanism': 'scc', 'time_law': {'equation': '9F.171', 'd': 1e-6, 'n': 0}, 'target_hours': 1e5})
        b = run({'mechanism': 'scc', 'time_law': {'equation': '9F.173', 'd': 1e-6}, 'target_hours': 1e5})
        self.assertAlmostEqual(a['final']['a'], b['final']['a'], places=12)
        self.assertEqual(a['stop'], b['stop'])

    def test_fatigue_matches_the_growth_tool(self):
        growth = {'preset': 'welded_upper', 'target_cycles': 1e7, 'required_cycles': 2e5, 'life_margin': 2}
        rl = run({'mechanism': 'fatigue', 'growth': growth})
        tool = crack_growth(CrackGrowthRequest(calculation=BASE, growth=growth))
        self.assertEqual(rl['stop'], tool['stop'])
        self.assertAlmostEqual(rl['steps']['step_6']['life'], tool['cycles'], places=6)
        self.assertAlmostEqual(rl['final']['a'], tool['a'], places=10)
        self.assertEqual(rl['steps']['step_6']['comparison']['criterion'], tool['remaining_life']['comparison']['criterion'])
        self.assertEqual(rl['steps']['step_6']['status'], 'limiting_size_reached')

    def test_hac_stops_at_kic_h(self):
        rl = run({'mechanism': 'hac', 'time_law': {'equation': '9F.174', 'd': 1e-6, 'n': 1.5, 'k_threshold': 20, 'k_upper': 45}, 'target_hours': 1e5})
        self.assertEqual(rl['stop'], 'k_upper_reached')
        self.assertEqual(rl['steps']['step_6']['status'], 'limiting_size_reached')
        self.assertEqual(rl['time_law']['k_upper'], 45)
        # Without an entered KIC, SCC uses the assessment Kmat (EDR-C34).
        scc = run({'mechanism': 'scc', 'time_law': {'equation': '9F.171', 'd': 1e-7, 'n': 2}, 'target_hours': 1e3})
        self.assertAlmostEqual(scc['time_law']['k_upper'], 53.5231, places=4)

    def test_corrosion_fatigue_superposition(self):
        cyc = {'preset': 'custom', 'law': 'paris', 'c': 5e-10, 'n': 3, 'threshold_mode': 'none', 'target_cycles': 1e7}
        plain = run({'mechanism': 'corrosion_fatigue', 'growth': cyc})
        with_scc = run({'mechanism': 'corrosion_fatigue', 'growth': cyc, 'time_law': {'equation': '9F.173', 'd': 1e-6}, 'cycle_period_hours': 2})
        above = run({'mechanism': 'corrosion_fatigue', 'growth': cyc, 'time_law': {'equation': '9F.173', 'd': 1e-6, 'k_threshold': 500},
                     'cycle_period_hours': 2})
        self.assertLess(with_scc['steps']['step_6']['life'], plain['steps']['step_6']['life'])
        self.assertAlmostEqual(above['steps']['step_6']['life'], plain['steps']['step_6']['life'], places=6)

    def test_step_6_comparison(self):
        self.assertEqual(comparison('limiting_size_reached', 100, 40, 2)['criterion'], 'numerically_met')
        self.assertEqual(comparison('limiting_size_reached', 70, 40, 2)['criterion'], 'not_met')
        self.assertEqual(comparison('not_reached_within_target', 70, 40, 2)['criterion'], 'not_determined')
        self.assertEqual(comparison('indeterminate', 1e9, 40, 2)['criterion'], 'not_determined')
        self.assertIsNone(comparison('limiting_size_reached', 1, None, 2))

    def test_refusals(self):
        scc = {'mechanism': 'scc', 'time_law': {'equation': '9F.173', 'd': 1e-6}, 'target_hours': 10}
        for change, message in (({'coefficients': {'mode': 'example'}}, 'automatic'), ({'fad': None}, 'STEP 5'),
                                ({'fad': {'interaction_mode': 'published_example'}}, 'STEP 5'), ({'crack_type': 'through_wall'}, 'through-wall')):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, message):
                run(scc, **change)
        for options, message in (({'mechanism': 'corrosion_fatigue', 'growth': {'target_cycles': 10}}, 'air'),
                                 ({'mechanism': 'scc', 'time_law': {'equation': '9F.174', 'd': 1, 'k_upper': 9}, 'target_hours': 1}, 'HAC'),
                                 ({'mechanism': 'fatigue', 'growth': {'target_cycles': 10}, 'target_hours': 5}, 'hours'),
                                 ({'mechanism': 'hac', 'time_law': {'equation': '9F.174', 'd': 1}, 'target_hours': 1}, 'KIC-H'),
                                 ({'mechanism': 'scc', 'time_law': {'equation': '9F.171', 'd': 1}}, 'target period')):
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, message):
                CalculationRequest(**{**BASE, 'remaining_life': {**TEXT, **options}})
        with self.assertRaisesRegex(ValueError, 'data_basis|String should have at least 1 character'):
            CalculationRequest(**{**BASE, 'remaining_life': {**scc, 'data_basis': '', 'environment': 'x'}})

    def test_circumferential_crack_grows(self):
        circ = {'example_id': 'sample-9-5', 'fad': {'interaction_mode': 'table_9_3', 'edge_constraint': 'plane_stress'},
                'inputs': {'unit_system': 'SI', 'inside_radius': 244.47, 'thickness': 9.53, 'depth': 2.0, 'half_length': 7.5, 'pressure': 4.4,
                           'primary_stress': [0]*5, 'residual_stress': 0, 'yield_strength': 240, 'toughness': 68.9801, 'temperature': 20},
                'circumferential': {'shape': 'semi_elliptical', 'surface': 'outside', 'loading': 'polynomial', 'moment_x': 36.8e6,
                                    'axial_stress': [55.3569, 0, 0, 0, 0], 'stress_source': 'PTB-14 Example 9.7'}}
        result = calculate(CalculationRequest(**{**circ, 'remaining_life': {**TEXT, 'mechanism': 'scc', 'target_hours': 1e6,
                                                 'time_law': {'equation': '9F.171', 'd': 1e-5, 'n': 2, 'k_threshold': 5}}}))
        rl = result['remaining_life']
        self.assertEqual(rl['length_unit'], 'mm')
        self.assertGreater(rl['final']['a'], 2.0)
        self.assertIn(rl['stop'], ('fad_outside_envelope', 'k_upper_reached', 'depth_limit_a_over_t_0.8'))

    def test_saved_run_and_reports(self):
        body = {**BASE, 'remaining_life': {**TEXT, 'mechanism': 'fatigue', 'monitoring': 'UT every turnaround',
                                           'growth': {'preset': 'welded_upper', 'target_cycles': 1e7, 'required_cycles': 2e4, 'life_margin': 2,
                                                      'blocks': [{'cycles': 10, 'min_factor': 0, 'max_factor': 1}, {'cycles': 100, 'min_factor': 0.5, 'max_factor': 0.8}],
                                                      'block_source': 'Operating history (test)'}}}
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'t.sqlite')) as client:
            saved = client.post('/api/assessments', json={**body, 'name': 'Remaining life'})
            self.assertEqual(saved.status_code, 201, saved.text)
            record = saved.json()
            self.assertEqual(record['result']['remaining_life']['steps']['step_6']['comparison']['criterion'], 'numerically_met')
            report = client.get(f"/api/assessments/{record['id']}/engineering-report").text
            for phrase in ('Remaining Life Assessment, 9.5.1.2', 'STEP 6 – Remaining life', 'Crack Growth — Depth and Half-Length',
                           'UT every turnaround', 'worked equations reproduced from the record'):
                self.assertIn(phrase, report)
            evidence = client.get(f"/api/assessments/{record['id']}/report").text
            self.assertIn('Remaining life · 9.5.1', evidence)
            self.assertNotIn('Acceptable', report + evidence)
            reopened = client.get(f"/api/assessments/{record['id']}").json()
            self.assertEqual(reopened['request']['remaining_life']['growth']['blocks'][1]['cycles'], 100)

    def test_records_without_the_block_are_unchanged(self):
        result = calculate(CalculationRequest(**BASE))
        self.assertNotIn('remaining_life', result)
        self.assertNotIn('remaining_life', CalculationRequest(**BASE).model_dump(exclude={'remaining_life'}))


if __name__ == '__main__':
    unittest.main()
