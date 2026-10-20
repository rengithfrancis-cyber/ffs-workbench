"""Review independence and mandatory evidence flags (0.98.0, enterprise review E-04, EDR-H37): the account that saved a record
cannot review or accept it; the stricter policy rule needs a third account's review before acceptance; the single-engineer rule
records self-acceptance as such; an evidence flag cannot be accepted as is; every review event records the independence check."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.policy import DEFAULT_POLICY, independence_rule
from backend.review_flags import EVIDENCE_FLAGS, kind_of, review_flags
from backend.reviews import check_independence
from test_access import PASSWORD, provision
from test_pressure_solution import full_pressure
from test_reviews import BASIS

ACCOUNTS = {'author': {'username': 'a.author', 'display_name': 'A. Author', 'role': 'approver', 'password': 'author-pass-2026!'},
            'checker': {'username': 'c.checker', 'display_name': 'C. Checker', 'role': 'reviewer', 'password': 'checker-pass-2026!'},
            'approver': {'username': 'b.approver', 'display_name': 'B. Approver', 'role': 'approver', 'password': 'approver-pass-2026!'}}


class RuleTests(unittest.TestCase):
    def test_flag_kinds(self):
        self.assertEqual(kind_of('inspection_evidence_missing'), 'evidence'); self.assertEqual(kind_of('cutoff_extended'), 'confirmation')
        flags = review_flags(full_pressure(), {})
        self.assertEqual({f['code']: f['kind'] for f in flags if f['kind'] == 'evidence'}, {c: 'evidence' for c in EVIDENCE_FLAGS if c in {f['code'] for f in flags}})
        self.assertEqual([f['kind'] for f in flags if f['code'] == 'cutoff_entered'], ['confirmation'])
        self.assertEqual(independence_rule({}), 'author_approver')   # a policy revision written before 0.98.0
        self.assertEqual(independence_rule(DEFAULT_POLICY), 'author_approver')

    def test_check_independence(self):
        a, b, c = {'id': 'A'}, {'id': 'B'}, {'id': 'C'}
        self.assertEqual(check_independence('author_approver', 'accepted', None, None, [])['statement'], 'Not verifiable: open workspace, the reviewer name was typed.')
        with self.assertRaisesRegex(ValueError, 'You saved this record'):
            check_independence('author_approver', 'accepted', a, 'A', [], 'P')
        with self.assertRaisesRegex(ValueError, 'another engineer to review'):
            check_independence('author_checker_approver', 'reviewed', a, 'A', [], 'P')
        self.assertEqual(check_independence('author_approver', 'submitted', a, 'A', [])['statement'], 'Not applicable to a "submitted" event.')
        ok = check_independence('author_approver', 'accepted', b, 'A', [])
        self.assertTrue(ok['verified']); self.assertFalse(ok['self_review'])
        with self.assertRaisesRegex(ValueError, 'third engineer'):
            check_independence('author_checker_approver', 'accepted', b, 'A', [{'state': 'reviewed', 'user_id': 'B', 'reviewer_name': 'B'}], 'P')
        three = check_independence('author_checker_approver', 'accepted', b, 'A', [{'state': 'reviewed', 'user_id': 'C', 'reviewer_name': 'C. Checker'}])
        self.assertTrue(three['verified']); self.assertEqual(three['checker_user_id'], 'C'); self.assertIn('three accounts', three['statement'])
        unknown = check_independence('author_approver', 'accepted', b, None, [])
        self.assertFalse(unknown['verified']); self.assertIn('saved without an account', unknown['statement'])
        none = check_independence('none', 'accepted', a, 'A', [])
        self.assertFalse(none['verified']); self.assertTrue(none['self_review']); self.assertIn('Not required', none['statement'])
        with self.assertRaises(ValueError):
            check_independence('whatever', 'accepted', a, 'A', [])


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = Path(self.tmp.name)/'independence.sqlite'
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

    def clean_run(self, client):
        project = client.post('/api/projects', json={'name': 'P'}).json()
        body = full_pressure(); body['fad'] = {**body['fad'], 'lr_max_basis': 'unknown'}
        body['stress_profiles'] = {'residual': {'mode': 'uniform', 'source': 'source report value'}, 'secondary': {'mode': 'none'}}
        draft = client.post('/api/drafts', json={'project_id': project['id'], 'title': 'clean', 'basis': BASIS, 'calculation': body}).json()
        run = client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']})
        self.assertEqual(run.status_code, 201, run.text)
        return run.json()

    def review(self, who, run, state, **extra):
        return self.clients[who].post(f"/api/reviews/assessment/{run['id']}", json={'state': state, 'reviewer_name': 'x', **extra})

    def set_policy(self, rule):
        r = self.admin.put('/api/policy', json={**DEFAULT_POLICY, 'name': f'Rule {rule}', 'review_independence': rule})
        self.assertEqual(r.status_code, 200, r.text)

    def test_the_author_cannot_review_or_accept_their_own_record(self):
        run = self.clean_run(self.clients['author'])
        info = self.clients['author'].get(f"/api/reviews/assessment/{run['id']}").json()['independence']
        self.assertEqual((info['rule'], info['self'], info['verifiable'], info['author_user_id']), ('author_approver', True, True, self.ids['author']))
        self.assertIn('A. Author (approver)', info['saved_by'])
        self.assertFalse(self.clients['approver'].get(f"/api/reviews/assessment/{run['id']}").json()['independence']['self'])
        for state in ('accepted', 'reviewed'):
            refused = self.review('author', run, state)
            self.assertEqual(refused.status_code, 403, refused.text); self.assertIn('You saved this record', refused.json()['detail'])
        submitted = self.review('author', run, 'submitted')
        self.assertEqual(submitted.status_code, 201, submitted.text)
        self.assertEqual(submitted.json()['independence']['statement'], 'Not applicable to a "submitted" event.')
        checked = self.review('checker', run, 'reviewed')
        self.assertEqual(checked.status_code, 201, checked.text); self.assertTrue(checked.json()['independence']['verified'])
        accepted = self.review('approver', run, 'accepted', notes='ok')
        self.assertEqual(accepted.status_code, 201, accepted.text)
        independence = accepted.json()['independence']
        self.assertEqual((independence['rule'], independence['verified'], independence['self_review']), ('author_approver', True, False))
        self.assertEqual(accepted.json()['review_version'], '1.1.0')
        html = self.clients['approver'].get(f"/api/assessments/{run['id']}/engineering-report").text
        self.assertIn('Independence', html); self.assertIn('Verified: the accepting approver is not the account that saved the record.', html)
        self.assertIn('ACCEPTED by B. Approver (approver)', html)
        entry = self.admin.get('/api/audit', params={'record_type': 'assessment', 'record_id': run['id']}).json()['items'][0]
        self.assertEqual((entry['action'], entry['detail']['independence'], entry['detail']['independence_verified']), ('review_added', 'author_approver', True))
        # the record itself is untouched by the review events
        self.assertEqual(self.clients['approver'].get(f"/api/assessments/{run['id']}").json()['id'], run['id'])

    def test_the_stricter_rule_needs_a_third_account_before_acceptance(self):
        self.set_policy('author_checker_approver')
        run = self.clean_run(self.clients['author'])
        refused = self.review('approver', run, 'accepted')
        self.assertEqual(refused.status_code, 403, refused.text); self.assertIn('third engineer', refused.json()['detail'])
        # the approver's own review does not count as the third account
        self.assertEqual(self.review('approver', run, 'reviewed').status_code, 201)
        self.assertEqual(self.review('approver', run, 'accepted').status_code, 403)
        self.assertEqual(self.review('checker', run, 'reviewed').status_code, 201)
        accepted = self.review('approver', run, 'accepted')
        self.assertEqual(accepted.status_code, 201, accepted.text)
        self.assertEqual(accepted.json()['independence']['checker_user_id'], self.ids['checker'])
        self.assertIn('three accounts', accepted.json()['independence']['statement'])
        self.assertIn('reviewed by C. Checker', self.clients['approver'].get(f"/api/assessments/{run['id']}/engineering-report").text)

    def test_the_single_engineer_rule_records_self_acceptance(self):
        self.set_policy('none')
        run = self.clean_run(self.clients['author'])
        info = self.clients['author'].get(f"/api/reviews/assessment/{run['id']}").json()['independence']
        self.assertEqual(info['rule'], 'none'); self.assertIn('not required', info['title'])
        accepted = self.review('author', run, 'accepted')
        self.assertEqual(accepted.status_code, 201, accepted.text)
        self.assertEqual((accepted.json()['independence']['verified'], accepted.json()['independence']['self_review']), (False, True))
        html = self.clients['author'].get(f"/api/assessments/{run['id']}/engineering-report").text
        self.assertIn('Not required by the workspace policy; this event is by the account that saved the record.', html)

    def test_an_evidence_flag_cannot_be_accepted_as_is(self):
        bare = self.clients['author'].post('/api/assessments', json={**full_pressure(), 'name': 'bare'}).json()
        flags = self.clients['approver'].get(f"/api/reviews/assessment/{bare['id']}").json()['open_flags']
        self.assertEqual({f['code']: f['kind'] for f in flags},
                         {'residual_not_sourced': 'evidence', 'load_evidence_missing': 'evidence', 'toughness_evidence_missing': 'evidence',
                          'inspection_evidence_missing': 'evidence', 'cutoff_entered': 'confirmation'})
        as_is = [{'code': f['code'], 'disposition': 'accepted_as_is'} for f in flags]
        refused = self.review('approver', bare, 'accepted', dispositions=as_is)
        self.assertEqual(refused.status_code, 422, refused.text); self.assertIn('cannot be accepted as is', refused.json()['detail'])
        justified = [{'code': f['code'], 'disposition': 'justified' if f['kind'] == 'evidence' else 'accepted_as_is', 'note': 'evidence: inspection report IR-7 and load case LC-1'} for f in flags]
        accepted = self.review('approver', bare, 'accepted', dispositions=justified)
        self.assertEqual(accepted.status_code, 201, accepted.text)
        self.assertEqual(sum(d['disposition'] == 'accepted_as_is' for d in accepted.json()['dispositions']), 1)

    def test_policy_carries_the_rule(self):
        info = self.admin.get('/api/policy').json()
        self.assertEqual(info['options']['review_independence'], ['author_approver', 'author_checker_approver', 'none'])
        self.assertEqual(info['policy']['review_independence'], 'author_approver'); self.assertEqual(info['policy_version'], '1.1.0')
        self.assertEqual(self.admin.put('/api/policy', json={**DEFAULT_POLICY, 'review_independence': 'later'}).status_code, 422)
        self.assertEqual(self.clients['checker'].put('/api/policy', json={**DEFAULT_POLICY, 'review_independence': 'none'}).status_code, 403)


class AttributionTests(ApiTests):
    """0.98.1 (Codex review R-06): a record's `*_saved` audit entry is written in the save's transaction, so a failed audit write leaves no
    record; a record saved after accounts existed without an author fails closed; records saved before the first account stay reviewable."""

    def test_a_failed_audit_write_leaves_no_record(self):
        from unittest import mock
        from backend.storage import Store
        from test_saved_studies import command as study_command
        from test_tool_runs import ENDPOINTS, PAYLOADS, save_body
        author = self.clients['author']
        project = author.post('/api/projects', json={'name': 'P'}).json()
        before = {'runs': len(author.get('/api/assessments').json()), 'audit': self.admin.get('/api/audit').json()['total']}
        tool = author.post(ENDPOINTS['plate'], json=PAYLOADS['plate']).json()
        study_body, _ = study_command(project_id=project['id'])
        with mock.patch.object(Store, '_audit_row', side_effect=RuntimeError('audit store unavailable')):
            for path, body in (('/api/assessments', {**full_pressure(), 'name': 'orphan'}),
                               ('/api/tool-runs', save_body('plate', tool, project['id'])),
                               ('/api/studies', study_body)):
                with self.assertRaises(RuntimeError):
                    author.post(path, json=body)
        self.assertEqual(len(author.get('/api/assessments').json()), before['runs'])
        self.assertEqual(author.get('/api/tool-runs').json()['total'], 0)
        self.assertEqual(author.get('/api/studies').json()['total'], 0)
        self.assertEqual(self.admin.get('/api/audit').json()['total'], before['audit'])
        # a normal save writes the record and its entry together
        saved = author.post('/api/assessments', json={**full_pressure(), 'name': 'kept'}).json()
        entry = self.admin.get('/api/audit', params={'record_type': 'assessment', 'record_id': saved['id']}).json()['items'][-1]
        self.assertEqual((entry['action'], entry['user_id']), ('run_saved', self.ids['author']))

    def test_a_record_without_attribution_saved_after_accounts_fails_closed(self):
        from backend.storage import Store
        store = Store(self.database)
        orphan = store.save('no audit entry', full_pressure(), self.clients['author'].post('/api/calculate', json=full_pressure()).json())
        info = self.clients['approver'].get(f"/api/reviews/assessment/{orphan['id']}").json()['independence']
        self.assertIsNone(info['author_user_id']); self.assertFalse(info['verifiable'])
        for state in ('reviewed', 'accepted'):
            refused = self.review('approver', orphan, state)
            self.assertEqual(refused.status_code, 403, refused.text); self.assertIn('no author attribution', refused.json()['detail'])
        self.assertEqual(self.review('author', orphan, 'submitted').status_code, 201)
        self.set_policy('none')   # the single-engineer rule does not require attribution
        self.assertEqual(self.review('approver', orphan, 'reviewed').status_code, 201)


class LegacyRecordTests(unittest.TestCase):
    def test_a_record_saved_before_the_first_account_stays_reviewable(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'legacy.sqlite'))
            saved = client.post('/api/assessments', json={**full_pressure(), 'name': 'before accounts'}).json()
            created = client.post('/api/users', json={'username': 'first.approver', 'display_name': 'F. Approver', 'role': 'approver', 'password': 'first-pass-2026!'})
            self.assertEqual(created.status_code, 201, created.text)
            self.assertEqual(client.post('/api/auth/login', json={'username': 'first.approver', 'password': 'first-pass-2026!'}).status_code, 200)
            reviewed = client.post(f"/api/reviews/assessment/{saved['id']}", json={'state': 'reviewed', 'reviewer_name': 'x'})
            self.assertEqual(reviewed.status_code, 201, reviewed.text)
            self.assertIn('saved without an account', reviewed.json()['independence']['statement'])
            client.close()


class OpenWorkspaceTests(unittest.TestCase):
    def test_a_typed_review_records_that_independence_is_not_verifiable(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'open.sqlite'))
            saved = client.post('/api/assessments', json={**full_pressure(), 'name': 'bare'}).json()
            info = client.get(f"/api/reviews/assessment/{saved['id']}").json()['independence']
            self.assertEqual((info['rule'], info['self'], info['verifiable'], info['author_user_id']), ('author_approver', False, False, None))
            returned = client.post(f"/api/reviews/assessment/{saved['id']}", json={'state': 'returned', 'reviewer_name': 'Typed', 'reviewer_role': 'reviewer',
                                                                                 'dispositions': [{'code': 'residual_zero', 'disposition': 'needs_change', 'note': 'x'}]})
            self.assertEqual(returned.status_code, 422)   # the bare run has residual_not_sourced, not residual_zero: unknown flag
            accepted = client.post(f"/api/reviews/assessment/{saved['id']}", json={'state': 'accepted', 'reviewer_name': 'Typed', 'reviewer_role': 'approver',
                'dispositions': [{'code': c, 'disposition': 'justified', 'note': 'stated'} for c in ('residual_not_sourced', 'load_evidence_missing', 'toughness_evidence_missing', 'inspection_evidence_missing')]
                                + [{'code': 'cutoff_entered', 'disposition': 'accepted_as_is'}]})
            self.assertEqual(accepted.status_code, 201, accepted.text)
            self.assertEqual(accepted.json()['independence']['statement'], 'Not verifiable: open workspace, the reviewer name was typed.')
            self.assertIn('Not verifiable: open workspace', client.get(f"/api/assessments/{saved['id']}/engineering-report").text)
            client.close()


if __name__ == '__main__':
    unittest.main()
