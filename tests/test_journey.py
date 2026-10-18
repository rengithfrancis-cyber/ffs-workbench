"""Guided journey and sample projects (0.94.0, EDR-H31): every demo record is a sample a first-time user can recreate from a blank
start. Each sample's route is offered by the start dialog for its flaw description, its request reproduces the demo record's result,
and every value it lists belongs to a journey step."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.journey import STEP_IDS, samples, step_of
from backend.ffs.models import CalculationRequest
from backend.ffs.request_check import request_check
from backend.ffs.solution_guide import guide


class JourneyTests(unittest.TestCase):
    def test_every_sample_is_reachable_from_a_blank_start_and_reproduces_the_demo(self):
        items = samples()
        self.assertGreaterEqual(len(items), 23)
        for s in items:
            with self.subTest(sample=s['name']):
                self.assertIn(s['request']['example_id'], ('new-pressure', 'new-stress'))
                offered = [c for c in guide(s['declaration'])['candidates'] if c['status'] == 'available']
                self.assertIn(s['route'], [c['id'] for c in offered])
                self.assertTrue(request_check(s['request'])['complete'])
                r = calculate(CalculationRequest.model_validate(s['request']))
                self.assertAlmostEqual(r['lr'], s['expected']['lr'], places=12)
                self.assertEqual(r['fad']['status'], s['expected']['status'])
                for got, want, demo in zip([p['kr'] for p in r['fad']['points']], s['expected']['kr'], s['source_record']['kr']):
                    self.assertAlmostEqual(got, want, places=12)
                    self.assertAlmostEqual(got, demo, places=9)      # the same numbers as the demo workspace record
                self.assertAlmostEqual(r['lr'], s['source_record']['lr'], places=9)
                self.assertTrue(all(v['step'] in STEP_IDS for v in s['values']))

    def test_step_of_every_kind_of_field(self):
        for loc, step in ((['inputs', 'depth'], 'geometry'), (['inputs', 'pressure'], 'loads'), (['inputs', 'toughness'], 'material'),
                          (['inputs', 'residual_stress'], 'residual'), (['fillet', 'weld_toe_radius'], 'geometry'), (['fillet', 'membrane_stress'], 'loads'),
                          (['material', 'reference_temperature'], 'material'), (['stress_profiles', 'residual', 'weld'], 'residual'),
                          (['fad', 'lr_max'], 'solution'), (['lbb', 'modulus'], 'extras'), (['remaining_life', 'growth'], 'extras')):
            self.assertEqual(step_of(loc), step, loc)

    def test_endpoint_lists_steps_and_samples(self):
        with tempfile.TemporaryDirectory() as tmp, TestClient(create_app(Path(tmp)/'w.sqlite')) as client:
            data = client.get('/api/journey').json()
        self.assertEqual([s['id'] for s in data['steps']], STEP_IDS)
        self.assertEqual(len(data['samples']), len(samples()))
        self.assertTrue(all(s['annex'] for s in data['steps']))


if __name__ == '__main__':
    unittest.main()
