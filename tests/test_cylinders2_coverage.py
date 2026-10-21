"""Annex 9B.5.7–9B.5.9, 9B.5.13–9B.5.15, 9C.5.7–9C.5.9, 9C.5.13–9C.5.15 and 9C.14 Tables 9C.3/9C.4 (0.98.8): the heavy-wall circumferential
reference stress, the 1 < Ri/t < 2 interpolation, the 9B.5.14.2(e) long-crack blend and the printed limits (PDF 549–553, 788–792, 799–800, 811–816)."""
import json
import math
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs import circumferential as cc
from backend.ffs.heavy_wall import HeavyWallUnavailable, lookup_f_ref_circumferential
from backend.ffs.models import CircumferentialRequest

BASE = dict(unit_system='US', yield_strength=40000, toughness=80000)


def run(**kw):
    return cc.circumferential(CircumferentialRequest(**{**BASE, **kw}))


class HeavyWallTableTests(unittest.TestCase):
    def test_tables_9c3_and_9c4_structure_and_printed_values(self):
        t3 = json.loads(Path('backend/ffs/data/table_9c_3_2021.json').read_text())
        t4 = json.loads(Path('backend/ffs/data/table_9c_4_2021.json').read_text())
        self.assertEqual((len(t3['nodes']), len(t4['nodes'])), (20, 140))
        self.assertEqual(t3['axes'], [[1.0, 1.5, 2.0, 2.5, 3.0], [0.2, 0.4, 0.6, 0.8]])
        self.assertEqual(t4['axes'][1], [0.03125, 0.0625, 0.125, 0.25, 0.5, 1.0, 2.0])
        nodes3 = {tuple(n['ratios']): n for n in t3['nodes']}
        self.assertEqual((nodes3[(1.0, 0.2)]['internal'], nodes3[(1.0, 0.2)]['external']), (1.163, 1.398))     # PDF 811, first row
        self.assertEqual((nodes3[(3.0, 0.8)]['internal'], nodes3[(3.0, 0.8)]['external']), (2.103, 1.332))     # PDF 811, last row
        nodes4 = {tuple(n['ratios']): n for n in t4['nodes']}
        self.assertEqual((nodes4[(1.0, 0.125, 0.2)]['internal'], nodes4[(1.0, 0.125, 0.2)]['external']), (1.172, 1.379))   # PDF 812
        self.assertEqual((nodes4[(1.0, 0.0625, 0.2)]['internal'], nodes4[(1.0, 0.0625, 0.2)]['external']), (None, 1.381))
        self.assertEqual((nodes4[(3.0, 2.0, 0.8)]['internal'], nodes4[(3.0, 2.0, 0.8)]['external']), (0.716, 0.908))       # PDF 816, last row
        self.assertEqual(sum(n['internal'] is None for n in t4['nodes']), 74); self.assertEqual(sum(n['external'] is None for n in t4['nodes']), 43)
        self.assertEqual({n['pdf_page'] for n in t4['nodes']}, {812, 813, 814, 815, 816})

    def test_lookup_interpolation_and_na_refusal(self):
        v, e = lookup_f_ref_circumferential('9C.3', {'t_over_ri': 1.0, 'a_over_t': 0.2})
        self.assertEqual(v, 1.163); self.assertEqual(e['column'], 'internal'); self.assertEqual(len(e['corners']), 1)
        v, _ = lookup_f_ref_circumferential('9C.3', {'t_over_ri': 1.25, 'a_over_t': 0.3})
        self.assertAlmostEqual(v, (1.163 + 1.202 + 0.904 + 0.904)/4, places=12)
        v, _ = lookup_f_ref_circumferential('9C.4', {'t_over_ri': 3.0, 'a_over_c': 2.0, 'a_over_t': 0.8}, 'outside')
        self.assertEqual(v, 0.908)
        with self.assertRaisesRegex(HeavyWallUnavailable, 'NA'):
            lookup_f_ref_circumferential('9C.4', {'t_over_ri': 1.0, 'a_over_c': 0.03125, 'a_over_t': 0.2})
        with self.assertRaisesRegex(HeavyWallUnavailable, 'outside Table 9C.3'):
            lookup_f_ref_circumferential('9C.3', {'t_over_ri': 0.5, 'a_over_t': 0.2})


class HeavyWallRouteTests(unittest.TestCase):
    def test_360_pressure_heavy_wall_and_interpolation(self):
        thick = run(shape='360', surface='inside', loading='pressure', inside_radius=1.0, thickness=1.0, depth=0.4, pressure=1000)
        self.assertEqual(thick['reference_stress']['branch'], 'heavy_wall_9c124 (Table 9C.3)')
        self.assertAlmostEqual(thick['reference_stress']['sigma_ref'], 1.202*1000, places=9)      # t/Ri = 1, a/t = 0.4, internal
        self.assertEqual(thick['solution'], 'KCSCCL1 / RCSCCL1')
        mid = run(shape='360', surface='inside', loading='pressure', inside_radius=1.5, thickness=1.0, depth=0.4, pressure=1000)
        ref = mid['reference_stress']
        self.assertEqual(ref['branch'], 'RCSCCL1 (1 < Ri/t < 2)'); self.assertAlmostEqual(ref['weight'], 0.5, places=12)
        self.assertAlmostEqual(ref['sigma_ref_ri_t_1'], 1.202*1000, places=9)
        self.assertAlmostEqual(ref['sigma_ref'], 0.5*ref['sigma_ref_ri_t_1'] + 0.5*ref['sigma_ref_ri_t_2'], places=9)
        # 0.99.2 (Codex R-09, EDR-C130): the upper endpoint is the complete σref of a cylinder with Ri = 2t at the entered t, a and p — the same value
        # the calculator gives at Ri/t = 2 — and the hand evaluation of Eqs. 9C.67–9C.75 for that cylinder; the midpoint follows.
        at2 = run(shape='360', surface='inside', loading='pressure', inside_radius=2.0, thickness=1.0, depth=0.4, pressure=1000)['reference_stress']['sigma_ref']
        self.assertAlmostEqual(ref['sigma_ref_ri_t_2'], at2, places=9)
        ri, t, a, p = 2.0, 1.0, 0.4, 1000.0; ro = ri + t
        sigma_ml = p*ri**2/(ro**2 - ri**2); sigma_mc = p*ri/t; sig_ml = sigma_ml*(ro**2 - ri**2)/(ro**2 - (ri + a)**2)
        u = 1.3807 - 0.2978*0.4 + (0.003*0.4 - 0.0154)*2.0
        self.assertAlmostEqual(at2, u*math.sqrt(((sigma_mc - sig_ml)**2 + sigma_mc**2 + sig_ml**2)/2), places=9)               # Mr = 0 under pressure alone
        self.assertAlmostEqual(ref['sigma_ref_ri_t_2'], 2155.4286478609663, places=6); self.assertAlmostEqual(ref['sigma_ref'], 1678.714323930483, places=6)   # independent anchors (Codex R-09)
        self.assertLess(ref['sigma_ref_entered_geometry_u_at_2'], ref['sigma_ref_ri_t_2'])                                   # the superseded EDR-C117 endpoint, disclosed
        out = run(shape='360', surface='outside', loading='pressure', inside_radius=1.5, thickness=1.0, depth=0.4, pressure=1000)['reference_stress']
        self.assertAlmostEqual(out['sigma_ref_ri_t_2'], 2206.616452436473, places=6); self.assertAlmostEqual(out['sigma_ref'], 1869.8082262182365, places=6)
        thin = run(shape='360', surface='inside', loading='pressure', inside_radius=2.0, thickness=1.0, depth=0.4, pressure=1000)
        self.assertEqual(thin['reference_stress']['branch'], 'RCSCCL1')
        with self.assertRaisesRegex(ValueError, 'pressure loading only'):
            run(shape='360', surface='inside', loading='pressure', inside_radius=1.5, thickness=1.0, depth=0.4, pressure=1000, axial_force=100)
        with self.assertRaisesRegex(ValueError, 'internal pressure only'):
            run(shape='360', surface='inside', loading='pressure', inside_radius=0.8, thickness=1.0, depth=0.4, pressure=1000, moment=50)
        with self.assertRaisesRegex(ValueError, 'polynomial stress'):
            run(shape='360', surface='inside', loading='polynomial', inside_radius=0.8, thickness=1.0, depth=0.4, stress=[100, 0, 0, 0, 0])

    def test_semi_elliptical_pressure_heavy_wall(self):
        r = run(shape='semi_elliptical', surface='outside', loading='pressure', inside_radius=0.5, thickness=1.0, depth=0.4, half_length=0.8, pressure=1000)
        self.assertEqual(r['reference_stress']['branch'], 'heavy_wall_9c124 (Table 9C.4)')
        v, _ = lookup_f_ref_circumferential('9C.4', {'t_over_ri': 2.0, 'a_over_c': 0.5, 'a_over_t': 0.4}, 'outside')
        self.assertAlmostEqual(r['reference_stress']['sigma_ref'], v*1000, places=9)
        self.assertEqual(next(l for l in r['limits'] if l['clause'].startswith('9C.5.13.2(c)'))['note'], 'applied')
        # Every "NA" node of Table 9C.4 is a crack longer than the circumference, which the K-side Table 9B.14 refuses first; the lookup refusal is tested above.
        with self.assertRaisesRegex(ValueError, '360°|NA'):
            run(shape='semi_elliptical', surface='inside', loading='pressure', inside_radius=0.9, thickness=1.0, depth=0.2, half_length=3.2, pressure=1000)


class LongCrackBlendTests(unittest.TestCase):
    def test_eqs_9b_191_9b_192_blend_is_continuous_and_tends_to_the_long_flaw(self):
        base = dict(shape='semi_elliptical', surface='inside', loading='pressure', inside_radius=10.0, thickness=1.0, depth=0.4, pressure=500)
        at_limit = run(**base, half_length=0.4/0.03125)
        just_below = run(**base, half_length=0.4/0.03125*1.0001)
        for a, b in zip(at_limit['points'], just_below['points']):
            self.assertAlmostEqual(a['g']['G0'], b['g']['G0'], delta=1e-3*abs(a['g']['G0']) + 1e-9)
        self.assertNotIn('long_crack', at_limit['coefficients']['table_9b_14_15'])
        self.assertIn('long_crack', just_below['coefficients']['table_9b_14_15'])
        # A thin, large cylinder keeps 2c inside the circumference at a/c = 0.004: the blend is w·table + (1 − w)·G^L·β^6 exactly (EDR-C116).
        wide = dict(shape='semi_elliptical', surface='inside', loading='pressure', inside_radius=1000.0, thickness=1.0, depth=0.4, pressure=500)
        very_long = run(**wide, half_length=0.4/0.004)
        w = 0.004/0.03125
        g_long, _ = cc.table_9b_11('inside', 0.001, 0.4)
        rows, _ = cc.table_9b_14_15('inside', 0.001, 0.03125, 0.4)
        deepest = next(p for p in very_long['points'] if p['position'] == 'deepest')
        tip = next(p for p in very_long['points'] if p['position'] == 'tip_0')
        self.assertAlmostEqual(deepest['g']['G0'], w*cc.poly(rows['a0'], 1.0) + (1 - w)*g_long[0], places=10)   # β = 1 at φ = π/2
        self.assertAlmostEqual(deepest['g']['G1'], w*cc.poly(rows['a1'], 1.0) + (1 - w)*g_long[1], places=10)
        self.assertAlmostEqual(tip['g']['G0'], w*cc.poly(rows['a0'], 0.0), places=10)                            # β = 0 at the tips: no long-flaw term
        self.assertEqual(very_long['coefficients']['table_9b_14_15']['long_crack']['equations'], ['9B.191', '9B.192'])
        self.assertIn('long-crack blend', next(l for l in very_long['limits'] if l['clause'] == '9B.5.14.2(d)(2)')['note'])
        with self.assertRaisesRegex(ValueError, 'no G5/G6'):
            run(**{**wide, 'loading': 'polynomial', 'pressure': 0, 'stress': [500, 0, 0, 0, 0], 'moment_x': 100}, half_length=0.4/0.004)


class LimitsAndApiTests(unittest.TestCase):
    def test_limits_listed_and_api(self):
        r = run(shape='360', surface='inside', loading='pressure', inside_radius=10.0, thickness=1.0, depth=0.4, pressure=500, moment=1e4)
        self.assertEqual([l['clause'] for l in r['limits']][:2], ['9B.5.7.2(c)(1)', '9B.5.7.2(c)(2)'])
        self.assertTrue(all(l['satisfied'] for l in r['limits']))
        semi = run(shape='semi_elliptical', surface='inside', loading='polynomial', inside_radius=10.0, thickness=1.0, depth=0.4, half_length=1.0,
                   stress=[500, -100, 0, 0, 0], moment_x=1e4)
        self.assertEqual(next(l for l in semi['limits'] if l['clause'] == '9B.5.14.2(g)/(h)')['note'], 'moments entered')
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            body = {**BASE, 'shape': 'semi_elliptical', 'surface': 'inside', 'loading': 'pressure', 'inside_radius': 10.0, 'thickness': 1.0, 'depth': 0.4,
                    'half_length': 1.0, 'pressure': 500}
            out = client.post('/api/circumferential-crack', json=body).json()
            self.assertEqual(out['calculator_version'], '1.1.0'); self.assertTrue(out['limits'])
            self.assertEqual(client.get('/api/development').json()['versions']['circumferential_crack_calculator'], '1.1.0')


if __name__ == '__main__':
    unittest.main()
