"""Embedded cracks: KPECL/RPECL, KPECE1/RPECE1, KPECE2/RPECE2 and the cylinder/sphere identifiers that use them (9B.3.7-9B.3.9)."""
import hashlib
import json
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs import embedded as em
from backend.ffs.models import EmbeddedRequest

DATA = Path(__file__).resolve().parents[1]/'backend/ffs/data'
BASE = dict(unit_system='US', thickness=1.0, yield_strength=40000.0, toughness=80000.0)


def run(**kw):
    return em.embedded(EmbeddedRequest(**{**BASE, **kw}))


def kp(result, name):
    return next(p['kp'] for p in result['points'] if p['position'] == name)


class EmbeddedTablesTest(unittest.TestCase):
    def test_transcription_and_symmetry(self):
        for table, (filename, sha) in em.DATASETS.items():
            self.assertEqual(hashlib.sha256((DATA/filename).read_bytes()).hexdigest(), sha, table)
        t4 = json.loads((DATA/'table_9b_4_2021.json').read_text())
        self.assertEqual(len(t4['nodes']), 12)
        self.assertEqual(t4['nodes'][0]['A'][0], 1.037474)                 # PDF 584
        for n in t4['nodes']:
            if n['d1_over_t'] == 0.5:      # centred crack: A and B mirror (even G equal, odd G opposite)
                self.assertEqual(n['A'][0::2], n['B'][0::2])
                self.assertEqual([-v for v in n['A'][1::2]], n['B'][1::2])
        t5 = json.loads((DATA/'table_9b_5_2021.json').read_text())
        self.assertEqual(len(t5['nodes']), 48)
        self.assertEqual(t5['nodes'][0]['a'][0][0], 0.453339)              # PDF 585
        self.assertEqual(t5['nodes'][0]['a'][1][0], 5.857e-05)
        for n in t5['nodes']:
            if n['d1_over_t'] == 0.5:      # centred crack: G0 is even in β
                g = lambda beta: sum(v*beta**j for j, v in enumerate(n['a'][0]))
                self.assertAlmostEqual(g(1)/g(-1), 1, delta=0.06, msg=(n['a_over_c'], n['a_over_d1']))   # curve fits: symmetric within about 4 %


class EmbeddedSolutionTest(unittest.TestCase):
    def test_mirror_symmetry_of_the_reversed_field(self):
        s = [10000, 3000, -1000, 500, 200]
        rev = em.reverse(s)
        for shape, extra in (('elliptical', {'half_length': 0.3}), ('infinite', {})):
            a = run(shape=shape, loading='polynomial', depth=0.08, d1=0.7, stress=s, **extra)
            b = run(shape=shape, loading='polynomial', depth=0.08, d1=0.3, stress=rev, **extra)
            self.assertAlmostEqual(kp(a, 'A'), kp(b, 'B'), places=6)
            self.assertAlmostEqual(kp(a, 'B'), kp(b, 'A'), places=6)
            self.assertAlmostEqual(a['lr'], b['lr'], places=12)

    def test_kpece1_against_kpece2_and_the_bending_sign(self):
        # Two independent solutions for the same crack under a linear stress σ(x) = (σm − σb) + 2σb(x/t) (σb in tension at x = t, Figure 9B.6).
        def k_pece1(a, c, d1, phi, sm, sb):
            f = em.kpece1_factors(a, c, 1.0, d1, phi, 1.0)
            return (f['mm']*(sm + sb*(1 - 2*(1 - d1))) + f['mb']*sb*2*a)*math.sqrt(math.pi*a/(1 + 1.464*(a/c)**1.65))

        def k_pece2(a, c, d1, beta, s):
            rows, _ = em.table_9b_5(a/c, d1, a/d1)
            g = [sum(v*beta**j for j, v in enumerate(row)) for row in rows]
            return sum(gi*x for gi, x in zip(g, em.crack_centre_terms(s, d1, a)))*math.sqrt(math.pi*a/(1 + 1.464*(a/c)**1.65))
        worst = 0.0
        for ac in (0.125, 0.25, 0.5, 1.0):
            for d1 in (0.25, 0.5):
                for adl in (0.2, 0.4, 0.6, 0.8):
                    a = adl*d1
                    c = a/ac
                    for sm, sb in ((100, 0), (0, 100), (100, 50)):
                        scale = max(abs(k_pece2(a, c, d1, b, [sm + sb, 0, 0, 0, 0])) for b in (-1, 1))
                        for beta, phi in ((-1, -math.pi/2), (1, math.pi/2)):
                            worst = max(worst, abs(k_pece1(a, c, d1, phi, sm, sb) - k_pece2(a, c, d1, beta, [sm - sb, 2*sb, 0, 0, 0]))/scale)
        self.assertLess(worst, 0.15)
        # Positive σb (tension at x = t) raises K at B for a centred crack (EDR-A19: the printed sign of Eq. 9B.86 gives the opposite).
        self.assertGreater(em.kpece1_factors(0.1, 0.2, 1.0, 0.5, math.pi/2, 1.0)['mb'], 0)
        self.assertGreater(k_pece2(0.1, 0.2, 0.5, 1, [-100, 200, 0, 0, 0]), 0)

    def test_reference_stress_9c35(self):
        r = run(shape='elliptical', depth=0.1, d1=0.3, half_length=0.4, membrane_stress=10000, bending_stress=2000)
        ref = r['reference_stress']
        alpha, d = (0.2/1)/(1 + 1/0.4), 0.3 - 0.1
        pm, pb = 10000, -2000                       # Pb in tension at the nearer surface (x = 0) is −σb
        x = pb + 3*pm*alpha
        den = (1 - alpha)**2 + 4*d*alpha/1
        self.assertAlmostEqual(ref['sigma_ref'], (x + math.sqrt(x**2 + 9*pm**2*den))/(3*den), places=6)
        narrow = run(shape='elliptical', depth=0.1, d1=0.3, half_length=0.4, half_width=1.0, membrane_stress=10000)['reference_stress']
        self.assertAlmostEqual(narrow['alpha'], 0.2*0.4/1.0, places=12)                         # 9C.40, W < c + t
        inf = run(shape='infinite', loading='polynomial', depth=0.1, d1=0.7, stress=[10000, 0, 0, 0, 0])['reference_stress']
        self.assertAlmostEqual(inf['alpha'], 0.2, places=12)                                     # 9C.37
        self.assertAlmostEqual(inf['d'], 0.3 - 0.1, places=12)                                   # ligament to the nearer surface

    def test_shell_identifiers_and_limits(self):
        for component, orientation, shape, ident in (('cylinder', 'longitudinal', 'infinite', 'KCECLL'), ('cylinder', 'circumferential', 'infinite', 'KCECCL'),
                                                     ('cylinder', 'longitudinal', 'elliptical', 'KCECLE'), ('cylinder', 'circumferential', 'elliptical', 'KCECCE'),
                                                     ('sphere', 'longitudinal', 'infinite', 'KSECCL'), ('sphere', 'longitudinal', 'elliptical', 'KSECCE')):
            kw = dict(component=component, orientation=orientation, shape=shape, inside_radius=20.0, depth=0.1, d1=0.4, loading='polynomial', stress=[10000, 0, 0, 0, 0])
            if shape == 'elliptical':
                kw['half_length'] = 0.4
            r = run(**kw)
            self.assertEqual(r['solution'].split(' / ')[0], ident)
            self.assertEqual(r['solution'].split(' / ')[1], 'R' + ident[1:])
        with self.assertRaisesRegex(ValueError, 'Ri/t'):
            run(component='cylinder', inside_radius=4.0, shape='infinite', loading='polynomial', depth=0.1, d1=0.4, stress=[1, 0, 0, 0, 0])
        with self.assertRaisesRegex(ValueError, 'inside the wall'):
            run(shape='elliptical', depth=0.35, d1=0.3, half_length=1.0, membrane_stress=1)
        with self.assertRaisesRegex(ValueError, '0.1'):
            run(shape='infinite', loading='polynomial', depth=0.02, d1=0.05, stress=[1, 0, 0, 0, 0])
        with self.assertRaisesRegex(ValueError, '9B.3.8.2'):
            run(shape='elliptical', depth=0.15, d1=0.3, half_length=0.5, membrane_stress=1)       # (d1 − a)/t = 0.15 < 0.2
        with self.assertRaisesRegex(ValueError, '0.125'):
            run(shape='elliptical', loading='polynomial', depth=0.05, d1=0.4, half_length=0.5, stress=[1, 0, 0, 0, 0])

    def test_us_si_equivalence(self):
        sf, kf = 0.006894757293168361, 0.006894757293168361*0.0254**0.5
        for kw in (dict(shape='elliptical', depth=0.1, d1=0.35, half_length=0.4, half_width=4.0, membrane_stress=10000, bending_stress=2000, residual_profile=[5000, 0, 0, 0, 0]),
                   dict(shape='infinite', loading='polynomial', depth=0.1, d1=0.6, stress=[10000, 2000, 0, 0, 0])):
            us = run(**kw)
            conv = {k: (v*25.4 if k in ('depth', 'd1', 'half_length', 'half_width') else [x*sf for x in v] if k in ('stress', 'residual_profile')
                        else v*sf if k in ('membrane_stress', 'bending_stress') else v) for k, v in kw.items()}
            si = em.embedded(EmbeddedRequest(unit_system='SI', thickness=25.4, yield_strength=40000*sf, toughness=80000*kf, **conv))
            self.assertAlmostEqual(us['lr'], si['lr'], places=9)
            for a, b in zip(us['points'], si['points']):
                self.assertAlmostEqual(a['fad']['kr'], b['fad']['kr'], places=9)

    def test_api_figures(self):
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            for kw, figure in ((dict(shape='elliptical', depth=0.1, d1=0.35, half_length=0.4, membrane_stress=10000), '9B.3(a)'),
                               (dict(shape='infinite', loading='polynomial', depth=0.1, d1=0.35, stress=[10000, 0, 0, 0, 0]), '9B.3(b)')):
                r = client.post('/api/embedded-crack', json={**BASE, **kw})
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json()['figure']['figure_figure'], figure)
                self.assertIn('Embedded crack FAD', r.json()['fad_svg'])
                self.assertEqual(r.json()['disposition'], 'not_evaluated')


if __name__ == '__main__':
    unittest.main()
