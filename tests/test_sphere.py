"""Cracks in spheres: KSTC/RSTC, KSSCCL1/2 with RSSCCL1/2, KSSCCE1/2 with RSSCCE1/2 (Annex 9B.6 / 9C.6)."""
import json
import math
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs import sphere as sp
from backend.ffs.primary_profile import fit_quartic
from backend.ffs.models import SphereRequest

DATA = Path(__file__).resolve().parents[1]/'backend/ffs/data'
BASE = dict(unit_system='US', inside_radius=100.0, thickness=2.0, pressure=300.0, yield_strength=40000.0, toughness=100000.0)


def run(**kw):
    return sp.sphere(SphereRequest(**{**BASE, **kw}))


def lame(surface, ri, t, p, n=201):
    """Least-squares quartic of the thick-sphere hoop stress, x/t from the cracked surface (independent of Eqs. 9B.208/9B.209)."""
    ro = ri + t
    samples = []
    for k in range(n):
        u = k/(n - 1)
        r = ri + u*t if surface == 'inside' else ro - u*t
        samples.append((u, p*ri**3/(ro**3 - ri**3)*(1 + ro**3/(2*r**3))))
    return fit_quartic(samples)


class SphereTablesTest(unittest.TestCase):
    def test_transcription_counts_and_printed_values(self):
        kstc = json.loads((DATA/'table_9b_16_17_2021.json').read_text())
        self.assertEqual([r['label'] for r in kstc['rows']], ['1/100', '1/60', '1/20', '1/10', '1/5', '1/3'])
        self.assertEqual(kstc['rows'][0]['inside']['G0'][0], 0.99617614)             # PDF 717
        self.assertEqual(kstc['rows'][-1]['inside']['Gp'][4], 0.630449841)
        t18 = json.loads((DATA/'table_9b_18_2021.json').read_text())
        self.assertEqual(len(t18['nodes']), 63)
        first = next(n for n in t18['nodes'] if n['t_over_ri'] == 0.001 and n['a_over_t'] == 0.05)
        self.assertEqual(first['inside'][0], 1.024082)                                 # PDF 719
        for node in t18['nodes']:
            if node['a_over_t'] == 0:
                self.assertEqual(node['inside'], [1.12, 0.682, 0.5245, 0.4404, 0.379075])
        for table, cylinder in (('9B.19', 'table_9b_12_2021.json'), ('9B.20', 'table_9b_13_2021.json')):
            data = json.loads((DATA/f'table_{table.replace(".", "_").lower()}_2021.json').read_text())
            self.assertEqual(len(data['nodes']), 230)
            cyl = {(round(n['ratios'][0], 6), n['ratios'][1], n['ratios'][2]): n for n in json.loads((DATA/cylinder).read_text())['nodes']}
            same = 0
            for n in data['nodes']:
                if n['t_over_ri'] == 0 or n['a_over_t'] == 0:
                    c = cyl[(round(n['t_over_ri'], 6), n['a_over_c'], n['a_over_t'])]
                    self.assertEqual((n['a0'], n['a1']), (c['a0'], c['a1']), (table, n['t_over_ri'], n['a_over_c'], n['a_over_t']))
                    same += 1
            self.assertEqual(same, 74)   # flat plate (t/Ri = 0) and a/t = 0 rows equal the cylinder tables

    def test_dataset_integrity_is_enforced(self):
        for table, (filename, sha) in sp.DATASETS.items():
            import hashlib
            self.assertEqual(hashlib.sha256((DATA/filename).read_bytes()).hexdigest(), sha, table)


class SphereSolutionTest(unittest.TestCase):
    def test_pressure_forms_reproduce_the_lame_stress(self):
        # Eqs. 9B.208/9B.209 and 9B.211/9B.212 against the polynomial forms (9B.210/9B.215) with a fitted Lamé hoop stress.
        for shape in ('360', 'semi_elliptical'):
            for surface in ('inside', 'outside'):
                for tr in (0.01, 0.05, 0.2):
                    t = 100*tr
                    geo = dict(shape=shape, surface=surface, inside_radius=100.0, thickness=t, depth=0.4*t, half_length=(1.6*t if shape != '360' else None))
                    pres = run(**geo, loading='pressure')
                    poly = run(**{**geo, 'pressure': 0.0}, loading='polynomial', stress=lame(surface, 100.0, t, 300.0),
                               crack_face_pressure=300.0 if surface == 'inside' else 0.0)
                    for a, b in zip(pres['points'], poly['points']):
                        self.assertAlmostEqual(a['kp']/b['kp'], 1, delta=2e-5, msg=(shape, surface, tr, a['position']))

    def test_kstc_and_rstc(self):
        r = run(shape='through_wall', half_length=3.0)
        ref = r['reference_stress']
        lam = 1.818*3/math.sqrt(200)
        self.assertAlmostEqual(ref['lambda'], lam, places=12)
        mt = (1.0005 + 0.49001*lam + 0.32409*lam**2)/(1 + 0.50144*lam - 0.011067*lam**2)
        ro = 102.0
        pm = 300*100**2/(ro**2 - 100**2)
        x = 2/100
        pb = 300*ro**3/(ro**3 - 100**3)*(0.75*x - 1.5*x**2 + 2.25*x**3)
        self.assertAlmostEqual(ref['sigma_ref'], (pb + math.sqrt(pb**2 + 9*(mt*pm)**2))/3, places=6)
        # Linear interpolation in t/Ri between the 1/60 and 1/20 rows (t/Ri = 0.02).
        rows = json.loads((DATA/'table_9b_16_17_2021.json').read_text())['rows']
        fit = lambda row: sum(a*lam**j for j, a in enumerate(row['inside']['Gp']))
        w = (0.02 - 1/60)/(0.05 - 1/60)
        gp = fit(rows[1])*(1 - w) + fit(rows[2])*w
        self.assertAlmostEqual(r['points'][0]['kp'], 300*ro**2/(ro**2 - 100**2)*gp*math.sqrt(math.pi*3), places=6)
        with self.assertRaisesRegex(ValueError, 'project limit'):
            run(shape='through_wall', half_length=60.0)

    def test_reference_stress_forms(self):
        semi = run(shape='semi_elliptical', depth=0.5, half_length=2.0)['reference_stress']
        a, c, t, ri = 0.5, 2.0, 2.0, 100.0
        lam_a = 1.818*c/math.sqrt(ri*a)
        mt = (1.0005 + 0.49001*lam_a + 0.32409*lam_a**2)/(1 + 0.50144*lam_a - 0.011067*lam_a**2)
        ms = 1/(1 - a/t + (a/t)/mt)
        alpha = (a/t)/(1 + t/c)
        g = 1 - 20*(a/(2*c))**0.75*alpha**3
        pm, pb = sp.pressure_pm_pb(300, ri, t)
        self.assertAlmostEqual(semi['sigma_ref'], (g*pb + math.sqrt((g*pb)**2 + 9*(ms*pm*(1 - alpha)**2)**2))/(3*(1 - alpha)**2), places=6)
        ring = run(shape='360', depth=0.5)['reference_stress']
        al = 0.25
        self.assertAlmostEqual(ring['sigma_ref'], (pb + math.sqrt(pb**2 + 9*(pm/(1 - al)*(1 - al)**2)**2))/(3*(1 - al)**2), places=6)

    def test_us_si_equivalence(self):
        sf, kf = 0.006894757293168361, 0.006894757293168361*0.0254**0.5
        for kw in (dict(shape='through_wall', half_length=3.0), dict(shape='360', depth=0.5), dict(shape='semi_elliptical', depth=0.5, half_length=2.0, surface='outside')):
            us = run(**kw)
            si_kw = {k: (v*25.4 if k in ('depth', 'half_length') else v) for k, v in kw.items()}
            si = sp.sphere(SphereRequest(unit_system='SI', inside_radius=2540.0, thickness=50.8, pressure=300*sf, yield_strength=40000*sf,
                                         toughness=100000*kf, **si_kw))
            self.assertAlmostEqual(us['lr'], si['lr'], places=9)
            for a, b in zip(us['points'], si['points']):
                self.assertAlmostEqual(a['fad']['kr'], b['fad']['kr'], places=9)

    def test_domain_refusals(self):
        with self.assertRaisesRegex(ValueError, 'prints no coefficients'):
            run(shape='semi_elliptical', inside_radius=10.0, thickness=2.5, depth=0.5, half_length=12.0)    # t/Ri 0.25, a/c 0.042
        with self.assertRaisesRegex(ValueError, '0.3333'):
            run(shape='semi_elliptical', inside_radius=5.0, thickness=2.0, depth=0.5, half_length=2.0)
        with self.assertRaisesRegex(ValueError, '0.8'):
            run(shape='360', depth=1.8)
        for bad in (dict(shape='360', depth=0.5, loading='membrane_bending'), dict(shape='through_wall', half_length=2, loading='polynomial', stress=[1]*5),
                    dict(shape='semi_elliptical', depth=0.5), dict(shape='360', depth=0.5, crack_face_pressure=10)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                SphereRequest(**{**BASE, **bad})

    def test_api_figures_and_fad(self):
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            for kw, figure in ((dict(shape='through_wall', half_length=3), '9B.21'), (dict(shape='360', depth=0.5), '9B.22'),
                               (dict(shape='semi_elliptical', depth=0.5, half_length=2, surface='outside'), '9B.23')):
                r = client.post('/api/sphere-crack', json={**BASE, **kw})
                self.assertEqual(r.status_code, 200, r.text)
                body = r.json()
                self.assertEqual(body['figure']['figure_figure'], figure)
                self.assertIn('Sphere crack FAD', body['fad_svg'])
                self.assertEqual(body['disposition'], 'not_evaluated')
            self.assertEqual(client.post('/api/sphere-crack', json={**BASE, 'shape': '360', 'depth': 1.9}).status_code, 422)
            self.assertEqual(client.get('/api/development').json().get('versions', {}).get('sphere_crack_calculator', '1.0.0'), '1.0.0')


if __name__ == '__main__':
    unittest.main()
