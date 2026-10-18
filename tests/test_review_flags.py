"""Review flags (0.81.0): derived from the request and the recorded basis, exposed on records, drafts and the report."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.review_flags import review_flags, summarize
from test_pressure_solution import full_pressure
import test_bar_engine as bar
import test_fillet_engine as fw

BASIS = {'equipment_tag': 'T-1', 'component': 'C', 'material': 'M', 'author': 'A', 'purpose': 'p', 'load_source': 'loads',
         'material_source': 'tests', 'inspection_source': 'UT'}


class FlagTests(unittest.TestCase):
    def test_bare_record_carries_every_flag(self):
        flags = review_flags(full_pressure(), {})
        self.assertEqual([f['code'] for f in flags], ['residual_not_sourced', 'load_evidence_missing', 'toughness_evidence_missing',
                                                       'inspection_evidence_missing', 'cutoff_entered'])
        self.assertEqual(summarize(flags)['steps'], [1, 2, 4, 5, 12])

    def test_sourced_inputs_clear_the_flags(self):
        body = full_pressure()
        body['stress_profiles'] = {'residual': {'mode': 'uniform', 'source': 'PTB-14 Example 9.5 value'}, 'secondary': {'mode': 'none'}}
        body['fad'] = {**body['fad'], 'lr_max_basis': 'unknown'}
        self.assertEqual(review_flags(body, BASIS), [])
        body['material'] = {'mode': 'indexed_curve', 'curve': 'KIC', 'reference_temperature': 20, 'reference_source': 's', 'applicability_note': 'n'}
        self.assertEqual(review_flags(body, {**BASIS, 'material_source': ''}), [])   # an Annex 9F route needs no supplied-value evidence

    def test_zero_residual_bar_and_tee_junction(self):
        opt, inputs = fw.BRANCHES['shallow pin']
        zero = fw.body(opt, dict(inputs, residual_stress=0))
        self.assertIn('residual_zero', [f['code'] for f in review_flags(zero, BASIS)])
        bopt = bar.BRANCHES[next(iter(bar.BRANCHES))]
        bopt = bopt[0] if isinstance(bopt, tuple) else bopt
        self.assertNotIn('residual_not_sourced', [f['code'] for f in review_flags(bar.body(bopt, dict(bar.US, residual_stress=3000)), BASIS)])
        tee = {**full_pressure(), 'tee_junction': {'junction': 'longitudinal_cylinder', 'weld_description': 'w', 'stress_basis': 's'}}
        self.assertIn('tee_junction_stiffness', [f['code'] for f in review_flags(tee, BASIS)])


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = TestClient(create_app(Path(self.tmp.name)/'flags.sqlite'))

    def tearDown(self):
        self.client.close(); self.tmp.cleanup()

    def test_records_drafts_and_report_carry_the_flags(self):
        saved = self.client.post('/api/assessments', json={**full_pressure(), 'name': 'bare'}).json()
        self.assertNotIn('review_flags', self.client.get(f"/api/assessments/{saved['id']}").json())   # payloads stay exact
        item = self.client.get(f"/api/assessments/{saved['id']}/review-flags").json()
        self.assertEqual(len(item['review_flags']), 5)
        listed = self.client.get('/api/assessments').json()
        self.assertEqual(len(listed[0]['review_flags']), 5)
        html = self.client.get(f"/api/assessments/{saved['id']}/engineering-report").text
        self.assertIn('Review flags', html); self.assertIn('5 open', html); self.assertIn('STEP 2: Residual stress', html)
        preview = self.client.post('/api/review-flags', json={'calculation': full_pressure(), 'basis': BASIS}).json()
        self.assertEqual([f['code'] for f in preview['review_flags']], ['residual_not_sourced', 'cutoff_entered'])
        project = self.client.post('/api/projects', json={'name': 'P'}).json()
        body = full_pressure(); body['fad'] = {**body['fad'], 'lr_max_basis': 'unknown'}
        body['stress_profiles'] = {'residual': {'mode': 'uniform', 'source': 'source report value'}, 'secondary': {'mode': 'none'}}
        draft = self.client.post('/api/drafts', json={'project_id': project['id'], 'title': 'clean', 'basis': BASIS, 'calculation': body}).json()
        run = self.client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']}).json()
        self.assertEqual(self.client.get(f"/api/assessments/{run['id']}/review-flags").json()['review_flags'], [])
        self.assertIn('None: every STEP input carries a recorded basis', self.client.get(f"/api/assessments/{run['id']}/engineering-report").text)
        self.assertIn('source report value', self.client.get(f"/api/assessments/{run['id']}/engineering-report").text)


if __name__ == '__main__':
    unittest.main()
