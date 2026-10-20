"""Circumferential surface cracks in a cylinder: Tables 9B.11/9B.14/9B.15, KCSCCL1/2, KCSCCE1/2 with RCSCCL1/2, RCSCCE1/2."""
import copy
import json
import math
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.circumferential import _dataset, circumferential, table_9b_11, table_9b_14_15
from backend.ffs.models import CircumferentialRequest

ROOT = Path(__file__).resolve().parents[1]
PSI = 0.006894757293168361
RESIDUAL = [61.80, 12.36, 1520.28, -3457.71, 2172.27]          # PTB-14 Example 9.6, Annex 9D Eq. 9D.8 from the outside surface
EX_9_6 = dict(unit_system='SI', shape='360', surface='outside', loading='pressure', inside_radius=244.47, thickness=9.53, depth=3.0,
              pressure=4.4, moment=36.8e6, residual_profile=RESIDUAL, yield_strength=240, toughness=68.9801, lr_max=1.25)
EX_9_7 = dict(unit_system='SI', shape='semi_elliptical', surface='outside', loading='polynomial', inside_radius=244.47, thickness=9.53,
              depth=4.0, half_length=7.5, pressure=4.4, stress=[55.3569, 0, 0, 0, 0], moment_x=36.8e6, residual_profile=RESIDUAL,
              yield_strength=240, toughness=68.9801, deepest_constraint='plane_strain', tip_constraint='plane_stress', lr_max=1.25)


def run(**body):
    return circumferential(CircumferentialRequest.model_validate(body))


class DatasetTests(unittest.TestCase):
    def test_tables_complete_and_flat_plate_limit(self):
        t11 = _dataset('9B.11')
        self.assertEqual(len(t11['nodes']), 70)
        self.assertTrue(all(n['inside'][0] == 1.12 and n['outside'][0] == 1.12 for n in t11['nodes'] if n['ratios'][1] == 0))
        for table, flat in (('9B.14', 'table_9b_12_2021.json'), ('9B.15', 'table_9b_13_2021.json')):
            data = _dataset(table)
            self.assertEqual(len(data['nodes']), 420)
            reference = {tuple(n['ratios']): n for n in json.loads((ROOT/'backend/ffs/data'/flat).read_text())['nodes']}
            for node in data['nodes']:
                if node['ratios'][0] == 0.0:
                    ref = reference[tuple(node['ratios'])]
                    self.assertLess(max(abs(x - y) for x, y in zip(node['a0'] + node['a1'], ref['a0'] + ref['a1'])), 5e-6, node['ratios'])
        self.assertEqual(sum(not n['available'] for n in _dataset('9B.14')['nodes']), 96)
        self.assertEqual(sum(not n['available'] for n in _dataset('9B.15')['nodes']), 63)
        self.assertEqual(len(_dataset('9B.14')['label_discrepancies']), 5)   # pages 650 (two records), 665, 674 (two blocks)

    def test_ptb14_printed_coefficients(self):
        # PTB-14:2023 Table E9.7-1 (Table 9B.15 rows) and Table E9.6-1 (Table 9B.11, outside surface).
        node = _dataset('9B.15')['index'][(1/60, 0.5, 0.4)]
        self.assertEqual([round(v, 5) for v in node['a0']], [1.00743, -0.76277, 3.29300, -2.77665, -2.09303, 4.32357, -1.80347])
        self.assertEqual([round(v, 5) for v in node['a5']], [0.98586, -0.61446, 2.56591, -1.23971, -3.57874, 4.85581, -1.80000])
        node = _dataset('9B.15')['index'][(0.05, 1.0, 0.6)]
        self.assertEqual([round(v, 5) for v in node['a1']], [0.25167, 0.49325, 0.85599, -0.78686, -0.92838, 1.42299, -0.54589])
        for (tr, at), g0 in (((0.025, 0.2), 1.316699), ((0.025, 0.4), 1.820527), ((0.05, 0.2), 1.301318), ((0.05, 0.4), 1.738126)):
            self.assertEqual(_dataset('9B.11')['index'][(tr, at)]['outside'][0], g0)
        g, _ = table_9b_11('outside', 9.53/244.47, 3.0/9.53)
        for got, want in zip(g, (1.575783, 0.845760, 0.603165, 0.478949, 0.418926)):
            self.assertAlmostEqual(got, want, delta=3e-5)


class ExampleTests(unittest.TestCase):
    def test_ptb14_example_9_6_360_degree_outside_crack(self):
        r = run(**EX_9_6)
        p = r['points'][0]
        self.assertEqual(r['solution'], 'KCSCCL1 / RCSCCL1')
        self.assertAlmostEqual(r['stresses']['sigma_0'], 75.5152, places=3)
        self.assertAlmostEqual(r['stresses']['sigma_1'], -0.7563, places=3)
        self.assertAlmostEqual(r['reference_stress']['mr'], 15.7664, places=3)
        self.assertAlmostEqual(r['reference_stress']['nr'], 100.6394, places=3)
        self.assertAlmostEqual(r['reference_stress']['sigma_ref'], 108.8309, places=3)
        self.assertAlmostEqual(r['lr'], 0.4535, places=4)
        self.assertAlmostEqual(p['kp'], 11.5327, delta=3e-4)
        self.assertAlmostEqual(p['k_residual'], 14.4476, delta=3e-4)
        self.assertAlmostEqual(p['fad']['xi'], 1.088922, places=5)
        self.assertAlmostEqual(p['fad']['kr'], 0.40246, delta=2e-5)
        self.assertEqual(r['fad_status'], 'within_envelope')

    def test_ptb14_example_9_7_semi_elliptical_outside_crack(self):
        r = run(**EX_9_7)
        ref = r['reference_stress']
        self.assertEqual(r['solution'], 'KCSCCE2 / RCSCCE2')
        for key, want, tol in (('z', 1.0061, 1e-4), ('u', 1.0407, 1e-4), ('pm_eq', 97.7558, 1e-3), ('beta', 0.9261, 1e-4),
                               ('sigma_ref_9c513', 102.3585, 5e-3), ('moment_term', 19.5624, 1e-3), ('sigma_ref', 121.9209, 5e-3)):
            self.assertAlmostEqual(ref[key], want, delta=tol, msg=key)
        self.assertAlmostEqual(r['lr'], 0.5080, places=4)
        self.assertAlmostEqual(r['q'], 1.5189, places=4)
        deepest, tip0, tip_pi = r['points']
        for point, kp, kr_res, kr, g in ((deepest, 8.1403, 12.3804, 0.3217, (1.1907, 0.7396, 0.5729, 0.4825, 0.4244, 1.1697)),
                                          (tip0, 7.1117, 6.9920, 0.2154, (1.0427, 0.1868, 0.07389, 0.03883, 0.02373, 1.0152))):
            self.assertAlmostEqual(point['kp'], kp, places=4)
            self.assertAlmostEqual(point['k_residual'], kr_res, delta=2e-4)
            self.assertAlmostEqual(point['fad']['kr'], kr, places=4)
            for key, value in zip(('G0', 'G1', 'G2', 'G3', 'G4', 'G5'), g):
                self.assertAlmostEqual(point['g'][key], value, delta=6e-5, msg=key)
        self.assertEqual(deepest['constraint'], 'plane_strain')
        self.assertEqual(tip0['constraint'], 'plane_stress')
        self.assertAlmostEqual(tip_pi['g']['G6'], -tip0['g']['G6'])
        self.assertAlmostEqual(tip_pi['g']['G5'], tip0['g']['G5'])

    def test_us_si_equivalence(self):
        si = run(**EX_9_7)
        us = run(**{**EX_9_7, 'unit_system': 'US', 'inside_radius': 244.47/25.4, 'thickness': 9.53/25.4, 'depth': 4/25.4, 'half_length': 7.5/25.4,
                    'pressure': 4.4/PSI, 'stress': [55.3569/PSI, 0, 0, 0, 0], 'moment_x': 36.8e6/(25.4*4.4482216152605),
                    'residual_profile': [v/PSI for v in RESIDUAL], 'yield_strength': 240/PSI, 'toughness': 68.9801/(PSI*0.0254**0.5)})
        self.assertAlmostEqual(si['lr'], us['lr'], places=9)
        for a, b in zip(si['points'], us['points']):
            self.assertAlmostEqual(a['fad']['kr'], b['fad']['kr'], places=9)
            self.assertAlmostEqual(a['kp'], b['kp']*PSI*0.0254**0.5, places=6)


class SolutionTests(unittest.TestCase):
    def test_360_stress_split_and_inside_crack_face_pressure(self):
        ri, t, m = 50.0, 5.0, 2.0e6
        ro = ri + t
        r = run(unit_system='SI', shape='360', surface='inside', inside_radius=ri, thickness=t, depth=1.0, pressure=0, moment=m,
                yield_strength=300, toughness=100)
        i_moment = math.pi*(ro**4 - ri**4)/4
        s0, s1 = r['stresses']['sigma_0'], r['stresses']['sigma_1']
        self.assertAlmostEqual(s0, m*ri/i_moment, places=9)          # bending stress at the inside surface
        self.assertAlmostEqual(s0 + s1, m*ro/i_moment, places=9)     # and at the outside surface (x = t)
        p = run(unit_system='SI', shape='360', surface='inside', inside_radius=ri, thickness=t, depth=1.0, pressure=10,
                yield_strength=300, toughness=100)
        self.assertEqual(p['stresses']['crack_face_pressure'], 10)
        self.assertAlmostEqual(p['stresses']['sigma_m'], 10*ri**2/(ro**2 - ri**2))
        semi = run(unit_system='SI', shape='semi_elliptical', surface='inside', inside_radius=ri, thickness=t, depth=1.0, half_length=4.0,
                   pressure=10, yield_strength=300, toughness=100)
        g0 = semi['points'][0]['g']['G0']
        self.assertAlmostEqual(semi['points'][0]['kp']*math.sqrt(1000), g0*10*ro**2/(ro**2 - ri**2)*math.sqrt(math.pi*1.0/semi['q']), places=9)

    def test_reference_stress_options_and_limits(self):
        base = run(**EX_9_7)
        excluded = run(**{**EX_9_7, 'polynomial_includes_axial': False})
        self.assertGreater(excluded['reference_stress']['sigma_ml'], base['reference_stress']['sigma_ml'])
        no_moment = run(**{**EX_9_7, 'moment_x': 0})
        self.assertIn('M = 0', no_moment['reference_stress']['branch'])
        both = run(**{**EX_9_7, 'moment_y': 20e6})
        self.assertNotAlmostEqual(both['points'][1]['kp'], both['points'][2]['kp'])
        self.assertAlmostEqual(both['reference_stress']['moment'], math.hypot(36.8e6, 20e6))
        thick = dict(unit_system='SI', shape='360', surface='inside', loading='polynomial', inside_radius=15.0, thickness=10.0, depth=2.0,
                     stress=[100, -20, 0, 0, 0], yield_strength=300, toughness=100)
        r = run(**thick)
        self.assertIn('1 ≤ Ri/t < 2', r['reference_stress']['branch'])
        # 0.98.8: 1 < Ri/t < 2 under pressure interpolates with the heavy-wall Table 9C.3 value (9C.5.7.1 bullet, EDR-C117).
        thick_pressure = run(**{**thick, 'loading': 'pressure', 'stress': None, 'pressure': 10})
        self.assertIn('1 < Ri/t < 2', thick_pressure['reference_stress']['branch'])
        with self.assertRaisesRegex(ValueError, 'Ri/t < 1'):
            run(**{**thick, 'inside_radius': 8.0})
        with self.assertRaisesRegex(ValueError, '>360°'):
            run(unit_system='US', shape='semi_elliptical', surface='inside', inside_radius=1.0, thickness=1.0, depth=0.4, half_length=12.8,
                pressure=100, yield_strength=30000, toughness=60000)
        with self.assertRaisesRegex(ValueError, '0.03125'):
            run(**{**EX_9_7, 'half_length': 200})
        with self.assertRaisesRegex(ValueError, 'a/t ≤ 0.8'):
            run(**{**EX_9_7, 'depth': 8.5})
        with self.assertRaises(ValidationError):
            CircumferentialRequest.model_validate({**EX_9_7, 'half_length': None})
        with self.assertRaises(ValidationError):
            CircumferentialRequest.model_validate({**EX_9_6, 'moment_x': 1})

    def test_api_returns_figure_and_fad(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'w.sqlite')) as client:
            r = client.post('/api/circumferential-crack', json=EX_9_7)
            self.assertEqual(r.status_code, 200, r.text)
            data = r.json()
            self.assertEqual(data['figure']['figure_figure'], '9B.16')
            self.assertTrue(data['fad_svg'].startswith('<svg'))
            r = client.post('/api/circumferential-crack', json=EX_9_6)
            self.assertEqual(r.json()['figure']['figure_figure'], '9B.14')
            self.assertEqual(client.post('/api/circumferential-crack', json={**EX_9_7, 'depth': 8.5}).status_code, 422)


if __name__ == '__main__':
    unittest.main()
