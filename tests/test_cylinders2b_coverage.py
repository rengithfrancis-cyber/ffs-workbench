"""Annex 9B.5.10–9B.5.12, 9B.5.16–9B.5.19, 9C.5.10–9C.5.12, 9C.5.16–9C.5.19 and 9C.14 (0.98.9): the longitudinal semi-elliptical tool on both
surfaces (Eqs. 9B.187/9B.188/9B.193, Tables 9B.12/9B.13 with the 9B.5.10.2(e) long-crack blend, Eq. 9C.85 with both Ms forms, Table 9C.2
internal and external columns), the weight-function outside route and the embedded-cylinder Figures 9B.17–9B.20
(PDF 550–551, 553–554, 761–763, 790, 793–794, 799–800, 806–810)."""
import math
from pathlib import Path
import tempfile
import unittest
import uuid

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs import longitudinal as lc
from backend.ffs.cylinder_tables import lookup_coefficients
from backend.ffs.heavy_wall import lookup_f_ref
from backend.ffs.infinite_crack import lookup as infinite_lookup
from backend.ffs.models import EmbeddedRequest, LongitudinalRequest, WeightFunctionRequest
from backend.ffs.stress_analysis import mt_cylinder_longitudinal
from backend.ffs.weight_function import weight_function
from test_heavy_wall import heavy
from test_manual_fad import run as engine_run
from test_pressure_solution import full_pressure

BASE = dict(unit_system='US', inside_radius=60, thickness=1, depth=0.2, half_length=1.6, pressure=275, yield_strength=38000, toughness=80000)
HEAVY = dict(inside_radius=1, thickness=1.5, depth=0.6, half_length=2.4)          # t/Ri = 1.5, a/t = 0.4, a/c = 0.25: Table 9C.2 node (PDF 807)


def run(**kw):
    return lc.longitudinal(LongitudinalRequest(**{**BASE, **kw}))


def tool_from_engine(data):
    v = data['inputs']
    return run(inside_radius=v['inside_radius'], thickness=v['thickness'], depth=v['depth'], half_length=v['half_length'],
               pressure=v['pressure'], yield_strength=v['yield_strength'])


class EngineAgreementTests(unittest.TestCase):
    def test_inside_pressure_equals_the_engine_full_eq_9b_187_route(self):
        # The engine's full Eq. 9B.187 is checked against independent 50-digit weight-function integrals (tests/test_pressure_solution.py);
        # the tool reproduces its K at both points and its paired 9C.85 reference stress (Pm = pRi/t, Pb = p/2, net-section Ms).
        data = full_pressure()
        engine = engine_run(data)
        tool = tool_from_engine(data)
        for position, eng_position in (('deepest', 'base'), ('surface', 'edge')):
            pt = next(p for p in tool['points'] if p['position'] == position)
            ep = next(p for p in engine['points'] if p['position'] == eng_position)
            self.assertAlmostEqual(pt['kp']/(ep['kp']*1000), 1, places=12)
            for i in range(5):
                self.assertAlmostEqual(pt['g'][f'G{i}'], ep['gi'][i], places=12)
        ref, eref = tool['reference_stress'], engine['pressure_solution']['reference_stress']
        self.assertAlmostEqual(ref['sigma_ref']/(eref['sigma_ref']*1000), 1, places=12)
        for key in ('ms', 'g', 'alpha', 'mt'):
            self.assertAlmostEqual(ref[key], eref[key], places=12)
        self.assertAlmostEqual(ref['lambda'], eref['lambda_a'], places=12)
        self.assertAlmostEqual(tool['lr'], engine['lr'], places=12)
        self.assertEqual((tool['solution'], tool['k_equation'], ref['branch']), ('KCSCLE1 / RCSCLE1', '9B.187', 'RCSCLE1'))
        self.assertEqual(tool['stresses']['crack_face_pressure'], 275)

    def test_heavy_wall_inside_equals_the_engine_table_9c2_branch(self):
        data = heavy()
        engine = engine_run(data)
        tool = tool_from_engine(data)
        self.assertEqual(tool['reference_stress']['f_ref'], 1.090)
        self.assertEqual(tool['reference_stress']['branch'], 'heavy_wall_9c124 (Table 9C.2, internal)')
        self.assertAlmostEqual(tool['lr'], engine['lr'], places=12)
        self.assertAlmostEqual(tool['points'][0]['kp']/(engine['points'][0]['kp']*1000), 1, places=12)


class OutsideSurfaceTests(unittest.TestCase):
    def test_eq_9b_188_by_hand_with_table_9b_13(self):
        r = run(surface='outside')
        ri, t, a, c, p = (BASE[k] for k in ('inside_radius', 'thickness', 'depth', 'half_length', 'pressure'))
        ro = ri + t
        q = 1 + 1.464*(a/c)**1.65
        self.assertEqual(r['coefficients']['table_9b_12_13']['table'], '9B.13')
        for pt in r['points']:
            g = [pt['g'][f'G{i}'] for i in range(5)]
            bracket = 2*g[0] + 2*g[1]*(a/ro) + 3*g[2]*(a/ro)**2 + 4*g[3]*(a/ro)**3 + 5*g[4]*(a/ro)**4
            self.assertAlmostEqual(pt['kp'], p*ri**2/(ro**2 - ri**2)*bracket*math.sqrt(math.pi*a/q), places=8)
            self.assertAlmostEqual(pt['equation']['a_over_ro'], a/ro, places=15)
        self.assertEqual(r['k_equation'], '9B.188')
        self.assertEqual(r['stresses'], {'pm': p*ri/t, 'pb': -p/2, 'crack_face_pressure': 0.0})      # 9C.48, 9C.50
        self.assertIn('9C.50', r['reference_stress']['equations'])
        # G0/G1 at the surface point are the A0 row sums at β = 0: the first coefficients of the Table 9B.13 rows.
        a0, a1, _ = lookup_coefficients('outside', {'t_over_ri': t/ri, 'a_over_c': a/c, 'a_over_t': a/t})
        surface = next(pt for pt in r['points'] if pt['position'] == 'surface')
        self.assertAlmostEqual(surface['g']['G0'], a0[0], places=12); self.assertAlmostEqual(surface['g']['G1'], a1[0], places=12)
        deepest = next(pt for pt in r['points'] if pt['position'] == 'deepest')
        self.assertAlmostEqual(deepest['g']['G0'], sum(a0), places=12)

    def test_thin_wall_limit_inside_and_outside_pressure_agree(self):
        # Tables 9B.12 and 9B.13 share the flat-plate row at t/Ri = 0; as t/Ri → 0 Eqs. 9B.187 and 9B.188 tend to the same value.
        inside = run(inside_radius=1e5)
        outside = run(inside_radius=1e5, surface='outside')
        for a, b in zip(inside['points'], outside['points']):
            self.assertAlmostEqual(a['kp']/b['kp'], 1, delta=1e-4)
        self.assertAlmostEqual(inside['lr']/outside['lr'], 1, delta=1e-4)

    def test_heavy_wall_outside_uses_the_external_column_of_table_9c2(self):
        outside = run(surface='outside', **HEAVY)
        inside = run(**HEAVY)
        self.assertEqual((outside['reference_stress']['f_ref'], inside['reference_stress']['f_ref']), (1.343, 1.090))   # PDF 807
        self.assertEqual(outside['reference_stress']['branch'], 'heavy_wall_9c124 (Table 9C.2, external)')
        self.assertAlmostEqual(outside['reference_stress']['sigma_ref'], 1.343*275, places=9)
        self.assertEqual(outside['reference_stress']['lookup']['column'], 'external')
        self.assertEqual(lookup_f_ref({'t_over_ri': 1.5, 'a_over_c': 0.25, 'a_over_t': 0.4}, 'outside')[0], 1.343)
        self.assertEqual(next(l for l in outside['limits'] if l['clause'] == '9C.14')['note'], 'applied')
        self.assertTrue(any('external column' in n for n in outside['notes']))
        self.assertEqual(outside['k_equation'], '9B.188')
        with self.assertRaisesRegex(ValueError, 'a/t = 0.15 is outside Table 9C.2'):
            run(surface='outside', inside_radius=1, thickness=1.5, depth=0.225, half_length=0.9)
        with self.assertRaisesRegex(ValueError, 't/Ri'):
            run(surface='outside', inside_radius=1, thickness=3.5, depth=1.4, half_length=5.6)
        # The polynomial form keeps Eq. 9C.85 in the heavy-wall range (9C.14 is given for internal pressure).
        poly = run(surface='outside', loading='polynomial', pressure=0, stress=[16500, 0, 0, 0, 0], **HEAVY)
        self.assertEqual(poly['reference_stress']['branch'], 'RCSCLE2')
        self.assertTrue(any('internal pressure only' in n for n in poly['notes']))
        self.assertEqual(next(l for l in poly['limits'] if l['clause'] == '9C.14')['note'], 'pressure loading only: 9C.85 used for the polynomial form')


class PolynomialAndLongCrackTests(unittest.TestCase):
    def test_eq_9b_193_uniform_stress_with_crack_face_pressure(self):
        r = run(loading='polynomial', pressure=0, stress=[16500, 0, 0, 0, 0], crack_face_pressure=275)
        a, c = BASE['depth'], BASE['half_length']
        root = math.sqrt(math.pi*a/(1 + 1.464*(a/c)**1.65))
        for pt in r['points']:
            self.assertAlmostEqual(pt['kp'], pt['g']['G0']*(16500 + 275)*root, places=9)
        self.assertEqual((r['solution'], r['k_equation']), ('KCSCLE2 / RCSCLE2', '9B.193'))
        self.assertEqual(r['reference_stress']['pm'], 16500); self.assertEqual(r['reference_stress']['pb'], 0)
        self.assertEqual(r['reference_stress']['equations'][:2], ['9C.4', '9C.5'])
        with self.assertRaisesRegex(ValidationError, 'no crack-face pressure'):
            LongitudinalRequest(**{**BASE, 'surface': 'outside', 'loading': 'polynomial', 'pressure': 0, 'stress': [1, 0, 0, 0, 0], 'crack_face_pressure': 1})
        with self.assertRaisesRegex(ValidationError, 'polynomial form only'):
            LongitudinalRequest(**{**BASE, 'stress': [1, 0, 0, 0, 0]})
        with self.assertRaisesRegex(ValidationError, 'positive internal pressure'):
            LongitudinalRequest(**{**BASE, 'pressure': 0})
        with self.assertRaisesRegex(ValueError, 'Compressive'):
            run(loading='polynomial', pressure=0, stress=[-100, 0, 0, 0, 0])

    def test_long_crack_blend_with_table_9b_10_and_continuity(self):
        ri, t, a = 1000.0, 1.0, 0.4
        rows, evidence = lc.table_9b_12_13('inside', t/ri, 0.004, a/t)
        a0, a1, _ = lookup_coefficients('inside', {'t_over_ri': t/ri, 'a_over_c': 0.03125, 'a_over_t': a/t})
        g_long, _ = infinite_lookup('9B.10', 'inside', t/ri, a/t)
        w = 0.004/0.03125
        self.assertAlmostEqual(sum(rows['a0']), w*sum(a0) + (1 - w)*g_long[0], places=12)        # deepest point: β = 1
        self.assertAlmostEqual(sum(rows['a1']), w*sum(a1) + (1 - w)*g_long[1], places=12)
        self.assertAlmostEqual(rows['a0'][0], w*a0[0], places=12)                                   # surface point: the long-flaw term vanishes at β = 0
        self.assertEqual(evidence['long_crack']['equations'], ['9B.191', '9B.192'])
        at_limit, _ = lc.table_9b_12_13('inside', t/ri, 0.03125, a/t)
        just_below, _ = lc.table_9b_12_13('inside', t/ri, 0.03125*(1 - 1e-9), a/t)
        self.assertLess(max(abs(x - y) for x, y in zip(at_limit['a0'] + at_limit['a1'], just_below['a0'] + just_below['a1'])), 1e-6)
        r = run(inside_radius=ri, depth=a, half_length=100)
        self.assertTrue(r['coefficients']['table_9b_12_13'].get('long_crack'))
        self.assertEqual(next(l for l in r['limits'] if l['clause'] == '9B.5.10.2(e)')['note'], 'applied')
        for surface in ('inside', 'outside'):
            rows, _ = lc.table_9b_12_13(surface, 0.5, 0.01, 0.6)
            g_long, _ = infinite_lookup('9B.10', surface, 0.5, 0.6)
            a0, _, _ = lookup_coefficients(surface, {'t_over_ri': 0.5, 'a_over_c': 0.03125, 'a_over_t': 0.6})
            self.assertAlmostEqual(sum(rows['a0']), 0.32*sum(a0) + 0.68*g_long[0], places=12)

    def test_a_over_c_to_2_with_eq_9b_16_and_the_printed_refusals(self):
        r = run(depth=0.5, half_length=0.25)
        self.assertAlmostEqual(r['q'], 1 + 1.464*(0.5)**1.65, places=12)
        self.assertEqual(next(l for l in r['limits'] if l['clause'] == '9B.5.10.2(c)')['note'], '9B.16 (a > c)')
        with self.assertRaisesRegex(ValueError, 'a/c'):
            run(depth=0.5, half_length=0.2)
        with self.assertRaisesRegex(ValueError, 'a/t'):
            run(depth=0.9)
        with self.assertRaisesRegex(ValueError, 't/Ri'):
            run(inside_radius=0.3)


class LimitsAndApiTests(unittest.TestCase):
    def test_limits_listed_ms_local_option_and_api(self):
        r = run()
        self.assertEqual([l['clause'] for l in r['limits']],
                         ['9B.5.10.2(a)', '9B.5.10.2(b)', '9B.5.10.2(c)', '9B.5.10.2(d)(1)', '9B.5.10.2(d)(2)', '9B.5.10.2(d)(3)', '9B.5.10.2(d)(4)',
                          '9B.5.10.2(e)', '9B.5.11.2(b)', '9C.5.10.2(b)', '9C.5.10.2(c)', '9C.14'])
        self.assertTrue(all(l['satisfied'] for l in r['limits']))
        self.assertEqual(r['disposition'], 'not_evaluated')
        local = run(ms_method='local', c_factor=0.85)
        ri, t, a, c = (BASE[k] for k in ('inside_radius', 'thickness', 'depth', 'half_length'))
        mt = mt_cylinder_longitudinal(1.818*c/math.sqrt(ri*t))
        self.assertAlmostEqual(local['reference_stress']['ms'], (1 - 0.85*(a/t)/mt)/(1 - 0.85*(a/t)), places=12)     # 9C.17
        self.assertIn('9C.17', local['reference_stress']['equations']); self.assertNotIn('9C.18', local['reference_stress']['equations'])
        self.assertNotEqual(local['lr'], r['lr'])
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            body = {**BASE, 'surface': 'outside'}
            ok = client.post('/api/longitudinal-crack', json=body)
            self.assertEqual(ok.status_code, 200, ok.text)
            data = ok.json()
            self.assertEqual(data['figure']['figure_figure'], '9B.15'); self.assertTrue(data['fad_svg'].startswith('<svg'))
            self.assertEqual(data['figure']['solution'], 'KCSCLE1'); self.assertEqual(data['figure']['reference_solution'], 'RCSCLE1')
            self.assertEqual(client.post('/api/longitudinal-crack', json={**BASE, 'depth': 0.9}).status_code, 422)
            project = client.post('/api/projects', json={'name': 'LC'}).json()
            saved = client.post('/api/tool-runs', json={'tool': 'longitudinal', 'request': body, 'title': 'lc', 'project_id': project['id'],
                                                        'expected_fingerprint': data['fingerprint'], 'idempotency_key': str(uuid.uuid4())})
            self.assertEqual(saved.status_code, 201, saved.text)
            self.assertEqual(client.get(f"/api/tool-runs/{saved.json()['id']}").json()['tool'], 'longitudinal')
            report = client.get(f"/api/tool-runs/{saved.json()['id']}/report")
            self.assertEqual(report.status_code, 200); self.assertIn('9B.188', report.text)
            versions = client.get('/api/development').json()['versions']
            self.assertEqual((versions['longitudinal_crack_calculator'], versions['weight_function_calculator'], versions['flaw_figures']), ('1.0.0', '1.4.0', '2.15.0'))   # weight function 1.4.0 since 0.99.33, flaw figures 2.15.0 since 0.99.31

    def test_units_and_residual_profile(self):
        us = run(residual_profile=[5000, 0, 0, 0, 0])
        sf = 0.006894757293168361
        si = run(unit_system='SI', inside_radius=60*25.4, thickness=25.4, depth=0.2*25.4, half_length=1.6*25.4, pressure=275*sf, yield_strength=38000*sf,
                 toughness=80000*sf*math.sqrt(0.0254), residual_profile=[5000*sf, 0, 0, 0, 0])
        self.assertAlmostEqual(si['lr'], us['lr'], places=10)
        for a, b in zip(si['points'], us['points']):
            self.assertAlmostEqual(a['fad']['kr'], b['fad']['kr'], places=9)
            self.assertGreater(a['k_residual'], 0)


class WeightFunctionOutsideTests(unittest.TestCase):
    def test_longitudinal_families_on_the_outside_surface(self):
        # 0.98.9 (EDR-C120): KCSCLE3/KCSCLL3 with Tables 9B.13/9B.10 (outside); a uniform stress reproduces σ·G0·√(πa/Q) exactly.
        base = dict(unit_system='US', thickness=1.0, depth=0.25, half_length=0.8, inside_radius=10.0, yield_strength=40000.0, toughness=80000.0,
                    stress_points=[[0, 1000], [1, 1000]])
        semi = weight_function(WeightFunctionRequest(**base, family='cyl_long_semi', surface='outside'))
        a0, _, _ = lookup_coefficients('outside', {'t_over_ri': 0.1, 'a_over_c': 0.3125, 'a_over_t': 0.25})
        root = math.sqrt(math.pi*0.25/(1 + 1.464*0.3125**1.65))
        self.assertAlmostEqual(next(p for p in semi['points'] if p['position'] == 'deepest')['kp'], 1000*sum(a0)*root, places=6)
        self.assertEqual(semi['coefficients']['table_9b_12_13']['table'], '9B.13')
        inside = weight_function(WeightFunctionRequest(**base, family='cyl_long_semi', surface='inside'))
        self.assertNotEqual(inside['points'][0]['kp'], semi['points'][0]['kp'])
        infinite = weight_function(WeightFunctionRequest(**base, family='cyl_long_infinite', surface='outside'))
        g, _ = infinite_lookup('9B.10', 'outside', 0.1, 0.25)
        self.assertAlmostEqual(infinite['points'][0]['kp'], 1000*g[0]*math.sqrt(math.pi*0.25), places=6)


class EmbeddedCylinderFigureTests(unittest.TestCase):
    def test_figures_9b17_to_9b20_and_the_cylinder_limit(self):
        base = dict(unit_system='US', component='cylinder', thickness=1.0, inside_radius=20.0, depth=0.1, d1=0.35, membrane_stress=10000, yield_strength=40000, toughness=80000)
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            for orientation, shape, figure, solution in (('longitudinal', 'infinite', '9B.17', 'KCECLL'), ('circumferential', 'infinite', '9B.18', 'KCECCL'),
                                                         ('longitudinal', 'elliptical', '9B.19', 'KCECLE'), ('circumferential', 'elliptical', '9B.20', 'KCECCE')):
                body = {**base, 'orientation': orientation, 'shape': shape, **({'half_length': 0.4} if shape == 'elliptical' else {})}
                if shape == 'infinite':
                    body.update(loading='polynomial', stress=[10000, 0, 0, 0, 0]); body.pop('membrane_stress')
                r = client.post('/api/embedded-crack', json=body)
                self.assertEqual(r.status_code, 200, r.text)
                data = r.json()
                self.assertEqual(data['figure']['figure_figure'], figure, (orientation, shape))
                self.assertEqual(data['solution'].split(' ')[0], solution)
                self.assertEqual(data['figure']['figure_pdf_page'], {'9B.17': 761, '9B.18': 761, '9B.19': 762, '9B.20': 763}[figure])
                ri_t = next(l for l in data['limits'] if 'Ri/t ≥ 5' in l['condition'])
                self.assertEqual((ri_t['value'], ri_t['satisfied'], ri_t['note']), (20.0, True, 'applied'))
                # The reversed field (d1/t > 0.5) keeps the cylinder figure and states the Figure 9B.4 re-characterization in the drawing.
                rev = client.post('/api/embedded-crack', json={**body, 'd1': 0.65}).json()
                self.assertEqual(rev['figure']['figure_figure'], figure); self.assertIn('Figure 9B.4(b)', rev['figure']['svg'])
            plate = client.post('/api/embedded-crack', json={**base, 'component': 'plate', 'shape': 'elliptical', 'half_length': 0.4}).json()
            self.assertEqual(plate['figure']['figure_figure'], '9B.3(a)')
            self.assertEqual(client.post('/api/embedded-crack', json={**base, 'inside_radius': 4.0, 'shape': 'elliptical', 'half_length': 0.4}).status_code, 422)


if __name__ == '__main__':
    unittest.main()
