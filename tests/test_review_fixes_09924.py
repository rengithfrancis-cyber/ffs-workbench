"""0.99.24 (EDR-H63): fixes for Codex review findings R-29–R-34 (docs/CODEX_REVIEW_09923.md); R-35/R-36 are covered by
tests/browser/review-fixes-09924.spec.cjs."""
import copy
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend import templates
from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.interaction_table import lookup_xi
from backend.ffs.models import CalculationRequest
from backend.ffs.request_check import request_check
from backend.ffs.units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN
from backend.remediation import plans
from test_manual_fad import to_si
from test_pressure_solution import full_pressure
import test_level3_c_e as lc
import test_annex_9i as a9

J_SI = 0.17512683535          # kJ/m² per in·lb/in²
L3 = {'uncertainty': 'sensitivity_analysis', 'uncertainty_reference': 't', 'documentation': 't'}
DECL = {'component': 'cylinder', 'crack': 'surface', 'orientation': 'longitudinal', 'extent': 'finite', 'surface': 'inside', 'loading': 'pressure', 'joint': 'none'}


def run(d):
    return calculate(CalculationRequest.model_validate(d))


def method_c_si(us):
    si = to_si(copy.deepcopy(us))
    mc = si['method_c']
    mc['modulus'] *= MPA_PER_PSI; mc['operating_stress'] *= MPA_PER_PSI; mc['k_sr'] *= MPA_ROOT_M_PER_PSI_ROOT_IN
    mc['steps'] = [[s*MPA_PER_PSI, j*J_SI] for s, j in us['method_c']['steps']]
    return si


class MethodCTests(unittest.TestCase):
    def test_r29_us_and_si_agree_with_nonzero_k_sr(self):
        for constraint in ('plane_strain', 'plane_stress'):
            us = lc.body(k_sr=20000); us['fad'] = {**us['fad'], 'base_constraint': constraint}
            a, b = run(us)['method_c']['operating'], run(method_c_si(us))['method_c']['operating']
            with self.subTest(constraint=constraint):
                self.assertGreater(a['phi0'], 1.0)
                self.assertAlmostEqual(a['phi0'], b['phi0'], places=6)
                self.assertAlmostEqual(a['kr'], b['kr'], places=6)
                self.assertAlmostEqual(a['lr'], b['lr'], places=6)
                self.assertEqual(a['within_envelope'], b['within_envelope'])

    def test_r31_through_wall_uses_c(self):
        def tw(depth):
            d = lc.body(k_sr=20000); d['crack_type'] = 'through_wall'; d['pressure_sif'] = 'example_g0'; d['inputs']['depth'] = depth
            return run(d)['method_c']['operating']
        a, b = tw(0.1), tw(0.9)
        self.assertEqual((a['phi0'], a['kr']), (b['phi0'], b['kr']))                # the unused depth does not matter
        self.assertEqual(a['effective_dimension'], 'c')
        c = full_pressure()['inputs']['half_length']; ys = full_pressure()['inputs']['yield_strength']
        divisor = 6 if a['constraint'] == 'plane_strain' else 2
        self.assertAlmostEqual(a['phi0'], math.sqrt((c + (20000/ys)**2/(divisor*math.pi))/c), places=12)

    def test_r32_curve_kept_to_the_cut_off(self):
        d = lc.body(); d['inputs']['toughness'] = 1e6
        base = run(d)['method_c']
        star, curve = base['stress_at_unit_lr'], base['fad_curve']
        self.assertAlmostEqual(curve[-1][0], base['lr_max'])                         # the displayed curve ends at the cut-off
        d['method_c']['operating_stress'] = 0.9996*star                               # just below Lr = 1, between FE points
        op = run(d)['method_c']['operating']
        self.assertIsNotNone(op['kr_limit']); self.assertTrue(op['within_envelope'])
        d['method_c']['operating_stress'] = star                                      # exactly at the cut-off
        self.assertIsNotNone(run(d)['method_c']['operating']['kr_limit'])
        short = lc.body(); short['inputs']['toughness'] = 1e6
        short['fad'] = {**short['fad'], 'lr_max_basis': 'c_mn', 'cutoff_source': 'C-Mn plate (test)'}           # cut-off 1.25
        short['method_c']['steps'] = [s for s in short['method_c']['steps'] if s[0] <= 1.06*star]               # FE data end near Lr = 1.06
        short['method_c']['operating_stress'] = 1.15*star                                                         # Lr = 1.15 < 1.25
        r = run(short)['method_c']
        self.assertEqual(r['status'], 'incomplete'); self.assertIn('extend the analysis', r['data_note'])
        self.assertIsNone(r['operating']['within_envelope'])


class LevelOutcomeTests(unittest.TestCase):
    def test_r30_selected_method_governs(self):
        ys = full_pressure()['inputs']['yield_strength']
        d = lc.body(operating_stress=26000, k_sr=0)
        r = run(d)
        self.assertEqual(r['method_c']['status'], 'outside_envelope'); self.assertEqual(r['fad']['status'], 'within_envelope')
        lo = r['level_outcome']
        self.assertEqual((lo['method'], lo['criterion']), ('C', 'not_met')); self.assertIn('Method C', lo['text'])
        self.assertEqual(lo['comparison']['analytic_fad_status'], 'within_envelope')
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'o.sqlite'))
            rec = client.post('/api/assessments', json={**d, 'name': 'C fails'}).json()
            html = client.get(f"/api/assessments/{rec['id']}/engineering-report").text
            client.close()
        self.assertIn('Level 3 Method C numerical criterion is not met', html)
        hot = full_pressure(); hot['inputs']['pressure'] *= 2.2
        hot.update(ductile_tearing={'jr_source': 'supplied', 'table_material': None, 'jr_c': 150, 'jr_n': 0.3, 'modulus': 27e6, 'max_extension': 0.2, 'steps': 5,
                                    'basis': 't'}, level3={'method': 'D', **L3})
        td = run(hot)
        if td['ductile_tearing']['outcome'] in ('ductile_instability', 'instability_after_tearing'):
            self.assertEqual(td['level_outcome']['criterion'], 'not_met')
        e = full_pressure(); e['level3'] = {'method': 'E', **L3, 'method_e_procedure': 'BS 7910 (test)'}
        self.assertEqual(run(e)['level_outcome']['criterion'], 'not_evaluated')


class TemplateAndMonitoringTests(unittest.TestCase):
    def test_r33_template_clearing(self):
        b = lc.body()
        t = templates.build({'name': 'x', 'declaration': DECL, 'calculation': b, 'keep_steps': ['geometry', 'residual']})['calculation']
        self.assertIsNone(t['method_c']['modulus']); self.assertEqual(t['method_c']['steps'][0], [None, None]); self.assertEqual(t['method_c']['source'], '')
        self.assertTrue(any(i['loc'][:1] == ['method_c'] for i in request_check(t)['items']))
        no_geometry = templates.build({'name': 'x', 'declaration': DECL, 'calculation': b, 'keep_steps': ['loads', 'material', 'residual']})['calculation']
        self.assertIsNone(no_geometry['method_c']['operating_stress'])                # FE results need geometry, loads and material kept
        kept = templates.build({'name': 'x', 'declaration': DECL, 'calculation': b, 'keep_steps': ['geometry', 'loads', 'material', 'residual']})['calculation']
        self.assertEqual(kept['method_c'], b['method_c'])
        c = a9.body(primary_membrane=27000, primary_bending=600, primary_basis='Old linearisation')
        # 0.99.38 (UI-007): the declaration must describe the calculation's route — a stress polynomial (KCSCLE2) here
        t9 = templates.build({'name': 'y', 'declaration': {**DECL, 'loading': 'polynomial'}, 'calculation': c, 'keep_steps': ['geometry', 'residual']})['calculation']['annex_9i']
        self.assertEqual((t9['primary_membrane'], t9['primary_bending'], t9['primary_basis'], t9['material_note']), (None, None, '', ''))

    def test_r34_through_wall_monitoring_uses_c(self):
        d = full_pressure(); d['crack_type'] = 'through_wall'; d['pressure_sif'] = 'example_g0'; d['inputs']['toughness'] = 50000; d['limiting_flaw'] = {}
        r = run(d); lf = r['limiting_flaw']
        self.assertEqual(lf['mode'], 'length')
        p = plans(d, r, {'monitoring_plan': {'nde_method': 'UT', 'sizing_allowance': 0.01}})
        if lf['status'] == 'limiting_flaw_found':
            mx = p['maximum_size_for_operation']
            self.assertEqual(mx['dimension'], 'half_length'); self.assertAlmostEqual(mx['value'], lf['half_length'] - 0.01)
        else:
            self.assertIsNone(p['maximum_size_for_operation'])


if __name__ == '__main__':
    unittest.main()
