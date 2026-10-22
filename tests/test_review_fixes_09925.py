"""0.99.25 (EDR-H64): fixes for Codex closure follow-ups R-37 and R-38 (docs/CODEX_REVIEW_09924.md); R-39 is covered by
tests/browser/review-fixes-09925.spec.cjs."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend import templates
from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest
from backend.ffs.request_check import request_check
from test_pressure_solution import full_pressure
import test_level3_c_e as lc

L3 = {'uncertainty': 'sensitivity_analysis', 'uncertainty_reference': 't', 'documentation': 't'}
DECL = {'component': 'cylinder', 'crack': 'surface', 'orientation': 'longitudinal', 'extent': 'finite', 'surface': 'inside', 'loading': 'pressure', 'joint': 'none'}
ALL = ['geometry', 'loads', 'material', 'residual']


def run(d):
    return calculate(CalculationRequest.model_validate(d))


def tearing_body(max_extension):
    d = full_pressure(); d['inputs']['pressure'] = 5; d['inputs']['residual_stress'] = 0
    d['ductile_tearing'] = {'jr_source': 'supplied', 'table_material': None, 'jr_c': 150, 'jr_n': 0.3, 'modulus': 27e6, 'max_extension': max_extension,
                            'steps': 10, 'basis': 't'}
    d['level3'] = {'method': 'D', **L3}
    return d


class TearingSeriesTests(unittest.TestCase):
    def test_r38_blocked_series_is_incomplete(self):
        d = tearing_body(0.65)
        r = run(d); td = r['ductile_tearing']
        self.assertTrue(any(p.get('blocked') for p in td['points']))
        self.assertTrue(any('inside' in p for p in td['points']))                    # the evaluated prefix is inside the FAD
        self.assertEqual(td['outcome'], 'incomplete_series'); self.assertIn('no conclusion', td['outcome_text'])
        self.assertIsNone(td['stable_extension'])
        lo = r['level_outcome']
        self.assertEqual((lo['method'], lo['criterion']), ('D', 'incomplete'))
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'t.sqlite'))
            rec = client.post('/api/assessments', json={**d, 'name': 'D incomplete'}).json()
            saved = client.get(f"/api/assessments/{rec['id']}").json()
            html = client.get(f"/api/assessments/{rec['id']}/engineering-report").text
            client.close()
        result = saved.get('result', saved)
        self.assertEqual(result['ductile_tearing']['outcome'], 'incomplete_series')
        self.assertEqual(result['level_outcome']['criterion'], 'incomplete')
        self.assertNotIn('numerical criterion is met', html)

    def test_r38_wholly_evaluated_series_still_met(self):
        r = run(tearing_body(0.05))
        td = r['ductile_tearing']
        self.assertFalse(any(p.get('blocked') for p in td['points']))
        self.assertEqual(td['outcome'], 'no_instability'); self.assertEqual(r['level_outcome']['criterion'], 'met')


class TemplateResidualTests(unittest.TestCase):
    def build(self, keep):
        return templates.build({'name': 'x', 'declaration': DECL, 'calculation': lc.body(), 'keep_steps': keep})['calculation']

    def test_r37_residual_excluded_clears_k_sr(self):
        t = self.build(['geometry', 'loads', 'material'])
        self.assertIsNone(t['method_c']['k_sr']); self.assertEqual(t['method_c']['k_sr_source'], '')
        self.assertIsNotNone(t['method_c']['operating_stress'])                          # FE results stay: geometry, loads and material kept
        self.assertTrue(any(i['loc'][:2] == ['method_c', 'k_sr'] for i in request_check(t)['items']))

    def test_r37_other_exclusions_and_round_trip(self):
        b = lc.body()
        no_loads = self.build(['geometry', 'material', 'residual'])                          # the FE-results rule still clears the block, K_SR included
        self.assertEqual((no_loads['method_c']['k_sr'], no_loads['method_c']['k_sr_source'], no_loads['method_c']['operating_stress']), (None, '', None))
        self.assertEqual(self.build(ALL)['method_c'], b['method_c'])
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'t.sqlite'))
            res = client.post('/api/templates', json={'name': 'x', 'declaration': DECL, 'calculation': b, 'keep_steps': ['geometry', 'loads', 'material']})
            client.close()
        self.assertLess(res.status_code, 300, res.text)
        body = res.json(); calc = body.get('calculation') or body.get('template', {}).get('calculation')
        self.assertIsNone(calc['method_c']['k_sr'])


if __name__ == '__main__':
    unittest.main()
