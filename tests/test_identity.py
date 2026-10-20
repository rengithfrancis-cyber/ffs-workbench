"""Local identity and audit log (0.84.0): open workspace until the first account, then sign-in for every change; role rules
for reviews; account stamps on reviews and comments; an append-only audit log; the saved-by line in reports."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.identity import hash_password, is_mutation, may_review, verify_password
from backend.storage import SCHEMA_VERSION
from workspace_db import INTEGRITY, raw, schema_version
from test_pressure_solution import full_pressure
from test_tool_runs import ENDPOINTS, PAYLOADS, save_body

BASIS = {'equipment_tag': 'T-1', 'component': 'C', 'material': 'M', 'author': 'A', 'purpose': 'p', 'load_source': 'loads',
         'material_source': 'tests', 'inspection_source': 'UT'}
APPROVER = {'username': 'Lead.Approver', 'display_name': 'L. Approver', 'role': 'approver', 'password': 'approve-2026!'}
AUTHOR = {'username': 'author1', 'display_name': 'A. Author', 'role': 'author', 'password': 'author-2026!'}
REVIEWER = {'username': 'rev1', 'display_name': 'R. Reviewer', 'role': 'reviewer', 'password': 'review-2026!'}


class RuleTests(unittest.TestCase):
    def test_password_hashing_mutations_and_role_rules(self):
        stored = hash_password('correct horse')
        self.assertTrue(stored.startswith('scrypt$')); self.assertTrue(verify_password(stored, 'correct horse'))
        self.assertFalse(verify_password(stored, 'wrong')); self.assertFalse(verify_password('garbage', 'x')); self.assertFalse(verify_password(None, 'x'))
        self.assertNotEqual(hash_password('a'), hash_password('a'))   # fresh salt each time
        for method, path, expected in (('POST', '/api/projects', True), ('POST', '/api/calculate', False), ('POST', '/api/studies/preview', False),
                                       ('POST', '/api/studies', True), ('POST', '/api/reviews/assessment/x', True), ('GET', '/api/projects', False),
                                       ('DELETE', '/api/projects/x', True), ('PUT', '/api/drafts/x', True), ('POST', '/api/fillet-crack', False),
                                       ('POST', '/api/auth/login', False), ('POST', '/api/auth/logout', False), ('POST', '/api/users', True),
                                       ('POST', '/api/tool-runs', True), ('POST', '/api/review-flags', False),
                                       ('PUT', '/api/policy', True), ('POST', '/api/policy/check', False)):
            self.assertEqual(is_mutation(method, path), expected, (method, path))
        self.assertTrue(may_review('approver', 'accepted')); self.assertFalse(may_review('reviewer', 'accepted')); self.assertFalse(may_review('author', 'returned'))
        self.assertTrue(may_review('reviewer', 'returned')); self.assertTrue(may_review('author', 'submitted'))


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/'identity.sqlite'
        self.client = TestClient(create_app(self.path))

    def tearDown(self):
        self.client.close(); self.tmp.cleanup()

    def login(self, client, account):
        r = client.post('/api/auth/login', json={'username': account['username'], 'password': account['password']})
        self.assertEqual(r.status_code, 200, r.text); return r.json()

    def test_open_workspace_allows_changes_and_audits_them_as_open_workspace(self):
        self.assertEqual(self.client.get('/api/auth/session').json()['mode'], 'open')
        self.assertFalse(self.client.get('/api/workspace').json()['accounts'])
        project = self.client.post('/api/projects', json={'name': 'P'}).json()
        saved = self.client.post('/api/assessments', json={**full_pressure(), 'name': 'bare'}).json()
        self.client.post(f"/api/reviews/assessment/{saved['id']}", json={'state': 'submitted', 'reviewer_name': 'Typed Name', 'reviewer_role': 'author'})
        self.client.post(f"/api/comments/assessment/{saved['id']}", json={'body': 'c', 'author_name': 'Typed Name'})
        res = self.client.post(ENDPOINTS['plate'], json=PAYLOADS['plate']).json()
        self.client.post('/api/tool-runs', json=save_body('plate', res, project['id']))
        from test_saved_studies import command
        body, _ = command(project_id=project['id']); self.client.post('/api/studies', json=body)
        log = self.client.get('/api/audit').json()
        actions = [e['action'] for e in log['items']][::-1]
        self.assertEqual(actions, ['project_created', 'run_saved', 'review_added', 'comment_added', 'tool_run_saved', 'study_saved'])
        self.assertTrue(all(e['actor'] == 'open workspace' and e['user_id'] is None for e in log['items']))
        # the typed name stands when nobody is signed in; the report says who saved the record
        self.assertEqual(self.client.get(f"/api/reviews/assessment/{saved['id']}").json()['current']['reviewer_name'], 'Typed Name')
        html = self.client.get(f"/api/assessments/{saved['id']}/engineering-report").text
        self.assertIn('Saved by', html); self.assertIn('open workspace, 20', html)
        self.assertIn('Saved by open workspace', self.client.get(f"/api/assessments/{saved['id']}/report").text)
        self.assertEqual(self.client.get('/api/audit', params={'record_type': 'assessment', 'record_id': saved['id']}).json()['total'], 3)

    def test_accounts_sign_in_roles_stamps_and_audit(self):
        # the first account must be an approver; it needs no sign-in
        self.assertEqual(self.client.post('/api/users', json=AUTHOR).status_code, 422)
        created = self.client.post('/api/users', json=APPROVER)
        self.assertEqual(created.status_code, 201, created.text); self.assertNotIn('password_hash', created.json())
        self.assertEqual(created.json()['username'], 'lead.approver')   # usernames are lower-cased
        self.assertEqual(self.client.get('/api/auth/session').json()['mode'], 'accounts')
        # now every change needs a signed-in user; reading and calculating stay open
        self.assertEqual(self.client.post('/api/projects', json={'name': 'P'}).status_code, 401)
        self.assertEqual(self.client.post('/api/calculate', json=full_pressure()).status_code, 200)
        self.assertEqual(self.client.get('/api/projects').status_code, 200)
        wrong = self.client.post('/api/auth/login', json={'username': 'lead.approver', 'password': 'nope'})
        self.assertEqual(wrong.status_code, 401)
        self.assertEqual(self.client.get('/api/audit').json()['items'][0]['action'], 'login_failed')
        approver = self.login(self.client, APPROVER)
        self.assertEqual(self.client.get('/api/auth/session').json()['user']['display_name'], 'L. Approver')
        self.assertEqual(self.client.post('/api/users', json={**AUTHOR, 'username': 'lead.approver'}).status_code, 409)
        author = self.client.post('/api/users', json=AUTHOR); self.assertEqual(author.status_code, 201, author.text)
        reviewer = self.client.post('/api/users', json=REVIEWER); self.assertEqual(reviewer.status_code, 201, reviewer.text)
        project = self.client.post('/api/projects', json={'name': 'P'}).json()
        entry = self.client.get('/api/audit', params={'record_type': 'project', 'record_id': project['id']}).json()['items'][0]
        self.assertEqual((entry['actor'], entry['user_id'], entry['action']), ('L. Approver (approver,administrator)', approver['id'], 'project_created'))   # 0.99.1: the first account also administers
        # an author signs in from another browser: cannot create accounts, cannot accept; the stamp comes from the account
        author_client = TestClient(create_app(self.path)); self.login(author_client, AUTHOR)
        self.assertEqual(author_client.post('/api/users', json=REVIEWER).status_code, 403)
        saved = author_client.post('/api/assessments', json={**full_pressure(), 'name': 'bare'}).json()
        refused = author_client.post(f"/api/reviews/assessment/{saved['id']}", json={'state': 'accepted', 'reviewer_name': 'x', 'reviewer_role': 'approver'})
        self.assertEqual(refused.status_code, 403); self.assertIn('only an approver accepts', refused.json()['detail'])
        self.assertEqual(author_client.post(f"/api/reviews/assessment/{saved['id']}", json={'state': 'returned', 'reviewer_name': 'x', 'reviewer_role': 'approver'}).status_code, 403)
        submitted = author_client.post(f"/api/reviews/assessment/{saved['id']}", json={'state': 'submitted', 'reviewer_name': 'Typed Name', 'reviewer_role': 'approver'}).json()
        self.assertEqual((submitted['reviewer_name'], submitted['reviewer_role'], submitted['user_id']), ('A. Author', 'author', author.json()['id']))
        comment = author_client.post(f"/api/comments/assessment/{saved['id']}", json={'body': 'see STEP 2', 'author_name': 'Typed', 'author_role': 'approver', 'anchor_step': 2}).json()
        self.assertEqual((comment['author_name'], comment['author_role']), ('A. Author', 'author'))
        reviewer_client = TestClient(create_app(self.path)); self.login(reviewer_client, REVIEWER)
        self.assertEqual(reviewer_client.post(f"/api/reviews/assessment/{saved['id']}", json={'state': 'accepted', 'reviewer_name': 'x'}).status_code, 403)
        self.assertEqual(reviewer_client.post(f"/api/reviews/assessment/{saved['id']}", json={'state': 'reviewed', 'reviewer_name': 'x'}).status_code, 201)
        # the approver accepts a clean run; the report names the saver and the acceptor
        body = full_pressure(); body['fad'] = {**body['fad'], 'lr_max_basis': 'unknown'}
        body['stress_profiles'] = {'residual': {'mode': 'uniform', 'source': 'source report value'}, 'secondary': {'mode': 'none'}}
        draft = author_client.post('/api/drafts', json={'project_id': project['id'], 'title': 'clean', 'basis': BASIS, 'calculation': body}).json()
        run = author_client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']}).json()
        accepted = self.client.post(f"/api/reviews/assessment/{run['id']}", json={'state': 'accepted', 'reviewer_name': 'ignored', 'reviewer_role': 'author'})
        self.assertEqual(accepted.status_code, 201, accepted.text)
        html = self.client.get(f"/api/assessments/{run['id']}/engineering-report").text
        self.assertIn('ACCEPTED by L. Approver (approver)', html); self.assertIn('Saved by', html); self.assertIn('A. Author (author), 20', html)
        self.assertIn('Saved by A. Author (author)', self.client.get(f"/api/assessments/{run['id']}/report").text)
        # passwords: self-change needs the current password; an approver resets others; sign-out revokes the session
        self.assertEqual(author_client.post(f"/api/users/{author.json()['id']}/password", json={'password': 'new-password-1'}).status_code, 403)
        self.assertEqual(author_client.post(f"/api/users/{author.json()['id']}/password", json={'password': 'new-password-1', 'current_password': AUTHOR['password']}).status_code, 200)
        self.assertEqual(author_client.post('/api/projects', json={'name': 'Q'}).status_code, 401)   # password change revokes sessions
        self.login(author_client, {**AUTHOR, 'password': 'new-password-1'})
        self.assertEqual(author_client.post('/api/auth/logout').status_code, 200)
        self.assertEqual(author_client.post('/api/projects', json={'name': 'Q'}).status_code, 401)
        self.assertIsNone(author_client.get('/api/auth/session').json()['user'])
        self.assertEqual(reviewer_client.post(f"/api/users/{author.json()['id']}/password", json={'password': 'reset-by-reviewer'}).status_code, 403)
        self.assertEqual(self.client.post(f"/api/users/{author.json()['id']}/password", json={'password': 'reset-by-approver'}).status_code, 200)
        # disabling: not yourself; a disabled account cannot sign in and its sessions end
        self.assertEqual(self.client.post(f"/api/users/{approver['id']}/disable").status_code, 422)
        self.assertEqual(reviewer_client.post(f"/api/users/{author.json()['id']}/disable").status_code, 403)
        self.assertEqual(self.client.post(f"/api/users/{reviewer.json()['id']}/disable").status_code, 200)
        self.assertEqual(reviewer_client.post('/api/projects', json={'name': 'Q'}).status_code, 401)
        self.assertEqual(reviewer_client.post('/api/auth/login', json={'username': 'rev1', 'password': REVIEWER['password']}).status_code, 401)
        self.assertEqual(self.client.post('/api/users/nope/disable').status_code, 404)
        users = self.client.get('/api/users').json()
        self.assertEqual([u['username'] for u in users], ['lead.approver', 'author1', 'rev1']); self.assertTrue(all('password_hash' not in u for u in users))
        self.assertIsNotNone(next(u for u in users if u['username'] == 'rev1')['disabled_at'])
        actions = {e['action'] for e in self.client.get('/api/audit', params={'limit': 500}).json()['items']}
        self.assertTrue({'user_created', 'login', 'login_failed', 'project_created', 'run_saved', 'review_added', 'comment_added', 'draft_created',
                         'password_changed', 'logout', 'user_disabled'} <= actions, actions)
        with raw(self.path) as db:
            self.assertEqual(schema_version(db), SCHEMA_VERSION); self.assertGreaterEqual(SCHEMA_VERSION, 8)
            with self.assertRaisesRegex(INTEGRITY, 'append-only'):
                db.execute("UPDATE audit_log SET actor='x'")
            with self.assertRaisesRegex(INTEGRITY, 'append-only'):
                db.execute('DELETE FROM audit_log')
        author_client.close(); reviewer_client.close()


if __name__ == '__main__':
    unittest.main()
