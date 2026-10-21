"""Codex closure finding R-19 (0.99.4): a review, comment or policy revision cannot commit between an issuance's eligibility checks and its
commit. `Store.add_issuance` holds the writer lock (`BEGIN IMMEDIATE`; the advisory lock on PostgreSQL) across its checks and insert, and
since 0.99.4 the review, comment, policy and library writers take the same lock before reading their sequence, so they wait for the
issuance to commit instead of slipping in. SQLite's database lock already serialized these writers; the case that failed before the fix is
PostgreSQL (`scripts/run_tests_postgres.py`), where only writers that take the advisory lock are held back. The pause is placed inside the
issuance transaction after its inserts, on the save's own audit row, which is the last statement before commit."""
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.policy import DEFAULT_POLICY
from backend.storage import Store
from test_access import PASSWORD, provision
from test_pressure_solution import full_pressure
from test_reviews import BASIS

PDF = b'%PDF-1.4 stub for R-19\n'
ISSUE = {'conclusion': 'fit_with_conditions', 'conclusion_text': 'restated', 'firm_reference': 'R-19'}
ACCOUNTS = {'author': {'username': 'a.author', 'display_name': 'A. Author', 'role': 'approver', 'password': 'author-pass-2026!'},
            'approver': {'username': 'b.approver', 'display_name': 'B. Approver', 'role': 'approver', 'password': 'approver-pass-2026!'},
            'checker': {'username': 'c.checker', 'display_name': 'C. Checker', 'role': 'reviewer', 'password': 'checker-pass-2026!'}}


class CommitWindowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = Path(self.tmp.name)/'r19.sqlite'
        provision(self.database)
        self.app = create_app(self.database, access='accounts')
        self.admin = TestClient(self.app)
        self.assertEqual(self.admin.post('/api/auth/login', json={'username': 'admin.one', 'password': PASSWORD}).status_code, 200)
        self.clients = {}
        for key, account in ACCOUNTS.items():
            self.assertEqual(self.admin.post('/api/users', json=account).status_code, 201)
            client = TestClient(self.app); self.assertEqual(client.post('/api/auth/login', json={'username': account['username'], 'password': account['password']}).status_code, 200)
            self.clients[key] = client

    def tearDown(self):
        for client in (self.admin, *self.clients.values()):
            client.close()
        self.tmp.cleanup()

    def accepted_run(self):
        client = self.clients['author']
        project = client.post('/api/projects', json={'name': 'P'}).json()
        body = full_pressure(); body['fad'] = {**body['fad'], 'lr_max_basis': 'unknown'}
        body['stress_profiles'] = {'residual': {'mode': 'uniform', 'source': 'source report value'}, 'secondary': {'mode': 'none'}}
        draft = client.post('/api/drafts', json={'project_id': project['id'], 'title': 'clean', 'basis': BASIS, 'calculation': body}).json()
        run = client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']}); self.assertEqual(run.status_code, 201, run.text)
        run = run.json()
        self.assertEqual(self.clients['approver'].post(f"/api/reviews/assessment/{run['id']}", json={'state': 'accepted', 'reviewer_name': 'x'}).status_code, 201)
        return run

    def writer(self, kind, rid):
        if kind == 'review':
            return self.clients['checker'].post(f'/api/reviews/assessment/{rid}', json={'state': 'returned', 'reviewer_name': 'ignored', 'notes': 'late'})
        if kind == 'comment':
            return self.clients['checker'].post(f'/api/comments/assessment/{rid}', json={'body': 'late', 'author_name': 'ignored'})
        return self.admin.put('/api/policy', json={**DEFAULT_POLICY, 'name': 'late policy'})

    def test_r19_writers_wait_for_an_issuance_that_has_passed_its_checks(self):
        original = Store._save_audit
        for kind in ('review', 'comment', 'policy'):
            run = self.accepted_run(); rid = run['id']
            paused, release = threading.Event(), threading.Event()

            def gated(store, db, audit, record_type, record_id):
                if audit and audit['action'] == 'issuance_created':          # inside the issuance transaction, after its checks and inserts
                    paused.set()
                    self.assertTrue(release.wait(15), 'the test never released the issuance')
                return original(store, db, audit, record_type, record_id)
            with patch.object(Store, '_save_audit', gated), patch('backend.app.html_to_pdf', return_value=PDF), ThreadPoolExecutor(max_workers=2) as pool:
                issuing = pool.submit(self.clients['approver'].post, f'/api/issuances/assessment/{rid}', json=ISSUE)
                try:
                    self.assertTrue(paused.wait(10), 'the issuance never reached its commit window')
                    writing = pool.submit(self.writer, kind, rid)
                    with self.assertRaises(FutureTimeout, msg=f'the {kind} committed while the issuance held the writer lock (R-19)'):
                        writing.result(timeout=1.5)
                finally:
                    release.set()
                issued, written = issuing.result(timeout=15), writing.result(timeout=15)
            self.assertEqual(issued.status_code, 201, issued.text)
            self.assertIn(written.status_code, (200, 201), written.text)
            # the issuance committed against the snapshot it checked; the writer's row follows it
            issuances = self.admin.get(f'/api/issuances/assessment/{rid}').json()['issuances']
            self.assertEqual([i['sequence'] for i in issuances], [1])
            self.assertEqual(issuances[0]['review']['accepted_sequence'], 1)
            if kind == 'review':
                self.assertEqual([r['sequence'] for r in Store(self.database).reviews('assessment', rid)], [1, 2])
            self.assertGreater(written.json()['created_at'], issuances[0]['created_at'])

    def test_r19_sequences_do_not_collide_under_concurrent_writers(self):
        run = self.accepted_run(); rid = run['id']
        with ThreadPoolExecutor(max_workers=6) as pool:
            comments = list(pool.map(lambda i: self.clients['checker'].post(f'/api/comments/assessment/{rid}', json={'body': f'c{i}', 'author_name': 'x'}), range(6)))
        self.assertEqual([c.status_code for c in comments], [201]*6)
        self.assertEqual(sorted(c.json()['sequence'] for c in comments), [1, 2, 3, 4, 5, 6])
