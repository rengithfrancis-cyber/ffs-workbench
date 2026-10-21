"""Cracks at fillet welds: KFWSCE1/RFWSCE1 (9B.12.1, 9C.12.1) with Table 9B.22."""
import hashlib
import json
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs import fillet as fw
from backend.ffs.models import FilletRequest, PlateRequest
from backend.ffs.plate import newman_raju, plate

DATA = Path(__file__).resolve().parents[1]/'backend/ffs/data'
BASE = dict(unit_system='US', thickness=1.0, half_length=0.8, weld_toe_radius=0.03, attachment_length=1.0,
            yield_strength=40000.0, toughness=80000.0)


def run(**kw):
    return fw.fillet(FilletRequest(**{**BASE, **kw}))


def point(result, name):
    return next(p for p in result['points'] if p['position'] == name)


class FilletTableTest(unittest.TestCase):
    def test_transcription(self):
        self.assertEqual(hashlib.sha256((DATA/'table_9b_22_2021.json').read_bytes()).hexdigest(), fw.DATASET[1])
        p = json.loads((DATA/'table_9b_22_2021.json').read_text())['parameters']
        self.assertEqual({k: len(v) for k, v in p.items()}, {k: 38 for k in p})
        self.assertEqual((p['deepest_mkm'][0], p['deepest_mkb'][0]), (1.04424, 1.19137))        # P1, PDF 748
        self.assertEqual((p['surface_mkm'][0], p['surface_mkb'][0]), (0.47722, 0.52011))
        self.assertEqual((p['surface_mkm'][32], p['surface_mkb'][37]), (16.6945, -0.48462))     # P33, P38
        self.assertTrue(all(p['deepest_mkm'][i] is None and p['deepest_mkb'][i] is None for i in range(32, 38)))


class FilletSolutionTest(unittest.TestCase):
    def test_mk_by_hand(self):
        a, c, t, rw, alpha, length = 0.1, 0.8, 1.0, 0.03, math.pi/4, 1.0
        p = [None] + json.loads((DATA/'table_9b_22_2021.json').read_text())['parameters']['deepest_mkm']
        ac, at, lt, sa = a/c, a/t, length/t, math.sin(alpha)
        f1 = (1 + p[1]*(rw/t)**(p[2] + p[3]*ac)*sa**(p[4] + p[5]*ac)*(1 - math.exp((p[6] + p[7]*ac)*lt)))*(1 + p[8]*ac**p[9])
        f2 = f1*(1 - p[10] - p[11]*ac) - p[12] - p[13]*ac
        f3 = (1 + p[14]*ac + p[15]*ac**2 + p[16]*ac**3 + p[17]*ac**4)*(p[18]*at + p[19]*at**2 + p[20]*at**3 + p[21]*at**4)
        d = at**p[24]
        f4 = (p[22]*math.exp(-p[23]*d) + p[25]*ac*math.exp(-d*(p[23] + p[26]*ac)) + p[27]*lt*math.exp(-d*(p[23] + p[28]*lt))
              + p[29]*(t/rw)*math.exp(-d*(p[23] + p[30]*(t/rw))) + p[31]*sa*math.exp(-d*(p[23] + p[32]*sa)))
        m = fw.mk_factor('deepest', 'mkm', a, c, t, rw, alpha, length)
        self.assertAlmostEqual(m['f1'], f1, places=12)
        self.assertAlmostEqual(m['f4'], f4, places=12)
        self.assertAlmostEqual(m['mk'], max((f1 - f2)*f4 + f2 + f3, 1.0), places=12)
        # Surface point: R and the 9B.259 form.
        q = [None] + json.loads((DATA/'table_9b_22_2021.json').read_text())['parameters']['surface_mkb']
        r = (q[23] + q[24]*ac**q[25] + (q[26] + q[27]*ac**q[28])*lt + (q[29] + q[30]*ac**q[31])*(t/rw) + (q[32] + q[33]*ac**q[34])*sa)
        ms = fw.mk_factor('surface', 'mkb', a, c, t, rw, alpha, length)
        self.assertAlmostEqual(ms['r'], r, places=12)
        self.assertAlmostEqual(ms['f4'], math.exp(-r*at**q[22]) + (q[35] + q[36]*ac**q[37])*at**q[38], places=12)

    def test_k_equation_and_physics(self):
        r = run(depth=0.2, membrane_stress=15000.0, bending_stress=5000.0, crack_face_pressure=100.0)
        q = 1 + 1.464*(0.2/0.8)**1.65
        for name, phi in (('deepest', math.pi/2), ('surface', 0.0)):
            nr = newman_raju(0.2, 0.8, 1.0, phi, 1.0)
            pt = point(r, name)
            hand = (pt['mkm']['mk']*nr['mm']*(15000 + 100) + pt['mkb']['mk']*nr['mb']*5000)*math.sqrt(math.pi*0.2/q)   # 9B.250
            self.assertAlmostEqual(pt['kp'], hand, places=8)
            self.assertGreaterEqual(pt['mkm']['mk'], 1.0)
            self.assertGreaterEqual(pt['mkb']['mk'], 1.0)
        # Deep crack: the deepest-point Mk reaches the 1.0 floor, so K equals the plate KPSCE1 value exactly.
        self.assertEqual(point(r, 'deepest')['mkm']['mk'], 1.0)
        pl = plate(PlateRequest(unit_system='US', shape='semi_elliptical', thickness=1.0, depth=0.2, half_length=0.8,
                                membrane_stress=15000.0, bending_stress=5000.0, crack_face_pressure=100.0,
                                yield_strength=40000.0, toughness=80000.0))
        self.assertAlmostEqual(point(r, 'deepest')['kp'], next(p['kp'] for p in pl['points'] if p['position'] == 'deepest'), places=8)
        # Shallow crack: the weld toe amplifies both points, and the surface point stays amplified.
        shallow = run(depth=0.03, membrane_stress=15000.0)
        self.assertGreater(point(shallow, 'deepest')['mkm']['mk'], 1.05)
        self.assertGreater(point(shallow, 'surface')['mkm']['mk'], 1.5)
        # Sharper toe (smaller rw) gives a higher surface Mk.
        sharp = run(depth=0.03, weld_toe_radius=0.01, membrane_stress=15000.0)
        self.assertGreater(point(sharp, 'surface')['mkm']['mk'], point(shallow, 'surface')['mkm']['mk'])
        # Reference stress is the plate 9C.3.4.1 value with the entered stresses (no Mk).
        self.assertAlmostEqual(r['reference_stress']['sigma_ref'], pl['reference_stress']['sigma_ref'], places=8)
        self.assertIn('RFWSCE1', r['reference_stress']['branch'])

    def test_limits_and_refusals(self):
        for kw, message in ((dict(depth=0.85, membrane_stress=1), 'a/t'), (dict(depth=0.2, half_length=0.15, membrane_stress=1), 'a/c'),
                            (dict(depth=0.2, weld_toe_radius=0.005, membrane_stress=1), 'rw/t'),
                            (dict(depth=0.2, weld_toe_radius=0.1, membrane_stress=1), 'rw/t'),
                            (dict(depth=0.2, weld_angle_degrees=20, membrane_stress=1), 'α'),
                            (dict(depth=0.2, attachment_length=0.1, membrane_stress=1), 'L/t'),
                            (dict(depth=0.2, attachment_length=5.0, membrane_stress=1), 'L/t'),
                            (dict(depth=0.2, membrane_stress=-1000, bending_stress=30000), 'Compressive')):
            with self.subTest(kw=kw), self.assertRaisesRegex(ValueError, message):
                run(**kw)
        neg = run(depth=0.2, membrane_stress=1000, residual_stress=-500)            # 0.99.23 (EDR-H62): STEP 9 sets K_I^SR < 0 to 0
        self.assertTrue(any('STEP 9' in p.get('step_8_9', '') for p in neg['points']))

    def test_us_si_equivalence(self):
        sf, kf = 0.006894757293168361, 0.006894757293168361*0.0254**0.5
        us = run(depth=0.2, half_width=4.0, membrane_stress=15000.0, bending_stress=5000.0, residual_stress=4000.0)
        si = fw.fillet(FilletRequest(unit_system='SI', thickness=25.4, depth=0.2*25.4, half_length=0.8*25.4, half_width=4*25.4,
                                     weld_toe_radius=0.03*25.4, weld_angle_degrees=45, attachment_length=25.4,
                                     membrane_stress=15000*sf, bending_stress=5000*sf, residual_stress=4000*sf,
                                     yield_strength=40000*sf, toughness=80000*kf))
        self.assertAlmostEqual(us['lr'], si['lr'], places=9)
        for a, b in zip(us['points'], si['points']):
            self.assertAlmostEqual(a['fad']['kr'], b['fad']['kr'], places=9)

    def test_api(self):
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            r = client.post('/api/fillet-crack', json={**BASE, 'depth': 0.2, 'membrane_stress': 15000, 'bending_stress': 5000})
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()['figure']['figure_figure'], '9B.33')
            self.assertIn('Fillet-weld crack FAD', r.json()['fad_svg'])
            self.assertEqual(r.json()['disposition'], 'not_evaluated')
            self.assertEqual(client.post('/api/fillet-crack', json={**BASE, 'depth': 0.2, 'weld_angle_degrees': 10, 'membrane_stress': 1}).status_code, 422)


if __name__ == '__main__':
    unittest.main()
