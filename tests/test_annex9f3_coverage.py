"""Annex 9F.5 (0.98.17, EDR-C128): every printed cyclic law (Eqs. 9F.134–9F.170), the time-dependent laws (9F.171–9F.174), the unit
conversion (9F.175–9F.178), Tables 9F.6–9F.10 and the recorded statements (PDF 898–907, 919–928)."""
import math
from pathlib import Path
import tempfile
import unittest
import uuid

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs import growth_laws_9f5 as gl
from backend.ffs.crack_growth import PRESETS
from backend.ffs.models import GrowthLawsRequest


def run(**kw):
    return gl.growth_laws(GrowthLawsRequest.model_validate(kw))


def cyc(law, si=False, **kw):
    return run(unit_system='SI' if si else 'US', cyclic={'law': law, **kw})['cyclic']


class ParisFamilyTests(unittest.TestCase):
    def test_paris_threshold_temperature_and_welded_forms_by_hand(self):
        c, n, th = 3.6e-10, 3.0, 1.8
        self.assertAlmostEqual(cyc('paris', delta_k=20, c=c, n=n)['rate'], c*20**3, places=18)                                    # 9F.134
        p = cyc('paris_threshold', delta_k=20, c=c, n=n, threshold=th); self.assertEqual(p['equations'], ['9F.135']); self.assertAlmostEqual(p['rate'], c*8000, places=18)
        z = cyc('paris_threshold', delta_k=1.5, c=c, n=n, threshold=th); self.assertEqual((z['rate'], z['equations']), (0.0, ['9F.136']))
        t = cyc('paris_temperature', delta_k=20, c=c, n=n, threshold=th, modulus_ratio=1.2)
        self.assertAlmostEqual(t['rate'], c*(1.2*20)**3, places=18); self.assertEqual((t['r_e'], t['equations']), (1.2, ['9F.137', '9F.139']))    # 9F.137: C·(R_E·ΔK)^n = 4.97664e-6 (PDF 900; Codex R-10 anchor)
        self.assertAlmostEqual(t['rate'], 4.97664e-6, places=15)
        self.assertEqual(cyc('paris_temperature', delta_k=20, c=c, n=n, threshold=th, modulus_ratio=0.8)['r_e'], 1.0)                              # max[E_y/E_yT, 1]
        self.assertEqual(cyc('paris_temperature', delta_k=1.0, c=c, n=n, threshold=th)['equations'], ['9F.138', '9F.139'])
        w = cyc('modified_paris', delta_k=20, c=c, n=n, threshold=th); self.assertAlmostEqual(w['rate'], c*(8000 - 1.8**3), places=18); self.assertEqual(w['equations'], ['9F.140'])
        self.assertEqual(cyc('modified_paris', delta_k=1.0, c=c, n=n, threshold=th)['equations'], ['9F.141'])
        wt = cyc('modified_paris_temperature', delta_k=20, c=c, n=n, threshold=th, modulus_ratio=1.5)
        self.assertAlmostEqual(wt['rate'], c*((1.5*20)**3 - 1.8**3), places=18); self.assertEqual(wt['equations'], ['9F.142', '9F.139'])   # 9F.142: C·((R_E·ΔK)^n − ΔK_th^n) (PDF 901)
        wt12 = cyc('modified_paris_temperature', delta_k=20, c=c, n=n, threshold=th, modulus_ratio=1.2)
        self.assertAlmostEqual(wt12['rate'], 4.97454048e-6, places=15)                                                                          # Codex R-10 anchor
        self.assertEqual(cyc('modified_paris_temperature', delta_k=1.0, c=c, n=n, threshold=th)['equations'], ['9F.143', '9F.139'])

    def test_walker_forms_agree(self):
        w = cyc('walker', delta_k=20, r=0.3, c=3.6e-10, n=3, threshold=1.8, walker_m=0.5)
        eff = 20/(1 - 0.3)**0.5
        self.assertAlmostEqual(w['delta_k_eff'], eff, places=12); self.assertAlmostEqual(w['rate'], 3.6e-10*eff**3, places=18)                     # 9F.144/9F.145
        self.assertAlmostEqual(w['k_max'], 20/0.7, places=12)                                                                                   # 9F.146
        self.assertAlmostEqual(w['delta_k_eff_9f_147'], eff, places=12); self.assertAlmostEqual(w['delta_k_eff_9f_148'], eff, places=12)      # 9F.147/9F.148
        self.assertEqual(cyc('walker', delta_k=20, r=0.3, c=3.6e-10, n=3, threshold=1.8, walker_m=0.0)['rate'], cyc('paris', delta_k=20, c=3.6e-10, n=3)['rate'])
        self.assertEqual(cyc('walker', delta_k=20, r=0.3, c=3.6e-10, n=3, walker_m=0.5)['threshold'], 0.0)                                      # ΔK_th optional for 9F.144
        with self.assertRaises(ValidationError):
            GrowthLawsRequest(cyclic={'law': 'walker', 'delta_k': 20, 'r': 0.3, 'n': 3})

    def test_bilinear_and_trilinear_stages(self):
        kw = dict(c1=1e-12, n1=5, c2=1e-10, n2=3, c3=1e-9, n3=2, transition_1=10, transition_2=30, threshold=1.8)
        self.assertAlmostEqual(cyc('trilinear', delta_k=5, **kw)['rate'], 1e-12*5**5, places=18); self.assertEqual(cyc('trilinear', delta_k=5, **kw)['stage'], '9F.149')
        self.assertAlmostEqual(cyc('trilinear', delta_k=20, **kw)['rate'], 1e-10*20**3, places=18); self.assertEqual(cyc('trilinear', delta_k=20, **kw)['stage'], '9F.150')
        self.assertAlmostEqual(cyc('trilinear', delta_k=40, **kw)['rate'], 1e-9*40**2, places=18); self.assertEqual(cyc('trilinear', delta_k=40, **kw)['stage'], '9F.151')
        self.assertEqual(cyc('trilinear', delta_k=1.0, **kw)['rate'], 0.0)
        b = cyc('bilinear', delta_k=40, c1=1e-12, n1=5, c2=1e-10, n2=3, transition_1=10, threshold=1.8)
        self.assertAlmostEqual(b['rate'], 1e-10*40**3, places=18); self.assertEqual(b['equations'], ['9F.150', '9F.151'])
        with self.assertRaises(ValidationError):
            GrowthLawsRequest(cyclic={'law': 'trilinear', 'delta_k': 5, **{**kw, 'transition_2': 5}})

    def test_forman_nasgro_and_collipriest_by_hand(self):
        c, n, th, kic, dk, r = 1e-10, 3.0, 2.0, 100.0, 20.0, 0.1
        kmax = dk/(1 - r)
        f = cyc('modified_forman', delta_k=dk, r=r, c=c, n=n, threshold=th, k_ic=kic, forman_m=0.5, p=0.5, q=0.5)
        self.assertAlmostEqual(f['rate'], c*dk**n*((1 - r)**0.5*(1 - th/dk)**0.5)/(1 - kmax/kic)**0.5, places=18)                              # 9F.152
        self.assertAlmostEqual(f['walker_equivalent_m_w'], -0.5/3, places=12); self.assertEqual(f['equations'], ['9F.152', '9F.153'])
        g = cyc('nasgro', delta_k=dk, r=r, c=c, n=n, threshold=th, k_ic=kic, p=0.5, q=0.5, closure_f=0.3)
        self.assertAlmostEqual(g['rate'], c*dk**n*((1 - 0.3)**n*(1 - th/dk)**0.5)/((1 - r)**n*(1 - dk/((1 - r)*kic))**0.5), places=18)       # 9F.154
        k = cyc('collipriest', delta_k=dk, r=r, c=c, n=n, threshold=th, k_ic=kic)
        inner = math.log(dk**2/(th*(1 - r)*kic))/math.log((1 - r)*kic/th)
        self.assertAlmostEqual(k['rate'], c*(th*kic)**(n/2)*math.exp((n/2)*math.log(kic/th)*math.tanh(inner)), places=18)                    # 9F.155 with a = 1
        self.assertAlmostEqual(k['tanh_argument'], inner, places=12)
        with self.assertRaises(ValueError):
            cyc('modified_forman', delta_k=dk, r=0.9, c=c, n=n, threshold=th, k_ic=kic)                                                      # K_max ≥ K_IC
        with self.assertRaises(ValidationError):
            GrowthLawsRequest(cyclic={'law': 'nasgro', 'delta_k': dk, 'c': c, 'n': n, 'threshold': th})


class DataAndEnvironmentTests(unittest.TestCase):
    def test_pipeline_crude_oil_9f_156_to_9f_169(self):
        s = cyc('pipeline_crude', si=True, delta_k=20, r=0.1, crude='sour', h2s_ppm=100)
        cl, cu = 7.12e-16*100 + 3.40e-13, 2.50e-11*100 + 1.48e-7
        self.assertAlmostEqual(s['c_l'], cl, places=24); self.assertAlmostEqual(s['c_u'], cu, places=18); self.assertEqual((s['n_l'], s['n_u'], s['b'], s['threshold']), (6.40, 2.72, 4.0, 6.0))
        tran = (cl/cu)**(1/(2.72 - 6.40)); self.assertAlmostEqual(s['delta_k_tran'], tran, places=10)                                          # 9F.159
        self.assertAlmostEqual(s['rate'], cl*(20 + 4.0*0.1)**6.40, places=18); self.assertIn('9F.156', s['equations'])                        # 9F.156
        above = cyc('pipeline_crude', si=True, delta_k=60, r=0.1, crude='sour', h2s_ppm=100)
        self.assertAlmostEqual(above['rate'], cu*(60 + 0.4)**2.72, places=14); self.assertIn('9F.157', above['equations'])
        sweet = cyc('pipeline_crude', si=True, delta_k=20, r=0.0, crude='sweet')
        self.assertEqual((sweet['c_l'], sweet['n_l'], sweet['c_u'], sweet['n_u'], sweet['threshold']), (1.48e-11, 4.80, 4.00e-7, 1.90, 8.0))
        self.assertEqual(cyc('pipeline_crude', si=True, delta_k=5, crude='sweet')['rate'], 0.0)
        with self.assertRaises(ValueError):
            cyc('pipeline_crude', si=False, delta_k=20, crude='sweet')
        with self.assertRaises(ValidationError):
            GrowthLawsRequest(unit_system='SI', cyclic={'law': 'pipeline_crude', 'delta_k': 20, 'crude': 'sour'})

    def test_b31_12_hydrogen_9f_170_and_table_9f_10(self):
        for si in (False, True):
            k = gl.TABLE_9F_10['SI' if si else 'US']
            h = cyc('b31_12_hydrogen', si=si, delta_k=20, r=0.1)
            self.assertAlmostEqual(h['rate'], k['a1']*20**k['b1'] + 1/(1/(k['a2']*20**k['b2']) + 1/(k['a3']*20**k['b3'])), places=18)         # 9F.170
            self.assertEqual(h['equations'], ['9F.170', '9F.146'])
        self.assertEqual((gl.TABLE_9F_10['US']['a1'], gl.TABLE_9F_10['SI']['b3']), (2.1746e-10, 3.6147))
        self.assertIn('R < 0.5', cyc('b31_12_hydrogen', delta_k=20, r=0.6)['warning'])

    def test_tables_9f_6_to_9f_9_and_the_existing_presets(self):
        t = run(include_tables=True)['tables']
        self.assertEqual(len(t['table_9f_4_5']), len(PRESETS)); self.assertEqual(t['table_9f_4_5'][1]['c'], 3.6e-10)
        self.assertEqual([x['c'] for x in t['table_9f_6']], [8.61e-10, 8.61e-10, 3.80e-9, 3.80e-9]); self.assertEqual([x['threshold'] for x in t['table_9f_6']], [1.8, 1.8, 1.8, 0.0])
        air_low = next(x for x in t['table_9f_7'] if x['environment'] == 'air' and x['r_band'] == 'low')
        self.assertEqual((air_low['c1_mean'], air_low['c1_upper'], air_low['n1'], air_low['c2_mean'], air_low['c2_upper'], air_low['n2'], air_low['transition_mean'], air_low['transition_upper'], air_low['threshold_9f_8']),
                         (1.79e-15, 6.45e-15, 8.16, 4.29e-10, 7.31e-10, 2.88, 10.45, 9.07, 1.8))
        cp = next(x for x in t['table_9f_7'] if x['environment'] == 'marine_cp_1100' and x['r_band'] == 'high'); self.assertEqual((cp['c2_upper'], cp['n2'], cp['transition_upper']), (5.77e-7, 1.4, 11.94))
        self.assertEqual([x['threshold'] for x in t['table_9f_8']], [1.8, 1.8, 0.0]); self.assertEqual(len(t['table_9f_9']), 17)
        self.assertEqual(next(x for x in t['table_9f_9'] if x['key'] == 'vintage_kaiser')['c'], 1.51e-11)
        si = run(unit_system='SI', include_tables=True)['tables']
        self.assertEqual([x['c'] for x in si['table_9f_6']], [1.65e-8, 1.65e-8, 7.27e-8, 7.27e-8]); self.assertEqual([x['threshold'] for x in si['table_9f_8']], [2.0, 2.0, 0.0])
        self.assertEqual(next(x for x in si['table_9f_7'] if x['environment'] == 'marine_free' and x['r_band'] == 'low')['transition_mean'], 42.25)
        self.assertEqual(next(x for x in si['table_9f_9'] if x['key'] == 'maxey_nacl')['c'], 1.51e-9)
        # US ↔ SI consistency of the transcribed Paris constants through Eq. 9F.176 (within the printed rounding).
        for us_row, si_row in zip(t['table_9f_9'], si['table_9f_9']):
            self.assertLess(abs(us_row['c']*25.4/1.0988434**us_row['n']/si_row['c'] - 1), 0.03, us_row['key'])


class TimeConversionAndGuidanceTests(unittest.TestCase):
    def test_time_dependent_laws_9f_171_to_9f_174(self):
        self.assertAlmostEqual(run(time_dependent={'equation': '9F.171', 'k': 30, 'd': 1e-6, 'n': 2, 'k_upper': 100})['time_dependent']['rate'], 1e-6*900, places=15)
        self.assertAlmostEqual(run(time_dependent={'equation': '9F.172', 'k': 30, 'd': 1e-3, 'n': -0.5, 't_hours': 100, 'k_upper': 100})['time_dependent']['rate'], 1e-3*100**-0.5, places=15)
        self.assertEqual(run(time_dependent={'equation': '9F.173', 'k': 30, 'd': 2e-5, 'k_upper': 100})['time_dependent']['rate'], 2e-5)
        h = run(unit_system='SI', time_dependent={'equation': '9F.174', 'k': 30, 'd': 1e-7, 'n': 1.5, 'k_threshold': 10, 'k_upper': 60})['time_dependent']
        self.assertAlmostEqual(h['rate'], 1e-7*30**1.5, places=15); self.assertEqual(h['rate_unit'], 'mm/h'); self.assertIn('K_IC-H', h['note'])
        out = run(time_dependent={'equation': '9F.171', 'k': 5, 'd': 1e-6, 'n': 2, 'k_threshold': 10, 'k_upper': 100})['time_dependent']
        self.assertEqual(out['rate'], 0.0); self.assertIn('does not apply', out['note'])
        with self.assertRaises(ValueError):
            run(time_dependent={'equation': '9F.172', 'k': 30, 'd': 1e-3, 'n': -0.5, 't_hours': 0, 'k_upper': 100})
        with self.assertRaises(ValidationError):
            GrowthLawsRequest(time_dependent={'equation': '9F.171', 'k': 30, 'd': 1e-6, 'k_threshold': 50, 'k_upper': 40})

    def test_unit_conversion_reproduces_the_printed_table_pairs(self):
        for key, preset in PRESETS.items():
            us, si = preset['US'], preset['SI']
            conv = run(conversion={'c': us[0], 'n': us[1]})['conversion']
            self.assertLess(abs(conv['c_b']/si[0] - 1), 0.01, key)                                                                             # 9F.176 against Tables 9F.4M/9F.5M
            back = run(conversion={'c': si[0], 'n': si[1], 'direction': 'SI_to_US'})['conversion']
            self.assertLess(abs(back['c_b']/us[0] - 1), 0.01, key)
        t = run(conversion={'c': 1e-6, 'n': 2, 'kind': 'time'})['conversion']
        self.assertEqual(t['equations'], ['9F.177', '9F.178']); self.assertAlmostEqual(t['c_b'], 1e-6*25.4/1.0988434**2, places=15)
        self.assertEqual(run(conversion={'c': 1e-6, 'n': 2})['conversion']['equations'], ['9F.175', '9F.176'])

    def test_sweep_statements_and_endpoint(self):
        c = cyc('paris_threshold', delta_k=20, c=3.6e-10, n=3, threshold=1.8)
        self.assertGreater(len(c['figure_9f_7']), 30); self.assertTrue(all(p['delta_k'] > 1.8 for p in c['figure_9f_7']))
        r = run(include_tables=True)
        clauses = [g['clause'] for g in r['guidance']]
        for k in ('9F.5.1.1', '9F.5.1.2', '9F.5.1.3', '9F.5.1.4', '9F.5.2.1', '9F.5.2.9', '9F.5.3.1', '9F.5.3.2', '9F.5.3.3', '9F.5.3.4', '9F.5.3.10', '9F.5.4.2', '9F.5.5', '9F.5.6', '9F.5.7'):
            self.assertIn(k, clauses)
        text = ' '.join(g['statement'] for g in r['guidance'])
        for needle in ('KD-430', 'RSE-M', 'Code Case 2938', 'Figure 9F.8', 'Figure 9F.9', 'K_ISCC', 'reference [20]'):
            self.assertIn(needle, text)
        self.assertEqual(r['disposition'], 'not_evaluated')
        with self.assertRaises(ValidationError):
            GrowthLawsRequest()
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            body = {'unit_system': 'US', 'cyclic': {'law': 'walker', 'delta_k': 20, 'r': 0.3, 'c': 3.6e-10, 'n': 3, 'threshold': 1.8, 'walker_m': 0.5}, 'conversion': {'c': 3.6e-10, 'n': 3}}
            res = client.post('/api/growth-laws', json=body); self.assertEqual(res.status_code, 200, res.text); out = res.json()
            self.assertEqual(out['laws_version'], '1.0.2'); self.assertIn('9F.147', out['equations'])
            self.assertEqual(client.post('/api/growth-laws', json={'unit_system': 'US'}).status_code, 422)
            self.assertEqual(client.post('/api/growth-laws', json={'unit_system': 'US', 'cyclic': {'law': 'pipeline_crude', 'delta_k': 20, 'crude': 'sweet'}}).status_code, 422)
            self.assertEqual(client.get('/api/development').json()['versions']['growth_laws_calculator'], '1.0.2')
            project = client.post('/api/projects', json={'name': 'laws'}).json()
            saved = client.post('/api/tool-runs', json={'tool': 'laws', 'request': body, 'title': 'gl', 'project_id': project['id'], 'expected_fingerprint': out['fingerprint'], 'idempotency_key': str(uuid.uuid4())})
            self.assertEqual(saved.status_code, 201, saved.text)
            report = client.get(f"/api/tool-runs/{saved.json()['id']}/report"); self.assertEqual(report.status_code, 200); self.assertIn('9F.145', report.text)


if __name__ == '__main__':
    unittest.main()
