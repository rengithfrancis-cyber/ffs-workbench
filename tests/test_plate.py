"""Cracks in flat plates: KPTC/RPTC, KPSCL1/RPSCL1, KPSCE1/RPSCE1 (Newman-Raju) and KPSCE2/RPSCE2 (Annex 9B.3 / 9C.3)."""
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs import plate as pl
from backend.ffs.cylinder_tables import lookup_coefficients
from backend.ffs.models import PlateRequest

BASE = dict(unit_system='US', thickness=1.0, yield_strength=40000.0, toughness=80000.0)


def run(**kw):
    return pl.plate(PlateRequest(**{**BASE, **kw}))


class PlateTest(unittest.TestCase):
    def test_kptc_griffith_limit_width_factor_and_rptc(self):
        r = run(shape='through_wall', half_length=1.0, membrane_stress=20000)
        self.assertAlmostEqual(r['points'][0]['kp'], 20000*math.sqrt(math.pi*1.0), places=6)    # infinite plate, membrane: σ√(πc)
        self.assertAlmostEqual(r['reference_stress']['sigma_ref'], 20000, places=9)              # 9C.27, α = 0, Pb = 0
        w = run(shape='through_wall', half_length=1.0, half_width=5.0, membrane_stress=20000, bending_stress=3000)
        psi = 1/math.sqrt(10)
        mb = (0.302327 + 70.50193*psi + 110.305*psi**2)/(1 + 110.960*psi + 98.7089*psi**2 + 0.753594*psi**3)
        fw = math.sqrt(1/math.cos(math.pi/10))
        self.assertAlmostEqual(w['points'][0]['kp'], (20000 + mb*3000)*math.sqrt(math.pi)*fw, places=6)
        self.assertAlmostEqual(w['reference_stress']['sigma_ref'], (3000 + math.sqrt(3000**2 + 9*20000**2))/(3*0.8), places=6)
        with self.assertRaisesRegex(ValueError, 'c/W'):
            run(shape='through_wall', half_length=5.0, half_width=5.0, membrane_stress=1)

    def test_table_9b_2_equation_form_and_edge_crack_limit(self):
        for k, at in enumerate(pl.TABLE_9B_2['a_over_t']):
            for i in range(5):
                self.assertAlmostEqual(pl.g_infinite(at)[i]/pl.TABLE_9B_2['g'][k][i], 1, delta=5e-3)
        r = run(shape='infinite', loading='polynomial', depth=0.001, stress=[10000, 0, 0, 0, 0])
        self.assertAlmostEqual(r['points'][0]['kp']/(10000*math.sqrt(math.pi*0.001)), 1.1202, places=3)   # edge crack, 1.12
        alpha = 0.001
        self.assertAlmostEqual(r['reference_stress']['sigma_ref'], (3*10000*alpha + math.sqrt((3*10000*alpha)**2 + 9*10000**2*(1 - alpha)**2))/(3*(1 - alpha)**2), places=6)

    def test_newman_raju_against_table_9b12_flat_plate(self):
        # Two independent solutions for the same plate crack: Eq. 9B.17 (Mm) and Table 9B.12 at t/Ri = 0 (G0 = Mm/fw, Eq. 9B.46).
        self.assertAlmostEqual(pl.newman_raju(0.001, 0.001, 1.0, math.pi/2, 1.0)['mm'], 1.04, places=4)   # classic a/c = 1 limit
        worst = 0.0
        for ac in (0.2, 0.25, 0.5, 1.0):
            for at in (0.2, 0.4, 0.6, 0.8):
                a0, _, _ = lookup_coefficients('inside', {'t_over_ri': 0.0, 'a_over_c': ac, 'a_over_t': at})
                for phi, g0 in ((math.pi/2, sum(a0)), (0.0, a0[0])):
                    worst = max(worst, abs(pl.newman_raju(at, at/ac, 1.0, phi, 1.0)['mm']/g0 - 1))
        self.assertLess(worst, 0.11)
        nr = run(shape='semi_elliptical', depth=0.3, half_length=1.2, membrane_stress=20000)
        poly = run(shape='semi_elliptical', loading='polynomial', depth=0.3, half_length=1.2, stress=[20000, 0, 0, 0, 0])
        for a, b in zip(nr['points'], poly['points']):
            self.assertAlmostEqual(a['kp']/b['kp'], 1, delta=0.03)

    def test_rpsce_restraint_options_and_alpha(self):
        kw = dict(shape='semi_elliptical', depth=0.4, half_length=1.0, membrane_stress=20000, bending_stress=5000)
        pin, restrained, normal = (run(**kw, restraint=r)['reference_stress'] for r in ('pin_jointed', 'bending_restraint', 'normal_restraint'))
        self.assertGreater(pin['sigma_ref'], normal['sigma_ref'])
        self.assertGreaterEqual(normal['sigma_ref'], restrained['sigma_ref'])
        alpha = 0.4/(1 + 1/1.0)
        g = 1 - 20*(0.4/2.0)**0.75*alpha**3
        self.assertAlmostEqual(restrained['g'], g, places=12)
        self.assertAlmostEqual(restrained['sigma_ref'], (g*5000 + math.sqrt((g*5000)**2 + 9*20000**2*(1 - alpha)**2))/(3*(1 - alpha)**2), places=6)
        narrow = run(**{**kw, 'half_width': 1.5}, restraint='pin_jointed')['reference_stress']   # W < c + t: Eq. 9C.34
        self.assertAlmostEqual(narrow['alpha'], 0.4*(1.0/1.5), places=12)
        deep = run(shape='semi_elliptical', depth=0.6, half_length=0.4, membrane_stress=1000, restraint='bending_restraint')['reference_stress']
        self.assertAlmostEqual(deep['g'], 1 - 20*0.5**0.75*deep['alpha']**3, places=12)        # a > c: a/2c = 0.5 (9C.3.4.2(d))

    def test_us_si_equivalence(self):
        sf, kf = 0.006894757293168361, 0.006894757293168361*0.0254**0.5
        for kw in (dict(shape='through_wall', half_length=1.0, half_width=5.0, membrane_stress=20000, bending_stress=2000),
                   dict(shape='infinite', loading='polynomial', depth=0.3, stress=[20000, -3000, 0, 0, 0]),
                   dict(shape='semi_elliptical', depth=0.3, half_length=1.2, half_width=8.0, membrane_stress=20000, bending_stress=2000, residual_profile=[5000, 0, 0, 0, 0])):
            us = run(**kw)
            conv = {k: (v*25.4 if k in ('depth', 'half_length', 'half_width') else [x*sf for x in v] if k in ('stress', 'residual_profile') else v*sf if k in ('membrane_stress', 'bending_stress') else v)
                    for k, v in kw.items()}
            si = pl.plate(PlateRequest(unit_system='SI', thickness=25.4, yield_strength=40000*sf, toughness=80000*kf, **conv))
            self.assertAlmostEqual(us['lr'], si['lr'], places=9)
            for a, b in zip(us['points'], si['points']):
                self.assertAlmostEqual(a['fad']['kr'], b['fad']['kr'], places=9)

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, '9B.3.5.2'):
            run(shape='semi_elliptical', loading='polynomial', depth=0.3, half_length=0.2, stress=[1, 0, 0, 0, 0])
        self.assertEqual(run(shape='semi_elliptical', depth=0.3, half_length=0.2, membrane_stress=1)['solution'], 'KPSCE1 / RPSCE1')   # a/c = 1.5
        with self.assertRaisesRegex(ValueError, '0.8'):
            run(shape='semi_elliptical', depth=0.9, half_length=2.0, membrane_stress=1)
        for bad in (dict(shape='infinite', depth=0.3, membrane_stress=1), dict(shape='through_wall', half_length=1, loading='polynomial', stress=[1]*5),
                    dict(shape='semi_elliptical', depth=0.3), dict(shape='infinite', loading='polynomial', depth=0.3, stress=[1]*5, half_width=3)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                PlateRequest(**{**BASE, **bad})

    def test_api_figures_and_fad(self):
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            for kw, figure in ((dict(shape='through_wall', half_length=1.0, membrane_stress=20000), '9B.1'),
                               (dict(shape='semi_elliptical', depth=0.3, half_length=1.2, membrane_stress=20000), '9B.2(a)'),
                               (dict(shape='infinite', loading='polynomial', depth=0.3, stress=[20000, 0, 0, 0, 0]), '9B.2(b)')):
                r = client.post('/api/plate-crack', json={**BASE, **kw})
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json()['figure']['figure_figure'], figure)
                self.assertIn('Plate crack FAD', r.json()['fad_svg'])
                self.assertEqual(r.json()['disposition'], 'not_evaluated')


if __name__ == '__main__':
    unittest.main()
