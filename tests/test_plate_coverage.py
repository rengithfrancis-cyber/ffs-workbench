"""Annex 9B.3 / 9C.3 plates (0.98.5): Table 9B.3 fits, Eqs. 9B.41/9B.42 and 9B.46/9B.47, the 9B.3.4.2(d) shell modification, the 9B.3.6
closed-form weight function, the printed limits and the embedded-crack figures (PDF 528–538, 583, 749–752, 781–783)."""
import math
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs import plate as pl
from backend.ffs.cylinder_tables import lookup_coefficients
from backend.ffs.models import EmbeddedRequest, PlateRequest, WeightFunctionRequest
from backend.ffs.weight_function import plate_closed_form_coefficients, weight_function, wf_integrate

BASE = dict(unit_system='US', thickness=1.0, yield_strength=40000, toughness=80000)


def run(**kw):
    return pl.plate(PlateRequest(**{**BASE, **kw}))


class Table9B3Tests(unittest.TestCase):
    def test_eq_9b_44_and_9b_45_by_hand(self):
        at, ac = 0.4, 0.5
        g = pl.g_table_9b_3(at, ac)
        y = ac/2
        c = pl.TABLE_9B_3['surface']['G0']
        num = c[0] + c[2]*at + c[4]*y + c[6]*at**2 + c[8]*y**2 + c[10]*at*y
        den = 1 + c[1]*at + c[3]*y + c[5]*at**2 + c[7]*y**2 + c[9]*at*y
        self.assertAlmostEqual(g['surface'][0], num/den, places=14)                                    # 9B.44
        c = pl.TABLE_9B_3['deepest']['G2']
        ln = math.log(y)
        self.assertAlmostEqual(g['deepest'][2], c[0] + c[1]*at + c[2]*ln + c[3]*at**2 + c[4]*ln**2 + c[5]*at*ln + c[6]*at**3 + c[7]*ln**3 + c[8]*at*ln**2 + c[9]*at**2*ln, places=14)  # 9B.45
        self.assertEqual([len(v) for v in pl.TABLE_9B_3['surface'].values()] + [len(v) for v in pl.TABLE_9B_3['deepest'].values()], [11]*10)
        self.assertEqual(pl.TABLE_9B_3['deepest']['G0'][:3], [0.79807, 0.041621, -0.55195])
        self.assertEqual(pl.TABLE_9B_3['surface']['G4'][10], 0.074990)
        with self.assertRaisesRegex(ValueError, 'Table 9B.3 covers'):
            pl.g_table_9b_3(0.4, 0.15)

    def test_table_9b_3_agrees_with_table_9b_12_at_t_over_ri_zero(self):
        # Two source routes for the same coefficients (9B.3.5.2(c) and note (h)); the fits are stated to be within 3 % of the XI data
        # and Table 9B.12 at t/Ri = 0 is a different fit of the same geometry. Observed in 0.98.5: deepest G0/G1 within 10 %, surface G0
        # within 9 % for 0.2 ≤ a/t ≤ 0.8 and 0.2 ≤ a/c ≤ 1.0 (EDR-C109).
        for at in (0.2, 0.4, 0.6, 0.8):
            for ac in (0.2, 0.4, 0.6, 0.8, 1.0):
                g = pl.g_table_9b_3(at, ac)
                a0, a1, _ = lookup_coefficients('inside', {'t_over_ri': 0.0, 'a_over_c': ac, 'a_over_t': at})
                with self.subTest(at=at, ac=ac):
                    self.assertAlmostEqual(g['deepest'][0]/sum(a0), 1, delta=0.10)
                    self.assertAlmostEqual(g['deepest'][1]/sum(a1), 1, delta=0.10)
                    self.assertAlmostEqual(g['surface'][0]/a0[0], 1, delta=0.09)
                    self.assertGreater(g['surface'][1], 0); self.assertGreater(g['deepest'][4], 0)

    def test_kpsce2_routes_and_eqs_9b_46_9b_47(self):
        table = run(shape='semi_elliptical', loading='polynomial', depth=0.4, half_length=0.8, stress=[20000, -5000, 0, 0, 0], coefficients='table_9b_3')
        self.assertIn('table_9b_3', table['coefficients']); self.assertEqual(table['coefficient_source'], 'table_9b_3')
        g = pl.g_table_9b_3(0.4, 0.5)
        self.assertEqual([table['points'][0]['g'][f'G{i}'] for i in range(5)], g['deepest'])
        default = run(shape='semi_elliptical', loading='polynomial', depth=0.4, half_length=0.8, stress=[20000, -5000, 0, 0, 0])
        self.assertIn('table_9b_12_t_over_ri_0', default['coefficients']); self.assertEqual(default['coefficient_source'], 'note_h_table_9b_12')
        self.assertAlmostEqual(table['points'][0]['kp']/default['points'][0]['kp'], 1, delta=0.10)
        # a/c < 0.2: G0/G1 from the KPSCE1 factors (Eqs. 9B.46/9B.47), G2-G4 from 9B.14.3.
        narrow = run(shape='semi_elliptical', loading='polynomial', depth=0.3, half_length=3.0, stress=[20000, 0, 0, 0, 0], coefficients='table_9b_3')
        self.assertTrue(narrow['coefficients'].get('eqs_9b_46_9b_47'))
        fw = pl.width_factor(3.0, 0.3, 1.0, None)
        g0, g1 = pl.g_from_newman_raju(0.3, 3.0, 1.0, math.pi/2, fw)
        nr = pl.newman_raju(0.3, 3.0, 1.0, math.pi/2, fw)
        self.assertAlmostEqual(g0, nr['mm']/fw, places=14); self.assertAlmostEqual(g1, (1/0.3)*((nr['mm'] - nr['mb'])/2)/fw, places=14)
        self.assertAlmostEqual(narrow['points'][0]['g']['G0'], g0, places=14)
        # a/c > 1 with the Table 9B.3 option and a residual term: falls back to note (h) with a note.
        wide = run(shape='semi_elliptical', depth=0.3, half_length=0.2, membrane_stress=10000, residual_profile=[5000, 0, 0, 0, 0], coefficients='table_9b_3')
        self.assertIn('table_9b_12_t_over_ri_0', wide['coefficients']); self.assertTrue(any('a/c > 1' in n for n in wide['notes']))


class KPSCE1Tests(unittest.TestCase):
    def test_eqs_9b_41_and_9b_42_width_factor(self):
        a, c, t, w = 0.3, 1.2, 1.0, 4.0
        for phi in (0.0, math.pi/2):
            fb = 1 + 0.38*(a/c)*(a/t)*(c/w)**2*math.cos(phi)
            expected = fb*math.sqrt(1/math.cos(math.pi*c/(2*w)*math.sqrt((a/t)*(1 - 0.6*math.sin(phi)))))
            self.assertAlmostEqual(pl.width_factor_membrane(c, a, t, w, phi), expected, places=14)
        r = run(shape='semi_elliptical', depth=a, half_length=c, half_width=w, membrane_stress=20000, bending_stress=4000, width_correction='eq_9b_41')
        base = run(shape='semi_elliptical', depth=a, half_length=c, half_width=w, membrane_stress=20000, bending_stress=4000)
        fw = pl.width_factor(c, a, t, w)
        for p, phi in zip(r['points'], (math.pi/2, 0.0)):
            fwm = pl.width_factor_membrane(c, a, t, w, phi)
            self.assertAlmostEqual(p['g']['fwm'], fwm, places=14)
            nr = pl.newman_raju(a, c, t, phi, fw)
            self.assertAlmostEqual(p['kp'], (nr['mm']/fw*fwm*20000 + nr['mb']*4000)*math.sqrt(math.pi*a/r['q']), places=9)
        self.assertNotEqual(r['points'][0]['kp'], base['points'][0]['kp'])
        self.assertEqual(r['width_correction'], 'eq_9b_41')
        with self.assertRaisesRegex(ValueError, '9B.3.4.2\\(e\\)'):
            run(shape='semi_elliptical', depth=a, half_length=c, membrane_stress=20000, width_correction='eq_9b_41')
        with self.assertRaisesRegex(ValueError, 'needs the plate half-width'):
            pl.width_factor_membrane(c, a, t, None, 0.0)

    def test_shell_modification_9b_3_4_2_d(self):
        from backend.ffs.stress_analysis import ms_net_section, mt_cylinder_longitudinal, shell_parameter_depth
        a, c, t, ri = 0.3, 1.2, 1.0, 30.0
        r = run(shape='semi_elliptical', depth=a, half_length=c, membrane_stress=20000, bending_stress=4000, crack_face_pressure=500,
                shell='cylinder_longitudinal', inside_radius=ri)
        lam_a = shell_parameter_depth(c, ri, a)
        ms = ms_net_section(a/t, mt_cylinder_longitudinal(lam_a, 'fit'))
        self.assertAlmostEqual(r['coefficients']['shell_correction']['ms'], ms, places=14)
        base = run(shape='semi_elliptical', depth=a, half_length=c, membrane_stress=20000, bending_stress=4000, crack_face_pressure=500)
        for p, b in zip(r['points'], base['points']):
            self.assertAlmostEqual(p['g']['Mm'], b['g']['Mm']*ms, places=12); self.assertEqual(p['g']['Ms'], ms)
        self.assertAlmostEqual(r['reference_stress']['pm'], 20000*ms, places=9)   # EDR-C111
        self.assertTrue(any('9B.3.4.2(d)' in n for n in r['notes']))
        poly = run(shape='semi_elliptical', loading='polynomial', depth=a, half_length=c, stress=[20000, 0, 0, 0, 0], shell='sphere', inside_radius=ri)
        self.assertIn('Ms', poly['points'][0]['g'])
        with self.assertRaisesRegex(ValueError, 'Ri/t > 10'):
            run(shape='semi_elliptical', depth=a, half_length=c, membrane_stress=20000, shell='cylinder_circumferential', inside_radius=8.0)
        with self.assertRaisesRegex(ValueError, 'leave the half-width blank'):
            run(shape='semi_elliptical', depth=a, half_length=c, half_width=5.0, membrane_stress=20000, shell='sphere', inside_radius=ri)
        with self.assertRaises(ValueError):
            PlateRequest(**{**BASE, 'shape': 'through_wall', 'half_length': 1.0, 'shell': 'sphere', 'inside_radius': ri})

    def test_limits_recorded_for_every_plate_solution(self):
        semi = run(shape='semi_elliptical', depth=0.3, half_length=1.2, half_width=4.0, membrane_stress=20000)
        clauses = {l['clause'] for l in semi['limits']}
        self.assertTrue({'9B.3.4.2(b)(1)', '9B.3.4.2(b)(2)', '9B.3.4.2(b)(3)', '9B.3.4.2(b)(4)', '9B.3.4.2(b)(5)', '9B.3.4.2(c)', '9B.3.4.2(d)', '9C.3.4.2(c)-(e)'} <= clauses)
        self.assertTrue(all(l['satisfied'] for l in semi['limits']))
        self.assertEqual(next(l for l in semi['limits'] if l['clause'] == '9B.3.4.2(b)(4)')['value'], 1.2/4.0)
        poly = run(shape='semi_elliptical', loading='polynomial', depth=0.3, half_length=1.2, stress=[20000, 0, 0, 0, 0])
        self.assertIn('9B.3.5.2(f)(2)', {l['clause'] for l in poly['limits']})
        infinite = run(shape='infinite', loading='polynomial', depth=0.3, stress=[20000, 0, 0, 0, 0])
        self.assertEqual([l['clause'] for l in infinite['limits']][:2], ['9B.3.2.2(d)', '9B.3.2.2(e)'])
        through = run(shape='through_wall', half_length=1.0, half_width=3.0, membrane_stress=20000)
        self.assertEqual(through['limits'][0]['clause'], '9B.3.1.2(b)'); self.assertAlmostEqual(through['limits'][0]['value'], 1/3)
        restrained = run(shape='semi_elliptical', depth=0.6, half_length=1.2, membrane_stress=20000, restraint='bending_restraint')
        self.assertIn('justify the restraint', next(l for l in restrained['limits'] if l['clause'] == '9C.3.4.2(c)-(e)')['note'])


class ClosedFormWeightFunctionTests(unittest.TestCase):
    def test_eqs_9b_49_to_9b_70_by_hand(self):
        a, c, t = 0.4, 1.0, 1.0
        k = plate_closed_form_coefficients(a, c, t)
        at, ac = 0.4, 0.4
        q = 1 + 1.464*ac**1.65
        b0, b1, b2 = 1.10190 - 0.019863*ac - 0.043588*ac**2, 4.32489 - 14.9372*ac + 19.4389*ac**2 - 8.52318*ac**3, -3.03329 + 9.96083*ac - 12.582*ac**2 + 5.3462*ac**3     # 9B.56, errata 23-879 item 7
        y0 = b0 + b1*at**2 + b2*at**4
        a0, a1, a2 = 0.456128 - 0.114206*ac - 0.046523*ac**2, 3.022 - 10.8679*ac + 14.94*ac**2 - 6.8537*ac**3, -2.28655 + 7.88771*ac - 11.0675*ac**2 + 5.16354*ac**3
        y1 = a0 + a1*at**2 + a2*at**4
        m1 = math.pi/math.sqrt(2*q)*(4*y0 - 6*y1) - 24/5
        self.assertAlmostEqual(k['deepest']['m1'], m1, places=12); self.assertEqual(k['deepest']['m2'], 3.0)
        self.assertAlmostEqual(k['deepest']['m3'], 2*(math.pi/math.sqrt(2*q)*y0 - m1 - 4), places=12)
        f0 = (1.14326 + 0.0175996*at + 0.501001*at**2)*ac**(0.458320 - 0.102985*at - 0.398175*at**2)
        f1 = (0.976770 - 0.131975*at + 0.484875*at**2)*ac**(0.448863 - 0.173295*at - 0.267775*at**2)
        n1 = math.pi/math.sqrt(4*q)*(30*f1 - 18*f0) - 8
        n2 = math.pi/math.sqrt(4*q)*(60*f0 - 90*f1) + 15
        self.assertAlmostEqual(k['surface']['m1'], n1, places=12); self.assertAlmostEqual(k['surface']['m2'], n2, places=12)
        self.assertAlmostEqual(k['surface']['m3'], -(1 + n1 + n2), places=12)
        # The weight function integrates a uniform stress to Y0·√(πa/Q)·… consistently: G0 from the closed form is close to the table route.
        root = math.sqrt(math.pi*a/q)
        g0 = wf_integrate([(0.0, 1.0), (1.0, 1.0)], a, t, {x: k['deepest'][x] for x in ('m1', 'm2', 'm3')}, True)/root
        a0_, _, _ = lookup_coefficients('inside', {'t_over_ri': 0.0, 'a_over_c': ac, 'a_over_t': at})
        self.assertAlmostEqual(g0/sum(a0_), 1, delta=0.05)

    def test_closed_form_route_in_the_calculator(self):
        base = dict(unit_system='US', family='plate_semi', thickness=1.0, depth=0.4, half_length=1.0, stress_points=[[0, 20000], [1, 5000]],
                    yield_strength=40000, toughness=80000)
        table = weight_function(WeightFunctionRequest(**base))
        closed = weight_function(WeightFunctionRequest(**base, plate_coefficients='closed_form'))
        self.assertIn('closed_form_9b_3_6', closed['coefficients'] if 'coefficients' in closed else closed['lookups'])
        for p, q in zip(closed['points'], table['points']):
            self.assertAlmostEqual(p['kp']/q['kp'], 1, delta=0.15)   # two source routes (EDR-C112); observed up to 31 % at a/t = 0.8
        self.assertTrue(any('9B.3.6 weight function' in n for n in closed['notes']))
        with self.assertRaisesRegex(ValueError, '9B.3.6.2\\(b\\)\\(2\\)'):
            weight_function(WeightFunctionRequest(**{**base, 'half_length': 8.0}, plate_coefficients='closed_form'))
        with self.assertRaisesRegex(ValueError, '9B.3.6.2\\(b\\)\\(1\\)'):
            weight_function(WeightFunctionRequest(**{**base, 'depth': 0.9}, plate_coefficients='closed_form'))


class EmbeddedCoverageTests(unittest.TestCase):
    def test_limits_and_reversed_field(self):
        base = dict(unit_system='US', component='plate', shape='elliptical', loading='membrane_bending', thickness=1.0, depth=0.1, half_length=0.4,
                    membrane_stress=20000, bending_stress=3000, yield_strength=40000, toughness=80000)
        from backend.ffs.embedded import embedded
        r = embedded(EmbeddedRequest(**base, d1=0.4))
        self.assertFalse(r['reversed_field'])
        clauses = [l['clause'] for l in r['limits']]
        self.assertIn('9B.3.8.2(d)(1)', clauses); self.assertIn('9B.3.8.2(b)/(c)', clauses)
        self.assertTrue(all(l['satisfied'] for l in r['limits']))
        rev = embedded(EmbeddedRequest(**base, d1=0.7))
        self.assertTrue(rev['reversed_field'])
        self.assertEqual(next(l for l in rev['limits'] if l['clause'].startswith('9B.3.7.2(d)(2)'))['note'], 'applied')

    def test_api_figures_9b_4_9b_5_9b_6(self):
        base = dict(unit_system='US', component='plate', shape='elliptical', loading='membrane_bending', thickness=1.0, depth=0.1, half_length=0.4,
                    membrane_stress=20000, bending_stress=-3000, yield_strength=40000, toughness=80000)
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            plain = client.post('/api/embedded-crack', json={**base, 'd1': 0.4}).json()
            self.assertEqual(plain['figure']['figure_figure'], '9B.3(a)')
            self.assertIn('Figures 9B.5/9B.6: negative σb', plain['figure']['svg'])
            rev = client.post('/api/embedded-crack', json={**base, 'd1': 0.7}).json()
            self.assertEqual(rev['figure']['figure_figure'], '9B.4'); self.assertIn('Figure 9B.4(b)', rev['figure']['svg'])
            poly = client.post('/api/embedded-crack', json={**base, 'd1': 0.4, 'loading': 'polynomial', 'membrane_stress': 0, 'bending_stress': 0,
                                                              'stress': [20000, 0, 0, 0, 0]}).json()
            self.assertNotIn('Figures 9B.5/9B.6', poly['figure']['svg'])
            self.assertEqual(client.get('/api/development').json()['versions']['flaw_figures'], '2.15.0')   # 2.15.0 (0.99.31): printed-page caption
            plate = client.post('/api/plate-crack', json={**BASE, 'shape': 'semi_elliptical', 'depth': 0.3, 'half_length': 1.2, 'membrane_stress': 20000,
                                                           'shell': 'sphere', 'inside_radius': 40.0}).json()
            self.assertEqual(plate['shell'], 'sphere'); self.assertTrue(plate['limits'])


if __name__ == '__main__':
    unittest.main()
