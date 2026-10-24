"""Annex 9F.4 (0.98.16, EDR-C127): ASME XI lower-bound curves with truncation (9F.44–9F.47), the Master Curve Weibull forms, median and
prediction (9F.48–9F.53, 9F.83–9F.85) with T0 by Options A–D and the 9F.4.5–9F.4.7 shifts, the upper shelf and the 9F.126 cap, electroslag
welds (9F.122–9F.125), warm pre-stress (9F.127–9F.129), the Charpy-based J-R curve (9F.130–9F.133), Table 9F.2 with dJ/da and the
recorded statements (PDF 881–898, 917)."""
import math
from pathlib import Path
import tempfile
import unittest
import uuid

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs import toughness_9f4 as te
from backend.ffs.master_curve import master_curve_kjc, option_a_t0
from backend.ffs.models import ToughnessEstimationRequest
from backend.ffs.properties import TABLE_9F_2

MC = {'reference_source': 'test', 'applicability_note': 'test'}


def run(**blocks):
    return te.toughness_estimation(ToughnessEstimationRequest.model_validate({'unit_system': blocks.pop('unit_system', 'US'), 'temperature': blocks.pop('temperature', 40.0), **blocks}))


class AsmeXiTests(unittest.TestCase):
    def test_curves_by_hand_truncation_and_reference_routes(self):
        x = run(temperature=40, asme_xi={'rt_ndt': 10.0})['asme_xi']
        self.assertAlmostEqual(x['kic'], 33.2 + 2.806*math.exp(0.02*(30 + 100)), places=10)                    # 9F.45
        self.assertAlmostEqual(x['kir'], 26.8 + 1.223*math.exp(0.0144*(30 + 160)), places=10)                  # 9F.47
        self.assertEqual((x['t_ref'], x['truncation'], x['equations']), (10.0, 100.0, ['9F.45', '9F.47']))
        si = run(unit_system='SI', temperature=20, asme_xi={'rt_ndt': -10.0, 'chemistry': 'qualified'})['asme_xi']
        self.assertAlmostEqual(si['kic'], 36.5 + 3.084*math.exp(0.036*(30 + 56)), places=10)                   # 9F.44
        self.assertAlmostEqual(si['kir'], 29.5 + 1.344*math.exp(0.0260*(30 + 89)), places=10)                  # 9F.46
        self.assertEqual((si['truncation'], si['equations']), (220.0, ['9F.44', '9F.46']))
        hot = run(temperature=200, asme_xi={'rt_ndt': 0.0})['asme_xi']
        self.assertEqual(hot['kic'], 100.0); self.assertTrue(hot['truncated']['kic']); self.assertGreater(hot['kic_untruncated'], 100)   # 9F.4.2.1(e)(1)
        curve = run(temperature=40, asme_xi={'curve': 'A', 'specified_yield': 36000})['asme_xi']
        self.assertAlmostEqual(curve['t_ref'], 73.73637587964583, places=9); self.assertIn('9F.29', curve['equations'])   # STEPs 2–3
        self.assertEqual(len(curve['sweep']), 61); self.assertTrue(all(p['kic'] <= 100.0 for p in curve['sweep']))
        with self.assertRaises(ValidationError):
            ToughnessEstimationRequest(temperature=40, asme_xi={'curve': 'A'})


class MasterCurveTests(unittest.TestCase):
    def test_weibull_median_and_prediction_consistency(self):
        for si, t, t0 in ((False, 40.0, 20.0), (True, 10.0, -5.0)):
            med = te.median_kjc(t, t0, si)
            self.assertAlmostEqual(med, (30 + 70*math.exp(0.0190*15)) if si else (27 + 64*math.exp(0.0106*20)), places=10)   # 9F.52 / 9F.53
            k0 = te.scale_k0(t, t0, si)
            ref = 25.0 if si else 1.0
            self.assertAlmostEqual(te.cumulative_probability(med, k0, ref, si), 0.5, places=12)                # 9F.50/9F.51 at the median, L = 25 mm (1 in)
            self.assertEqual(te.cumulative_probability(1.0, k0, ref, si), 0.0)
            self.assertAlmostEqual(te.weibull_probability(med, k0, 20.0 if si else 18.2, ref, si), 0.5, places=12)   # 9F.48/9F.49 with the project K_min
            kjc, length, eq = master_curve_kjc(t, t0, 0.05, 2*ref, si)
            pf = te.cumulative_probability(kjc, k0, length, si)
            self.assertLess(abs(pf - 0.05), 0.002)                                                              # printed constants agree within rounding
            k0_84 = (31 + 77*math.exp(0.0190*(t - t0))) if si else (28.1 + 70.1*math.exp(0.0106*(t - t0)))
            self.assertLess(abs(k0_84/k0 - 1), 0.004)

    def test_t0_options_and_adjustments_through_the_tool(self):
        a = run(temperature=40, crack_length=2.0, master_curve={'t0_method': 'exemption_curve', 'exemption_curve': 'A', 'sulfur': 'low', 'specified_yield': 36000, **MC})['master_curve']
        self.assertAlmostEqual(a['t0'], option_a_t0('A', 'low', 36000, False)[0], places=12)
        self.assertAlmostEqual(a['kjc'], master_curve_kjc(40, a['t0'], 0.05, 2.0, False)[0], places=12)
        self.assertEqual(a['crack_front_length'], 2.0); self.assertIn('9F.85', a['equations']); self.assertIn('9F.55', a['equations'])
        self.assertEqual(len(a['curves']), 41); self.assertTrue(all(c['p05'] < c['p50'] < c['p95'] for c in a['curves']))
        s = run(temperature=40, master_curve={'t0_method': 'supplied', 'reference_temperature': 20, 'modern_cr_mo': True, **MC})['master_curve']
        self.assertTrue(any('API 934' in n for n in s['notes']))                                             # 9F.4.3.4
        b = run(temperature=40, master_curve={'t0_method': 'cvn_single', 'cv': 25, 'cv_temperature': 30, 'specified_yield': 36000, 'sulfur': 'low', **MC})['master_curve']
        self.assertIn('9F.71', b['equations']); self.assertIn('9F.75', b['equations']); self.assertEqual(b['t0_record']['detail']['delta_t0'], 32.4)
        c = run(temperature=40, master_curve={'t0_method': 'cvn_t28', 't_reference': 10, 'cv_upper_shelf': 60, 'specified_yield': 36000, **MC})['master_curve']
        self.assertAlmostEqual(c['t0'], 10 - 142 + 36/0.725 - 60/24.2 + 32.4, places=10)                     # 9F.75
        d = run(temperature=40, master_curve={'t0_method': 'toughness_tests', 'test_temperature': 0, 'test_toughness': 60, 'test_thickness': 1.0, **MC})['master_curve']
        self.assertAlmostEqual(d['t0'], 0 - (1/0.0106)*math.log((60 - 27)/64), places=10)                     # 9F.80/9F.82 with B = 1 in
        arrest = run(temperature=40, yield_strength=38000, master_curve={'t0_method': 'supplied', 'reference_temperature': 20, **MC,
                                                                        't0_adjustments': {'loading_rate': 'arrest', 'basis': 'event'}})['master_curve']
        self.assertEqual(arrest['figure_9f_5']['loading_rate'], 'arrest'); self.assertGreater(arrest['t0'], 20)
        self.assertEqual(arrest['figure_9f_5']['t0_static'], 20); self.assertEqual(len(arrest['figure_9f_5']['shifted']), 41)
        dyn = run(temperature=40, yield_strength=38000, master_curve={'t0_method': 'supplied', 'reference_temperature': 20, **MC,
                                                                     't0_adjustments': {'loading_rate': 'dynamic', 'k_rate_dynamic': 1000, 'basis': 'event'}})
        self.assertIn('9F.94', dyn['equations']); self.assertIn('9F.97', dyn['equations'])
        temper = run(temperature=40, master_curve={'t0_method': 'supplied', 'reference_temperature': -100, **MC,
                                                   't0_adjustments': {'temper_embrittlement': {'grade': '2.25cr_1mo_base'}, 'basis': 'vintage'}})
        self.assertIn('9F.114', temper['equations']); self.assertIn('9F.116', temper['equations']); self.assertGreater(temper['master_curve']['t0'], -100)
        with self.assertRaises(ValidationError):
            ToughnessEstimationRequest(temperature=40, master_curve={'t0_method': 'supplied', 'reference_temperature': 20, **MC,
                                                                    'constraint_9h': {'material_note': 'x', 'linearity_note': 'y'}})


class UpperShelfAndCapTests(unittest.TestCase):
    def test_options_a_b_and_eq_9f_126(self):
        r = run(temperature=40, master_curve={'t0_method': 'supplied', 'reference_temperature': 20, **MC}, upper_shelf={'cv_upper_shelf': 60, 'modulus': 29e6})
        u = r['upper_shelf']
        self.assertAlmostEqual(u['j1mm'], 4.482*60**1.28, places=9); self.assertAlmostEqual(u['j_crit'], 0.7*u['j1mm'], places=9)   # 9F.89, 9F.90
        self.assertAlmostEqual(u['k_us'], math.sqrt(u['j_crit']*29e6/0.91)/1000, places=9); self.assertEqual(u['equations'], ['9F.89', '9F.90'])
        self.assertEqual(r['k_mat']['k_mat'], min(r['master_curve']['kjc'], u['k_us'])); self.assertEqual(r['k_mat']['equation'], '9F.126')
        med = run(unit_system='SI', temperature=20, upper_shelf={'cv_upper_shelf': 80, 'modulus': 200000, 'correlation': 'median'})['upper_shelf']
        self.assertAlmostEqual(med['j1mm'], 0.74*80**1.28, places=9); self.assertEqual(med['equations'][0], '9F.86')
        self.assertAlmostEqual(med['k_us'], math.sqrt(0.7*med['j1mm']*200000/0.91)/math.sqrt(1000), places=9)
        self.assertEqual(run(temperature=40, upper_shelf={'option': 'B'})['upper_shelf']['k_us'], 100.0)                                  # 9F.91
        self.assertEqual(run(unit_system='SI', temperature=40, upper_shelf={'option': 'B', 'chemistry': 'qualified'})['upper_shelf']['k_us'], 220.0)   # 9F.92
        hot = run(temperature=300, master_curve={'t0_method': 'supplied', 'reference_temperature': -50, 'upper_shelf_toughness': 150, **MC})
        self.assertEqual((hot['k_mat']['k_mat'], hot['k_mat']['cap_applied']), (150.0, True))
        with self.assertRaises(ValidationError):
            ToughnessEstimationRequest(temperature=40, upper_shelf={'cv_upper_shelf': 60})


class OtherBlockTests(unittest.TestCase):
    def test_electroslag_9f_122_to_9f_125(self):
        e = run(temperature=40, electroslag={'fatt': 150, 'specified_yield': 60000, 'cv_upper_shelf': 60})['electroslag']
        self.assertAlmostEqual(e['t54j'], 137.4, places=10); self.assertFalse(e['above_reported_limit'])
        t28 = (150 - 12.6) - 0.26*(47.34 + 60/2.828); self.assertAlmostEqual(e['t28j'], t28, places=10)        # 9F.125
        self.assertAlmostEqual(e['t0'], t28 - 142 + 60/0.725 - 60/24.2 + 32.4, places=10)                     # 9F.75
        si = run(unit_system='SI', temperature=20, electroslag={'fatt': 180, 'specified_yield': 400, 'cv_upper_shelf': 80})['electroslag']
        self.assertAlmostEqual(si['t28j'], (180 - 7) - 0.26*(26.3 + 400/35.1), places=10); self.assertTrue(si['above_reported_limit'])   # 9F.124, 9F.122
        self.assertEqual(si['equations'], ['9F.122', '9F.124', '9F.74'])

    def test_warm_prestress_9f_127_to_9f_129(self):
        w = run(temperature=40, warm_prestress={'k1_wps': 80, 'k2': 20, 'k_mat': 50})['warm_prestress']
        self.assertAlmostEqual(w['kf'], 0.15*50 + math.sqrt(50*60) + 20, places=10); self.assertEqual(w['equations'], ['9F.128']); self.assertTrue(w['condition_d_met'])
        small = run(temperature=40, warm_prestress={'k1_wps': 80, 'k2': 40, 'k_mat': 50})['warm_prestress']            # K2 ≥ K1 − Kmat → K2 = K1
        self.assertEqual(small['k2'], 80.0); self.assertEqual(small['equations'], ['9F.127', '9F.128']); self.assertAlmostEqual(small['kf'], 0.15*50 + 80, places=10)
        none = run(temperature=40, warm_prestress={'k1_wps': 30, 'k2': 1, 'k_mat': 100})['warm_prestress']               # 9F.128 gives K_f ≤ K_mat
        self.assertEqual((none['kf'], none['equations'][-1], none['condition_d_met']), (100.0, '9F.129', False))

    def test_jr_curve_9f_130_to_9f_133(self):
        j = run(temperature=40, jr_curve={'cv_upper_shelf': 60, 'yield_strength': 36000, 'delta_a': [0.039, 0.1]})['jr_curve']
        m = 0.432*(60/73.7)**0.256 - 36/676 + 0.03
        self.assertAlmostEqual(j['m'], m, places=12); self.assertAlmostEqual(j['j1mm'], 4.482*60**1.28, places=9)   # 9F.133, 9F.89
        self.assertAlmostEqual(j['points'][0]['j_r'], j['j1mm'], places=9)                                            # 9F.131 at Δa = 0.039 in
        self.assertAlmostEqual(j['points'][1]['j_r'], j['j1mm']*(0.1/0.039)**m, places=9)
        si = run(unit_system='SI', temperature=20, jr_curve={'cv_upper_shelf': 80, 'yield_strength': 260, 'correlation': 'median', 'delta_a': [1.0, 2.0]})['jr_curve']
        self.assertAlmostEqual(si['m'], 0.432*(80/100)**0.256 - 260/4664 + 0.03, places=12)                          # 9F.132
        self.assertAlmostEqual(si['points'][0]['j_r'], 0.74*80**1.28, places=9); self.assertEqual(si['equations'], ['9F.86', '9F.132', '9F.130'])
        sup = run(temperature=40, jr_curve={'cv_upper_shelf': 60, 'yield_strength': 36000, 'j1mm': 500, 'm': 0.4, 'delta_a': [0.039]})['jr_curve']
        self.assertEqual((sup['j1mm'], sup['m'], sup['equations']), (500.0, 0.4, ['9F.131']))

    def test_table_9f_2_values_interpolation_and_conversion(self):
        for si in (False, True):
            a = run(unit_system='SI' if si else 'US', temperature=20, austenitic={})['austenitic']
            self.assertEqual(len(a['rows']), 12); self.assertEqual(a['table'], '9F.2M' if si else '9F.2')
            for row in a['rows']:
                band = TABLE_9F_2['SI' if si else 'US']['bands'].index(row['band'])
                self.assertEqual(row['jc'], TABLE_9F_2['SI' if si else 'US'][row['condition']][row['bound']][band])
        self.assertEqual(te.TABLE_9F_2_DJDA['US']['gta_weld']['mean'], (679.2, 534.0)); self.assertEqual(te.TABLE_9F_2_DJDA['SI']['wrought']['lower_bound'], (59.0, 79.0))
        sel = run(temperature=100, austenitic={'temperature': 100, 'condition': 'wrought', 'modulus': 28e6})['austenitic']['selected']
        self.assertEqual((sel['jc'], sel['djda']), (1224.0, 102.0)); self.assertAlmostEqual(sel['k_jc'], math.sqrt(1224*28e6/0.91)/1000, places=9)
        mid = run(temperature=500, austenitic={'temperature': 504.5, 'condition': 'gta_weld', 'bound': 'mean'})['austenitic']['selected']
        self.assertAlmostEqual(mid['jc'], (2808 + 1668)/2, places=9); self.assertIn('interpolation', mid['basis'])                       # note 3
        with self.assertRaises(ValueError):
            run(temperature=800, austenitic={'temperature': 800, 'condition': 'sa_weld'})
        with self.assertRaises(ValueError):
            run(temperature=2000, austenitic={'temperature': 2000, 'condition': 'wrought'})


class GuidanceTests(unittest.TestCase):
    def test_statements_and_the_endpoint(self):
        r = run(temperature=40, warm_prestress={'k1_wps': 80, 'k2': 20, 'k_mat': 50})
        clauses = [g['clause'] for g in r['guidance']]
        for c in ('9F.4.1', '9F.4.2.1', '9F.4.3.1', '9F.4.3.4', '9F.4.4.1', '9F.4.5.1', '9F.4.6.1', '9F.4.6.2(b)', '9F.4.6.3', '9F.4.7.1', '9F.4.9', '9F.4.10.1', '9F.4.10.4', '9F.4.11', '9F.4.12', '9F.4.13'):
            self.assertIn(c, clauses)
        text = ' '.join(g['statement'] for g in r['guidance'])
        for needle in ('RT_NDT', 'ASTM E1921', 'API 934', 'sigma phase', '885 °F', 'LCF', 'Table 9F.2', 'Table 9F.3', '9F.126'):
            self.assertIn(needle, text)
        self.assertEqual(r['disposition'], 'not_evaluated')
        with self.assertRaises(ValidationError):
            ToughnessEstimationRequest(temperature=40)
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            body = {'unit_system': 'US', 'temperature': 40, 'crack_length': 2.0, 'asme_xi': {'curve': 'A', 'specified_yield': 36000},
                    'master_curve': {'t0_method': 'exemption_curve', 'exemption_curve': 'A', 'sulfur': 'low', 'specified_yield': 36000, **MC}, 'upper_shelf': {'option': 'B'}}
            res = client.post('/api/toughness-estimation', json=body); self.assertEqual(res.status_code, 200, res.text); out = res.json()
            self.assertEqual(out['k_mat']['equation'], '9F.126'); self.assertEqual(out['estimation_version'], '1.1.0')
            self.assertEqual(client.post('/api/toughness-estimation', json={'unit_system': 'US', 'temperature': 40}).status_code, 422)
            self.assertEqual(client.post('/api/toughness-estimation', json={**body, 'austenitic': {'temperature': 2000, 'condition': 'wrought'}}).status_code, 422)
            self.assertEqual(client.get('/api/development').json()['versions']['toughness_estimation_calculator'], '1.1.0')
            project = client.post('/api/projects', json={'name': 'te'}).json()
            saved = client.post('/api/tool-runs', json={'tool': 'estimation', 'request': body, 'title': 'te', 'project_id': project['id'],
                                                        'expected_fingerprint': out['fingerprint'], 'idempotency_key': str(uuid.uuid4())})
            self.assertEqual(saved.status_code, 201, saved.text)
            report = client.get(f"/api/tool-runs/{saved.json()['id']}/report"); self.assertEqual(report.status_code, 200); self.assertIn('9F.126', report.text)


if __name__ == '__main__':
    unittest.main()
