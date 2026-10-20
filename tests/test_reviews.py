"""Engineering review events (0.82.0): append-only, named reviewer, dispositions per flag, states, report marks."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.reviews import mark, validate_review
from backend.storage import SCHEMA_VERSION, Store
from workspace_db import INTEGRITY, raw, schema_version
from test_pressure_solution import full_pressure
from test_tool_runs import ENDPOINTS, PAYLOADS, save_body

BASIS = {'equipment_tag': 'T-1', 'component': 'C', 'material': 'M', 'author': 'A', 'purpose': 'p', 'load_source': 'loads',
         'material_source': 'tests', 'inspection_source': 'UT'}


class ValidationTests(unittest.TestCase):
    flags = [{'code': 'residual_not_sourced', 'step': 2}, {'code': 'cutoff_entered', 'step': 12}]

    def test_acceptance_needs_every_flag_dispositioned(self):
        with self.assertRaisesRegex(ValueError, 'missing: cutoff_entered'):
            validate_review('accepted', [{'code': 'residual_not_sourced', 'disposition': 'justified', 'note': 'remote from welds'}], self.flags)
        # 0.98.0 (E-04): an evidence flag cannot be accepted as is; a confirmation flag can (the 0.82.0 assertion used accepted_as_is here)
        with self.assertRaisesRegex(ValueError, 'cannot be accepted as is'):
            validate_review('reviewed', [{'code': 'residual_not_sourced', 'disposition': 'accepted_as_is'}], self.flags)
        self.assertEqual(validate_review('reviewed', [{'code': 'cutoff_entered', 'disposition': 'accepted_as_is'}], self.flags)[0]['disposition'], 'accepted_as_is')
        ok = validate_review('accepted', [{'code': 'residual_not_sourced', 'disposition': 'justified', 'note': 'remote from welds'},
                                          {'code': 'cutoff_entered', 'disposition': 'accepted_as_is'}], self.flags)
        self.assertEqual(ok[0]['note'], 'remote from welds')
        with self.assertRaisesRegex(ValueError, 'needs a note'):
            validate_review('reviewed', [{'code': 'cutoff_entered', 'disposition': 'justified'}], self.flags)
        with self.assertRaisesRegex(ValueError, 'cannot be accepted'):
            validate_review('accepted', [{'code': 'residual_not_sourced', 'disposition': 'needs_change', 'note': 'x'},
                                         {'code': 'cutoff_entered', 'disposition': 'accepted_as_is'}], self.flags)
        with self.assertRaisesRegex(ValueError, 'returns the record'):
            validate_review('reviewed', [{'code': 'cutoff_entered', 'disposition': 'needs_change', 'note': 'x'}], self.flags)
        with self.assertRaisesRegex(ValueError, 'unknown'):
            validate_review('reviewed', [{'code': 'nope', 'disposition': 'accepted_as_is'}], self.flags)
        self.assertEqual(validate_review('accepted', [], []), [])
        self.assertIn('UNREVIEWED', mark(None)); self.assertIn('RETURNED', mark({'state': 'returned'}))


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/'reviews.sqlite'
        self.client = TestClient(create_app(self.path))

    def tearDown(self):
        self.client.close(); self.tmp.cleanup()

    def save_clean_run(self):
        project = self.client.post('/api/projects', json={'name': 'P'}).json()
        body = full_pressure(); body['fad'] = {**body['fad'], 'lr_max_basis': 'unknown'}
        body['stress_profiles'] = {'residual': {'mode': 'uniform', 'source': 'source report value'}, 'secondary': {'mode': 'none'}}
        draft = self.client.post('/api/drafts', json={'project_id': project['id'], 'title': 'clean', 'basis': BASIS, 'calculation': body}).json()
        return self.client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']}).json(), project

    def test_review_lifecycle_on_a_saved_run(self):
        bare = self.client.post('/api/assessments', json={**full_pressure(), 'name': 'bare'}).json()
        r = self.client.get(f"/api/reviews/assessment/{bare['id']}").json()
        self.assertEqual(r['current']['state'], 'unreviewed'); self.assertEqual(len(r['open_flags']), 5)
        self.assertIn('UNREVIEWED', self.client.get(f"/api/assessments/{bare['id']}/engineering-report").text)
        # acceptance without dispositions is refused; a return with a needs-change disposition is recorded
        rejected = self.client.post(f"/api/reviews/assessment/{bare['id']}", json={'state': 'accepted', 'reviewer_name': 'H. B.', 'reviewer_role': 'reviewer'})
        self.assertEqual(rejected.status_code, 422); self.assertIn('missing', rejected.json()['detail'])
        returned = self.client.post(f"/api/reviews/assessment/{bare['id']}", json={
            'state': 'returned', 'reviewer_name': 'H. B.', 'reviewer_role': 'reviewer', 'notes': 'residual stress must follow Annex 9D',
            'dispositions': [{'code': 'residual_not_sourced', 'disposition': 'needs_change', 'note': 'use 9D.11'}]})
        self.assertEqual(returned.status_code, 201, returned.text); self.assertEqual(returned.json()['sequence'], 1)
        self.assertEqual(self.client.get('/api/assessments').json()[0]['review_state'], 'returned')
        html = self.client.get(f"/api/assessments/{bare['id']}/engineering-report").text
        self.assertIn('RETURNED FOR CHANGES', html); self.assertIn('Engineering Review', html); self.assertIn('use 9D.11', html)
        # a clean run can be accepted; the record itself is unchanged and the acceptance prints in the footer
        run, project = self.save_clean_run()
        before = self.client.get(f"/api/assessments/{run['id']}").json()
        accepted = self.client.post(f"/api/reviews/assessment/{run['id']}", json={'state': 'accepted', 'reviewer_name': 'H. B.', 'reviewer_role': 'approver', 'notes': 'ok'})
        self.assertEqual(accepted.status_code, 201, accepted.text)
        self.assertEqual(self.client.get(f"/api/assessments/{run['id']}").json(), before)
        html = self.client.get(f"/api/assessments/{run['id']}/engineering-report").text
        self.assertIn('ACCEPTED by H. B. (approver)', html); self.assertNotIn('UNREVIEWED', html); self.assertIn('Not evaluated', html)
        self.assertIn('ACCEPTED by H. B.', self.client.get(f"/api/assessments/{run['id']}/report").text)
        project_html = self.client.get(f"/api/projects/{project['id']}/report").text
        self.assertIn('Accepted', project_html)
        history = self.client.get(f"/api/reviews/assessment/{run['id']}").json()
        self.assertEqual(history['current']['state'], 'accepted'); self.assertEqual(len(history['history']), 1)
        self.assertEqual(self.client.get('/api/reviews/assessment/nope').status_code, 404)
        self.assertEqual(self.client.get('/api/reviews/nothing/x').status_code, 404)

    def test_tool_runs_and_studies_take_reviews_and_rows_are_append_only(self):
        project = self.client.post('/api/projects', json={'name': 'P'}).json()
        res = self.client.post(ENDPOINTS['plate'], json=PAYLOADS['plate']).json()
        rec = self.client.post('/api/tool-runs', json=save_body('plate', res, project['id'])).json()
        self.assertIn('UNREVIEWED', self.client.get(f"/api/tool-runs/{rec['id']}/report").text)
        ok = self.client.post(f"/api/reviews/tool_run/{rec['id']}", json={'state': 'accepted', 'reviewer_name': 'R', 'reviewer_role': 'reviewer'})
        self.assertEqual(ok.status_code, 201, ok.text)
        self.assertIn('ACCEPTED by R', self.client.get(f"/api/tool-runs/{rec['id']}/report").text)
        from test_saved_studies import command
        body, _ = command(project_id=project['id'])
        study = self.client.post('/api/studies', json=body).json()
        self.assertIn('UNREVIEWED', self.client.get(f"/api/studies/{study['id']}/report").text)
        self.client.post(f"/api/reviews/study/{study['id']}", json={'state': 'submitted', 'reviewer_name': 'A', 'reviewer_role': 'author'})
        self.assertIn('SUBMITTED FOR REVIEW', self.client.get(f"/api/studies/{study['id']}/report").text)
        with raw(self.path) as db:
            self.assertEqual(schema_version(db), SCHEMA_VERSION)
            with self.assertRaisesRegex(INTEGRITY, 'append-only'):
                db.execute("UPDATE reviews SET state='accepted'")
            with self.assertRaisesRegex(INTEGRITY, 'append-only'):
                db.execute('DELETE FROM reviews')


if __name__ == '__main__':
    unittest.main()
