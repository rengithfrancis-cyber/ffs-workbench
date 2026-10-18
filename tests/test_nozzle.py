"""Nozzle corner cracks: KNCC1/RNCC1 and KNCC2/RNCC2 (9B.8, 9C.8)."""
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs import nozzle as nz
from backend.ffs.models import NozzleRequest

BASE = dict(unit_system='US', thickness=1.0, nozzle_thickness=0.8, nozzle_diameter=12.0, yield_strength=40000.0, toughness=80000.0)


def run(**kw):
    return nz.nozzle(NozzleRequest(**{**BASE, **kw}))


def point(result, name):
    return next(p for p in result['points'] if p['position'] == name)


class NozzleTest(unittest.TestCase):
    def test_kncc1_by_hand(self):
        a, t, tn, dn, ktn, s = 0.2, 1.0, 0.8, 12.0, 2.5, 15000.0
        r = run(depth=a, nominal_stress=s, scf=ktn, crack_face_pressure=100)
        for name, phi in (('bisector', math.pi/4), ('surface', 0.0)):
            sc = math.sin(phi) + math.cos(phi)
            mf = 1.43 - 0.24*sc                                                  # 9B.217
            mb = 1 + 0.15*(a/math.sqrt(t*t + tn*tn))**2                          # 9B.218
            b = 2.7 - 2*math.sqrt(tn/dn)                                         # 9B.221 (cylinder)
            kta = 1 + (ktn - 1)*(1 + math.pi*a*sc/(2*(dn - tn)))**(-b)          # 9B.219
            self.assertAlmostEqual(point(r, name)['kp'], mf*mb*(kta*s + 100)*2*math.sqrt(math.pi*a)/math.pi, places=8)   # 9B.216
        self.assertGreater(point(r, 'surface')['kp'], point(r, 'bisector')['kp'])   # Mf and kta are largest at the wall surfaces
        self.assertEqual(r['solution'], 'KNCC1 / RNCC1')
        for shell, b0 in (('sphere', 2.0), ('cylinder', 2.7), ('plate', 3.3)):
            self.assertAlmostEqual(nz.b_exponent(shell, 0.8, 12.0), b0 - 2*math.sqrt(0.8/12), places=12)
        # kta tends to ktn for a vanishing crack and falls towards 1 as the crack grows.
        self.assertAlmostEqual(nz.kncc1_factors(1e-9, 1, 0.8, 12, 3.0, 'cylinder', math.pi/4)['kta'], 3.0, places=6)
        self.assertLess(nz.kncc1_factors(0.7, 1, 0.8, 12, 3.0, 'cylinder', math.pi/4)['kta'], nz.kncc1_factors(0.1, 1, 0.8, 12, 3.0, 'cylinder', math.pi/4)['kta'])

    def test_kncc1_against_kncc2(self):
        # Independent solutions (References [36]/[37] and [40]) for a uniform stress at φ = π/4 and ktn = 1:
        # 2Mf/π = 2(1.43 − 0.24√2)/π = 0.6943 against 0.706 in Eq. 9B.224, with Mb → 1 for a small crack.
        k1 = point(run(depth=0.01, nominal_stress=1000.0), 'bisector')['kp']
        k2 = point(run(depth=0.01, loading='cubic', stress=[1000.0, 0, 0, 0]), 'bisector')['kp']
        self.assertAlmostEqual(k1/k2, 2*(1.43 - 0.24*math.sqrt(2))/math.pi/0.706, places=4)
        self.assertLess(abs(k1/k2 - 1), 0.02)

    def test_kncc2_by_hand_and_reference_stress(self):
        a, s = 0.3, [30000.0, -20000.0, 5000.0, -1000.0]
        r = run(depth=a, loading='cubic', stress=s, crack_face_pressure=200, residual_profile=[8000.0, -4000.0, 0, 0])
        k = (0.706*(s[0] + 200) + 0.537*(2*a/math.pi)*s[1] + 0.448*(a*a/2)*s[2] + 0.393*(4*a**3/(3*math.pi))*s[3])*math.sqrt(math.pi*a)   # 9B.224
        self.assertAlmostEqual(r['points'][0]['kp'], k, places=8)
        self.assertAlmostEqual(r['points'][0]['k_residual'], (0.706*8000 + 0.537*(2*a/math.pi)*-4000)*math.sqrt(math.pi*a), places=8)
        self.assertEqual([p['position'] for p in r['points']], ['bisector'])
        ref = r['reference_stress']
        pm = s[0] + s[1]/2 + s[2]/3 + s[3]/4                                     # Eq. 9C.4 with Pi = σi t^i, t = 1
        rn = (12 - 0.8)/2                                                        # 9C.113
        q = max(2*rn, rn + 0.8 + 1)                                              # 9C.112: 2rn governs here
        area = 2.5*0.8**2 + (q - rn)*1
        self.assertAlmostEqual(ref['sigma_ref'], pm*area/(area - 0.25*math.pi*a*a), places=8)   # 9C.111
        self.assertEqual(ref['q'], 2*rn)
        small = run(depth=0.1, nozzle_diameter=2.0, nominal_stress=10000.0)['reference_stress']
        self.assertAlmostEqual(small['q'], (2 - 0.8)/2 + 0.8 + 1, places=12)    # rn + tn + t governs for a small nozzle
        self.assertEqual(run(depth=0.1, nominal_stress=10000.0, reference_membrane_stress=7000.0)['reference_stress']['pm'], 7000.0)

    def test_limits_and_refusals(self):
        for kw, message in ((dict(depth=0.2, nozzle_diameter=0.7, nominal_stress=1), 'nozzle diameter'),
                            (dict(depth=0.85, nominal_stress=1), 'less than both'),
                            (dict(depth=0.45, loading='cubic', stress=[1, 0, 0, 0]), '0.5'),
                            (dict(depth=0.2, nominal_stress=1, scf=0.9), 'at least 1'),
                            (dict(depth=0.2, nominal_stress=-1000), 'Compressive')):
            with self.subTest(kw=kw), self.assertRaisesRegex(ValueError, message):
                run(**kw)
        self.assertTrue(any('9B.8.1 states no limits' in n for n in run(depth=0.45, nominal_stress=1000)['notes']))
        for bad in (dict(loading='cubic'), dict(stress=[1, 0, 0, 0]), dict(loading='cubic', stress=[1, 0, 0, 0], scf=2.0)):
            with self.assertRaises(ValueError):
                NozzleRequest(**BASE, depth=0.2, **bad)

    def test_us_si_equivalence(self):
        sf, kf = 0.006894757293168361, 0.006894757293168361*0.0254**0.5
        si_base = dict(unit_system='SI', thickness=25.4, nozzle_thickness=0.8*25.4, nozzle_diameter=12*25.4, yield_strength=40000*sf, toughness=80000*kf)
        for us_kw, si_kw in ((dict(depth=0.2, nominal_stress=15000.0, scf=2.5, residual_stress=4000.0, crack_face_pressure=100.0),
                              dict(depth=0.2*25.4, nominal_stress=15000*sf, scf=2.5, residual_stress=4000*sf, crack_face_pressure=100*sf)),
                             (dict(depth=0.3, loading='cubic', stress=[30000.0, -20000.0, 5000.0, -1000.0], residual_profile=[5000.0, -2000.0, 0, 0]),
                              dict(depth=0.3*25.4, loading='cubic', stress=[v*sf/25.4**i for i, v in enumerate([30000.0, -20000.0, 5000.0, -1000.0])],
                                   residual_profile=[v*sf/25.4**i for i, v in enumerate([5000.0, -2000.0, 0, 0])]))):
            us, si = run(**us_kw), nz.nozzle(NozzleRequest(**si_base, **si_kw))
            self.assertAlmostEqual(us['lr'], si['lr'], places=9)
            for a, b in zip(us['points'], si['points']):
                self.assertAlmostEqual(a['fad']['kr'], b['fad']['kr'], places=9)

    def test_api(self):
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            r = client.post('/api/nozzle-crack', json={**BASE, 'depth': 0.2, 'nominal_stress': 15000, 'scf': 2.5, 'residual_stress': 5000})
            self.assertEqual(r.status_code, 200, r.text)
            body = r.json()
            self.assertEqual(body['figure']['figure_figure'], '9B.27')
            self.assertIn('Nozzle corner crack FAD', body['fad_svg'])
            self.assertEqual(body['disposition'], 'not_evaluated')
            self.assertEqual([g['cracks'] for g in body['general_solution']], ['A', 'B', 'D and F', 'E and C', 'G'])
            self.assertEqual(client.post('/api/nozzle-crack', json={**BASE, 'depth': 0.9, 'nominal_stress': 1}).status_code, 422)
            fig = client.post('/api/flaw-figure', json={'method': 'KNCC2', 'component': 'nozzle', 'thickness': 1, 'depth': 0.2, 'inside_radius': 12, 'nozzle_thickness': 0.8})
            self.assertEqual(fig.json()['figure_figure'], '9B.27')
            self.assertIn('tn = 0.8 in', fig.json()['svg'])


if __name__ == '__main__':
    unittest.main()
