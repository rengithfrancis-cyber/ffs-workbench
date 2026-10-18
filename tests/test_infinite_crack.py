"""KCSCLL1 / RCSCLL1 infinite-length longitudinal crack (supplied 2021 PDF 547–548, 595–596, 787, 799–805)."""
import math
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.fad import fad_ordinate
from backend.ffs.infinite_crack import _dataset, infinite_crack, lookup
from backend.ffs.models import InfiniteCrackRequest

MPA = 0.006894757293168361
SIF = MPA*math.sqrt(0.0254)  # psi√in → MPa√m (exact)


def request(**values):
    return InfiniteCrackRequest.model_validate({'unit_system': 'US', 'inside_radius': 60, 'thickness': 1, 'depth': 0.2,
                                                'pressure': 275, 'yield_strength': 38000, 'toughness': 53523.1, **values})


def polyfit4(xs, ys):
    """Least-squares fourth-order fit (normal equations, Gaussian elimination); coefficients of x^0..x^4."""
    m = [[sum(x**(i+j) for x in xs) for j in range(5)] + [sum(y*x**i for x, y in zip(xs, ys))] for i in range(5)]
    for col in range(5):
        pivot = max(range(col, 5), key=lambda r: abs(m[r][col])); m[col], m[pivot] = m[pivot], m[col]
        for r in range(5):
            if r != col:
                f = m[r][col]/m[col][col]; m[r] = [a-f*b for a, b in zip(m[r], m[col])]
    return [m[i][5]/m[i][i] for i in range(5)]


class TableTests(unittest.TestCase):
    def test_table_9b10_structure_edge_crack_row_and_printed_values(self):
        data, nodes = _dataset('9B.10')
        self.assertEqual(len(nodes), 70); self.assertEqual(data['axes'][1], [0.0, 0.2, 0.4, 0.6, 0.8])
        self.assertEqual(data['axes'][0][1], 1/300); self.assertEqual(data['axes'][0][3], 1/60); self.assertEqual(data['axes'][0][8], 1/3)
        for t in data['axes'][0]:                       # a/t = 0: flat-plate edge-crack influence coefficients
            self.assertEqual(nodes[(t, 0.0)]['inside'], [1.12, 0.682, 0.5245, 0.4404, 0.379075])
        self.assertEqual(nodes[(0.001, 0.8)]['inside'][0], 11.68545)           # read from the rendered page 595
        self.assertEqual(nodes[(3.0, 0.8)]['outside'], [2.49499, 1.215762, 0.825746, 0.639874, 0.531117])
        self.assertEqual(nodes[(1/3, 0.2)]['inside'][4], 0.359594)             # flagged probable typo, used as printed
        self.assertTrue(any('0.359594' in n for n in data['source_notes']))

    def test_table_9c1_and_bilinear_lookup(self):
        data, nodes = _dataset('9C.1')
        self.assertEqual(nodes[(1.0, 0.8)]['internal'], 5.941); self.assertEqual(nodes[(3.0, 0.2)]['external'], 1.027)
        mid, evidence = lookup('9C.1', 'internal', 1.25, 0.3)
        self.assertAlmostEqual(mid, (1.461+1.915+1.087+1.425)/4, places=12); self.assertEqual(len(evidence['corners']), 4)
        with self.assertRaisesRegex(ValueError, 'extrapolation'):
            lookup('9C.1', 'internal', 2, 0.1)


class CalculatorTests(unittest.TestCase):
    def test_inside_k_reference_stress_and_fad_by_hand(self):
        result = infinite_crack(request())
        g = [1.353978, 0.771359, 0.574252, 0.473441, 0.403767]                 # node t/Ri = 1/60, a/t = 0.2
        self.assertEqual(result['g'], g)
        r = 0.2/60; ro = 61
        kp = 275*ro**2/(ro**2-60**2)*(2*g[0]-2*g[1]*r+3*g[2]*r**2-4*g[3]*r**3+5*g[4]*r**4)*math.sqrt(math.pi*0.2)  # Eq. 9B.176
        self.assertAlmostEqual(result['kp'], kp, places=8)
        pm, pb, alpha = 275*60, 137.5, 0.2
        ref = (pb+math.sqrt(pb**2+9*((1/(1-alpha))*pm*(1-alpha)**2)**2))/(3*(1-alpha)**2)                     # Eq. 9C.64
        self.assertAlmostEqual(result['reference_stress']['sigma_ref'], ref, places=8)
        self.assertAlmostEqual(result['lr'], ref/38000, places=14)
        self.assertAlmostEqual(result['fad']['kr'], kp/53523.1, places=12)                                    # no residual stress
        self.assertEqual(result['fad']['status'], 'within_envelope' if kp/53523.1 <= fad_ordinate(ref/38000) else 'outside_envelope')

    def test_thin_wall_shallow_limit(self):
        # t/Ri → 0, a/t → small: K ≈ 1.12(pR/t + p)√(πa) (hoop stress plus crack-face pressure).
        result = infinite_crack(request(inside_radius=1000, thickness=1, depth=0.02))
        approx = 1.12*(275*1000/1+275)*math.sqrt(math.pi*0.02)
        self.assertAlmostEqual(result['kp']/approx, 1, delta=0.03)

    def test_outside_surface_and_negative_bending(self):
        result = infinite_crack(request(surface='outside'))
        node_g = lookup('9B.10', 'outside', 1/60, 0.2)[0]
        r = 0.2/61
        kp = 275*60**2/(61**2-60**2)*(2*node_g[0]+2*node_g[1]*r+3*node_g[2]*r**2+4*node_g[3]*r**3+5*node_g[4]*r**4)*math.sqrt(math.pi*0.2)
        self.assertAlmostEqual(result['kp'], kp, places=8); self.assertEqual(result['k_equation'], '9B.177')
        self.assertEqual(result['reference_stress']['pb'], -137.5); self.assertIn('9C.50', result['reference_stress']['equations'])

    def test_heavy_wall_branch_and_limits(self):
        heavy = infinite_crack(request(inside_radius=10, thickness=15, depth=6))
        self.assertEqual(heavy['reference_stress']['branch'], 'heavy_wall_9c124')
        self.assertEqual(heavy['reference_stress']['f_ref'], 1.425); self.assertAlmostEqual(heavy['lr'], 1.425*275/38000, places=14)
        self.assertIn('a/t', heavy['reference_stress']['note'])
        with self.assertRaisesRegex(ValueError, 'extrapolation'):
            infinite_crack(request(inside_radius=10, thickness=15, depth=1.5))     # a/t 0.1 below Table 9C.1
        with self.assertRaisesRegex(ValueError, 'a/t ≤ 0.8'):
            infinite_crack(request(depth=0.85))
        with self.assertRaisesRegex(ValueError, 'extrapolation'):
            infinite_crack(request(inside_radius=0.3, thickness=1, depth=0.2))     # t/Ri 3.33

    def test_residual_interaction_and_units(self):
        us = infinite_crack(request(residual_stress=29520))
        self.assertGreater(us['k_residual'], 0); self.assertIsNotNone(us['fad']['xi'])
        self.assertAlmostEqual(us['fad']['kr'], (us['kp']+us['fad']['phi']*us['k_residual'])/53523.1, places=12)
        si = infinite_crack(request(unit_system='SI', inside_radius=60*25.4, thickness=25.4, depth=0.2*25.4, pressure=275*MPA,
                                    residual_stress=29520*MPA, yield_strength=38000*MPA, toughness=53523.1*SIF))
        self.assertAlmostEqual(si['fad']['kr']/us['fad']['kr'], 1, places=8)
        self.assertAlmostEqual(si['lr']/us['lr'], 1, places=12)
        self.assertAlmostEqual(si['kp']/(us['kp']*SIF), 1, places=8)

    def test_polynomial_mode_eq_9b178_and_9c4_9c5_by_hand(self):
        sigma = [20000, -3000, 500, -200, 100]
        result = infinite_crack(request(loading='polynomial', pressure=0, stress=sigma, crack_face_pressure=275,
                                        residual_profile=[10000, -8000, 0, 0, 0]))
        g = [1.353978, 0.771359, 0.574252, 0.473441, 0.403767]; at = 0.2
        kp = (g[0]*(sigma[0]+275)+sum(g[i]*sigma[i]*at**i for i in range(1, 5)))*math.sqrt(math.pi*0.2)        # Eq. 9B.178
        self.assertAlmostEqual(result['kp'], kp, places=8); self.assertEqual(result['k_equation'], '9B.178')
        kr_res = (10000*g[0]-8000*g[1]*at)*math.sqrt(math.pi*0.2)
        self.assertAlmostEqual(result['k_residual'], kr_res, places=8)
        pm = 20000-1500+500/3-50+20; pb = 1500-250+90-40                                                       # Eqs. 9C.4/9C.5
        ref = result['reference_stress']
        self.assertAlmostEqual(ref['pm'], pm, places=9); self.assertAlmostEqual(ref['pb'], pb, places=9)
        self.assertAlmostEqual(ref['sigma_ref'], (pb+math.sqrt(pb**2+9*(pm*(1-at))**2))/(3*(1-at)**2), places=8)
        self.assertEqual(result['solution'], 'KCSCLL2 / RCSCLL2'); self.assertEqual(ref['branch'], 'shell_9c64_polynomial')

    def test_polynomial_lame_profile_reproduces_pressure_solution(self):
        # A fourth-order fit of the Lamé hoop stress (with crack-face pressure p) should reproduce Eq. 9B.176.
        ri, t, p = 20.0, 2.0, 1000.0; ro = ri+t
        xs = [i/200 for i in range(201)]
        hoop = [p*ri**2/(ro**2-ri**2)*(1+ro**2/(ri+x*t)**2) for x in xs]
        coeffs = polyfit4(xs, hoop)
        for depth in (0.4, 1.0, 1.6):
            pressure = infinite_crack(request(inside_radius=ri, thickness=t, depth=depth, pressure=p))
            poly = infinite_crack(request(inside_radius=ri, thickness=t, depth=depth, loading='polynomial', pressure=0,
                                          stress=coeffs, crack_face_pressure=p))
            self.assertAlmostEqual(poly['kp']/pressure['kp'], 1, delta=0.005)
            self.assertAlmostEqual(poly['reference_stress']['pm'], p*ri/t, delta=0.002*p*ri/t)               # Lamé mean = pRi/t

    def test_polynomial_mode_refusals_and_heavy_wall_note(self):
        with self.assertRaisesRegex(ValueError, 'σ0–σ4'):
            infinite_crack(request(loading='polynomial', pressure=0))
        with self.assertRaisesRegex(ValueError, 'leave internal pressure at 0'):
            infinite_crack(request(loading='polynomial', stress=[1000, 0, 0, 0, 0]))
        with self.assertRaisesRegex(ValueError, 'polynomial \\(KCSCLL2\\) mode only'):
            infinite_crack(request(stress=[1000, 0, 0, 0, 0]))
        with self.assertRaisesRegex(ValueError, 'not both'):
            infinite_crack(request(residual_stress=100, residual_profile=[100, 0, 0, 0, 0]))
        with self.assertRaisesRegex(ValueError, 'Negative primary or residual'):
            infinite_crack(request(residual_profile=[-100, 0, 0, 0, 0]))
        with self.assertRaisesRegex(ValueError, 'compressive or zero primary membrane'):
            infinite_crack(request(loading='polynomial', pressure=0, stress=[1000, -4000, 0, 0, 0]))
        heavy = infinite_crack(request(loading='polynomial', pressure=0, inside_radius=10, thickness=15, depth=6, stress=[5000, 0, 0, 0, 0]))
        self.assertEqual(heavy['reference_stress']['branch'], 'shell_9c64_polynomial')
        self.assertIn('heavy-wall applicability', heavy['reference_stress']['note'])

    def test_api(self):
        with tempfile.TemporaryDirectory() as directory:
            with TestClient(create_app(Path(directory)/'test.sqlite')) as client:
                ok = client.post('/api/infinite-crack', json=request().model_dump())
                self.assertEqual(ok.status_code, 200); self.assertEqual(ok.json()['disposition'], 'not_evaluated')
                bad = request().model_dump(); bad['depth'] = 1.2
                self.assertEqual(client.post('/api/infinite-crack', json=bad).status_code, 422)


if __name__ == '__main__':
    unittest.main()
