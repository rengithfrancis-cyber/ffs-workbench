"""Codex review fixes R-09, R-11–R-18 (0.99.2): the saved-assessment envelope at 1 < Ri/t < 2 (R-09, EDR-C130); no unit-blind SI yield default
(R-11); issuance renders and binds one snapshot and refuses a changed record at commit (R-12); only the current package can be superseded and
sequences are unique (R-13); archived provenance is bound, not today's installation (R-14); a package is byte-stable without a PDF renderer
(R-15) and across the clock for tool runs and studies (R-16); the saved-run report does not claim identity with a different format (R-17);
an unattributed post-account record cannot be issued (R-18). R-10's anchors are in tests/test_annex9f3_coverage.py."""
import hashlib
import json
import tempfile
import unittest
import uuid
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.models import ToughnessEstimationRequest
from backend.pdf import PdfUnavailable
from backend.policy import DEFAULT_POLICY
from backend.storage import IssuanceConflict, Store
from test_access import PASSWORD, provision
from test_pressure_solution import full_pressure
from test_reviews import BASIS

PDF = b'%PDF-1.4 stub for the review fixes\n'
ISSUE = {'conclusion': 'fit_with_conditions', 'conclusion_text': 'restated', 'firm_reference': 'R-fix'}
ACCOUNTS = {'author': {'username': 'a.author', 'display_name': 'A. Author', 'role': 'approver', 'password': 'author-pass-2026!'},
            'approver': {'username': 'b.approver', 'display_name': 'B. Approver', 'role': 'approver', 'password': 'approver-pass-2026!'}}


class EnvelopeTests(unittest.TestCase):
    def test_saved_assessment_at_ri_t_1_5_crosses_the_cutoff_with_the_full_endpoint(self):
        """Codex R-09 probe: with the EDR-C117 endpoint this run was within_envelope (Lr 0.936); the full 9C.67 endpoint at Ri/t = 2 gives Lr 1.119."""
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'r09.sqlite')) as client:
            body = {'name': 'R-09 record', 'example_id': 'sample-9-5',
                    'inputs': {'unit_system': 'US', 'inside_radius': 1.5, 'thickness': 1, 'depth': 0.4, 'half_length': 1, 'pressure': 10000, 'primary_stress': [0, 0, 0, 0, 0],
                               'residual_stress': 0, 'yield_strength': 15000, 'toughness': 80000, 'temperature': 68},
                    'circumferential': {'shape': '360', 'surface': 'inside', 'loading': 'pressure'},
                    'fad': {'base_constraint': 'plane_strain', 'edge_constraint': 'plane_stress', 'interaction_mode': 'table_9_3'}}
            saved = client.post('/api/assessments', json=body)
            self.assertEqual(saved.status_code, 201, saved.text); rec = saved.json()['result']
            text = json.dumps(rec)
            self.assertIn('16787.14', text); self.assertNotIn('14044.52', text)                     # the full-endpoint reference stress, not the EDR-C117 one
            self.assertAlmostEqual(rec['lr'], 1.119142883, places=6)
            self.assertEqual(rec['fad_status'] if 'fad_status' in rec else rec['fad']['status'], 'outside_envelope')


class YieldDefaultTests(unittest.TestCase):
    def test_si_shift_without_a_yield_strength_is_refused_not_defaulted(self):
        mc = {'t0_method': 'supplied', 'reference_temperature': -20, 'reference_source': 'x', 'applicability_note': 'y',
              't0_adjustments': {'loading_rate': 'dynamic', 'k_rate_dynamic': 1000, 'basis': 'event'}}
        with self.assertRaisesRegex(ValidationError, 'yield strength'):
            ToughnessEstimationRequest(unit_system='SI', temperature=20, master_curve=mc)
        with self.assertRaisesRegex(ValidationError, 'yield strength'):
            ToughnessEstimationRequest(unit_system='US', temperature=68, master_curve={**mc, 't0_adjustments': {'loading_rate': 'arrest', 'basis': 'event'}})
        ok = ToughnessEstimationRequest(unit_system='SI', temperature=20, master_curve=mc, yield_strength=248.211262)
        self.assertEqual(ok.yield_strength, 248.211262)
        self.assertIsNone(ToughnessEstimationRequest(unit_system='SI', temperature=20, upper_shelf={'option': 'B'}).yield_strength)   # no shift: no yield needed
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'r11.sqlite')) as client:
            r = client.post('/api/toughness-estimation', json={'unit_system': 'SI', 'temperature': 20, 'master_curve': mc})
            self.assertEqual(r.status_code, 422); self.assertIn('yield strength', r.json()['detail'] if isinstance(r.json()['detail'], str) else json.dumps(r.json()))
            r = client.post('/api/toughness-estimation', json={'unit_system': 'SI', 'temperature': 20, 'master_curve': mc, 'yield_strength': 248.211262})
            self.assertEqual(r.status_code, 200, r.text); self.assertAlmostEqual(r.json()['master_curve']['kjc'], 127.635553, places=3)


class IssuanceFixTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = Path(self.tmp.name)/'fixes.sqlite'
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

    def issue(self, run, **extra):
        with patch('backend.app.html_to_pdf', return_value=PDF):
            return self.clients['approver'].post(f"/api/issuances/assessment/{run['id']}", json={**ISSUE, **extra})

    def test_r12_a_review_appended_during_rendering_refuses_the_commit(self):
        run = self.accepted_run()
        store = Store(self.database)

        def pdf_then_return(html):
            store.add_review('assessment', run['id'], {'state': 'returned', 'reviewer_name': 'C', 'reviewer_role': 'reviewer', 'notes': 'late problem', 'dispositions': []})
            return PDF
        with patch('backend.app.html_to_pdf', side_effect=pdf_then_return):
            refused = self.clients['approver'].post(f"/api/issuances/assessment/{run['id']}", json=ISSUE)
        self.assertEqual(refused.status_code, 409, refused.text); self.assertIn('review changed', refused.json()['detail'])
        self.assertEqual(self.admin.get(f"/api/issuances/assessment/{run['id']}").json()['issuances'], [])
        # the same for a comment and a policy revision appended during rendering
        run2 = self.accepted_run()

        def pdf_then_comment(html):
            store.add_comment('assessment', run2['id'], {'body': 'late', 'author_name': 'C', 'author_role': 'reviewer', 'anchor_step': None, 'anchor_label': '', 'parent_id': None, 'resolves': None})
            return PDF
        with patch('backend.app.html_to_pdf', side_effect=pdf_then_comment):
            self.assertEqual(self.clients['approver'].post(f"/api/issuances/assessment/{run2['id']}", json=ISSUE).status_code, 409)

        def pdf_then_policy(html):
            store.set_policy({**DEFAULT_POLICY, 'name': 'late policy'}, created_by='admin'); return PDF
        with patch('backend.app.html_to_pdf', side_effect=pdf_then_policy):
            self.assertEqual(self.clients['approver'].post(f"/api/issuances/assessment/{run2['id']}", json=ISSUE).status_code, 409)
        self.assertEqual(self.issue(run2).status_code, 201)                                       # and succeeds once nothing moves

    def test_r13_only_the_current_package_can_be_superseded_and_sequences_are_unique(self):
        run = self.accepted_run()
        a = self.issue(run).json()
        b = self.issue(run, supersedes=a['id'], supersede_reason='second').json()
        stale = self.issue(run, supersedes=a['id'], supersede_reason='branch')
        self.assertEqual(stale.status_code, 409); self.assertIn('not the current package', stale.json()['detail'])
        rows = self.admin.get(f"/api/issuances/assessment/{run['id']}").json()['issuances']
        self.assertEqual([r['sequence'] for r in rows], [1, 2]); self.assertEqual(rows[0]['superseded_by'], b['id']); self.assertTrue(rows[1]['current'])
        # a concurrent first issuance committed while this one rendered: the commit conflicts, nothing is duplicated
        run2 = self.accepted_run()
        store = Store(self.database)

        def pdf_then_first_issuance(html):
            payload = json.loads(json.dumps({**a, 'id': str(uuid.uuid4()), 'record_id': run2['id']}))
            for k in ('sequence', 'html_sha256', 'pdf_sha256', 'html_size', 'pdf_size', 'superseded_by', 'current'):
                payload.pop(k, None)
            store.add_issuance('assessment', run2['id'], payload, {'html': b'<html>other</html>'})
            return PDF
        with patch('backend.app.html_to_pdf', side_effect=pdf_then_first_issuance):
            late = self.clients['approver'].post(f"/api/issuances/assessment/{run2['id']}", json=ISSUE)
        self.assertEqual(late.status_code, 409, late.text)
        self.assertEqual([r['sequence'] for r in store.issuances('assessment', run2['id'])], [1])
        with self.assertRaises(Exception):                                                      # the unique index itself
            with store.connect() as db:
                db.execute("INSERT INTO issuances (id, record_type, record_id, sequence, created_at, payload) VALUES ('dup', 'assessment', ?, 1, 'x', '{}')", (run2['id'],))
        with self.assertRaises(IssuanceConflict):
            store.add_issuance('assessment', run2['id'], {'x': 1}, {'html': b'x'}, expect={'review_sequence': 99, 'comments_count': 0, 'policy_sequence': None, 'supersedes': None})

    def test_r14_archived_provenance_is_bound_not_todays_installation(self):
        store = Store(self.database)
        rec = self.clients['author'].post('/api/assessments', json={**full_pressure(), 'name': 'current'}).json()
        old = dict(rec['result']); old['engine_version'] = '0.43.0'
        author = self.clients['author'].get('/api/auth/session').json()['user']
        saved = store.save('historical', rec['request'], old, audit={'actor': {'id': author['id'], 'display_name': author['display_name'], 'role': author['role']}, 'action': 'run_saved', 'detail': {}})
        store.add_review('assessment', saved['id'], {'state': 'accepted', 'reviewer_name': 'x', 'reviewer_role': 'approver', 'notes': '', 'dispositions': []})
        with patch('backend.app.html_to_pdf', return_value=PDF):
            res = self.clients['approver'].post(f"/api/issuances/assessment/{saved['id']}", json=ISSUE)
        self.assertEqual(res.status_code, 201, res.text); iss = res.json()
        self.assertEqual(iss['engine_version'], '0.43.0'); self.assertEqual(iss['archived']['engine_version'], '0.43.0')
        self.assertEqual(iss['renderer']['engine_version_installed'], self.admin.get('/api/development').json()['versions']['engine'])
        html = self.admin.get(f"/api/issued/{iss['id']}/package.html").text
        self.assertIn('engine 0.43.0', html); self.assertIn('the installation that rendered this package', html)

    def test_r15_r16_packages_are_byte_stable_without_a_pdf_renderer_and_across_the_clock(self):
        run = self.accepted_run()
        with patch('backend.app.html_to_pdf', side_effect=PdfUnavailable('Review forced unavailable')):
            res = self.clients['approver'].post(f"/api/issuances/assessment/{run['id']}", json=ISSUE)
        self.assertEqual(res.status_code, 201, res.text); iss = res.json()
        self.assertIsNone(iss['pdf_sha256']); self.assertIn('forced unavailable', iss['pdf_note'])
        listing = self.admin.get(f"/api/issuances/assessment/{run['id']}").json()
        self.assertTrue(listing['rendition']['identical'], listing['rendition'])
        # a tool run issued at one minute re-renders identically at another
        project = self.clients['author'].post('/api/projects', json={'name': 'T'}).json()
        body = {'unit_system': 'US', 'transition': {'points': [[-40, 5], [-20, 8], [0, 14], [20, 26], [40, 40], [60, 50], [80, 56], [100, 58]]}}
        preview = self.clients['author'].post('/api/charpy-toughness', json=body).json()
        saved = self.clients['author'].post('/api/tool-runs', json={'tool': 'charpy', 'request': body, 'title': 'ch', 'project_id': project['id'], 'expected_fingerprint': preview['fingerprint'], 'idempotency_key': str(uuid.uuid4())})
        run_id = saved.json()['id']
        self.assertEqual(self.clients['approver'].post(f"/api/reviews/tool_run/{run_id}", json={'state': 'accepted', 'reviewer_name': 'x'}).status_code, 201)

        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime(2026, 10, 20, 12, 0, tzinfo=timezone.utc)
        with patch('backend.report_qualification.datetime', Clock), patch('backend.app.html_to_pdf', return_value=PDF):
            tool = self.clients['approver'].post(f"/api/issuances/tool_run/{run_id}", json={**ISSUE, 'conclusion': 'other'})
        self.assertEqual(tool.status_code, 201, tool.text)

        class Later(datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime(2026, 10, 21, 9, 7, tzinfo=timezone.utc)
        with patch('backend.report_qualification.datetime', Later):
            self.assertTrue(self.admin.get(f"/api/issuances/tool_run/{run_id}").json()['rendition']['identical'])
            self.assertIn('RENDITION, bytes identical', self.admin.get(f"/api/tool-runs/{run_id}/report").text)

    def test_r17_the_saved_run_report_does_not_claim_identity_with_the_engineering_package(self):
        run = self.accepted_run(); iss = self.issue(run).json()
        html = self.admin.get(f"/api/assessments/{run['id']}/report").text
        self.assertNotIn('RENDITION, bytes identical to the issued package', html)
        self.assertIn('RENDITION in the saved-run format', html); self.assertIn('not the issued package', html); self.assertIn(iss['id'][:8].upper(), html)
        self.assertIn('RENDITION, bytes identical to the issued package', self.admin.get(f"/api/assessments/{run['id']}/engineering-report").text)

    def test_r18_an_unattributed_post_account_record_cannot_be_issued(self):
        store = Store(self.database)
        rec = self.clients['author'].post('/api/assessments', json={**full_pressure(), 'name': 'attributed'}).json()
        orphan = store.save('orphan', rec['request'], rec['result'])                         # saved after the first account, without an author (the R-06 state)
        store.add_review('assessment', orphan['id'], {'state': 'accepted', 'reviewer_name': 'x', 'reviewer_role': 'approver', 'notes': '', 'dispositions': []})
        self.assertEqual(self.clients['approver'].post(f"/api/reviews/assessment/{orphan['id']}", json={'state': 'accepted', 'reviewer_name': 'x'}).status_code, 403)
        refused = self.issue(orphan)
        self.assertEqual(refused.status_code, 403, refused.text); self.assertIn('no author attribution', refused.json()['detail'])
        self.assertEqual(self.admin.get(f"/api/issuances/assessment/{orphan['id']}").json()['issuances'], [])


if __name__ == '__main__':
    unittest.main()
