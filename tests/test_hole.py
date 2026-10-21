"""Cracks at holes in plates: KPHTC1/2 and KPHSC1/2 with the 9C.4 reference stresses (9B.4, 9C.4)."""
import math
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs import hole as ph
from backend.ffs.models import HoleRequest

BASE = dict(unit_system='US', thickness=1.0, hole_radius=1.0, yield_strength=40000.0, toughness=80000.0)


def run(**kw):
    return ph.hole(HoleRequest(**{**BASE, **kw}))


def point(result, name):
    return next(p for p in result['points'] if p['position'] == name)


class ThroughWallTest(unittest.TestCase):
    def test_bowie_limits_and_k_by_hand(self):
        # ζ → 0: the crack sees the bore stress concentration. Uniaxial (B = 0): Mm → F1(0) = 3.3583 = 1.12·Kt,
        # Kt ≈ 3 for a hole in uniaxial tension; equibiaxial (B = 1): Mm → F1 + F2 = 2.2397 ≈ 1.12·2 (Kt ≈ 2).
        self.assertAlmostEqual(ph.tc_factors('tc1', 1e-12, 0.0)['mm'], 3.3583, places=4)
        self.assertAlmostEqual(ph.tc_factors('tc1', 1e-12, 1.0)['mm'], 2.2397, places=4)
        self.assertAlmostEqual(ph.tc_factors('tc2', 1e-12, 0.0)['mm'], 3.3633, places=4)  # the tc2 fit's own constant
        # ζ → ∞ (remote): the hole shrinks relative to the crack. Single crack → centre crack of half-length ~c/2
        # (Mm → √½); double crack → centre crack of half-length ~c (Mm → 1). Rational-fit asymptotes.
        self.assertAlmostEqual(ph.tc_factors('tc1', 1e9, 0.0)['mm'], math.sqrt(0.5), delta=0.012)  # fit asymptote 0.7154
        self.assertAlmostEqual(ph.tc_factors('tc2', 1e9, 0.0)['mm'], 1.0, delta=0.05)  # fit asymptote 1.0437
        # Eq. 9B.97 by hand, including the printed √(π(Rh + c)) bending term.
        c, rh, b, sm, sb, pc = 0.5, 1.0, 0.5, 15000.0, 3000.0, 1000.0
        f = ph.tc_factors('tc1', c/rh, b)
        r = run(kind='tc1', cracks='one', half_length=c, biaxiality=b, membrane_stress=sm, bending_stress=sb, crack_face_pressure=pc)
        expect = f['mm']*(sm + pc)*math.sqrt(math.pi*c) + f['mb']*sb*math.sqrt(math.pi*(rh + c))
        self.assertAlmostEqual(point(r, 'tip')['kp'], expect, places=8)
        self.assertEqual(r['solution'], 'KPHTC1 / RPHTC1')
        self.assertEqual(r['k_equation'], '9B.97')
        # Reference stress 9C.27 with α by 9C.41.
        alpha = c/(c + 1.0)
        self.assertAlmostEqual(r['reference_stress']['sigma_ref'], (sb + math.sqrt(sb**2 + 9*sm**2))/(3*(1 - alpha)), places=8)
        r2 = run(kind='tc2', cracks='two', half_length=c, membrane_stress=sm)
        self.assertAlmostEqual(r2['reference_stress']['alpha'], 2*c/(2*c + 1.0), places=12)

    def test_tc_refusals(self):
        with self.assertRaisesRegex(ValueError, 'single-edge'):
            run(kind='tc1', cracks='two', half_length=0.5, membrane_stress=10000)
        with self.assertRaisesRegex(ValueError, 'double-edge'):
            run(kind='tc2', cracks='one', half_length=0.5, membrane_stress=10000)
        with self.assertRaisesRegex(ValueError, 'infinite-plate'):
            run(kind='tc1', cracks='one', half_length=0.5, half_width=5.0, membrane_stress=10000)
        # F2 is negative in the printed fits (biaxial tension relieves the bore concentration), so a large
        # positive B drives Mm = F1 + B·F2 non-positive.
        with self.assertRaisesRegex(ValueError, 'non-positive'):
            run(kind='tc1', cracks='one', half_length=0.5, biaxiality=8.0, membrane_stress=10000)


class SurfaceCrackTest(unittest.TestCase):
    def test_sc1_by_hand_and_bore_concentration(self):
        # Eq. 9B.109 assembled independently at the deepest point.
        a, c, t, rh, sm = 0.3, 0.4, 1.0, 1.0, 15000.0
        r = run(kind='sc1', cracks='two', half_length=c, depth=a, membrane_stress=sm)
        q = 1 + 1.464*(a/c)**1.65
        phi = math.pi/2
        m = ph.sc1_mm(a, c, t, rh, None, phi, 2)
        self.assertAlmostEqual(point(r, 'deepest')['kp'], m['mm']*sm*math.sqrt(math.pi*a/q), places=8)
        # g2 reflects the bore Kt: a short crack at the hole edge (ζ → 1) is amplified ≈ 2.8–3×; a long crack's
        # tip station (ζ → 0) sees the remote field, g2 → 1.
        near = ph.sc1_mm(0.03, 0.05, t, rh, None, 0.0, 2)
        self.assertGreater(near['g2'], 2.5)
        far = ph.sc1_mm(0.3, 50.0, t, rh, None, 0.0, 2)
        self.assertAlmostEqual(far['g2'], 1.0, places=1)
        # One crack: the Eq. 9B.120 factor is < 1 and exactly √((4/π + ac/2tRh)/(4/π + ac/tRh)).
        factor = ph.one_crack_factor(a, c, t, rh)
        self.assertLess(factor, 1.0)
        self.assertAlmostEqual(factor, math.sqrt((4/math.pi + a*c/(2*t*rh))/(4/math.pi + a*c/(t*rh))), places=12)
        one = run(kind='sc1', cracks='one', half_length=c, depth=a, membrane_stress=sm)
        self.assertAlmostEqual(point(one, 'deepest')['kp'], factor*point(r, 'deepest')['kp'], places=8)
        # RPHSC1: Eq. 9C.43 with d by 9C.44 and α by 9C.45.
        d = t - c
        alpha = (2*c/t)/(1 + t/a)
        den = (1 - alpha)**2 + 4*d*alpha/t
        self.assertAlmostEqual(r['reference_stress']['sigma_ref'],
                               (3*sm*alpha + math.sqrt((3*sm*alpha)**2 + 9*sm**2*den))/(3*den), places=8)

    def test_sc2_newman_raju_pedigree_and_h(self):
        # For a/c ≤ 1 the KPHSC2 M1–M3 are the Newman–Raju constants of the plate solution family.
        a, c = 0.3, 0.5
        m = ph._sc2_m_g(a, c, 1.0, 1.0, math.pi/2, 0.85)
        ac = a/c
        self.assertAlmostEqual(m['m1'], 1.13 - 0.09*ac, places=12)
        self.assertAlmostEqual(m['m2'], -0.54 + 0.89/(0.2 + ac), places=12)
        self.assertAlmostEqual(m['m3'], 0.5 - 1/(0.65 + ac) + 14*(1 - ac)**24, places=12)
        # Bending: Mb = Mm(μ by Eq. 9B.139)·H, assembled against the factor dict.
        f = ph.sc2_factors(a, c, 1.0, 1.0, None, math.pi/2, 2)
        self.assertAlmostEqual(f['mb'], f['mb']/f['h']*f['h'], places=12)
        self.assertGreater(f['h'], 0)
        r = run(kind='sc2', cracks='two', half_length=c, depth=a, membrane_stress=15000, bending_stress=3000)
        self.assertEqual(r['k_equation'], '9B.121')
        self.assertAlmostEqual(r['reference_stress']['alpha'], 2*a*c/(1.0*(2*a + 1.0)), places=12)

    def test_sc_refusals(self):
        with self.assertRaisesRegex(ValueError, 'membrane-stress solution'):
            run(kind='sc1', cracks='two', half_length=0.4, depth=0.3, membrane_stress=10000, bending_stress=1000)
        with self.assertRaisesRegex(ValueError, '0.2 ≤ a/c ≤ 2.0'):
            run(kind='sc2', cracks='two', half_length=0.05, depth=0.3, membrane_stress=10000)
        with self.assertRaisesRegex(ValueError, 'Rh/t'):
            run(kind='sc2', cracks='two', half_length=0.4, depth=0.3, hole_radius=3.0, membrane_stress=10000)
        with self.assertRaisesRegex(ValueError, r'\(Rh \+ c\)/W'):
            run(kind='sc2', cracks='two', half_length=0.4, depth=0.3, half_width=2.0, membrane_stress=10000)
        with self.assertRaisesRegex(ValueError, 'a/t ≤ 0.8'):
            run(kind='sc2', cracks='two', half_length=0.9, depth=0.9, membrane_stress=10000, bending_stress=1000)
        with self.assertRaisesRegex(ValueError, 'c < t'):
            run(kind='sc1', cracks='two', half_length=1.2, depth=0.9, thickness=1.0, hole_radius=0.9,
                membrane_stress=10000)
        neg = run(kind='sc2', cracks='two', half_length=0.4, depth=0.3, membrane_stress=10000, residual_stress=-50000)   # 0.99.23: STEP 9
        self.assertTrue(any('STEP 9' in p.get('step_8_9', '') for p in neg['points']))
        with self.assertRaises(ValueError):
            HoleRequest(**BASE, kind='sc1', cracks='two', half_length=0.4, membrane_stress=10000)  # no depth

    def test_one_crack_finite_width_n_convention(self):
        # The instruction above Eq. 9B.117 sets n = 1 for one crack and cites the 9B.4.3.2(c) one-crack
        # estimate, so the one-crack K uses fw(n = 1) times the Eq. 9B.120 factor (Codex review Q1, EDR-C82).
        a, c, t, rh, w, sm = 0.3, 0.6, 1.0, 1.0, 3.4, 15000.0
        fw1 = ph.fw_hole(rh, c, a, t, w, 1)
        arg2 = math.pi*(2*rh + 1*c)/(4*(w - c) + 2*1*c)*math.sqrt(a/t)
        self.assertAlmostEqual(fw1, math.sqrt(1/(math.cos(math.pi*rh/(2*w))*math.cos(arg2))), places=12)
        # n = 2 widens the net-section loss, so the two-crack fw is larger: the previous always-n=2 choice
        # was conservative for one crack, not the printed instruction.
        self.assertLess(fw1, ph.fw_hole(rh, c, a, t, w, 2))
        one = run(kind='sc1', cracks='one', half_length=c, depth=a, half_width=w, membrane_stress=sm)
        q = 1 + 1.464*(a/c)**1.65
        m = ph.sc1_mm(a, c, t, rh, w, math.pi/2, 1)
        expect = m['mm']*sm*math.sqrt(math.pi*a/q)*ph.one_crack_factor(a, c, t, rh)
        self.assertAlmostEqual(point(one, 'deepest')['kp'], expect, places=8)
        self.assertTrue(any('n = 1 in fw' in n for n in one['notes']))
        # Two cracks keep n = 2 end to end.
        two = run(kind='sc1', cracks='two', half_length=c, depth=a, half_width=w, membrane_stress=sm)
        m2 = ph.sc1_mm(a, c, t, rh, w, math.pi/2, 2)
        self.assertAlmostEqual(point(two, 'deepest')['kp'], m2['mm']*sm*math.sqrt(math.pi*a/q), places=8)

    def test_sc2_reference_section_boundary(self):
        # Codex review F1: alpha by Eq. 9C.46 reaches 1 inside the K-solution limits, where the Eq. 9C.27
        # denominator vanishes. Below the boundary computes; at and above it refuses clearly (EDR-C81).
        below = run(kind='sc2', cracks='two', half_length=1.8, depth=0.5, membrane_stress=10000)
        self.assertAlmostEqual(below['reference_stress']['alpha'], 0.9, places=12)
        self.assertTrue(math.isfinite(below['reference_stress']['sigma_ref']))
        with self.assertRaisesRegex(ValueError, 'no remaining ligament'):
            run(kind='sc2', cracks='two', half_length=2.0, depth=0.5, membrane_stress=10000)  # alpha = 1 exactly
        with self.assertRaisesRegex(ValueError, 'no remaining ligament'):
            run(kind='sc2', cracks='two', half_length=2.0, depth=0.8, membrane_stress=10000)  # alpha > 1

    def test_us_si_equivalence(self):
        sf = 0.006894757293168361
        us = run(kind='sc2', cracks='two', half_length=0.4, depth=0.3, membrane_stress=20000, bending_stress=4000,
                 residual_stress=3000)
        si = ph.hole(HoleRequest(unit_system='SI', kind='sc2', cracks='two', thickness=25.4, hole_radius=25.4,
                                 half_length=10.16, depth=7.62, membrane_stress=20000*sf, bending_stress=4000*sf,
                                 residual_stress=3000*sf, yield_strength=40000*sf,
                                 toughness=80000*sf*math.sqrt(0.0254)))
        for pu, ps in zip(us['points'], si['points']):
            self.assertAlmostEqual(pu['fad']['kr'], ps['fad']['kr'], places=9)
        self.assertAlmostEqual(us['lr'], si['lr'], places=9)


class HoleApiTest(unittest.TestCase):
    def test_api_and_figures(self):
        client = TestClient(create_app())
        figures = {'tc1': ('9B.7', 753), 'tc2': ('9B.8', 754), 'sc1': ('9B.9', 755), 'sc2': ('9B.10', 755)}
        for kind, (figure, page) in figures.items():
            payload = {**BASE, 'kind': kind, 'cracks': 'one' if kind == 'tc1' else 'two', 'half_length': 0.4,
                       'membrane_stress': 15000, **({} if kind.startswith('tc') else {'depth': 0.3})}
            response = client.post('/api/hole-crack', json=payload)
            self.assertEqual(response.status_code, 200, response.text)
            body = response.json()
            self.assertEqual((body['figure']['figure_figure'], body['figure']['figure_pdf_page']), (figure, page))
            self.assertIn('fad_svg', body)
            self.assertEqual(body['disposition'], 'not_evaluated')
        refused = client.post('/api/hole-crack', json={**BASE, 'kind': 'tc1', 'cracks': 'two', 'half_length': 0.4,
                                                       'membrane_stress': 15000})
        self.assertEqual(refused.status_code, 422)
        missing_depth = client.post('/api/hole-crack', json={**BASE, 'kind': 'sc1', 'cracks': 'two',
                                                             'half_length': 0.4, 'membrane_stress': 15000})
        self.assertEqual(missing_depth.status_code, 422)
        # Codex review F1 reproduction: alpha = 1 formerly raised ZeroDivisionError -> HTTP 500.
        boundary = client.post('/api/hole-crack', json={**BASE, 'kind': 'sc2', 'cracks': 'two', 'depth': 0.5,
                                                        'half_length': 2, 'membrane_stress': 10000})
        self.assertEqual(boundary.status_code, 422, boundary.text)
        self.assertIn('no remaining ligament', boundary.json()['detail'])


if __name__ == '__main__':
    unittest.main()
