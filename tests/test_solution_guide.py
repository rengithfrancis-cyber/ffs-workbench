"""Guided solution selection (0.88.0, EDR-C99): declaration → Annex 9B/9C candidates and the Annex 9D clause; the chosen route
is checked against the calculation and recorded with its alternatives; KFWSCE1 and 9B.12.2 side by side for fillet welds."""
import copy
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest
from backend.ffs.solution_guide import guide, residual_clause
from test_circumferential_engine import EX_9_6
from test_pressure_solution import full_pressure
import test_fillet_engine as fw
import test_sphere_engine as sph

LONG = {'component': 'cylinder', 'crack': 'surface', 'loading': 'pressure', 'joint': 'longitudinal_seam'}


def selected(body, declaration, chosen, reason='Longitudinal seam indication, pressure template'):
    return {**body, 'solution_selection': {'declaration': declaration, 'chosen': chosen, 'reason': reason}}


class GuideTests(unittest.TestCase):
    def test_candidates_titles_and_clauses_come_from_the_inventory(self):
        g = guide({**LONG})
        ids = [c['id'] for c in g['candidates']]
        self.assertEqual(ids, ['cyl_long_surface', 'cyl_long_surface_arbitrary'])
        sol = g['candidates'][0]['solutions'][0]
        self.assertEqual((sol['code'], sol['clause'], sol['reference_stress']), ('KCSCLE1', '9B.5.10', {'code': 'RCSCLE1', 'clause': '9C.5.10'}))
        self.assertIn('Internal Pressure', sol['title'])
        self.assertEqual(g['candidates'][1]['status'], 'loading_not_supported')      # 0.99.9: the arbitrary-stress route takes σ(x), not a declared pressure
        self.assertEqual(g['residual']['clause'], '9D.6.1')
        poly = guide({**LONG, 'loading': 'membrane_bending'})
        self.assertEqual(poly['candidates'][0]['status'], 'available')                  # 0.99.74 (EDR-H99): the first-order profile on the Table 9B.12 route
        self.assertEqual([s['code'] for s in poly['candidates'][0]['solutions']], ['KCSCLE2'])
        self.assertEqual([c['id'] for c in poly['candidates'] if c['status'] == 'available'], ['cyl_long_surface', 'cyl_long_surface_arbitrary'])   # 0.99.9 (EDR-H48); 0.99.74

    def test_annex_9d_clause_by_joint_and_orientation(self):
        base = {'component': 'cylinder', 'crack': 'surface'}
        expect = {('longitudinal_seam', 'longitudinal'): '9D.6.1', ('longitudinal_seam', 'circumferential'): '9D.6.2',
                  ('circumferential_girth', 'circumferential'): '9D.5.1', ('circumferential_girth', 'longitudinal'): '9D.5.2'}
        for (joint, orient), clause in expect.items():
            self.assertEqual(residual_clause({**base, 'joint': joint, 'orientation': orient})['clause'], clause)
        self.assertEqual(residual_clause({'component': 'sphere', 'crack': 'surface', 'joint': 'circumferential_girth'})['clause'], '9D.7')
        self.assertEqual(residual_clause({'component': 'sphere', 'crack': 'surface', 'joint': 'longitudinal_seam'})['clause'], '9D.8')
        self.assertEqual(residual_clause({'component': 'nozzle', 'crack': 'corner', 'joint': 'nozzle_corner'})['settings'], {'weld': 'corner_joint'})
        self.assertTrue(residual_clause({'component': 'bar', 'crack': 'surface', 'joint': 'repair'})['refused'])
        self.assertTrue(residual_clause({'component': 'plate', 'crack': 'embedded', 'joint': 'repair'})['refused'])
        self.assertIsNone(residual_clause({'component': 'plate', 'crack': 'surface'})['clause'])

    def test_fillet_tee_joint_lists_both_routes_side_by_side(self):
        for att, code in (('flat_plate', 'KPSCE2'), ('longitudinal_cylinder', 'KCSCLE2'), ('circumferential_cylinder', 'KCSCCE2'), ('sphere', 'KSSCCE2')):
            orient = 'circumferential' if att == 'circumferential_cylinder' else 'longitudinal'   # 0.99.38 (UI-013): the attachment fixes it
            g = guide({'component': 'fillet_tee_joint', 'crack': 'surface', 'loading': 'membrane_bending', 'joint': 'tee_fillet', 'attachment': att, 'orientation': orient})
            self.assertTrue(g['side_by_side']); self.assertIn('KFWSCE1', g['comparison'])
            self.assertEqual(g['available'], ['fillet_kfwsce1', 'fillet_general'])
            general = g['candidates'][1]
            self.assertEqual(general['route']['tee_junction'], att); self.assertEqual(general['solutions'][0]['code'], code)
            self.assertEqual(g['residual']['clause'], '9D.11')


class SelectionTests(unittest.TestCase):
    def test_selection_recorded_with_alternatives_and_checked_against_the_run(self):
        r = calculate(CalculationRequest.model_validate(selected(full_pressure(), LONG, 'cyl_long_surface')))
        ss = r['solution_selection']
        self.assertEqual((ss['chosen']['id'], ss['solution_used'], ss['solution_consistent']), ('cyl_long_surface', 'KCSCLE1', True))
        self.assertEqual([a['id'] for a in ss['alternatives']], ['cyl_long_surface_arbitrary']); self.assertEqual(ss['residual']['clause'], '9D.6.1')
        self.assertIsNone(ss['residual_matches'])   # uniform residual in this body: nothing to compare
        circ = {'component': 'cylinder', 'crack': 'surface', 'orientation': 'circumferential', 'extent': 'full', 'surface': 'outside', 'loading': 'pressure'}
        ok = calculate(CalculationRequest.model_validate(selected(copy.deepcopy(EX_9_6), circ, 'cyl_circ_surface')))
        self.assertEqual(ok['solution_selection']['solution_used'], 'KCSCCL1')
        with self.assertRaisesRegex(ValueError, 'does not follow the chosen route'):
            calculate(CalculationRequest.model_validate(selected(full_pressure(), circ, 'cyl_circ_surface')))
        with self.assertRaisesRegex(ValueError, 'not a candidate'):
            calculate(CalculationRequest.model_validate(selected(full_pressure(), LONG, 'sph_surface')))
        with self.assertRaisesRegex(ValueError, 'loading not supported'):
            calculate(CalculationRequest.model_validate(selected(full_pressure(), LONG, 'cyl_long_surface_arbitrary')))
        opt, inputs = fw.BRANCHES['shallow pin']
        fd = {'component': 'fillet_tee_joint', 'crack': 'surface', 'loading': 'membrane_bending', 'joint': 'tee_fillet', 'attachment': 'flat_plate'}
        f = calculate(CalculationRequest.model_validate(selected(fw.body(opt, inputs), fd, 'fillet_kfwsce1', 'Toe crack with Table 9B.22 data')))
        self.assertEqual([a['id'] for a in f['solution_selection']['alternatives']], ['fillet_general']); self.assertIn('KFWSCE1', f['solution_selection']['comparison'])
        sopt = next(iter(sph.BRANCHES.values())); sopt = sopt[0] if isinstance(sopt, tuple) else sopt
        s = calculate(CalculationRequest.model_validate(selected(sph.body(sopt), {'component': 'sphere', 'crack': 'surface', 'loading': 'pressure', 'joint': 'circumferential_girth'}, 'sph_surface')))
        self.assertEqual(s['solution_selection']['residual']['clause'], '9D.7')
        self.assertIsNone(calculate(CalculationRequest.model_validate(full_pressure())).get('solution_selection'))


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = TestClient(create_app(Path(self.tmp.name)/'guide.sqlite'))

    def tearDown(self):
        self.client.close(); self.tmp.cleanup()

    def test_guide_endpoint_saved_run_and_report(self):
        g = self.client.post('/api/solution-guide', json=LONG)
        self.assertEqual(g.status_code, 200); self.assertEqual(g.json()['available'], ['cyl_long_surface'])
        self.assertEqual(self.client.post('/api/solution-guide', json={**LONG, 'component': 'tank'}).status_code, 422)
        saved = self.client.post('/api/assessments', json={**selected(full_pressure(), LONG, 'cyl_long_surface'), 'name': 'guided'})
        self.assertEqual(saved.status_code, 201, saved.text); rec = saved.json()
        self.assertEqual(rec['request']['solution_selection']['chosen'], 'cyl_long_surface')
        html = self.client.get(f"/api/assessments/{rec['id']}/engineering-report").text
        for needle in ('Solution Selection (Annex 9B/9C, 9D)', 'KCSCLE1 (9B.5.10) with RCSCLE1 (9C.5.10)', 'Alternative', '9D.6.1', 'Longitudinal seam indication'):
            self.assertIn(needle, html)
        self.assertEqual(self.client.post('/api/assessments', json={**selected(full_pressure(), LONG, 'nope'), 'name': 'x'}).status_code, 422)


if __name__ == '__main__':
    unittest.main()
