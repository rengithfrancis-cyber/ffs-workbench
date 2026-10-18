"""9.5.2 leak-before-break numerical steps (supplied 2021 PDF 477–479; Eq. 9.21 checked on the rendered page)."""
import math
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.coa import crack_opening_area
from backend.ffs.fad import fad_ordinate
from backend.ffs.lbb import lbb
from backend.ffs.models import LbbRequest, ThroughWallRequest
from backend.ffs.through_wall import through_wall

BASE = {'unit_system': 'US', 'inside_radius': 60, 'thickness': 1, 'pressure': 275, 'yield_strength': 38000, 'toughness': 53523.1,
        'flaw_half_length': 1.6, 'flaw_depth': 0.9, 'modulus': 29e6}


def request(**values):
    return LbbRequest.model_validate({**BASE, **values})


def tw(c, **values):
    data = {k: v for k, v in {**BASE, **values}.items() if k in ThroughWallRequest.model_fields}
    return through_wall(ThroughWallRequest.model_validate({**data, 'half_length': c}))


class LbbTests(unittest.TestCase):
    def test_eq_9_21_lbb_flaw(self):
        result = lbb(request())
        self.assertEqual(result['lbb_flaw']['half_length'], 1.6 + 1)                          # 2c_LBB = 2c + 2t
        self.assertEqual(result['lbb_flaw']['fad_status'], tw(2.6)['fad_status'])
        self.assertAlmostEqual(result['lbb_flaw']['lr'], tw(2.6)['lr'], places=14)

    def test_critical_length_lies_on_the_fad_boundary(self):
        for values in ({}, {'residual_membrane': 10000}, {'loading': 'membrane_bending', 'pressure': 0, 'membrane_stress': 20000,
                                                        'bending_stress': 2000, 'crack_face_pressure': 275}):
            result = lbb(request(**values))
            step = result['steps']['step_2']
            self.assertEqual(step['status'], 'determined')
            c = step['critical_half_length']
            at = tw(c, **values)
            governing = max(p['fad']['kr'] for p in at['points'])
            self.assertEqual(at['fad_status'], 'within_envelope')
            self.assertAlmostEqual(governing/fad_ordinate(at['lr']), 1, delta=1e-6)            # Kr on the Eq. 9.22 curve
            self.assertEqual(tw(c*(1 + 1e-6), **values)['fad_status'], 'outside_envelope')

    def test_beyond_limit_and_below_scan(self):
        long = lbb(request(pressure=20, toughness=200000))
        self.assertEqual(long['steps']['step_2']['status'], 'beyond_limit'); self.assertIsNone(long['leak_area_critical'])
        self.assertEqual(long['steps']['step_3']['status'], 'not_determined')
        short = lbb(request(residual_membrane=36000, toughness=500))
        self.assertEqual(short['steps']['step_2']['status'], 'below_scan')

    def test_leak_area_is_the_smaller_surface_coa_with_through_wall_lr(self):
        result = lbb(request())
        c = result['steps']['step_2']['critical_half_length']; lr = tw(c)['lr']
        coa = crack_opening_area(SimpleNamespace(unit_system='US', orientation='longitudinal', inside_radius=60, thickness=1, half_length=c,
                                                 modulus=29e6, moment=0.0, pressure=275, membrane=0.0, bending=0.0, load_ratio=lr,
                                                 load_ratio_source=''), 'US')
        expected = min(s['coa'] for s in coa['surfaces'].values())
        self.assertAlmostEqual(result['leak_area_critical']['leak_area'], expected, places=14)
        self.assertTrue(result['leak_area_critical']['plasticity_applied'])
        elastic = lbb(request(use_plasticity=False))
        self.assertEqual(elastic['leak_area_critical']['basis'], 'coa_elastic')
        self.assertLess(elastic['leak_area_critical']['leak_area'], expected)                   # γ > 1 at this Lr

    def test_detectability_comparison_and_unevaluated_steps(self):
        met = lbb(request(detectable_area=0.001, detectable_area_source='Leak detection system spec'))
        self.assertEqual(met['steps']['step_4']['comparison']['criterion'], 'numerically_met')
        missed = lbb(request(detectable_area=1.0))
        self.assertEqual(missed['steps']['step_4']['comparison']['criterion'], 'not_met')
        self.assertIsNone(lbb(request())['steps']['step_4']['comparison'])
        result = lbb(request())
        self.assertEqual(result['steps']['step_1']['status'], 'not_evaluated'); self.assertEqual(result['steps']['step_4']['status'], 'not_evaluated')
        self.assertEqual(len(result['limitations_not_evaluated']), 4); self.assertEqual(result['disposition'], 'not_evaluated')

    def test_validation_and_api(self):
        with self.assertRaises(ValidationError):
            LbbRequest.model_validate({k: v for k, v in BASE.items() if k != 'modulus'})
        with self.assertRaisesRegex(ValueError, 'project limit'):
            lbb(request(flaw_half_length=40))
        with tempfile.TemporaryDirectory() as directory:
            with TestClient(create_app(Path(directory)/'test.sqlite')) as client:
                ok = client.post('/api/leak-before-break', json=request().model_dump())
                self.assertEqual(ok.status_code, 200); self.assertEqual(ok.json()['lbb_flaw']['equation'], '9.21')
                self.assertEqual(client.post('/api/leak-before-break', json=request(flaw_half_length=40).model_dump()).status_code, 422)


if __name__ == '__main__':
    unittest.main()
