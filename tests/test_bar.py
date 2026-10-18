"""Round bars and bolts: KBSCL/RBSCL, KBSCS/RBSCS, KBSCC/RBSCC and KBSC/RBSC (9B.11, 9C.11)."""
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs import bar as br
from backend.ffs.models import BarRequest

BASE = dict(unit_system='US', radius=1.0, yield_strength=40000.0, toughness=80000.0)


def run(**kw):
    return br.bar(BarRequest(**{**BASE, **kw}))


class BarTest(unittest.TestCase):
    def test_factors_by_hand(self):
        z = 1 - 0.2
        f = br.factors('360', 0.2, 1.0)
        self.assertAlmostEqual(f['mm'], 0.5/z**1.5*(1 + 0.5*z + 0.375*z**2 - 0.363*z**3 + 0.731*z**4), places=12)       # 9B.229
        self.assertAlmostEqual(f['mb'], 0.375/z**2.5*(1 + 0.5*z + 0.375*z**2 + 0.313*z**3 + 0.273*z**4 + 0.537*z**5), places=12)   # 9B.230
        z = 0.2
        f = br.factors('straight', 0.4, 1.0)
        self.assertAlmostEqual(f['mm'], 0.926 - 1.771*z + 26.421*z**2 - 78.481*z**3 + 87.911*z**4, places=12)          # 9B.235
        self.assertAlmostEqual(f['mb'], 1.04 - 3.64*z + 16.86*z**2 - 32.59*z**3 + 28.41*z**4, places=12)              # 9B.236
        psi = math.pi*0.4/4
        g = 1.84/math.pi*math.sqrt(math.tan(psi)/psi)/math.cos(psi)
        f = br.factors('semi_circular', 0.4, 1.0)
        self.assertAlmostEqual(f['mm'], g*(0.752 + 2.02*z + 0.37*(1 - math.sin(psi))**3), places=12)                  # 9B.241
        self.assertAlmostEqual(f['mb'], g*(0.923 + 0.199*(1 - math.sin(psi))**4), places=12)                          # 9B.242
        z = 0.15
        f = br.factors('bolt', 0.3, 1.0)
        self.assertAlmostEqual(f['mm'], 2.043*math.exp(-31.332*z) + 0.6507 + 0.5367*z + 3.0469*z**2 - 19.504*z**3 + 45.647*z**4, places=12)   # 9B.247
        self.assertAlmostEqual(f['mb'], 0.6301 + 0.03488*z - 3.3365*z**2 + 13.406*z**3 - 6.0021*z**4, places=12)      # 9B.248
        r = run(shape='straight', depth=0.4, membrane_stress=20000, bending_stress=5000)
        fs = br.factors('straight', 0.4, 1.0)
        self.assertAlmostEqual(r['points'][0]['kp'], (fs['mm']*20000 + fs['mb']*5000)*math.sqrt(math.pi*0.4), places=8)   # 9B.234

    def test_limits_against_known_solutions(self):
        # The 360° crack tends to the edge crack (1.12) as a → 0; the semi-circular crack to the semi-circular plate value
        # (≈ 0.66); KBSC with the thread term removed (9B.11.4.2(d)) agrees with KBSCC within 1 %.
        f = br.factors('360', 1e-9, 1.0)
        self.assertAlmostEqual(f['mm'], 1.1215, places=6)
        self.assertAlmostEqual(f['mb'], 1.12425, places=6)
        cc = br.factors('semi_circular', 1e-6, 1.0)['mm']
        bolt = br.factors('bolt', 1e-9, 1.0)
        self.assertAlmostEqual(cc, 0.6571, places=4)
        self.assertLess(abs((bolt['mm'] - bolt['thread_term'])/cc - 1), 0.01)
        # Reference stresses reduce to Pm in tension and to 3πPbg/16 (fully plastic solid section) in bending as a → 0.
        for shape in ('360', 'straight'):
            self.assertAlmostEqual(br.bar_reference(shape, 1e-9, 1.0, 100.0, 0.0)['sigma_ref'], 100.0, places=5)
        self.assertAlmostEqual(br.bar_reference('360', 1e-9, 1.0, 0.0, 100.0)['sigma_ref'], 300*math.pi/16, places=5)
        self.assertAlmostEqual(br.bar_reference('straight', 1e-9, 1.0, 0.0, 100.0)['sigma_ref'], 300*math.pi/16/1.0002, places=8)

    def test_reference_stress_by_hand(self):
        a, r, pm, pb = 0.3, 1.0, 20000.0, 5000.0
        nr = pm*r**2/(r - a)**2
        mr = pb*3*math.pi/16*r**4/(r*(r - a)**3)
        self.assertAlmostEqual(run(shape='360', depth=a, membrane_stress=pm, bending_stress=pb)['reference_stress']['sigma_ref'], mr/2 + math.sqrt(nr**2 + mr**2/4), places=8)
        beta = math.asin((r - a)/r)
        x = a/2
        omega = 1.0002 - 3.9927*x**1.5 + 5.8491*x**2.5 - 2.8550*x**3
        ref = math.pi*pm/(math.pi/2 + math.sin(2*beta)/2 + beta) + 3*math.pi*pb/(16*omega)
        for shape in ('straight', 'semi_circular', 'bolt'):
            self.assertAlmostEqual(run(shape=shape, depth=a, membrane_stress=pm, bending_stress=pb)['reference_stress']['sigma_ref'], ref, places=8)

    def test_force_moment_and_limits(self):
        f = run(shape='bolt', depth=0.2, loading='force_moment', axial_force=50000.0, bending_moment=8000.0, radius=0.5)
        self.assertAlmostEqual(f['membrane_stress'], 50000/(math.pi*0.25), places=8)                                  # 9B.232 with Rth
        self.assertAlmostEqual(f['bending_stress'], 4*8000/(math.pi*0.125), places=8)                                 # 9B.233 with Rth
        for kw, message in ((dict(shape='straight', depth=0.1, membrane_stress=1), '0.0625'),
                            (dict(shape='straight', depth=1.3, membrane_stress=1), '0.625'),
                            (dict(shape='semi_circular', depth=1.3, membrane_stress=1), '0.6'),
                            (dict(shape='bolt', depth=1.1, membrane_stress=1), '0.5'),
                            (dict(shape='360', depth=1.0, membrane_stress=1), 'inside the section'),
                            (dict(shape='straight', depth=0.4, membrane_stress=-1), 'Compressive')):
            with self.subTest(kw=kw), self.assertRaisesRegex(ValueError, message):
                run(**kw)
        with self.assertRaises(ValueError):
            BarRequest(**BASE, depth=0.4, membrane_stress=1, axial_force=1)

    def test_us_si_equivalence(self):
        sf, kf = 0.006894757293168361, 0.006894757293168361*0.0254**0.5
        for shape in ('360', 'straight', 'semi_circular', 'bolt'):
            us = run(shape=shape, depth=0.3, membrane_stress=20000.0, bending_stress=5000.0, residual_stress=4000.0)
            si = br.bar(BarRequest(unit_system='SI', shape=shape, radius=25.4, depth=0.3*25.4, membrane_stress=20000*sf, bending_stress=5000*sf,
                                   residual_stress=4000*sf, yield_strength=40000*sf, toughness=80000*kf))
            self.assertAlmostEqual(us['lr'], si['lr'], places=9)
            self.assertAlmostEqual(us['points'][0]['fad']['kr'], si['points'][0]['fad']['kr'], places=9)
        f_us = run(shape='straight', depth=0.4, loading='force_moment', axial_force=60000.0, bending_moment=9000.0)
        f_si = br.bar(BarRequest(unit_system='SI', shape='straight', radius=25.4, depth=0.4*25.4, loading='force_moment', axial_force=60000*4.4482216152605,
                                 bending_moment=9000*4.4482216152605*25.4, yield_strength=40000*sf, toughness=80000*kf))
        self.assertAlmostEqual(f_us['points'][0]['fad']['kr'], f_si['points'][0]['fad']['kr'], places=9)

    def test_api(self):
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            for shape, figure in (('360', '9B.30'), ('straight', '9B.31'), ('semi_circular', '9B.31'), ('bolt', '9B.32')):
                r = client.post('/api/bar-crack', json={**BASE, 'shape': shape, 'depth': 0.3, 'membrane_stress': 20000, 'bending_stress': 5000})
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json()['figure']['figure_figure'], figure)
                self.assertIn('Bar or bolt crack FAD', r.json()['fad_svg'])
                self.assertEqual(r.json()['disposition'], 'not_evaluated')
            self.assertEqual(client.post('/api/bar-crack', json={**BASE, 'shape': 'straight', 'depth': 0.05, 'membrane_stress': 1}).status_code, 422)


if __name__ == '__main__':
    unittest.main()
