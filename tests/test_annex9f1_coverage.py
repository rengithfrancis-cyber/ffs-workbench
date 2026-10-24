"""Annex 9F.1–9F.3 (0.98.15, EDR-C126): sub-size Charpy corrections (plates and the pipeline procedure, Eqs. 9F.1–9F.13), the
hyperbolic-tangent transition curve (9F.14–9F.21), the exemption-curve transition and reference temperatures (9F.22–9F.35) with the
Part 9 Table 9.2 comparison, the J/CTOD/K relationships (9F.36–9F.39), the ASME VIII toughness (9F.40–9F.43), Table 9F.1, Table 9F.3
and the recorded statements (PDF 872–880)."""
import math
from pathlib import Path
import tempfile
import unittest
import uuid

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs import charpy_9f as ch
from backend.ffs.level1 import reference_temperature
from backend.ffs.models import CharpyToughnessRequest, PipelineCharpySpec
from backend.ffs.tearing import TABLE_9F3


def run(**blocks):
    return ch.charpy_toughness(CharpyToughnessRequest.model_validate({'unit_system': blocks.pop('unit_system', 'US'), **blocks}))


class SubsizeTests(unittest.TestCase):
    def test_plate_corrections_with_the_errata_sign(self):
        s = run(subsize_plate={'cv_ss': 30, 'tt_ss': 60, 't_ss': 0.125})['subsize_plate']
        self.assertAlmostEqual(s['cv_std'], 30*(10/25.4)/0.125, places=12)                                # 9F.1: C_V-ss·(t_std/t_ss)
        self.assertAlmostEqual(s['t_shift'], -92.52*math.log(2*(2.54*0.125)**0.25 - 1), places=12)        # 9F.4, errata 23-879 item 16
        self.assertEqual(s['equations'], ['9F.1', '9F.2', '9F.4']); self.assertIn('EDR-D14', s['caution'])
        si = run(unit_system='SI', subsize_plate={'cv_ss': 40, 'tt_ss': 10, 't_ss': 5})['subsize_plate']
        self.assertAlmostEqual(si['t_shift'], -51.4*math.log(2*0.5**0.25 - 1), places=12)                 # 9F.3, errata 23-879 item 16

    def test_pipeline_procedure_steps_1_to_6_by_hand(self):
        p = run(subsize_pipeline={'specimen_size': '1/2', 't_ss': 0.197, 't_nwt': 0.5, 'temperature': 40, 'cv_ss': 20, 'cv_us_ss': 40})['subsize_pipeline']
        self.assertEqual((p['c_a'], p['c_b']), (36.0, 30.0))                                                # STEP 1 table
        sa = 1.1*(20/40 - 0.1); self.assertAlmostEqual(p['sa_ss'], sa, places=12)                            # 9F.5
        tc = 40 - 30*math.log(sa/(1 - sa)) + 36; self.assertAlmostEqual(p['tc_ss'], tc, places=12)          # 9F.8
        t_c = tc + 66*0.5**0.55*(0.197**-0.7 - 0.394**-0.7); self.assertAlmostEqual(p['tc_full'], t_c, places=10)   # 9F.9
        sa_full = 1/(1 + math.exp(-((40 - t_c) + 50)/33)); self.assertAlmostEqual(p['sa_full'], sa_full, places=12)  # 9F.10
        self.assertAlmostEqual(p['cv_us_full'], 40*0.394/0.197, places=12)                                   # 9F.11
        self.assertAlmostEqual(p['cv_full'], 80*(0.9*sa_full + 0.1), places=10); self.assertEqual(p['cv_equation'], '9F.12')
        self.assertEqual([d[0] for d in p['derived']], ['SA_ss', 'T_c-ss'])
        for size, ca, cb in (('1/4', 22, 19), ('1/3', 28, 24), ('2/3', 41, 32), ('full', 50, 33)):
            self.assertEqual((ch.PIPELINE_CA[size], ch.PIPELINE_CB[size]), (ca, cb))

    def test_pipeline_procedure_derives_the_missing_quantities(self):
        # SA_ss and T_c-ss known → C_V-US-ss cannot follow from them alone, so C_V-ss is also needed; C_V-ss and T_c-ss → SA (9F.7) → US (9F.6).
        p = run(subsize_pipeline={'specimen_size': '1/2', 't_ss': 0.197, 't_nwt': 0.5, 'temperature': 40, 'cv_ss': 20, 'tc_ss': 83.0})['subsize_pipeline']
        sa = 1/(1 + math.exp(-((40 - 83.0) + 36)/30)); self.assertAlmostEqual(p['sa_ss'], sa, places=12)      # 9F.7
        self.assertAlmostEqual(p['cv_us_ss'], 20/(0.9*sa + 0.1), places=12)                                  # 9F.6
        low = run(subsize_pipeline={'specimen_size': '1/2', 't_ss': 0.197, 't_nwt': 0.5, 'temperature': -60, 'cv_ss': 3, 'cv_us_ss': 40})['subsize_pipeline']
        self.assertTrue(low['lower_shelf']); self.assertEqual(low['cv_equation'], '9F.13'); self.assertAlmostEqual(low['cv_full'], 3*0.394/0.197, places=12)
        self.assertIsNone(low['tc_full']); self.assertLess(low['sa_ss'], 0)                                 # 9F.5 gives SA_ss < 0 → 9F.8 not solvable
        low2 = run(subsize_pipeline={'specimen_size': '1/2', 't_ss': 0.197, 't_nwt': 0.5, 'temperature': -60, 'cv_ss': 5, 'cv_us_ss': 40, 'tc_ss': 80})['subsize_pipeline']
        self.assertTrue(low2['lower_shelf']); self.assertEqual(low2['cv_equation'], '9F.13'); self.assertIsNotNone(low2['tc_full'])
        with self.assertRaises(ValueError):
            run(subsize_pipeline={'specimen_size': '1/2', 't_ss': 0.197, 't_nwt': 0.5, 'temperature': -60, 'cv_ss': 41, 'cv_us_ss': 40})    # SA_ss ≥ 1: 9F.8 unsolvable
        with self.assertRaises(ValueError):
            ch.pipeline_subsize(PipelineCharpySpec(t_ss=0.197, t_nwt=0.5, temperature=40, cv_ss=20))        # one quantity: no transformation
        with self.assertRaises(ValidationError):
            CharpyToughnessRequest(unit_system='SI', subsize_pipeline={'t_ss': 5, 't_nwt': 12, 'temperature': 5, 'cv_ss': 20, 'cv_us_ss': 40})


class TransitionCurveTests(unittest.TestCase):
    def test_fit_recovers_an_exact_tanh_curve(self):
        pts = [[t, 30 + 25*math.tanh((t - 20)/30)] for t in range(-80, 141, 10)]
        f = ch.fit_transition([tuple(p) for p in pts])
        for key, value in (('A', 30), ('B', 25), ('C', 30), ('D', 20)):
            self.assertAlmostEqual(f[key], value, places=5, msg=key)
        self.assertAlmostEqual(f['cv_upper_shelf'], 55, places=5); self.assertAlmostEqual(f['cv_lower_shelf'], 5, places=5)   # 9F.15/9F.16 inverted
        self.assertLess(f['rms_error'], 1e-5)
        noisy = ch.fit_transition([(t, 30 + 25*math.tanh((t - 20)/30) + (0.4 if i % 2 else -0.4)) for i, t in enumerate(range(-80, 141, 10))])
        self.assertLess(abs(noisy['D'] - 20), 1.0); self.assertLess(noisy['rms_error'], 0.5)
        with self.assertRaises(ValueError):
            ch.fit_transition([(0, 10), (10, 10), (20, 10), (30, 10)])

    def test_inverse_temperatures_9f_19_to_9f_21(self):
        f = ch.fit_transition([(t, 30 + 25*math.tanh((t - 20)/30)) for t in range(-80, 141, 10)])
        t, eq = ch.temperature_for_energy(f, 40.0, 0.05)
        self.assertEqual(eq, '9F.19'); self.assertAlmostEqual(ch.tanh_curve((f['A'], f['B'], f['C'], f['D']), t), 40.0, places=6)
        self.assertAlmostEqual(t, 20 + 30/2*math.log((40 - 5)/(55 - 40)), places=4)                          # 9F.19 by hand
        t_ls, eq_ls = ch.temperature_for_energy(f, f['cv_lower_shelf'], 0.05)
        self.assertEqual(eq_ls, '9F.20'); self.assertAlmostEqual(t_ls, 20 + 15*math.log(0.05/0.95), places=4)
        t_us, eq_us = ch.temperature_for_energy(f, f['cv_upper_shelf'], 0.05)
        self.assertEqual(eq_us, '9F.21'); self.assertAlmostEqual(t_us, 20 + 15*math.log(0.95/0.05), places=4)
        with self.assertRaises(ValueError):
            ch.temperature_for_energy(f, 80.0, 0.05)
        r = run(transition={'points': [[t, 30 + 25*math.tanh((t - 20)/30)] for t in range(-80, 141, 20)], 'target_cv': 40})['transition']
        self.assertEqual(r['temperature_equation'], '9F.19'); self.assertIn('9F.19', r['equations'])


class ExemptionTests(unittest.TestCase):
    def test_tref_and_the_printed_level1_and_part12_forms(self):
        e = run(exemption={'curve': 'A', 'specified_yield': 36000, 'sulfur': 'low'})['exemption']
        self.assertAlmostEqual(e['tref'], 73.73637587964583, places=9)                                       # 9F.29 (existing hand value)
        lower = 1.84 + 0.738*(36/66.7)**2; upper = 147.6; c = 61 + 36/2.83 - upper/5.86                     # 9F.61, 9F.65, 9F.69 as the text cites
        self.assertEqual(e['shelves_as_printed']['equations'], ['9F.61', '9F.65', '9F.69'])
        self.assertAlmostEqual(e['level1_reference_temperature'], 114 + c/4*math.log((15 - lower)/(upper - 15)), places=10)   # 9F.31
        self.assertAlmostEqual(e['part12_reference_temperature'], 114 + c/4*math.log((30 - lower)/(upper - 30)), places=10)   # 9F.35
        self.assertEqual((e['level1_equation'], e['part12_equation'], e['level1_energy'], e['part12_energy']), ('9F.31', '9F.35', 15.0, 30.0))
        hs = run(exemption={'curve': 'B', 'specified_yield': 36000, 'sulfur': 'high', 'steel_type': 'low_alloy'})['exemption']
        self.assertEqual(hs['shelves_as_printed']['equations'], ['9F.61', '9F.67', '9F.69']); self.assertEqual((hs['level1_equation'], hs['level1_energy']), ('9F.33', 20.0))
        si = run(unit_system='SI', exemption={'curve': 'C', 'specified_yield': 250, 'sulfur': 'low'})['exemption']
        self.assertEqual((si['level1_equation'], si['part12_equation'], si['level1_energy'], si['part12_energy']), ('9F.30', '9F.34', 20.0, 40.0))
        self.assertEqual(si['shelves_as_printed']['equations'], ['9F.60', '9F.64', '9F.68'])
        self.assertAlmostEqual(si['level1_reference_temperature'], 3.3 + (34 + 250/35.1 - 200/14.3)/4*math.log((20 - (2.5 + (250/460)**2))/(200 - 20)), places=10)
        si_la = run(unit_system='SI', exemption={'curve': 'D', 'specified_yield': 250, 'steel_type': 'low_alloy'})['exemption']
        self.assertEqual((si_la['level1_equation'], si_la['level1_energy']), ('9F.32', 27.0))

    def test_table_9_2_is_reproduced_by_the_recorded_combination(self):
        for curve in 'ABCD':
            for sigma in (30, 36, 50):
                e = run(exemption={'curve': curve, 'specified_yield': sigma*1000})['exemption']
                t92 = e['table_9_2']
                self.assertAlmostEqual(t92['value'], reference_temperature('US', 'carbon', curve, sigma)[0], places=9)
                self.assertLess(abs(t92['reproduction_difference']), 0.5, (curve, sigma, t92))                 # 9F.25 + 73.8 ft·lb + 9F.69 reproduce the table
                self.assertEqual(t92['reproduction'] - t92['value'], t92['reproduction_difference'])
        e = run(exemption={'curve': 'A', 'specified_yield': 36000})['exemption']['table_9_2']
        self.assertGreater(abs(e['difference_as_printed']), 1.0)                                              # the printed-cited shelves do not
        self.assertIn('EDR-C126', e['note'])
        far = run(exemption={'curve': 'A', 'specified_yield': 150000})['exemption']['table_9_2']
        self.assertIn('unavailable', far)                                                                     # outside the printed table range
        with self.assertRaises(ValueError):
            ch.level1_reference('A', 10.0, 20.0, 50.0, 25.0, False)


class ParameterTests(unittest.TestCase):
    def test_k_from_j_and_ctod_9f_36_to_9f_39(self):
        p = run(parameters={'j': 800, 'ctod': 0.004, 'yield_strength': 36000, 'tensile_strength': 58000, 'modulus': 29e6, 'poisson': 0.3})['parameters']
        self.assertAlmostEqual(p['k_jc'], math.sqrt(800*29e6/(1 - 0.09)), places=6)                          # 9F.36
        self.assertEqual(p['flow_stress'], 47000.0)                                                           # 9F.39
        self.assertAlmostEqual(p['j_from_ctod'], 1.5*47000*0.004, places=9)                                   # 9F.37
        self.assertAlmostEqual(p['k_dc'], math.sqrt(1.5*47000*0.004*29e6/0.91), places=6)                     # 9F.38
        self.assertEqual(p['equations'], ['9F.36', '9F.37', '9F.38', '9F.39']); self.assertEqual(p['k_unit'], 'psi√in')
        si = run(unit_system='SI', parameters={'j': 100, 'modulus': 200000})['parameters']
        self.assertAlmostEqual(si['k_jc'], math.sqrt(100*200000/0.91)/math.sqrt(1000), places=9)             # kJ/m²·MPa → MPa√m
        self.assertAlmostEqual(si['k_jc'], 148.25, places=1)
        with self.assertRaises(ValueError):
            run(parameters={'ctod': 0.004, 'modulus': 29e6})
        with self.assertRaises(ValueError):
            run(parameters={'modulus': 29e6})

    def test_viii_toughness_9f_40_to_9f_43(self):
        v = run(viii={'curve': 'A', 'specified_yield': 36000, 'temperature': -10})['viii']
        self.assertAlmostEqual(v['dynamic']['k'], 28.612694031876142, places=9); self.assertEqual(v['dynamic']['equation'], '9F.41')
        self.assertEqual(v['static']['equation'], '9F.43'); self.assertGreater(v['static']['k'], v['dynamic']['k'])
        si = run(unit_system='SI', viii={'curve': 'B', 'specified_yield': 250, 'temperature': 0})['viii']
        self.assertEqual((si['dynamic']['equation'], si['static']['equation'], si['k_unit']), ('9F.40', '9F.42', 'MPa√m'))

    def test_table_9f_1_equivalent_minimum_of_three(self):
        m = run(minimum_of_three={'values': [90, 100, 120], 'kind': 'K'})['minimum_of_three']
        self.assertEqual((m['rank'], m['equivalent_minimum'], m['scatter_excessive']), (1, 90.0, False))
        bad = run(minimum_of_three={'values': [50, 100, 120], 'kind': 'K'})['minimum_of_three']
        self.assertTrue(bad['scatter_excessive']); self.assertIn('additional test data', bad['scatter_note'])  # 50 < 0.7 × 90
        j_ok = run(minimum_of_three={'values': [50, 100, 120], 'kind': 'J'})['minimum_of_three']
        self.assertFalse(j_ok['scatter_excessive'])                                                           # J bounds 0.5–2.0 × average
        for n, rank in ((5, 1), (6, 2), (10, 2), (11, 3), (15, 3), (16, 4), (20, 4), (21, 5), (25, 5), (26, 6), (30, 6)):
            r = ch.minimum_of_three([float(i) for i in range(1, n + 1)], 'K')
            self.assertEqual((r['rank'], r['equivalent_minimum']), (rank, float(rank)), n)
            self.assertNotIn('scatter_excessive', r) if n > 3 else None
        with self.assertRaises(ValidationError):
            CharpyToughnessRequest(minimum_of_three={'values': [1, 2]})

    def test_table_9f_3_listing_matches_the_tearing_module(self):
        for si in (False, True):
            t = run(unit_system='SI' if si else 'US', include_jr_table=True)['jr_table']
            self.assertEqual(t['table'], '9F.3M' if si else '9F.3'); self.assertEqual(len(t['rows']), len(TABLE_9F3))
            for row in t['rows']:
                name, us, sim = TABLE_9F3[row['key']]
                src = sim if si else us
                self.assertEqual((row['material'], row['temperature'], row['thickness'], row['j_initiation'], row['c_r'], row['n_r']), (name, *src))


class GuidanceTests(unittest.TestCase):
    def test_statements_cover_the_scope_definition_sampling_testing_and_estimation_clauses(self):
        r = run(include_jr_table=True)
        clauses = [g['clause'] for g in r['guidance']]
        self.assertEqual(clauses, ['9F.1', '9F.2.1', '9F.2.2(a)', '9F.2.4.1', '9F.3.1', '9F.3.3.1', '9F.3.3.2', '9F.3.3.3', '9F.3.4'])
        text = ' '.join(g['statement'] for g in r['guidance'])
        for needle in ('ASTM E1820', 'ASTM E1921', 'ISO 15653:2018', 'Table 9F.1', 'exemption curves A–D', '9F.4.2', 'retired component', 'dynamic J-R'):
            self.assertIn(needle, text)
        self.assertEqual(r['disposition'], 'not_evaluated'); self.assertEqual(r['charpy_version'], '1.1.0')
        with self.assertRaises(ValidationError):
            CharpyToughnessRequest()

    def test_endpoint_registry_and_versions(self):
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            body = {'unit_system': 'US', 'transition': {'points': [[-40, 5], [-20, 8], [0, 14], [20, 26], [40, 40], [60, 50], [80, 56], [100, 58]], 'target_cv': 15},
                    'exemption': {'curve': 'A', 'specified_yield': 36000}, 'minimum_of_three': {'values': [90, 100, 120]}}
            r = client.post('/api/charpy-toughness', json=body)
            self.assertEqual(r.status_code, 200, r.text); out = r.json()
            self.assertIsInstance(out['fingerprint'], str); self.assertEqual(out['charpy_version'], '1.1.0'); self.assertEqual(out['request']['exemption']['curve'], 'A')
            self.assertAlmostEqual(out['exemption']['table_9_2']['value'], 89.4, places=6)
            self.assertEqual(client.post('/api/charpy-toughness', json={'unit_system': 'US', 'transition': {'points': [[0, 10], [10, 10], [20, 10], [30, 10]]}}).status_code, 422)
            self.assertEqual(client.post('/api/charpy-toughness', json={'unit_system': 'US'}).status_code, 422)
            versions = client.get('/api/development').json()
            self.assertEqual(versions['versions']['charpy_toughness_calculator'], '1.1.0')
            project = client.post('/api/projects', json={'name': 'charpy'}).json()
            saved = client.post('/api/tool-runs', json={'tool': 'charpy', 'request': body, 'title': 'ch', 'project_id': project['id'],
                                                        'expected_fingerprint': out['fingerprint'], 'idempotency_key': str(uuid.uuid4())})
            self.assertEqual(saved.status_code, 201, saved.text)
            self.assertEqual(client.get(f"/api/tool-runs/{saved.json()['id']}").json()['tool'], 'charpy')
            report = client.get(f"/api/tool-runs/{saved.json()['id']}/report")
            self.assertEqual(report.status_code, 200, report.text[:300]); self.assertIn('9F.29', report.text)


if __name__ == '__main__':
    unittest.main()
