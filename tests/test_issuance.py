"""Issuance of reviewed records (0.99.0, review-and-issuance design §6, EDR-H39): only an accepted record is issued by an approver
who did not save it; the issuance binds the record, engine, source, template, review, policy, comments, basis, issuer and
conclusion and stores the package bytes with their hashes; the issued package prints ISSUED, a later print is a RENDITION that
states whether its bytes match, a superseding issuance marks the earlier one SUPERSEDED; rows are append-only."""
import hashlib
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.issuance import CONCLUSIONS, check_issuable, mark, with_supersession
from backend.pdf import find_browser
from backend.policy import DEFAULT_POLICY
from backend.storage import Store
from test_access import PASSWORD, provision
from test_pressure_solution import full_pressure
from test_reviews import BASIS

ACCOUNTS = {'author': {'username': 'a.author', 'display_name': 'A. Author', 'role': 'approver', 'password': 'author-pass-2026!'},
            'checker': {'username': 'c.checker', 'display_name': 'C. Checker', 'role': 'reviewer', 'password': 'checker-pass-2026!'},
            'approver': {'username': 'b.approver', 'display_name': 'B. Approver', 'role': 'approver', 'password': 'approver-pass-2026!'}}
ISSUE = {'conclusion': 'fit_with_conditions', 'conclusion_text': 'Fit for continued service to the next inspection; re-inspect the flaw in 24 months.',
         'firm_reference': 'ACME-2026-0042'}


class RuleTests(unittest.TestCase):
    def test_check_issuable_and_marks(self):
        accepted = {'state': 'accepted', 'sequence': 2, 'created_at': '2026-10-20T10:00:00+00:00', 'reviewer_name': 'B', 'user_id': 'B'}
        history = [{'state': 'reviewed', 'sequence': 1, 'user_id': 'C', 'reviewer_name': 'C'}, accepted]
        approver, author = {'id': 'B', 'role': 'approver'}, {'id': 'A', 'role': 'approver'}
        binding = check_issuable(accepted, history, approver, 'A', 'author_approver', {'name': 'P'}, {'open': 0})
        self.assertEqual((binding['accepted_sequence'], binding['history_length'], binding['accepted_by']), (2, 2, 'B'))
        with self.assertRaisesRegex(ValueError, 'Only an accepted'):
            check_issuable({'state': 'reviewed'}, history, approver, 'A', 'author_approver', {'name': 'P'}, {'open': 0})
        with self.assertRaisesRegex(ValueError, 'only an approver'):
            check_issuable(accepted, history, {'id': 'C', 'role': 'reviewer'}, 'A', 'author_approver', {'name': 'P'}, {'open': 0})
        with self.assertRaisesRegex(ValueError, 'You saved this record'):
            check_issuable(accepted, history, author, 'A', 'author_approver', {'name': 'P'}, {'open': 0})
        self.assertTrue(check_issuable(accepted, history, author, 'A', 'none', {'name': 'P'}, {'open': 0}))
        with self.assertRaisesRegex(ValueError, 'open comment threads'):
            check_issuable(accepted, history, approver, 'A', 'author_approver', {'name': 'P', 'accept_with_open_comments': 'block'}, {'open': 2})
        self.assertTrue(check_issuable(accepted, history, None, None, 'author_approver', {'name': 'P'}, {'open': 0}))   # open workspace: typed issuer
        iss = {'id': 'abcdef1234567890', 'html_sha256': 'f'*64, 'issuer_name': 'B. Approver', 'created_at': '2026-10-20T10:00:00+00:00'}
        self.assertEqual(mark(iss), 'ISSUED ABCDEF12 · B. Approver · 2026-10-20')
        self.assertTrue(mark(iss, rendition={'identical': True}).startswith('RENDITION, bytes identical'))
        self.assertTrue(mark({**iss, 'superseded_by': 'ffff0000aaaa'}).startswith('SUPERSEDED by FFFF0000'))
        rows = with_supersession([{'id': 'one', 'supersedes': None}, {'id': 'two', 'supersedes': 'one'}])
        self.assertEqual((rows[0]['superseded_by'], rows[0]['current'], rows[1]['superseded_by'], rows[1]['current']), ('two', False, None, True))
        self.assertEqual(len(CONCLUSIONS), 5)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = Path(self.tmp.name)/'issuance.sqlite'
        provision(self.database)
        self.app = create_app(self.database, access='accounts')
        self.admin = TestClient(self.app)
        self.assertEqual(self.admin.post('/api/auth/login', json={'username': 'admin.one', 'password': PASSWORD}).status_code, 200)
        self.clients, self.ids = {}, {}
        for key, account in ACCOUNTS.items():
            created = self.admin.post('/api/users', json=account); self.assertEqual(created.status_code, 201, created.text)
            self.ids[key] = created.json()['id']
            client = TestClient(self.app)
            self.assertEqual(client.post('/api/auth/login', json={'username': account['username'], 'password': account['password']}).status_code, 200)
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
        r = self.clients['approver'].post(f"/api/reviews/assessment/{run['id']}", json={'state': 'accepted', 'reviewer_name': 'x', 'notes': 'ok'})
        self.assertEqual(r.status_code, 201, r.text)
        return run, project

    def test_issue_bind_rendition_supersede_and_refusals(self):
        run, project = self.accepted_run()
        # refusals: the author (who saved it), a reviewer, an unknown record, an unaccepted record
        self.assertEqual(self.clients['author'].post(f"/api/issuances/assessment/{run['id']}", json=ISSUE).status_code, 403)
        self.assertEqual(self.clients['checker'].post(f"/api/issuances/assessment/{run['id']}", json=ISSUE).status_code, 403)
        self.assertEqual(self.clients['approver'].post('/api/issuances/assessment/nope', json=ISSUE).status_code, 404)
        bare = self.clients['author'].post('/api/assessments', json={**full_pressure(), 'name': 'bare'}).json()
        self.assertEqual(self.clients['approver'].post(f"/api/issuances/assessment/{bare['id']}", json=ISSUE).status_code, 409)
        self.assertEqual(self.clients['approver'].post(f"/api/issuances/assessment/{run['id']}", json={**ISSUE, 'conclusion': 'whatever'}).status_code, 422)
        # the approver who did not save it issues
        res = self.clients['approver'].post(f"/api/issuances/assessment/{run['id']}", json=ISSUE)
        self.assertEqual(res.status_code, 201, res.text); iss = res.json()
        self.assertEqual((iss['sequence'], iss['record_type'], iss['conclusion'], iss['firm_reference'], iss['issuer_name']), (1, 'assessment', 'fit_with_conditions', 'ACME-2026-0042', 'B. Approver'))
        self.assertEqual(iss['fingerprint'], self.clients['author'].get(f"/api/assessments/{run['id']}").json()['result']['input_hash'])
        self.assertEqual(iss['review']['accepted_by'], 'B. Approver'); self.assertEqual(iss['review']['history_length'], 1)
        self.assertEqual(iss['policy']['sequence'], self.admin.get('/api/policy').json()['sequence']); self.assertEqual(iss['comments']['open'], 0)
        self.assertTrue(iss['independence']['verified']); self.assertEqual(iss['disposition'], 'not_evaluated'); self.assertEqual(len(iss['html_sha256']), 64)
        self.assertEqual(iss['basis']['equipment_tag'], BASIS['equipment_tag']); self.assertEqual(iss['governing_source']['sha256'], self.admin.get('/api/development').json()['versions']['governing_source']['sha256'])
        # the stored package is served byte-identical and prints ISSUED with the issuance id, the conclusion band and no application acceptance
        pkg = self.clients['author'].get(f"/api/issued/{iss['id']}/package.html")
        self.assertEqual(pkg.status_code, 200); self.assertEqual(hashlib.sha256(pkg.content).hexdigest(), iss['html_sha256'])
        html = pkg.text
        self.assertIn(f"ISSUED {iss['id'][:8].upper()}", html); self.assertIn('Issuance', html); self.assertIn('Fit for service with conditions', html)
        self.assertIn('re-inspect the flaw in 24 months', html); self.assertIn('not an equipment acceptance', html); self.assertIn('Not evaluated', html)
        if find_browser():
            self.assertEqual(len(iss['pdf_sha256']), 64)
            pdf = self.clients['author'].get(f"/api/issued/{iss['id']}/package.pdf")
            self.assertEqual(pdf.status_code, 200); self.assertTrue(pdf.content.startswith(b'%PDF')); self.assertEqual(hashlib.sha256(pdf.content).hexdigest(), iss['pdf_sha256'])
        else:
            self.assertIsNone(iss['pdf_sha256']); self.assertEqual(self.clients['author'].get(f"/api/issued/{iss['id']}/package.pdf").status_code, 404)
        # a later print of the record is a rendition: identical while nothing changed, differing after a policy revision
        rend = self.clients['author'].get(f"/api/assessments/{run['id']}/engineering-report")
        self.assertIn('RENDITION, bytes identical to the issued package', rend.text)
        listing = self.clients['author'].get(f"/api/issuances/assessment/{run['id']}").json()
        self.assertEqual(len(listing['issuances']), 1); self.assertTrue(listing['issuances'][0]['current']); self.assertEqual(listing['rendition']['identical'], True)
        self.assertEqual(self.admin.put('/api/policy', json={**DEFAULT_POLICY, 'name': 'Revised policy'}).status_code, 200)
        rend2 = self.clients['author'].get(f"/api/assessments/{run['id']}/engineering-report")
        self.assertIn('RENDITION, differs from the issued package', rend2.text)
        self.assertEqual(hashlib.sha256(self.clients['author'].get(f"/api/issued/{iss['id']}/package.html").content).hexdigest(), iss['html_sha256'])   # stored bytes unchanged
        # supersession: a second issuance with a reason; the first prints SUPERSEDED on a rendition and stays retrievable
        self.assertEqual(self.clients['approver'].post(f"/api/issuances/assessment/{run['id']}", json={**ISSUE, 'supersedes': iss['id']}).status_code, 422)   # reason needed
        res2 = self.clients['approver'].post(f"/api/issuances/assessment/{run['id']}", json={**ISSUE, 'conclusion': 'fit_for_service', 'supersedes': iss['id'], 'supersede_reason': 'policy revised; conclusion restated'})
        self.assertEqual(res2.status_code, 201, res2.text); iss2 = res2.json()
        self.assertEqual((iss2['sequence'], iss2['supersedes']), (2, iss['id']))
        listing = self.clients['author'].get(f"/api/issuances/assessment/{run['id']}").json()
        self.assertEqual([i['superseded_by'] for i in listing['issuances']], [iss2['id'], None]); self.assertTrue(listing['issuances'][1]['current'])
        old = self.clients['author'].get(f"/api/assessments/{run['id']}/engineering-report?issuance={iss['id']}")
        self.assertIn('SUPERSEDED by ' + iss2['id'][:8].upper(), old.text)
        self.assertIn(f"ISSUED {iss2['id'][:8].upper()}", self.clients['author'].get(f"/api/issued/{iss2['id']}/package.html").text)
        self.assertEqual(self.clients['author'].get(f"/api/assessments/{run['id']}/engineering-report?issuance=nope").status_code, 404)
        # the project report counts issued packages; the audit log records both issuances
        self.assertIn('2 issued package', self.clients['author'].get(f"/api/projects/{project['id']}/report").text)
        actions = [a['action'] for a in self.admin.get(f"/api/audit?record_type=assessment&record_id={run['id']}").json()['items']]
        self.assertEqual(actions.count('issuance_created'), 2)
        # append-only at the store
        store = Store(self.database)
        with self.assertRaises(Exception):
            with store.connect() as db:
                db.execute('DELETE FROM issuances')
        with self.assertRaises(Exception):
            with store.connect() as db:
                db.execute("UPDATE issuance_files SET sha256='x'")

    def test_open_comment_threads_block_when_the_policy_blocks_acceptance_with_them(self):
        run, _ = self.accepted_run()
        self.assertEqual(self.admin.put('/api/policy', json={**DEFAULT_POLICY, 'name': 'Strict', 'accept_with_open_comments': 'block'}).status_code, 200)
        c = self.clients['checker'].post(f"/api/comments/assessment/{run['id']}", json={'body': 'check the residual basis', 'author_name': 'C'})
        self.assertEqual(c.status_code, 201, c.text)
        refused = self.clients['approver'].post(f"/api/issuances/assessment/{run['id']}", json=ISSUE)
        self.assertEqual(refused.status_code, 422); self.assertIn('open comment threads', refused.json()['detail'])
        r = self.clients['checker'].post(f"/api/comments/assessment/{run['id']}", json={'body': 'resolved', 'author_name': 'C', 'resolves': c.json()['id']})
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(self.clients['approver'].post(f"/api/issuances/assessment/{run['id']}", json=ISSUE).status_code, 201)

    def test_tool_runs_and_studies_are_issued_with_their_reports(self):
        import uuid
        author, approver = self.clients['author'], self.clients['approver']
        project = author.post('/api/projects', json={'name': 'T'}).json()
        body = {'unit_system': 'US', 'transition': {'points': [[-40, 5], [-20, 8], [0, 14], [20, 26], [40, 40], [60, 50], [80, 56], [100, 58]]}}
        preview = author.post('/api/charpy-toughness', json=body).json()
        saved = author.post('/api/tool-runs', json={'tool': 'charpy', 'request': body, 'title': 'ch', 'project_id': project['id'], 'expected_fingerprint': preview['fingerprint'], 'idempotency_key': str(uuid.uuid4())})
        self.assertEqual(saved.status_code, 201, saved.text); run_id = saved.json()['id']
        self.assertEqual(approver.post(f"/api/issuances/tool_run/{run_id}", json=ISSUE).status_code, 409)       # not accepted
        self.assertEqual(approver.post(f"/api/reviews/tool_run/{run_id}", json={'state': 'accepted', 'reviewer_name': 'x'}).status_code, 201)
        res = approver.post(f"/api/issuances/tool_run/{run_id}", json={**ISSUE, 'conclusion': 'other', 'conclusion_text': 'helper calculation issued for the file'})
        self.assertEqual(res.status_code, 201, res.text); iss = res.json()
        html = author.get(f"/api/issued/{iss['id']}/package.html").text
        self.assertIn('ISSUED ' + iss['id'][:8].upper(), html); self.assertIn('helper calculation issued for the file', html)
        self.assertIn('RENDITION, bytes identical', author.get(f"/api/tool-runs/{run_id}/report").text)


class OpenWorkspaceTests(unittest.TestCase):
    def test_a_typed_issuer_is_recorded_as_not_verifiable(self):
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'open.sqlite')) as client:
            project = client.post('/api/projects', json={'name': 'P'}).json()
            body = full_pressure(); body['fad'] = {**body['fad'], 'lr_max_basis': 'unknown'}
            body['stress_profiles'] = {'residual': {'mode': 'uniform', 'source': 'source report value'}, 'secondary': {'mode': 'none'}}
            draft = client.post('/api/drafts', json={'project_id': project['id'], 'title': 'clean', 'basis': BASIS, 'calculation': body}).json()
            run = client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']}).json()
            self.assertEqual(client.post(f"/api/reviews/assessment/{run['id']}", json={'state': 'accepted', 'reviewer_name': 'H. B.', 'reviewer_role': 'approver'}).status_code, 201)
            self.assertEqual(client.post(f"/api/issuances/assessment/{run['id']}", json=ISSUE).status_code, 422)               # issuer name needed
            res = client.post(f"/api/issuances/assessment/{run['id']}", json={**ISSUE, 'issuer_name': 'H. B.'})
            self.assertEqual(res.status_code, 201, res.text); iss = res.json()
            self.assertEqual(iss['issuer_role'], 'typed'); self.assertFalse(iss['independence']['verified']); self.assertIn('typed', iss['independence']['statement'])
            self.assertIn('ISSUED', client.get(f"/api/issued/{iss['id']}/package.html").text)


if __name__ == '__main__':
    unittest.main()
