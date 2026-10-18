"""Organisation policy layer (0.85.0): a per-workspace policy with an append-only history gates saving, accepting and printing;
the default policy requires nothing; policy results print as kind 'policy'."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.policy import DEFAULT_POLICY, DEMO_POLICY, blocking, evaluate, refusal
from backend.storage import SCHEMA_VERSION
from workspace_db import INTEGRITY, raw, schema_version
from test_pressure_solution import full_pressure

BASIS = {'equipment_tag': 'T-1', 'component': 'C', 'material': 'M', 'author': 'A', 'purpose': 'p', 'load_source': 'loads',
         'material_source': 'tests', 'inspection_source': 'UT'}
STRICT = {**DEMO_POLICY, 'name': 'Strict', 'require_sign_in': False}


def clean_body():
    body = full_pressure(); body['fad'] = {**body['fad'], 'lr_max_basis': 'unknown'}
    body['stress_profiles'] = {'residual': {'mode': 'uniform', 'source': 'source report value'}, 'secondary': {'mode': 'none'}}
    return body


class EvaluationTests(unittest.TestCase):
    def test_default_policy_requires_nothing_and_strict_policy_names_every_gap(self):
        self.assertEqual(evaluate(DEFAULT_POLICY, full_pressure(), {}), [])
        checks = evaluate(STRICT, full_pressure(), {})
        self.assertTrue(all(c['kind'] == 'policy' for c in checks))
        self.assertEqual([c['id'] for c in blocking(checks)], ['policy_basis_load_source', 'policy_basis_material_source', 'policy_basis_inspection_source',
                                                                 'policy_residual_at_welds', 'policy_toughness', 'policy_cutoff_basis', 'policy_open_flags'])
        self.assertIn('refuses this save', refusal(STRICT, checks))
        clean = evaluate(STRICT, clean_body(), BASIS)
        self.assertEqual(blocking(clean), []); self.assertEqual(len(clean), 7); self.assertIsNone(refusal(STRICT, clean))


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/'policy.sqlite'
        self.client = TestClient(create_app(self.path))

    def tearDown(self):
        self.client.close(); self.tmp.cleanup()

    def test_policy_gates_saving_accepting_and_printing(self):
        info = self.client.get('/api/policy').json()
        self.assertEqual((info['source'], info['sequence'], info['policy']['name'], info['revisions']), ('default', 0, DEFAULT_POLICY['name'], 0))
        bare = self.client.post('/api/assessments', json={**full_pressure(), 'name': 'before policy'})
        self.assertEqual(bare.status_code, 201)   # nothing is required by default
        self.assertEqual(self.client.post('/api/policy/check', json={'calculation': full_pressure(), 'basis': {}}).json()['checks'], [])
        # an open workspace may set the policy; it is appended, never edited
        set_ = self.client.put('/api/policy', json=STRICT)
        self.assertEqual(set_.status_code, 200, set_.text); self.assertEqual(set_.json()['sequence'], 1)
        self.assertEqual(self.client.get('/api/workspace').json()['policy'], {'name': 'Strict', 'sequence': 1})
        check = self.client.post('/api/policy/check', json={'calculation': full_pressure(), 'basis': {}}).json()
        self.assertEqual(check['policy_name'], 'Strict'); self.assertIn('policy_residual_at_welds', check['blocking'])
        refused = self.client.post('/api/assessments', json={**full_pressure(), 'name': 'bare'})
        self.assertEqual(refused.status_code, 422); self.assertIn('Workspace policy "Strict" refuses this save', refused.json()['detail'])
        self.assertEqual(len(self.client.get('/api/assessments').json()), 1)
        project = self.client.post('/api/projects', json={'name': 'P'}).json()
        thin = self.client.post('/api/drafts', json={'project_id': project['id'], 'title': 'thin', 'basis': {**BASIS, 'inspection_source': ''}, 'calculation': clean_body()}).json()
        run = self.client.post(f"/api/drafts/{thin['id']}/runs", json={'expected_revision': thin['revision']})
        self.assertEqual(run.status_code, 422); self.assertIn('Inspection evidence', run.json()['detail'])
        draft = self.client.post('/api/drafts', json={'project_id': project['id'], 'title': 'clean', 'basis': BASIS, 'calculation': clean_body()}).json()
        run = self.client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']})
        self.assertEqual(run.status_code, 201, run.text); run = run.json()
        html = self.client.get(f"/api/assessments/{run['id']}/engineering-report").text
        self.assertIn('Workspace policy', html); self.assertIn('Strict (revision 1)', html); self.assertIn('7 requirements in force, all met', html)
        before_html = self.client.get(f"/api/assessments/{bare.json()['id']}/engineering-report").text
        self.assertIn('not met', before_html)   # the earlier record is judged under the current policy at print time
        # open comments block acceptance; resolving them clears the gate
        root = self.client.post(f"/api/comments/assessment/{run['id']}", json={'body': 'check STEP 2', 'author_name': 'R', 'anchor_step': 2}).json()
        accept = {'state': 'accepted', 'reviewer_name': 'H. B.', 'reviewer_role': 'approver'}
        refused = self.client.post(f"/api/reviews/assessment/{run['id']}", json=accept)
        self.assertEqual(refused.status_code, 422); self.assertIn('open comment threads', refused.json()['detail'])
        self.client.post(f"/api/comments/assessment/{run['id']}", json={'body': 'done', 'author_name': 'A', 'resolves': root['id']})
        self.assertEqual(self.client.post(f"/api/reviews/assessment/{run['id']}", json=accept).status_code, 201)
        # printing unaccepted reports can be blocked; the accepted run still prints
        blocked = self.client.put('/api/policy', json={**STRICT, 'print_unaccepted': 'block'})
        self.assertEqual(blocked.json()['sequence'], 2)
        self.assertEqual(self.client.get(f"/api/assessments/{bare.json()['id']}/engineering-report").status_code, 409)
        self.assertEqual(self.client.get(f"/api/assessments/{bare.json()['id']}/report").status_code, 409)
        self.assertEqual(self.client.get(f"/api/assessments/{run['id']}/engineering-report").status_code, 200)
        self.assertEqual(self.client.get(f"/api/projects/{project['id']}/report").status_code, 200)   # only accepted flaws in this project
        history = self.client.get('/api/policy/history').json()
        self.assertEqual([h['sequence'] for h in history], [2, 1]); self.assertEqual(self.client.get('/api/policy').json()['revisions'], 2)
        self.assertEqual(self.client.get('/api/audit', params={'record_type': 'policy'}).json()['total'], 2)
        with raw(self.path) as db:
            self.assertEqual(schema_version(db), SCHEMA_VERSION); self.assertGreaterEqual(SCHEMA_VERSION, 9)
            with self.assertRaisesRegex(INTEGRITY, 'append-only'):
                db.execute("UPDATE policies SET payload='{}'")
            with self.assertRaisesRegex(INTEGRITY, 'append-only'):
                db.execute('DELETE FROM policies')

    def test_require_sign_in_and_approver_only_edits(self):
        self.client.put('/api/policy', json={**DEFAULT_POLICY, 'name': 'Locked', 'require_sign_in': True})
        self.assertTrue(self.client.get('/api/auth/session').json()['require_sign_in'])
        refused = self.client.post('/api/projects', json={'name': 'P'})
        self.assertEqual(refused.status_code, 401); self.assertIn('requires sign-in', refused.json()['detail'])
        self.assertEqual(self.client.put('/api/policy', json=DEFAULT_POLICY).status_code, 401)   # locked until an account exists
        first = self.client.post('/api/users', json={'username': 'boss', 'display_name': 'B.', 'role': 'approver', 'password': 'approve-2026!'})
        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(self.client.post('/api/auth/login', json={'username': 'boss', 'password': 'approve-2026!'}).status_code, 200)
        self.assertEqual(self.client.post('/api/projects', json={'name': 'P'}).status_code, 201)
        self.assertEqual(self.client.post('/api/users', json={'username': 'aut', 'display_name': 'A.', 'role': 'author', 'password': 'author-2026!'}).status_code, 201)
        author = TestClient(create_app(self.path))
        author.post('/api/auth/login', json={'username': 'aut', 'password': 'author-2026!'})
        self.assertEqual(author.put('/api/policy', json=DEFAULT_POLICY).status_code, 403)
        changed = self.client.put('/api/policy', json={**DEFAULT_POLICY, 'name': 'Relaxed'})
        self.assertEqual(changed.status_code, 200); self.assertEqual(changed.json()['created_by'], 'B.')
        self.assertEqual(self.client.put('/api/policy', json={**DEFAULT_POLICY, 'residual_at_welds': 'always'}).status_code, 422)
        author.close()


if __name__ == '__main__':
    unittest.main()
