"""0.99.18 (EDR-H57): assessment levels and actions (9.4.1, 9.4.2.3, 9.4.2.4, 9.4.3.6, Figures 9.10/9.11) and the 9.4.3.5 limiting flaw size."""
import copy
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.applicability import evaluate_applicability
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest
from backend.workspace_models import AssessmentBasis
from test_pressure_solution import full_pressure
import test_hole_route as hol


def run(d):
    return calculate(CalculationRequest.model_validate(d))


class LevelOutcomeTests(unittest.TestCase):
    def test_criterion_and_actions(self):
        met = run(full_pressure())['level_outcome']
        self.assertEqual((met['level'], met['criterion'], met['disposition']), (2, 'met', 'not_evaluated'))
        self.assertNotIn('actions', met)
        hot = full_pressure(); hot['inputs']['pressure'] *= 3
        out = run(hot)['level_outcome']
        self.assertEqual(out['criterion'], 'not_met'); self.assertEqual(out['actions_clause'], '9.4.3.6'); self.assertIn('Perform a Level 3 Assessment', out['actions'])
        # 0.99.43 (EDR-H84): no endpoint tie rule — the front's highest Kr (here at φ ≈ 90°, equal to the deepest point to 1e-6) is listed too
        self.assertEqual([p['position'] for p in out['points']][:2], ['base', 'edge'])
        self.assertLessEqual(len(out['points']), 3)

    def test_level_1_by_the_level_2_calculation(self):
        d = full_pressure(); d['applicability'] = {'declarations': {'assessment_level': 'level_1'}, 'reviews': {}}
        checks = {c['id']: c for c in evaluate_applicability(CalculationRequest.model_validate(d))['checks']}
        self.assertEqual(checks['scope_assessment_level']['status'], 'satisfied')
        self.assertIn('level1_by_level2', checks)                       # Lmsd not entered → limits not established → not satisfied
        self.assertEqual(checks['level1_by_level2']['status'], 'not_satisfied')
        d['applicability']['declarations']['discontinuity_distance'] = 100.0
        checks = {c['id']: c for c in evaluate_applicability(CalculationRequest.model_validate(d))['checks']}
        self.assertEqual(checks['level1_by_level2']['status'], 'satisfied', checks['level1_by_level2']['reason'])
        self.assertEqual(run(d)['level_outcome']['level'], 1)

    def test_next_action_record(self):
        self.assertNotIn('next_action', AssessmentBasis().model_dump())
        self.assertEqual(AssessmentBasis(next_action={'action': 'refine_data', 'note': 'UT re-sizing'}).model_dump()['next_action']['action'], 'refine_data')


class LimitingFlawTests(unittest.TestCase):
    def test_limiting_size_is_on_the_fad(self):
        d = full_pressure(); d['limiting_flaw'] = {}
        r = run(d); lf = r['limiting_flaw']
        self.assertEqual(lf['status'], 'limiting_flaw_found')
        a0, c0 = d['inputs']['depth'], d['inputs']['half_length']
        self.assertAlmostEqual(lf['depth']/a0, lf['half_length']/c0, places=12)            # proportional by the aspect ratio
        lo, hi = lf['scale_bracket']
        self.assertLessEqual(hi - lo, 1e-4*hi)
        inside, outside = copy.deepcopy(full_pressure()), copy.deepcopy(full_pressure())
        inside['inputs'].update(depth=a0*lo, half_length=c0*lo); outside['inputs'].update(depth=a0*hi, half_length=c0*hi)
        self.assertEqual(run(inside)['fad']['status'], 'within_envelope'); self.assertEqual(run(outside)['fad']['status'], 'outside_envelope')

    def test_outside_flaw_and_through_wall_and_domain(self):
        hot = full_pressure(); hot['inputs']['pressure'] *= 1.5; hot['limiting_flaw'] = {}
        lf = run(hot)['limiting_flaw']
        self.assertLess(lf['scale'], 1.0); self.assertEqual(lf['status'], 'limiting_flaw_found')
        collapse = full_pressure(); collapse['inputs']['pressure'] *= 3; collapse['limiting_flaw'] = {}
        self.assertEqual(run(collapse)['limiting_flaw']['status'], 'no_acceptable_size_found')   # Lr beyond the cut-off at any size
        tw = hol.body(hol.CASES['tc2']); tw['limiting_flaw'] = {}
        lt = run(tw)['limiting_flaw']
        self.assertIn('c only', lt['proportion'])
        self.assertTrue(all(e['depth'] == tw['inputs']['depth'] for e in lt['evaluations']))
        small = full_pressure(); small['inputs']['pressure'] *= 0.2; small['limiting_flaw'] = {'max_scale': 1.5}
        self.assertIn(run(small)['limiting_flaw']['status'], ('no_limit_within_range', 'limited_by_domain', 'limiting_flaw_found'))
        self.assertNotIn('limiting_flaw', {k for k, v in CalculationRequest.model_validate(full_pressure()).model_dump().items() if v is not None})

    def test_report_bands(self):
        d = full_pressure(); d['limiting_flaw'] = {}
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'l.sqlite'))
            project = client.post('/api/projects', json={'name': 'Levels'}).json()
            draft = client.post('/api/drafts', json={'project_id': project['id'], 'title': 'L', 'calculation': d,
                                                     'basis': {'next_action': {'action': 'none_required', 'note': 'criterion met'}}}).json()
            run_ = client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']}).json()
            html = client.get(f"/api/assessments/{run_['id']}/engineering-report").text
            client.close()
        for needle in ('Assessment Level Outcome', 'Limiting Flaw Size (9.4.3.5)', 'Recorded next action', 'none required'):
            self.assertIn(needle, html)


if __name__ == '__main__':
    unittest.main()
