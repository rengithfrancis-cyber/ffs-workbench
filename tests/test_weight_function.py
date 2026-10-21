"""The 9B.14 weight-function method and the eight arbitrary-stress solutions (KPSCL2, KPSCE3, KCSCLL3, KCSCCL3, KCSCLE3,
KCSCCE3, KSSCCL3, KSSCCE3) with their paired reference stresses."""
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.models import (CircumferentialRequest, InfiniteCrackRequest, PlateRequest, SphereRequest, WeightFunctionRequest)
from backend.ffs.weight_function import equivalent_membrane_bending, weight_function

BASE = dict(unit_system='US', thickness=1.0, depth=0.25, half_length=0.8, yield_strength=40000.0, toughness=80000.0,
            stress_points=[[0, 10000], [1, 10000]])
FAMILIES = {'plate_infinite': {}, 'plate_semi': {}, 'cyl_long_infinite': {'inside_radius': 10.0}, 'cyl_long_semi': {'inside_radius': 10.0},
            'cyl_circ_360': {'inside_radius': 10.0}, 'cyl_circ_semi': {'inside_radius': 10.0},
            'sphere_360': {'inside_radius': 60.0}, 'sphere_semi': {'inside_radius': 60.0}}
QUARTIC = [12000.0, -3000.0, 2500.0, -1500.0, 800.0]


def run(**kw):
    return weight_function(WeightFunctionRequest(**{**BASE, **kw}))


def sampled(coeffs, n=4000):
    f = lambda x: sum(c*x**i for i, c in enumerate(coeffs))
    return [[i/n, f(i/n)] for i in range(n + 1)]


def point(result, name):
    return next(p for p in result['points'] if p['position'] == name)


class WeightFunctionIdentityTest(unittest.TestCase):
    def test_uniform_and_linear_identities_every_family(self):
        # The M/N coefficients are derived so that a uniform stress gives σ0·G0·√(πa/Q) and a linear stress σ1·G1·(a/t)·√(πa/Q);
        # the closed-form segment integration must reproduce both identically.
        for family, extra in FAMILIES.items():
            with self.subTest(family=family):
                r = run(family=family, **extra)
                for pt in r['points']:
                    self.assertAlmostEqual(pt['kp']/(10000*pt['g0']*math.sqrt(math.pi*0.25/r['q'])*r['fw']), 1.0, places=12)
                linear = run(family=family, stress_points=[[0, 0], [1, 20000]], **extra)
                for pt in linear['points']:
                    self.assertAlmostEqual(pt['kp']/(20000*pt['g1']*0.25*math.sqrt(math.pi*0.25/linear['q'])*linear['fw']), 1.0, places=12)

    def test_pm_pb_exact(self):
        pm, pb = equivalent_membrane_bending([(0.0, 12000.0), (0.5, 8000.0), (1.0, 2000.0)], 1.0)
        # Hand integration of the two linear segments (Eqs. 9C.1/9C.2).
        self.assertAlmostEqual(pm, 0.5*(12000 + 8000)/2 + 0.5*(8000 + 2000)/2, places=9)
        hand = 0.0
        for (x1, s1), (x2, s2) in (((0.0, 12000.0), (0.5, 8000.0)), ((0.5, 8000.0), (1.0, 2000.0))):
            b = (s2 - s1)/(x2 - x1)
            a0 = s1 - b*x1
            f = lambda z: a0*z/2 + b*z**2/4 - a0*z**2/2 - b*z**3/3
            hand += 6*(f(x2) - f(x1))
        self.assertAlmostEqual(pb, hand, places=9)
        # A quartic sampled finely reproduces the closed-form Eqs. 9C.4/9C.5 values.
        pm_q, pb_q = equivalent_membrane_bending([tuple(p) for p in sampled(QUARTIC)], 1.0)
        self.assertAlmostEqual(pm_q, sum(v/(i + 1) for i, v in enumerate(QUARTIC)), delta=abs(pm_q)*1e-7)
        self.assertAlmostEqual(pb_q, -QUARTIC[1]/2 - QUARTIC[2]/2 - 9*QUARTIC[3]/20 - 6*QUARTIC[4]/15, delta=5e-3)


class WeightFunctionOracleTest(unittest.TestCase):
    def test_quartic_matches_the_plate_circ_and_sphere_calculators(self):
        # These families derive G2–G4 by the same 9B.14.3 relations, so a finely sampled quartic must match the existing
        # calculators end to end (K, Kr and σref); the residue is the piecewise-linear sampling (~2e-9 at 4000 segments).
        pts = sampled(QUARTIC)
        r = run(family='plate_semi', stress_points=pts)
        pl = __import__('backend.ffs.plate', fromlist=['plate']).plate(PlateRequest(
            unit_system='US', shape='semi_elliptical', loading='polynomial', thickness=1, depth=0.25, half_length=0.8,
            stress=QUARTIC, yield_strength=40000, toughness=80000))
        for a, b in zip(r['points'], pl['points']):
            self.assertAlmostEqual(a['kp']/b['kp'], 1.0, delta=1e-7)
            self.assertAlmostEqual(a['fad']['kr']/b['fad']['kr'], 1.0, delta=1e-7)
        self.assertAlmostEqual(r['reference_stress']['sigma_ref']/pl['reference_stress']['sigma_ref'], 1.0, delta=1e-7)
        r = run(family='cyl_circ_semi', inside_radius=10.0, stress_points=pts)
        cc = __import__('backend.ffs.circumferential', fromlist=['circumferential']).circumferential(CircumferentialRequest(
            unit_system='US', surface='inside', shape='semi_elliptical', loading='polynomial', inside_radius=10, thickness=1,
            depth=0.25, half_length=0.8, pressure=0, stress=QUARTIC, polynomial_includes_axial=True, yield_strength=40000, toughness=80000))
        ccp = {p['position']: p for p in cc['points']}
        self.assertAlmostEqual(point(r, 'deepest')['kp']/ccp['deepest']['kp'], 1.0, delta=1e-7)
        self.assertAlmostEqual(point(r, 'surface')['kp']/ccp['tip_0']['kp'], 1.0, delta=1e-7)
        self.assertAlmostEqual(r['reference_stress']['sigma_ref']/cc['reference_stress']['sigma_ref'], 1.0, delta=1e-7)
        r = run(family='sphere_semi', inside_radius=60.0, stress_points=pts)
        sp = __import__('backend.ffs.sphere', fromlist=['sphere']).sphere(SphereRequest(
            unit_system='US', shape='semi_elliptical', surface='inside', loading='polynomial', inside_radius=60, thickness=1,
            depth=0.25, half_length=0.8, pressure=0, stress=QUARTIC, yield_strength=40000, toughness=80000))
        spp = {p['position']: p for p in sp['points']}
        for name in ('deepest', 'surface'):
            self.assertAlmostEqual(point(r, name)['kp']/spp[name]['kp'], 1.0, delta=1e-7)
        self.assertAlmostEqual(r['reference_stress']['sigma_ref']/sp['reference_stress']['sigma_ref'], 1.0, delta=1e-7)

    def test_quartic_against_the_tabulated_g2_g4_families(self):
        # Tables 9B.10/9B.11/9B.18 print their own G2–G4; the …3 clauses prescribe the 9B.14.3 relations instead, so the two
        # methods differ slightly. The agreement bounds below document that difference; σref (Pm/Pb only) matches exactly.
        pts = sampled(QUARTIC)
        r = run(family='cyl_long_infinite', inside_radius=10.0, stress_points=pts)
        ic = __import__('backend.ffs.infinite_crack', fromlist=['infinite_crack']).infinite_crack(InfiniteCrackRequest(
            unit_system='US', inside_radius=10, thickness=1, depth=0.25, loading='polynomial', stress=QUARTIC,
            yield_strength=40000, toughness=80000))
        self.assertAlmostEqual(r['points'][0]['kp']/ic['kp'], 1.0, delta=1e-3)
        self.assertAlmostEqual(r['reference_stress']['sigma_ref']/ic['reference_stress']['sigma_ref'], 1.0, delta=1e-7)
        r = run(family='sphere_360', inside_radius=60.0, stress_points=pts)
        sp = __import__('backend.ffs.sphere', fromlist=['sphere']).sphere(SphereRequest(
            unit_system='US', shape='360', surface='inside', loading='polynomial', inside_radius=60, thickness=1, depth=0.25,
            half_length=0.8, pressure=0, stress=QUARTIC, yield_strength=40000, toughness=80000))
        self.assertAlmostEqual(r['points'][0]['kp']/sp['points'][0]['kp'], 1.0, delta=1e-4)
        self.assertAlmostEqual(r['reference_stress']['sigma_ref']/sp['reference_stress']['sigma_ref'], 1.0, delta=1e-7)
        # Circumferential 360°: K excludes any crack-face pressure (it belongs in σ(x)); the entered pressure feeds only σmc.
        r = run(family='cyl_circ_360', inside_radius=10.0, stress_points=pts, pressure=200.0)
        cc = __import__('backend.ffs.circumferential', fromlist=['circumferential']).circumferential(CircumferentialRequest(
            unit_system='US', surface='inside', shape='360', loading='polynomial', inside_radius=10, thickness=1, depth=0.25,
            half_length=0.8, pressure=200, stress=QUARTIC, polynomial_includes_axial=True, yield_strength=40000, toughness=80000))
        k_adjusted = r['points'][0]['kp'] + r['points'][0]['g0']*200*math.sqrt(math.pi*0.25)
        self.assertAlmostEqual(k_adjusted/cc['points'][0]['kp'], 1.0, delta=0.03)
        self.assertAlmostEqual(r['reference_stress']['sigma_ref']/cc['reference_stress']['sigma_ref'], 1.0, delta=1e-7)


class WeightFunctionLimitsTest(unittest.TestCase):
    def test_refusals(self):
        for kw, message in ((dict(stress_points=[[0.1, 1], [1, 1]]), 'span the full wall'),
                            (dict(stress_points=[[0, 1], [0.5, 1]]), 'span the full wall'),
                            (dict(stress_points=[[0, 1], [0.5, 2], [0.4, 3], [1, 1]]), 'increasing'),
                            (dict(family='cyl_long_semi', inside_radius=10.0, half_length=0.1), 'outside the cylinder coefficient table'),
                            (dict(family='cyl_circ_360', inside_radius=1.5), 'Ri/t ≥ 2'),
                            (dict(family='plate_semi', stress_points=[[0, -10000], [1, -10000]]), 'Negative|Compressive')):
            with self.subTest(kw=kw), self.assertRaisesRegex(ValueError, message):
                run(**kw)
        self.assertTrue(any('STEP 9' in p.get('step_8_9', '') for p in run(family='plate_semi', residual_stress=-100)['points']))   # 0.99.23
        with self.assertRaisesRegex(ValueError, 'half-length'):
            WeightFunctionRequest(**{**BASE, 'half_length': None, 'family': 'plate_semi'})
        with self.assertRaisesRegex(ValueError, 'inside radius'):
            WeightFunctionRequest(**{**BASE, 'family': 'sphere_360'})

    def test_us_si_equivalence(self):
        sf, kf = 0.006894757293168361, 0.006894757293168361*0.0254**0.5
        for family, extra in (('plate_semi', {}), ('cyl_circ_semi', {'inside_radius': 10.0}), ('sphere_360', {'inside_radius': 60.0})):
            with self.subTest(family=family):
                us = run(family=family, stress_points=[[0, 12000], [0.4, 9000], [1, 2000]], residual_stress=4000.0, **extra)
                si = weight_function(WeightFunctionRequest(
                    unit_system='SI', family=family, thickness=25.4, depth=0.25*25.4, half_length=0.8*25.4,
                    inside_radius=(extra.get('inside_radius')*25.4 if extra else None),
                    stress_points=[[0, 12000*sf], [0.4, 9000*sf], [1, 2000*sf]], residual_stress=4000*sf,
                    yield_strength=40000*sf, toughness=80000*kf))
                self.assertAlmostEqual(us['lr'], si['lr'], places=9)
                for a, b in zip(us['points'], si['points']):
                    self.assertAlmostEqual(a['fad']['kr'], b['fad']['kr'], places=9)

    def test_api_and_figures(self):
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            for family, extra, figure, method in (('plate_semi', {'half_length': 0.8}, '9B.2(a)', 'KPSCE3'),
                                                  ('cyl_circ_semi', {'inside_radius': 10, 'half_length': 0.8}, '9B.16', 'KCSCCE3'),
                                                  ('sphere_360', {'inside_radius': 60}, '9B.22', 'KSSCCL3'),
                                                  ('cyl_long_infinite', {'inside_radius': 10}, '9B.13', 'KCSCLL3')):
                r = client.post('/api/weight-function', json={'family': family, 'thickness': 1, 'depth': 0.25, **extra,
                                                              'stress_points': [[0, 12000], [0.5, 8000], [1, 3000]],
                                                              'yield_strength': 40000, 'toughness': 80000})
                self.assertEqual(r.status_code, 200, r.text)
                body = r.json()
                self.assertEqual(body['figure']['figure_figure'], figure)
                self.assertEqual(body['figure']['solution'], method)
                self.assertIn(method, body['solution'])
                self.assertIn('Weight-function FAD', body['fad_svg'])
                self.assertEqual(body['disposition'], 'not_evaluated')
            self.assertEqual(client.post('/api/weight-function', json={'family': 'plate_semi', 'thickness': 1, 'depth': 0.25,
                                                                       'half_length': 0.8, 'stress_points': [[0.2, 1], [1, 1]],
                                                                       'yield_strength': 40000, 'toughness': 80000}).status_code, 422)


if __name__ == '__main__':
    unittest.main()
