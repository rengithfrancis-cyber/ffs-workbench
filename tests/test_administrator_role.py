"""Administrator role separate from engineering approval (0.99.1, firm-access design §4, EDR-H40): an administrator manages accounts
and the policy and has no review authority; an approver accepts and issues but no longer administers; an account may hold both; every
approver of an earlier schema keeps both roles on upgrade; the first account of a workspace holds the administrator role."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.identity import ROLE_SETS, engineering_role, may_manage_accounts, may_review, public, roles_of
from backend.storage import SCHEMA_VERSION, Store
from test_access import PASSWORD, provision
from test_pressure_solution import full_pressure
from test_reviews import BASIS


class RuleTests(unittest.TestCase):
    def test_role_sets_and_rules(self):
        self.assertEqual(roles_of('approver,administrator'), ('approver', 'administrator')); self.assertEqual(roles_of({'role': 'author'}), ('author',)); self.assertEqual(roles_of(None), ())
        self.assertEqual(engineering_role('approver,administrator'), 'approver'); self.assertEqual(engineering_role('administrator'), 'other'); self.assertEqual(engineering_role('reviewer'), 'reviewer')
        self.assertTrue(may_review('approver,administrator', 'accepted')); self.assertFalse(may_review('administrator', 'accepted')); self.assertFalse(may_review('administrator', 'reviewed'))
        self.assertTrue(may_review('administrator', 'submitted')); self.assertTrue(may_review('reviewer', 'returned'))
        self.assertTrue(may_manage_accounts('administrator')); self.assertTrue(may_manage_accounts('approver,administrator')); self.assertFalse(may_manage_accounts('approver'))
        p = public({'id': '1', 'username': 'u', 'display_name': 'U', 'role': 'approver,administrator', 'created_at': 'x', 'disabled_at': None, 'password_hash': 'h'})
        self.assertEqual((p['roles'], p['engineering_role']), (['approver', 'administrator'], 'approver')); self.assertNotIn('password_hash', p)
        self.assertIn('approver,administrator', ROLE_SETS)


class UpgradeTests(unittest.TestCase):
    def test_legacy_approvers_keep_administration_on_upgrade(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'legacy.sqlite'
            store = Store(path)
            if store.dialect != 'sqlite':
                self.skipTest('the legacy-schema upgrade is exercised on a SQLite file; the PostgreSQL migration is covered by test_postgres')
            store.create_first_user('boss', 'B.', 'approver', 'hash'); store.create_user('eng', 'E.', 'reviewer', 'hash')
            with sqlite3.connect(path) as db:   # pretend the workspace was last opened by 0.99.0 (schema 11): approvers were administrators then
                db.execute("UPDATE users SET role='approver' WHERE username='boss'"); db.execute('PRAGMA user_version = 11'); db.commit()
            reopened = Store(path)
            roles = {u['username']: u['role'] for u in reopened.users()}
            self.assertEqual(roles, {'boss': 'approver,administrator', 'eng': 'reviewer'})
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], SCHEMA_VERSION)
            # a workspace already at schema 12 is not touched again: an approver created by an administrator stays an approver
            reopened.create_user('new.approver', 'N.', 'approver', 'hash')
            self.assertEqual({u['username']: u['role'] for u in Store(path).users()}['new.approver'], 'approver')

    def test_the_first_local_account_holds_the_administrator_role(self):
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'first.sqlite')) as client:
            self.assertEqual(client.post('/api/users', json={'username': 'a.b', 'display_name': 'A', 'role': 'author', 'password': 'local-pass-2026'}).status_code, 422)
            first = client.post('/api/users', json={'username': 'a.b', 'display_name': 'A', 'role': 'approver', 'password': 'local-pass-2026'})
            self.assertEqual(first.status_code, 201, first.text); self.assertEqual(first.json()['role'], 'approver,administrator'); self.assertEqual(first.json()['roles'], ['approver', 'administrator'])


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = Path(self.tmp.name)/'roles.sqlite'
        provision(self.database)                                   # scripts/create_admin.py → approver,administrator
        self.app = create_app(self.database, access='accounts')
        self.admin = TestClient(self.app)
        self.assertEqual(self.admin.post('/api/auth/login', json={'username': 'admin.one', 'password': PASSWORD}).status_code, 200)
        self.assertEqual(self.admin.get('/api/auth/session').json()['user']['roles'], ['approver', 'administrator'])
        self.clients = {}
        for key, role in (('author', 'author'), ('approver', 'approver'), ('office', 'administrator')):
            account = {'username': f'{key}.one', 'display_name': key.title(), 'role': role, 'password': f'{key}-pass-2026!'}
            created = self.admin.post('/api/users', json=account); self.assertEqual(created.status_code, 201, created.text)
            client = TestClient(self.app); self.assertEqual(client.post('/api/auth/login', json={'username': account['username'], 'password': account['password']}).status_code, 200)
            self.clients[key] = client

    def tearDown(self):
        for client in (self.admin, *self.clients.values()):
            client.close()
        self.tmp.cleanup()

    def clean_run(self, client):
        project = client.post('/api/projects', json={'name': 'P'}).json()
        body = full_pressure(); body['fad'] = {**body['fad'], 'lr_max_basis': 'unknown'}
        body['stress_profiles'] = {'residual': {'mode': 'uniform', 'source': 'source report value'}, 'secondary': {'mode': 'none'}}
        draft = client.post('/api/drafts', json={'project_id': project['id'], 'title': 'clean', 'basis': BASIS, 'calculation': body}).json()
        run = client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']}); self.assertEqual(run.status_code, 201, run.text)
        return run.json()

    def test_administrator_administers_but_does_not_review_and_approver_approves_but_does_not_administer(self):
        office, approver, author = self.clients['office'], self.clients['approver'], self.clients['author']
        run = self.clean_run(author)
        # the administrator can create accounts and set the policy
        self.assertEqual(office.post('/api/users', json={'username': 'rev.two', 'display_name': 'R', 'role': 'reviewer', 'password': 'reviewer-pass-2026'}).status_code, 201)
        policy = self.admin.get('/api/policy').json()['policy']
        self.assertEqual(office.put('/api/policy', json={**policy, 'name': 'Office policy'}).status_code, 200)
        # but cannot review, accept or issue
        refused = office.post(f"/api/reviews/assessment/{run['id']}", json={'state': 'reviewed', 'reviewer_name': 'x'})
        self.assertEqual(refused.status_code, 403); self.assertIn('no engineering review authority', refused.json()['detail'])
        self.assertEqual(office.post(f"/api/reviews/assessment/{run['id']}", json={'state': 'accepted', 'reviewer_name': 'x'}).status_code, 403)
        submitted = office.post(f"/api/reviews/assessment/{run['id']}", json={'state': 'submitted', 'reviewer_name': 'x'})
        self.assertEqual(submitted.status_code, 201); self.assertEqual(submitted.json()['reviewer_role'], 'other')   # anyone submits; the stamp says what role acted
        # the approver accepts and issues but cannot administer
        accepted = approver.post(f"/api/reviews/assessment/{run['id']}", json={'state': 'accepted', 'reviewer_name': 'x', 'notes': 'ok'})
        self.assertEqual(accepted.status_code, 201, accepted.text); self.assertEqual(accepted.json()['reviewer_role'], 'approver')
        self.assertEqual(office.post(f"/api/issuances/assessment/{run['id']}", json={'conclusion': 'other'}).status_code, 403)
        issued = approver.post(f"/api/issuances/assessment/{run['id']}", json={'conclusion': 'fit_for_service'})
        self.assertEqual(issued.status_code, 201, issued.text); self.assertEqual(issued.json()['issuer_role'], 'approver')
        for refusal in (approver.post('/api/users', json={'username': 'x.y', 'display_name': 'X', 'role': 'author', 'password': 'another-pass-2026'}),
                        approver.put('/api/policy', json={**policy, 'name': 'Approver policy'})):
            self.assertEqual(refusal.status_code, 403); self.assertIn('administrator', refusal.json()['detail'])
        # the principal who holds both roles does both; comments and audit stamp the engineering role
        both = self.admin.post(f"/api/comments/assessment/{run['id']}", json={'body': 'noted', 'author_name': 'x'})
        self.assertEqual(both.status_code, 201); self.assertEqual(both.json()['author_role'], 'approver')
        entry = next(a for a in self.admin.get('/api/audit?limit=5').json()['items'] if a['action'] == 'comment_added')
        self.assertEqual(entry['actor'], 'Admin One (approver,administrator)')
        self.assertIn('approver,administrator', self.admin.get('/api/auth/session').json()['role_sets'])


if __name__ == '__main__':
    unittest.main()
