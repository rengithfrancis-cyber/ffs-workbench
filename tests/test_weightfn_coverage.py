"""Annex 9B.14 (0.98.12): the weight-function identities (Eqs. 9B.261–9B.266) at the endpoints, the 9B.14.3 closed forms, and the 9B.14.4 /
9B.14.5(c) crack-front forms (Eqs. 9B.281–9B.300) as printed, reported as a diagnostic with the identity ratios they fail to meet in this
transcription (EDR-C123; PDF 565–569)."""
import math
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs import weight_function as wf
from backend.ffs.circumferential import g2_g4, poly
from backend.ffs.cylinder_tables import lookup_coefficients
from backend.ffs.models import WeightFunctionRequest

BASE = dict(unit_system='US', family='plate_semi', thickness=1.0, depth=0.25, half_length=0.8, yield_strength=40000.0, toughness=80000.0)
UNIFORM = [[0, 10000], [1, 10000]]
LINEAR = [[0, 0], [1, 10000]]


def run(**kw):
    return wf.weight_function(WeightFunctionRequest(**{**BASE, **kw}))


class EndpointIdentityTests(unittest.TestCase):
    def test_eqs_9b_264_9b_266_identities_and_9b_14_3_closed_forms(self):
        a, t = 0.25, 1.0
        u, l = run(stress_points=UNIFORM), run(stress_points=LINEAR)
        root = math.sqrt(math.pi*a/u['q'])
        for pu, pl in zip(u['points'], l['points']):
            self.assertAlmostEqual(pu['kp']/(10000*pu['g0']*root), 1.0, places=10)                     # 9B.264
            self.assertAlmostEqual(pl['kp']/(10000*pl['g1']*(a/t)*root), 1.0, places=10)               # 9B.265 / 9B.266
            # 9B.14.3: G2–G4 from M/N (Eqs. 9B.275–9B.280) equal the integrals of x², x³, x⁴ through the weight function (9B.261–9B.263).
            deepest = pu['position'] == 'deepest'
            for k, g in zip((2, 3, 4), pu['g2_g4']):
                pts = [(i/2000, (i/2000)**k) for i in range(2001)]           # the residue is the piecewise-linear sampling (~1e-6)
                self.assertAlmostEqual(wf.wf_integrate(pts, a, t, pu['wf'], deepest)/((a/t)**k*root)/g, 1.0, delta=3e-5, msg=(pu['position'], k))
        self.assertEqual(u['k_equation'], '9B.261')


class CrackFrontTests(unittest.TestCase):
    def test_adopted_kernel_and_the_printed_forms_beside_it(self):
        a, t, c = 0.25, 1.0, 0.8
        q = 1 + 1.464*(a/c)**1.65
        a0, a1, _ = lookup_coefficients('inside', {'t_over_ri': 0.0, 'a_over_c': a/c, 'a_over_t': a/t})
        for deg in (30, 45, 60):
            r = run(stress_points=UNIFORM, crack_front_angle=deg)
            cf = r['crack_front']
            self.assertEqual(cf['status'], 'evaluated'); self.assertEqual(cf['kernel_form'], 'adopted')
            self.assertEqual([p['position'] for p in r['points']], ['deepest', 'surface'])        # the FAD keeps the two endpoints
            beta = deg/90
            self.assertAlmostEqual(cf['g0'], poly(a0, beta), places=12); self.assertAlmostEqual(cf['g1'], poly(a1, beta), places=12)
            m = cf['wf']
            z = math.sin(math.radians(deg))
            self.assertAlmostEqual(m['z'], z, places=14)
            self.assertAlmostEqual(m['delta'], math.sqrt(1 + z), places=14); self.assertAlmostEqual(m['omega'], math.sqrt(1 - z), places=14)
            self.assertAlmostEqual(m['eta'], math.sqrt(1/z - 1), places=14)                                                  # 9B.294–9B.297
            self.assertAlmostEqual(m['m2'], (3 - m['m1'])/3, places=14)                                                       # 9B.291 as adopted (EDR-H74)
            self.assertAlmostEqual(cf['as_printed']['wf']['m2'], (m['m1'] - 3)/3, places=14)                                  # 9B.291 as printed
            self.assertAlmostEqual(m['m4'], (1 + m['m3']*m['eta'])*z/(z - 1), places=12)                                       # 9B.293
            # Eq. 9B.290 and 9B.292 re-evaluated by hand from the printed forms.
            d, e, rq = m['delta'], m['eta'], math.sqrt(q)
            m1 = (-1050*math.pi*cf['g1'] + 105*math.pi*cf['g0']*(3 + 7*z) - 4*rq*(35 - 70*z + 35*z**2 + 189*d*z**0.5 + 61*d*z**1.5))/(rq*(168 + 152*z)*z**0.5*d)
            m3 = 2*(-105*math.pi*cf['g1'] + 45*math.pi*cf['g0']*z + rq*(28 + 24*z - 52*z**2 + 44*d*z**1.5))/(rq*(-21 + 2*z + 19*z**2)*e)
            self.assertAlmostEqual(m['m1'], m1, places=12); self.assertAlmostEqual(m['m3'], m3, places=12)
            # Eq. 9B.283 by hand.
            g21 = 108 + 180*z + 576*z**2 - 864*z**3 + (1056 + 128*m1)*d*z**2.5
            g22 = m3*(45*e + 54*e*z + 72*e*z**2 - 315*m['omega']*z**2.5 + 144*e*z**3)
            self.assertAlmostEqual(cf['as_printed']['g2_g4'][0], rq/(945*math.pi)*(g21 + g22), places=12)
            self.assertAlmostEqual(cf['g2_g4'][0], rq/(945*math.pi)*(g21 + g22), places=10)          # G2 does not involve M2 or the 910 term
            # The adopted kernel recovers the reference loads; the 2021 printed forms, kept beside it, do not (EDR-C123, EDR-H74).
            ratios, printed = cf['identity'], cf['as_printed']['identity']
            self.assertAlmostEqual(ratios['uniform_ratio'], 1.0, places=10); self.assertAlmostEqual(ratios['linear_ratio'], 1.0, places=10)
            self.assertTrue(0.6 < printed['uniform_ratio'] < 0.9 and 0.8 < printed['linear_ratio'] < 1.0, printed)
            self.assertAlmostEqual(cf['k_weight_function']/(10000*cf['g0']*math.sqrt(math.pi*a/q)), 1.0, places=10)
            for got, integrated in zip(cf['g2_g4'], cf['g2_g4_integrated']):
                self.assertAlmostEqual(got, integrated, places=4)        # the 400-point piecewise-linear x^k integration
            self.assertTrue(any('EDR-H74' in n for n in r['notes']))

    def test_integrator_against_an_independent_quadrature(self):
        # The closed-form segment integration of Eqs. 9B.298–9B.300 is checked against a midpoint quadrature with the square-root substitutions.
        a, t = 0.25, 1.0
        q = 1 + 1.464*(0.25/0.8)**1.65
        m = wf.crack_front_coefficients(1.0, 0.45, q, math.radians(40))
        s = m['z']; xs = a*s; V = 1/s - 1
        pts = [(0.0, 12000.0), (0.3, 9000.0), (1.0, 3000.0)]
        sigma = lambda x: next(s1 + (s2 - s1)*(x/t - x1)/(x2 - x1) for (x1, s1), (x2, s2) in zip(pts, pts[1:]) if x1 - 1e-12 <= x/t <= x2 + 1e-12)
        n = 200000
        total = 0.0
        for i in range(n):
            w = (i + 0.5)/n; u = w*w; x = xs*(1 - u)
            total += math.sqrt(1 + s)/math.sqrt(math.pi*xs*u)*(1 + m['m1']*u + m['m2']*u*u)*sigma(x)*xs*2*w/n
            v = V*w*w; x = xs*(1 + v)
            total += math.sqrt(1 - s)/math.sqrt(math.pi*xs*v)*(1 + m['m3']*math.sqrt(v) + m['m4']*v)*sigma(x)*xs*V*2*w/n
        self.assertAlmostEqual(wf.wf_integrate_at_phi(pts, a, t, m, math.radians(40))/total, 1.0, delta=1e-6)

    def test_refusals_and_api(self):
        with self.assertRaisesRegex(ValidationError, 'semi-elliptical families'):
            WeightFunctionRequest(**{**BASE, 'family': 'plate_infinite', 'stress_points': UNIFORM, 'crack_front_angle': 30})
        with self.assertRaisesRegex(ValidationError, 'closed-form'):
            WeightFunctionRequest(**{**BASE, 'plate_coefficients': 'closed_form', 'stress_points': UNIFORM, 'crack_front_angle': 30})
        for bad in (0, 90, 95):
            with self.assertRaises(ValidationError):
                WeightFunctionRequest(**{**BASE, 'stress_points': UNIFORM, 'crack_front_angle': bad})
        with self.assertRaisesRegex(ValueError, '0 < φ < π/2'):
            wf.crack_front_coefficients(1.0, 0.5, 1.1, math.pi/2)
        self.assertIsNone(run(stress_points=UNIFORM)['crack_front'])
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            r = client.post('/api/weight-function', json={**BASE, 'stress_points': UNIFORM, 'crack_front_angle': 45})
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()['crack_front']['status'], 'evaluated')
            self.assertEqual(client.get('/api/development').json()['versions']['weight_function_calculator'], '1.5.0')


if __name__ == '__main__':
    unittest.main()
