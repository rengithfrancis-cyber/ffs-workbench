"""Annex 9B.5.1–9B.5.6 / 9C.5.1–9C.5.6 (0.98.7): the printed limits recorded with every through-wall and infinite-crack result, and the
linear (first-order polynomial) forms Eqs. 9B.158/9B.163 as the identity with the membrane/bending forms (PDF 545–548, 785–788)."""
import math
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.infinite_crack import infinite_crack
from backend.ffs.models import InfiniteCrackRequest, ThroughWallRequest
from backend.ffs.through_wall import influence, through_wall

TW = dict(unit_system='US', inside_radius=60.0, thickness=1.0, half_length=1.5, yield_strength=40000, toughness=80000)
INF = dict(unit_system='US', inside_radius=60.0, thickness=1.0, depth=0.4, pressure=275, yield_strength=40000, toughness=80000)


class ThroughWallLimitsTests(unittest.TestCase):
    def test_longitudinal_limits_and_forms(self):
        r = through_wall(ThroughWallRequest(**TW, loading='pressure', pressure=275))
        clauses = [l['clause'] for l in r['limits']]
        self.assertEqual(clauses, ['9B.5.1.2(b)', '9B.5.1.1', '9C.5.1.2(b)', '9C.5.1.2(c)'])
        self.assertTrue(all(l['satisfied'] for l in r['limits']))
        self.assertAlmostEqual(r['limits'][0]['value'], r['lambda'])
        self.assertEqual(r['limits'][1]['note'], 'pressure form')
        mb = through_wall(ThroughWallRequest(**TW, loading='membrane_bending', membrane_stress=12000, bending_stress=3000))
        self.assertEqual(mb['limits'][1]['note'], 'membrane and bending form')

    def test_eq_9b_158_linear_form_equals_eq_9b_157(self):
        # σ(x) = σ0 + σ1·x/t: K = [(σ0 + pc)G0 + σ1 G1]√(πc) (Eq. 9B.158) equals the membrane/bending form with σm = σ0 + σ1/2, σb = −σ1/2.
        s0, s1 = 15000.0, -4000.0
        linear = through_wall(ThroughWallRequest(**TW, loading='membrane_bending', linear_stress=[s0, s1]))
        self.assertIn('linear form entered', linear['limits'][1]['note'])
        for p in linear['points']:
            g, _ = influence(p['surface'], 1/60, linear['lambda'], 'longitudinal')
            self.assertAlmostEqual(p['kp'], (s0*g['G0'] + s1*g['G1'])*math.sqrt(math.pi*1.5), places=8)   # 9B.158
        direct = through_wall(ThroughWallRequest(**TW, loading='membrane_bending', membrane_stress=s0 + s1/2, bending_stress=-s1/2))
        for a, b in zip(linear['points'], direct['points']):
            self.assertAlmostEqual(a['kp'], b['kp'], places=9)

    def test_circumferential_limits_and_eq_9b_163(self):
        base = dict(TW, orientation='circumferential', inside_radius=10.0, half_length=2.0)
        r = through_wall(ThroughWallRequest(**base, loading='pressure', pressure=500, axial_force=1000, moment=2e5))
        clauses = [l['clause'] for l in r['limits']]
        self.assertIn('9B.5.2.2(c) / 9B.5.3.2(c)', clauses); self.assertIn('9C.5.3.2(b)', clauses)
        self.assertEqual(next(l for l in r['limits'] if l['clause'] == '9C.5.3.2(b)')['note'], 'RCTCC2 term added')
        self.assertTrue(all(l['satisfied'] for l in r['limits']))
        theta = next(l for l in r['limits'] if l['clause'].startswith('θ'))
        self.assertAlmostEqual(theta['value'], 2.0/10.5/math.pi, places=12)
        s0, s1 = 9000.0, 2000.0
        linear = through_wall(ThroughWallRequest(**base, loading='membrane_bending', linear_stress=[s0, s1]))
        for p in linear['points']:
            g, _ = influence(p['surface'], 0.1, linear['lambda'], 'circumferential')
            self.assertAlmostEqual(p['kp'], (s0*g['G0'] + s1*g['G1'])*math.sqrt(math.pi*2.0), places=8)   # 9B.163
        no_moment = through_wall(ThroughWallRequest(**base, loading='pressure', pressure=500))
        self.assertEqual(next(l for l in no_moment['limits'] if l['clause'] == '9C.5.3.2(b)')['note'], 'RCTCC1 used')


class InfiniteCrackLimitsTests(unittest.TestCase):
    def test_limits_for_pressure_and_polynomial(self):
        r = infinite_crack(InfiniteCrackRequest(**INF))
        self.assertEqual([l['clause'] for l in r['limits']][:2], ['9B.5.4.2(c)(1)', '9B.5.4.2(c)(2)'])
        self.assertTrue(all(l['satisfied'] for l in r['limits']))
        self.assertEqual(r['limits'][4]['value'], 'shell_9c64')
        heavy = infinite_crack(InfiniteCrackRequest(**{**INF, 'inside_radius': 0.5, 'thickness': 1.0, 'depth': 0.4}))
        self.assertEqual(heavy['limits'][4]['value'], 'heavy_wall_9c124')
        self.assertTrue(heavy['limits'][1]['satisfied'])
        poly = infinite_crack(InfiniteCrackRequest(**{**INF, 'pressure': 0, 'loading': 'polynomial', 'stress': [20000, -5000, 0, 0, 0]}))
        self.assertEqual(poly['limits'][3]['note'], 'supplied by the engineer, not fitted here')
        self.assertEqual(poly['limits'][4]['value'], 'shell_9c64_polynomial')

    def test_api_versions_and_figures(self):
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            tw = client.post('/api/through-wall', json={**TW, 'loading': 'pressure', 'pressure': 275}).json()
            self.assertEqual(tw['calculator_version'], '1.2.0'); self.assertTrue(tw['limits'])
            circ = client.post('/api/through-wall', json={**TW, 'orientation': 'circumferential', 'inside_radius': 10.0, 'loading': 'pressure', 'pressure': 500}).json()
            self.assertTrue(circ['limits'])
            inf = client.post('/api/infinite-crack', json=INF).json()
            self.assertEqual(inf['calculator_version'], '1.2.0'); self.assertTrue(inf['limits'])
            # The tool screens draw the code figures from the figure catalogue (Figures 9B.11–9B.13).
            from backend.figures import selection
            self.assertEqual(selection(method='KCTCL', crack_type='through_wall')['figure_figure'], '9B.11')
            self.assertEqual(selection(method='KCTCC1', crack_type='through_wall', orientation='circumferential')['figure_figure'], '9B.12')
            self.assertEqual(selection(method='KCSCLL1', crack_length='infinite')['figure_figure'], '9B.13')
            versions = client.get('/api/development').json()['versions']
            self.assertEqual((versions['through_wall_calculator'], versions['infinite_crack_calculator']), ('1.2.0', '1.2.0'))


if __name__ == '__main__':
    unittest.main()
