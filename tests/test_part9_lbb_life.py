"""0.99.20 (EDR-H59): remaining life and leak-before-break (9.5): the 9.5.2.2 limitations as declarations, the 9.5.2.6 leak rate with its model
against the detectable rate, the 9.5.2.7 detection basis, leak-before-break for a circumferential surface flaw, and the 9.5.1.2 STEP 6
declarations with the 9.5.1.1 guidance and the 9.5.1.3 statement."""
import copy
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest, LbbOptions
from test_pressure_solution import full_pressure
import test_circumferential_engine as ce

LIMITS = {'detectable': 'met', 'no_stress_concentration': 'met', 'growth_rate_not_high': 'met', 'consequences_acceptable': 'met'}
LEAK = {'leak_rate': 2.0, 'detectable_leak_rate': 0.5, 'leak_rate_unit': 'L/min', 'leak_rate_basis': 'Annex 9A ref [32] model (test)',
        'detection_basis': 'Acoustic emission monitoring, validated 2026 (test)'}


def run(d):
    return calculate(CalculationRequest.model_validate(d))


def circ(**lbb):
    b = copy.deepcopy(ce.EX_9_7)
    b['circumferential'] = dict(shape='semi_elliptical', surface='inside', loading='pressure', stress_source='t')
    b['lbb'] = {'modulus': 200000, **lbb}
    return json_safe(b)


def json_safe(b):
    import json
    return json.loads(json.dumps(b))


class LeakBeforeBreakTests(unittest.TestCase):
    def test_limitations_leak_rate_and_detection(self):
        d = full_pressure(); d['lbb'] = {'modulus': 27e6, 'limitations': LIMITS, **LEAK}
        lbb = run(d)['lbb']
        self.assertTrue(lbb['limitations_met'])
        self.assertEqual(lbb['steps']['step_4_leak_rate']['status'], 'detectable')
        self.assertIn('Acoustic', lbb['critical_leak_length']['note'])
        low = full_pressure(); low['lbb'] = {'modulus': 27e6, **{**LEAK, 'leak_rate': 0.1}}
        self.assertEqual(run(low)['lbb']['steps']['step_4_leak_rate']['status'], 'not_detectable')
        plain = full_pressure(); plain['lbb'] = {'modulus': 27e6}
        p = run(plain)['lbb']
        self.assertEqual({r['status'] for r in p['limitations']}, {'not_declared'}); self.assertEqual(p['steps']['step_4_leak_rate']['status'], 'not_evaluated')
        self.assertEqual(LbbOptions(modulus=1).model_dump(), {'modulus': 1, 'use_plasticity': True, 'detectable_area': None, 'detectable_area_source': ''})
        with self.assertRaises(ValidationError):
            LbbOptions(modulus=1, leak_rate=1.0)                       # unit and model required

    def test_circumferential_surface_flaw(self):
        r = ce.run(circ(limitations={**LIMITS, 'consequences_acceptable': 'not_met'}))
        lbb = r['lbb']
        self.assertEqual(lbb['lbb_flaw']['equation'], '9.21')
        i = ce.EX_9_7['inputs']
        self.assertAlmostEqual(lbb['lbb_flaw']['half_length'], i['half_length'] + i['thickness'])     # 2c_LBB = 2c + 2t
        self.assertIn('should not be applied', ' '.join(lbb['notes']))
        self.assertIn('without PWHT', lbb['limitations'][1]['note'])
        with self.assertRaisesRegex(ValueError, 'σ5/σ6'):
            b = copy.deepcopy(ce.EX_9_7); b['lbb'] = {'modulus': 200000}; ce.run(b)
        with self.assertRaisesRegex(ValueError, '360'):
            ce.run({**copy.deepcopy(ce.EX_9_6), 'lbb': {'modulus': 200000}})


class RemainingLifeTests(unittest.TestCase):
    def test_step_six_and_statements(self):
        rl = {'mechanism': 'fatigue', 'growth': {'preset': 'custom', 'law': 'paris', 'c': 3.6e-10, 'n': 3.0, 'target_cycles': 1e4},
              'data_basis': 'test data', 'environment': 'air', 'conditions': {'monitored': 'met', 'lbb_if_through_wall': 'not_applicable'}}
        d = {**full_pressure(), 'remaining_life': rl, 'level3': {'method': 'A', 'uncertainty': 'sensitivity_analysis', 'uncertainty_reference': 't', 'documentation': 't'}}
        r = run(d)['remaining_life']
        conds = {c['id']: c['status'] for c in r['steps']['step_6']['conditions']}
        self.assertEqual(conds, {'monitored': 'declared_met', 'observed_rate_below': 'not_declared', 'upsets_avoidable': 'not_declared', 'lbb_if_through_wall': 'not_applicable'})
        self.assertIn('Level 3 Method A', r['steps']['step_1']['note'])
        self.assertEqual(len(r['guidance_9511']), 5); self.assertIn('KD-4', r['alternative_9513'])
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'r.sqlite'))
            rec = client.post('/api/assessments', json={**d, 'name': 'RL'}).json()
            for path in ('report', 'engineering-report'):
                html = client.get(f"/api/assessments/{rec['id']}/{path}").text
                self.assertIn('declared met', html)
            client.close()


if __name__ == '__main__':
    unittest.main()
