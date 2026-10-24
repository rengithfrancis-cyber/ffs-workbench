"""Annex 9B.6 and 9C.6 spheres (0.98.10): the printed limits with every sphere result, the 9B.6.5.2(e) long-crack blend with Table 9B.18,
the printed pressure forms re-evaluated by hand, the embedded-sphere Figures 9B.24/9B.25 and the API (PDF 554–557, 717–740, 766, 794–795)."""
import math
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs import sphere as sp
from backend.ffs.models import SphereRequest

BASE = dict(unit_system='US', inside_radius=100.0, thickness=2.0, pressure=300.0, yield_strength=40000.0, toughness=100000.0)


def run(**kw):
    return sp.sphere(SphereRequest(**{**BASE, **kw}))


class LimitsTests(unittest.TestCase):
    def test_limits_listed_for_every_shape(self):
        tw = run(shape='through_wall', half_length=3.0)
        self.assertEqual([l['clause'] for l in tw['limits']], ['9B.6.1.2(a)', '9B.6.1.2(b)', '9C.6.1.2(b)', '9C.6.1.2(c)'])
        self.assertIn('EDR-C36', next(l for l in tw['limits'] if l['clause'] == '9B.6.1.2(b)')['note'])
        ring = run(shape='360', depth=0.5)
        self.assertEqual([l['clause'] for l in ring['limits']], ['9B.6.2.2(a)', '9B.6.2.2(b)', '9B.6.2.2(c)(1)', '9B.6.2.2(c)(2)', '9B.6.3.2(b)', '9C.6.2.2(b)', '9C.6.2.2(c)'])
        self.assertEqual(next(l for l in ring['limits'] if l['clause'] == '9B.6.2.2(c)(2)')['value'], 0.02)
        semi = run(shape='semi_elliptical', depth=0.5, half_length=2.0)
        self.assertEqual([l['clause'] for l in semi['limits']],
                         ['9B.6.5.2(a)', '9B.6.5.2(b)', '9B.6.5.2(c)', '9B.6.5.2(d)(1)', '9B.6.5.2(d)(2)', '9B.6.5.2(d)(3)', '9B.6.5.2(d)(4)', '9B.6.5.2(e)',
                          '9B.6.6.2(b)', '9C.6.5.2(b)', '9C.6.5.2(c)'])
        for r in (tw, ring, semi):
            self.assertTrue(all(l['satisfied'] for l in r['limits']))
            self.assertEqual(r['disposition'], 'not_evaluated')
        self.assertEqual(next(l for l in semi['limits'] if l['clause'] == '9B.6.5.2(e)')['note'], 'not needed')
        poly = run(shape='semi_elliptical', depth=0.5, half_length=2.0, loading='polynomial', pressure=0, stress=[10000, 0, 0, 0, 0])
        self.assertEqual(next(l for l in poly['limits'] if l['clause'] == '9B.6.6.2(b)')['note'], 'supplied by the engineer')
        over = run(shape='semi_elliptical', depth=0.5, half_length=0.25)       # a/c = 2 (allowed, Eq. 9B.16)
        self.assertEqual(next(l for l in over['limits'] if l['clause'] == '9B.6.5.2(c)')['note'], '9B.16 (a > c)')
        with self.assertRaisesRegex(ValueError, 'a/c'):
            run(shape='semi_elliptical', depth=0.5, half_length=0.2)


class LongCrackTests(unittest.TestCase):
    def test_eqs_9b_191_9b_192_blend_with_table_9b_18_and_continuity(self):
        for surface in ('inside', 'outside'):
            rows, evidence = sp.table_9b_19_20(surface, 0.05, 0.01, 0.4)
            table, _ = sp.table_9b_19_20(surface, 0.05, 0.03125, 0.4)
            g_long, _ = sp.table_9b_18(surface, 0.05, 0.4)
            w = 0.01/0.03125
            self.assertAlmostEqual(sum(rows['a0']), w*sum(table['a0']) + (1 - w)*g_long[0], places=12)     # deepest point, β = 1
            self.assertAlmostEqual(sum(rows['a1']), w*sum(table['a1']) + (1 - w)*g_long[1], places=12)
            self.assertAlmostEqual(rows['a0'][0], w*table['a0'][0], places=12)                              # surface point: no long-flaw term at β = 0
            self.assertEqual(evidence['long_crack']['equations'], ['9B.191', '9B.192'])
            below, _ = sp.table_9b_19_20(surface, 0.05, 0.03125*(1 - 1e-9), 0.4)
            self.assertLess(max(abs(x - y) for x, y in zip(below['a0'] + below['a1'], table['a0'] + table['a1'])), 1e-6)
        r = run(shape='semi_elliptical', depth=0.8, half_length=100.0, surface='outside')      # a/c = 0.008
        self.assertTrue(r['coefficients']['tables_9b_19_20']['long_crack'])
        self.assertEqual(next(l for l in r['limits'] if l['clause'] == '9B.6.5.2(e)')['note'], 'applied')
        self.assertEqual(next(l for l in r['limits'] if l['clause'] == '9B.6.5.2(d)(2)')['note'], 'long-crack blend applied (EDR-C121)')
        # The blend tends to the 360° solution at the deepest point as a/c → 0.
        ring = run(shape='360', depth=0.8, surface='outside')
        tiny, _ = sp.table_9b_19_20('outside', 0.02, 1e-9, 0.4)
        self.assertAlmostEqual(sum(tiny['a0']), ring['points'][0]['g']['G0'], delta=1e-6)
        with self.assertRaisesRegex(ValueError, '0.001 < t/Ri'):
            sp.table_9b_19_20('inside', 0.0, 0.01, 0.4)
        with self.assertRaisesRegex(ValueError, 'prints no coefficients'):
            sp.table_9b_19_20('inside', 0.25, 0.01, 0.4)       # no a/c = 0.03125 row at t/Ri = 0.25


class PrintedFormTests(unittest.TestCase):
    def test_pressure_brackets_and_prefactors_by_hand(self):
        ri, t, p = 100.0, 2.0, 300.0
        ro = ri + t
        for surface in ('inside', 'outside'):
            ring = run(shape='360', depth=0.5, surface=surface)
            g = [ring['points'][0]['g'][f'G{i}'] for i in range(5)]
            a = 0.5
            if surface == 'inside':
                bracket = 1.5*g[0] - 1.5*g[1]*(a/ri) + 3*g[2]*(a/ri)**2 - 5*g[3]*(a/ri)**3 + 7.5*g[4]*(a/ri)**4          # 9B.208
                expected = p*ro**3/(ro**3 - ri**3)*bracket*math.sqrt(math.pi*a)
            else:
                bracket = 1.5*g[0] + 1.5*g[1]*(a/ro) + 3*g[2]*(a/ro)**2 + 5*g[3]*(a/ro)**3 + 7.5*g[4]*(a/ro)**4          # 9B.209
                expected = p*ri**3/(ro**3 - ri**3)*bracket*math.sqrt(math.pi*a)
            self.assertAlmostEqual(ring['points'][0]['kp'], expected, places=8)
            self.assertEqual(ring['k_equation'], '9B.208' if surface == 'inside' else '9B.209')
            semi = run(shape='semi_elliptical', depth=0.5, half_length=2.0, surface=surface)
            q = 1 + 1.464*0.25**1.65
            for pt in semi['points']:
                g = [pt['g'][f'G{i}'] for i in range(5)]
                if surface == 'inside':
                    bracket = 1.5*g[0] - 1.5*g[1]*(a/ri) + 3*g[2]*(a/ri)**2 - 5*g[3]*(a/ri)**3 + 7.5*g[4]*(a/ri)**4      # 9B.211
                    expected = p*ro**3/(ro**3 - ri**3)*bracket*math.sqrt(math.pi*a/q)
                else:
                    bracket = 1.5*g[0] + 1.5*g[1]*(a/ro) + 3*g[2]*(a/ro)**2 + 5*g[3]*(a/ro)**3 + 7.5*g[4]*(a/ro)**4      # 9B.212
                    expected = p*ri**3/(ro**3 - ri**3)*bracket*math.sqrt(math.pi*a/q)
                self.assertAlmostEqual(pt['kp'], expected, places=8)
            self.assertEqual(semi['k_equation'], '9B.211' if surface == 'inside' else '9B.212')
        # Eq. 9C.110 by hand and the 9C.109 membrane term.
        pm, pb = sp.pressure_pm_pb(p, ri, t)
        x = t/ri
        self.assertAlmostEqual(pm, p*ri**2/(ro**2 - ri**2), places=12)
        self.assertAlmostEqual(pb, p*ro**3/(ro**3 - ri**3)*(3*x/4 - 3*x**2/2 + 9*x**3/4), places=12)

    def test_kstc_linear_form_eq_9b_204_and_polynomial_forms(self):
        # Eq. 9B.204 (σ0 + σ1·x/t) equals Eq. 9B.203 with σm = σ0 + σ1/2, σb = −σ1/2 (the 0.92.0 adapter); K = [(pc + σ0)G0 + σ1 G1]√(πc).
        lin = run(shape='through_wall', half_length=3.0, loading='membrane_bending', pressure=0, linear_stress=[12000, -4000], crack_face_pressure=300)
        mb = run(shape='through_wall', half_length=3.0, loading='membrane_bending', pressure=0, membrane_stress=10000, bending_stress=2000, crack_face_pressure=300)
        for a, b in zip(lin['points'], mb['points']):
            self.assertAlmostEqual(a['kp'], b['kp'], places=9)
            g = a['g']
            self.assertAlmostEqual(a['kp'], ((300 + 12000)*g['G0'] - 4000*g['G1'])*math.sqrt(math.pi*3.0), places=6)
        self.assertEqual(lin['k_equation'], '9B.203')
        # Eqs. 9B.210 / 9B.215: a uniform stress with crack-face pressure gives G0·(σ0 + pc)·√(πa [/Q]).
        ring = run(shape='360', depth=0.5, loading='polynomial', pressure=0, stress=[10000, 0, 0, 0, 0], crack_face_pressure=300)
        self.assertAlmostEqual(ring['points'][0]['kp'], ring['points'][0]['g']['G0']*10300*math.sqrt(math.pi*0.5), places=8)
        semi = run(shape='semi_elliptical', depth=0.5, half_length=2.0, loading='polynomial', pressure=0, stress=[10000, 0, 0, 0, 0], crack_face_pressure=300)
        q = 1 + 1.464*0.25**1.65
        for pt in semi['points']:
            self.assertAlmostEqual(pt['kp'], pt['g']['G0']*10300*math.sqrt(math.pi*0.5/q), places=8)
        self.assertEqual((ring['k_equation'], semi['k_equation']), ('9B.210', '9B.215'))


class ApiAndFigureTests(unittest.TestCase):
    def test_embedded_sphere_figures_9b24_9b25_and_versions(self):
        base = dict(unit_system='US', component='sphere', thickness=1.0, inside_radius=20.0, depth=0.1, d1=0.35, membrane_stress=10000, yield_strength=40000, toughness=80000)
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            ell = client.post('/api/embedded-crack', json={**base, 'shape': 'elliptical', 'half_length': 0.4}).json()
            self.assertEqual((ell['figure']['figure_figure'], ell['figure']['figure_pdf_page'], ell['solution'].split(' ')[0]), ('9B.25', 766, 'KSECCE'))
            inf = client.post('/api/embedded-crack', json={**base, 'shape': 'infinite', 'loading': 'polynomial', 'stress': [10000, 0, 0, 0, 0], 'membrane_stress': 0}).json()
            self.assertEqual((inf['figure']['figure_figure'], inf['solution'].split(' ')[0]), ('9B.24', 'KSECCL'))
            rev = client.post('/api/embedded-crack', json={**base, 'shape': 'elliptical', 'half_length': 0.4, 'd1': 0.65}).json()
            self.assertEqual(rev['figure']['figure_figure'], '9B.25'); self.assertIn('Figure 9B.4(b)', rev['figure']['svg'])
            r = client.post('/api/sphere-crack', json={**BASE, 'shape': 'semi_elliptical', 'depth': 0.5, 'half_length': 2.0})
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(len(r.json()['limits']), 11)
            versions = client.get('/api/development').json()['versions']
            self.assertEqual((versions['sphere_crack_calculator'], versions['flaw_figures']), ('1.1.0', '2.15.0'))


if __name__ == '__main__':
    unittest.main()
