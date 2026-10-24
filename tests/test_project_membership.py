"""Project membership and visibility (0.99.31, firm-access design §3, EDR-H70).

A restricted project is visible to its members only: to any other account every route that names it, one of its drafts or one of its
records answers 404 as if it did not exist, and every list leaves it out. Members hold the needs of their project role (lead,
engineer, reviewer, reader). A firm-visible project, the default and the state of every project saved before schema 14, behaves as
before for every account; only its leads and the administrators manage it. Every route of backend/access.py PROJECT_CHECKS is
exercised against a restricted project here, and a route that takes a record or project identifier without an entry fails the
registry test.
"""
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from backend.access import PROJECT_CHECKS, RECORD_PARAMETERS
from backend.app import create_app
from backend.membership import FIRM_NEEDS, ROLE_NEEDS, can_see, needs_of, review_need
from backend.storage import SCHEMA_VERSION, Store
from test_access import PASSWORD, provision
from test_level3 import L3, tearing
from test_pressure_solution import full_pressure
from test_reviews import BASIS
from test_saved_studies import command as study_command
from test_tool_runs import ENDPOINTS, PAYLOADS, save_body
from workspace_db import INTEGRITY, raw, sqlite_only

SECRET = 'Restricted client project 5c1d'
ACCOUNTS = {
    'lead': ('l.lead', 'L. Lead', 'author'),
    'engineer': ('e.engineer', 'E. Engineer', 'author'),
    'checker': ('c.checker', 'C. Checker', 'reviewer'),
    'approver': ('a.approver', 'A. Approver', 'approver'),
    'reader': ('r.reader', 'R. Reader', 'author'),
    'outsider': ('o.outsider', 'O. Outsider', 'approver'),
}
ISSUE = {'conclusion': 'fit_with_conditions', 'conclusion_text': 'Fit to the next inspection.', 'firm_reference': 'REF-1'}


def calculation():
    body = full_pressure()
    body['fad'] = {**body['fad'], 'lr_max_basis': 'unknown'}
    body['stress_profiles'] = {'residual': {'mode': 'uniform', 'source': 'source report value'}, 'secondary': {'mode': 'none'}}
    return body


class RuleTests(unittest.TestCase):
    def test_needs_by_visibility_and_role(self):
        firm = {'visibility': 'firm', 'members': {'L': 'lead'}}
        restricted = {'visibility': 'restricted', 'members': {'L': 'lead', 'R': 'reader', 'C': 'reviewer', 'E': 'engineer'}}
        other, admin = {'id': 'X'}, {'id': 'A'}
        self.assertEqual(needs_of(other, firm), FIRM_NEEDS)
        self.assertNotIn('manage', needs_of(other, firm))
        self.assertIn('manage', needs_of({'id': 'L'}, firm))
        self.assertIn('manage', needs_of(admin, firm, administrator=True))
        self.assertFalse(can_see(other, restricted)); self.assertEqual(needs_of(other, restricted), frozenset())
        self.assertTrue(can_see(admin, restricted, administrator=True))
        self.assertEqual(needs_of(admin, restricted, administrator=True), frozenset({'manage'}))   # manage, but read only as a member
        for user, role in restricted['members'].items():
            self.assertEqual(needs_of({'id': user}, restricted), ROLE_NEEDS[role])
        self.assertFalse(can_see(None, restricted)); self.assertEqual(needs_of(None, firm), FIRM_NEEDS)
        self.assertEqual(needs_of(other, None), FIRM_NEEDS)   # a standalone record
        self.assertEqual((review_need('submitted'), review_need('reviewed'), review_need('accepted')), ('write', 'review', 'review'))

    def test_every_route_that_names_a_record_has_a_project_check(self):
        with tempfile.TemporaryDirectory() as d:
            app = create_app(Path(d)/'routes.sqlite', access='accounts')
        pairs = {(m, r.path) for r in app.routes if isinstance(r, APIRoute) for m in r.methods}
        unchecked = sorted(p for p in pairs if any(param in p[1] for param in RECORD_PARAMETERS) and p not in PROJECT_CHECKS)
        self.assertEqual(unchecked, [], 'add a project check (backend/access.py PROJECT_CHECKS) and the route to this test')
        self.assertEqual(sorted(set(PROJECT_CHECKS) - pairs), [], 'PROJECT_CHECKS names a route that does not exist')
        for method, path in (('GET', '/api/assessments'), ('GET', '/api/studies'), ('GET', '/api/tool-runs'), ('GET', '/api/drafts'),
                             ('GET', '/api/projects'), ('GET', '/api/audit'), ('POST', '/api/drafts'), ('POST', '/api/studies'),
                             ('POST', '/api/tool-runs'), ('POST', '/api/compare'), ('POST', '/api/assessments')):
            self.assertIn((method, path), PROJECT_CHECKS)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = Path(self.tmp.name)/'membership.sqlite'
        provision(self.database)
        self.app = create_app(self.database, access='accounts')
        self.admin = self.client('admin.one', PASSWORD)
        self.c, self.ids = {}, {}
        for key, (username, name, role) in ACCOUNTS.items():
            created = self.admin.post('/api/users', json={'username': username, 'display_name': name, 'role': role, 'password': f'{username}-pass-2026!'})
            self.assertEqual(created.status_code, 201, created.text)
            self.ids[key] = created.json()['id']
            self.c[key] = self.client(username, f'{username}-pass-2026!')

    def tearDown(self):
        for client in (self.admin, *self.c.values()):
            client.close()
        self.tmp.cleanup()

    def client(self, username, password):
        client = TestClient(self.app)
        self.assertEqual(client.post('/api/auth/login', json={'username': username, 'password': password}).status_code, 200)
        return client

    def ok(self, response, status=200):
        self.assertEqual(response.status_code, status, response.text[:300])
        return response.json() if 'json' in response.headers.get('content-type', '') else response

    def restricted_world(self):
        """A restricted project with a draft, an accepted and issued run, a tool run, a study and a comment; members of every role."""
        lead = self.c['lead']
        project = self.ok(lead.post('/api/projects', json={'name': SECRET}), 201)
        self.assertEqual((project['project_role'], project['visibility']), ('lead', 'firm'))
        for key, role in (('engineer', 'engineer'), ('checker', 'reviewer'), ('approver', 'reviewer'), ('reader', 'reader')):
            self.ok(lead.post(f"/api/projects/{project['id']}/members", json={'user_id': self.ids[key], 'project_role': role}))
        members = self.ok(lead.put(f"/api/projects/{project['id']}/visibility", json={'visibility': 'restricted', 'reason': 'client NDA'}))
        self.assertEqual(members['visibility'], 'restricted')
        engineer = self.c['engineer']
        draft = self.ok(engineer.post('/api/drafts', json={'project_id': project['id'], 'title': SECRET + ' draft', 'basis': BASIS, 'calculation': calculation()}), 201)
        run = self.ok(engineer.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']}), 201)
        second = self.ok(engineer.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']}), 201)
        result = self.ok(engineer.post(ENDPOINTS['plate'], json=PAYLOADS['plate']))
        tool = self.ok(engineer.post('/api/tool-runs', json=save_body('plate', result, project['id'])), 201)
        body, _ = study_command(project_id=project['id'])
        study = self.ok(engineer.post('/api/studies', json=body), 201)
        self.ok(self.c['checker'].post(f"/api/comments/assessment/{run['id']}", json={'body': SECRET + ' remark', 'author_name': 'x'}), 201)
        self.ok(self.c['approver'].post(f"/api/reviews/assessment/{run['id']}", json={'state': 'accepted', 'reviewer_name': 'x', 'notes': 'ok'}), 201)
        issuance = self.ok(self.c['approver'].post(f"/api/issuances/assessment/{run['id']}", json=ISSUE), 201)
        return {'project': project, 'draft': draft, 'run': run, 'second': second, 'tool': tool, 'study': study, 'issuance': issuance,
                'plate_result': result}

    def checked_requests(self, w):
        """One concrete request for every PROJECT_CHECKS route that names the restricted project or one of its records."""
        P, R, T, S, D, I = w['project']['id'], w['run']['id'], w['tool']['id'], w['study']['id'], w['draft']['id'], w['issuance']['id']
        study_body, _ = study_command(project_id=P)
        rows = {
            ('GET', '/api/assessments/{assessment_id}'): ('GET', f'/api/assessments/{R}', None),
            ('GET', '/api/assessments/{assessment_id}/engineering-report'): ('GET', f'/api/assessments/{R}/engineering-report', None),
            ('GET', '/api/assessments/{assessment_id}/engineering-report.pdf'): ('GET', f'/api/assessments/{R}/engineering-report.pdf', None),
            ('GET', '/api/assessments/{assessment_id}/report'): ('GET', f'/api/assessments/{R}/report', None),
            ('GET', '/api/assessments/{assessment_id}/report.pdf'): ('GET', f'/api/assessments/{R}/report.pdf', None),
            ('GET', '/api/assessments/{assessment_id}/review-flags'): ('GET', f'/api/assessments/{R}/review-flags', None),
            ('POST', '/api/compare'): ('POST', '/api/compare', {'assessment_ids': [R, w['second']['id']]}),
            ('GET', '/api/comments/{record_type}/{record_id}'): ('GET', f'/api/comments/assessment/{R}', None),
            ('POST', '/api/comments/{record_type}/{record_id}'): ('POST', f'/api/comments/assessment/{R}', {'body': 'x', 'author_name': 'x'}),
            ('GET', '/api/drafts'): ('GET', f'/api/drafts?project_id={P}', None),
            ('POST', '/api/drafts'): ('POST', '/api/drafts', {'project_id': P, 'title': 'x', 'basis': BASIS, 'calculation': calculation()}),
            ('GET', '/api/drafts/{draft_id}'): ('GET', f'/api/drafts/{D}', None),
            ('PUT', '/api/drafts/{draft_id}'): ('PUT', f'/api/drafts/{D}', {'expected_revision': 1, 'title': 'x', 'basis': BASIS, 'calculation': calculation()}),
            ('GET', '/api/drafts/{draft_id}/revisions'): ('GET', f'/api/drafts/{D}/revisions', None),
            ('GET', '/api/drafts/{draft_id}/revisions/{revision}'): ('GET', f'/api/drafts/{D}/revisions/1', None),
            ('POST', '/api/drafts/{draft_id}/runs'): ('POST', f'/api/drafts/{D}/runs', {'expected_revision': 1}),
            ('GET', '/api/issuances/{record_type}/{record_id}'): ('GET', f'/api/issuances/assessment/{R}', None),
            ('POST', '/api/issuances/{record_type}/{record_id}'): ('POST', f'/api/issuances/assessment/{R}', {**ISSUE, 'supersedes': I, 'supersede_reason': 'x'}),
            ('GET', '/api/issued/{issuance_id}/package.html'): ('GET', f'/api/issued/{I}/package.html', None),
            ('GET', '/api/issued/{issuance_id}/package.pdf'): ('GET', f'/api/issued/{I}/package.pdf', None),
            ('PATCH', '/api/projects/{project_id}'): ('PATCH', f'/api/projects/{P}', {'name': 'renamed'}),
            ('DELETE', '/api/projects/{project_id}'): ('DELETE', f'/api/projects/{P}', None),
            ('POST', '/api/projects/{project_id}/archive'): ('POST', f'/api/projects/{P}/archive', None),
            ('POST', '/api/projects/{project_id}/restore'): ('POST', f'/api/projects/{P}/restore', None),
            ('GET', '/api/projects/{project_id}/events'): ('GET', f'/api/projects/{P}/events', None),
            ('GET', '/api/projects/{project_id}/members'): ('GET', f'/api/projects/{P}/members', None),
            ('POST', '/api/projects/{project_id}/members'): ('POST', f'/api/projects/{P}/members', {'user_id': self.ids['outsider'], 'project_role': 'lead'}),
            ('DELETE', '/api/projects/{project_id}/members/{user_id}'): ('DELETE', f"/api/projects/{P}/members/{self.ids['reader']}", None),
            ('PUT', '/api/projects/{project_id}/visibility'): ('PUT', f'/api/projects/{P}/visibility', {'visibility': 'firm'}),
            ('GET', '/api/projects/{project_id}/report'): ('GET', f'/api/projects/{P}/report', None),
            ('GET', '/api/projects/{project_id}/report.pdf'): ('GET', f'/api/projects/{P}/report.pdf', None),
            ('GET', '/api/rerun/{record_type}/{record_id}'): ('GET', f'/api/rerun/assessment/{R}', None),
            ('GET', '/api/rerun/{record_type}/{record_id}/report'): ('GET', f'/api/rerun/assessment/{R}/report', None),
            ('GET', '/api/rerun/{record_type}/{record_id}/report.pdf'): ('GET', f'/api/rerun/assessment/{R}/report.pdf', None),
            ('GET', '/api/reviews/{record_type}/{record_id}'): ('GET', f'/api/reviews/assessment/{R}', None),
            ('POST', '/api/reviews/{record_type}/{record_id}'): ('POST', f'/api/reviews/assessment/{R}', {'state': 'reviewed', 'reviewer_name': 'x'}),
            ('GET', '/api/studies'): ('GET', f'/api/studies?project_id={P}', None),
            ('POST', '/api/studies'): ('POST', '/api/studies', study_body),
            ('GET', '/api/studies/{study_id}'): ('GET', f'/api/studies/{S}', None),
            ('GET', '/api/studies/{study_id}/report'): ('GET', f'/api/studies/{S}/report', None),
            ('GET', '/api/studies/{study_id}/report.pdf'): ('GET', f'/api/studies/{S}/report.pdf', None),
            ('GET', '/api/tool-runs'): ('GET', f'/api/tool-runs?project_id={P}', None),
            ('POST', '/api/tool-runs'): ('POST', '/api/tool-runs', save_body('plate', w['plate_result'], P)),
            ('GET', '/api/tool-runs/{run_id}'): ('GET', f'/api/tool-runs/{T}', None),
            ('GET', '/api/tool-runs/{run_id}/report'): ('GET', f'/api/tool-runs/{T}/report', None),
            ('GET', '/api/tool-runs/{run_id}/report.pdf'): ('GET', f'/api/tool-runs/{T}/report.pdf', None),
        }
        return rows

    # Routes checked by what they return rather than by refusal: the lists and the two standalone creations.
    LISTED = {('GET', '/api/assessments'), ('GET', '/api/audit'), ('GET', '/api/projects'), ('POST', '/api/projects'), ('POST', '/api/assessments')}

    def test_an_outsider_finds_nothing_on_every_checked_route(self):
        w = self.restricted_world()
        rows = self.checked_requests(w)
        self.assertEqual(sorted(set(PROJECT_CHECKS) - set(rows) - self.LISTED), [], 'every project check needs a request in this test')
        for client_key in ('outsider',):
            client = self.c[client_key]
            for key, (method, url, body) in rows.items():
                response = client.request(method, url, json=body)
                self.assertEqual(response.status_code, 404, f'{key} {url}: {response.status_code} {response.text[:200]}')
                self.assertNotIn(SECRET, response.text, key)
        # The lists leave the project and its records out.
        P = w['project']['id']
        record_ids = {w['run']['id'], w['second']['id'], w['tool']['id'], w['study']['id'], w['draft']['id'], P}
        outsider = self.c['outsider']
        for url in ('/api/projects', '/api/projects?include_archived=true', '/api/assessments', '/api/drafts', '/api/studies', '/api/tool-runs',
                    '/api/audit?limit=500', f"/api/audit?record_type=assessment&record_id={w['run']['id']}"):
            text = self.ok(outsider.get(url)).__repr__()
            self.assertNotIn(SECRET, text, url)
            for record_id in record_ids:
                self.assertNotIn(record_id, text, url)
        # A Level 3 record cannot name a study the account cannot read.
        refused = outsider.post('/api/assessments', json={**full_pressure(), 'name': 'x', 'ductile_tearing': tearing(), 'level3': {**L3, 'study_id': w['study']['id']}})
        self.assertEqual(refused.status_code, 422); self.assertIn('not a saved study', refused.json()['detail'])
        # Nothing was changed by the refused requests.
        self.assertEqual(self.ok(self.c['lead'].get(f'/api/projects/{P}/members'))['visibility'], 'restricted')
        self.assertEqual(self.ok(self.c['lead'].get(f'/api/projects/{P}/members'))['members'][0]['project_role'], 'lead')
        # Control: the same requests reach the routes for the project's lead (so the 404s above are the project check, not wrong URLs).
        # Reads first, then changes; refusals for other reasons (409 non-empty project, 403 issuance by a non-approver) are not 404.
        lead = self.c['lead']
        for key, (method, url, body) in sorted(rows.items(), key=lambda item: item[1][0] != 'GET'):
            response = lead.request(method, url, json=body)
            if key == ('GET', '/api/issued/{issuance_id}/package.pdf') and response.status_code == 404:
                self.assertIn('No PDF was produced', response.text)   # no browser in this environment at issuance
                continue
            self.assertNotEqual(response.status_code, 404, f'lead {key} {url}: {response.text[:200]}')

    def test_members_hold_the_needs_of_their_project_role(self):
        w = self.restricted_world()
        P, R = w['project']['id'], w['run']['id']
        reader, checker, engineer, lead = self.c['reader'], self.c['checker'], self.c['engineer'], self.c['lead']
        for client in (reader, checker, engineer, lead, self.c['approver']):
            self.ok(client.get(f'/api/assessments/{R}'))
            self.ok(client.get(f'/api/projects/{P}/report'))
            self.assertIn(SECRET, self.ok(client.get('/api/projects')).__repr__())
        draft_body = {'project_id': P, 'title': 'x', 'basis': BASIS, 'calculation': calculation()}
        # reader: read only
        self.assertEqual(reader.post(f'/api/comments/assessment/{R}', json={'body': 'x', 'author_name': 'x'}).status_code, 403)
        self.assertEqual(reader.post('/api/drafts', json=draft_body).status_code, 403)
        self.assertEqual(reader.post(f'/api/reviews/assessment/{R}', json={'state': 'submitted', 'reviewer_name': 'x'}).status_code, 403)
        # reviewer: comment and review, no drafts, no submission
        self.ok(checker.post(f'/api/reviews/assessment/{w["second"]["id"]}', json={'state': 'reviewed', 'reviewer_name': 'x'}), 201)
        self.assertEqual(checker.post('/api/drafts', json=draft_body).status_code, 403)
        # engineer: drafts, comments, submission; no review outcome
        self.ok(engineer.post('/api/drafts', json=draft_body), 201)
        self.ok(engineer.post(f'/api/reviews/assessment/{w["second"]["id"]}', json={'state': 'submitted', 'reviewer_name': 'x'}), 201)
        self.assertEqual(engineer.post(f'/api/reviews/assessment/{w["second"]["id"]}', json={'state': 'reviewed', 'reviewer_name': 'x'}).status_code, 403)
        # only the lead (or an administrator) edits and manages
        for client in (reader, checker, engineer):
            self.assertEqual(client.patch(f'/api/projects/{P}', json={'name': 'x'}).status_code, 403)
            self.assertEqual(client.put(f'/api/projects/{P}/visibility', json={'visibility': 'firm'}).status_code, 403)
            self.assertEqual(client.post(f'/api/projects/{P}/members', json={'user_id': self.ids['outsider'], 'project_role': 'reader'}).status_code, 403)
        self.ok(lead.patch(f'/api/projects/{P}', json={'name': SECRET + ' (renamed)'}))
        report = lead.get(f'/api/projects/{P}/report').text   # membership changes are listed in the project report
        for expected in ('Project Access', 'Restricted: members only', 'Membership Changes', 'Visibility set to restricted', 'client NDA', 'R. Reader'):
            self.assertIn(expected, report)
        mine = [p for p in self.ok(reader.get('/api/projects')) if p['id'] == P][0]
        self.assertEqual((mine['visibility'], mine['project_role'], mine['may']), ('restricted', 'reader', ['read']))

    def test_administrators_manage_but_read_only_as_members(self):
        w = self.restricted_world()
        P, R = w['project']['id'], w['run']['id']
        listed = [p for p in self.ok(self.admin.get('/api/projects')) if p['id'] == P]
        self.assertEqual(len(listed), 1); self.assertEqual(listed[0]['may'], ['manage'])
        self.assertEqual(self.admin.get(f'/api/assessments/{R}').status_code, 403)
        self.assertEqual(self.admin.get(f'/api/projects/{P}/report').status_code, 403)
        self.assertNotIn(R, self.ok(self.admin.get('/api/assessments')).__repr__())
        members = self.ok(self.admin.get(f'/api/projects/{P}/members'))
        self.assertEqual(len(members['members']), 5)
        # adding oneself is a recorded membership change, after which the records are readable
        self.ok(self.admin.post(f'/api/projects/{P}/members', json={'user_id': self.ok(self.admin.get('/api/auth/session'))['user']['id'],
                                                                     'project_role': 'reader', 'reason': 'support request 12'}))
        self.ok(self.admin.get(f'/api/assessments/{R}'))
        entries = self.ok(self.admin.get(f'/api/audit?record_type=project&record_id={P}'))['items']
        self.assertIn('project_member_set', [e['action'] for e in entries])
        self.assertIn('project_visibility_set', [e['action'] for e in entries])

    def test_a_restricted_project_keeps_a_lead_and_the_history_is_append_only(self):
        w = self.restricted_world()
        P, lead = w['project']['id'], self.c['lead']
        self.assertEqual(lead.delete(f"/api/projects/{P}/members/{self.ids['lead']}").status_code, 409)
        self.assertEqual(lead.post(f'/api/projects/{P}/members', json={'user_id': self.ids['lead'], 'project_role': 'engineer'}).status_code, 409)
        self.ok(lead.post(f'/api/projects/{P}/members', json={'user_id': self.ids['engineer'], 'project_role': 'lead'}))
        gone = self.ok(lead.delete(f"/api/projects/{P}/members/{self.ids['lead']}"))
        self.assertEqual(gone['visible'], False)
        self.assertEqual(lead.get(f'/api/projects/{P}/report').status_code, 404)
        history = self.ok(self.c['engineer'].get(f'/api/projects/{P}/members'))['history']
        kinds = [(h['kind'], h.get('project_role'), h.get('visibility')) for h in history]
        self.assertEqual(kinds[0], ('member', 'lead', None))
        self.assertIn(('visibility', None, 'restricted'), kinds)
        self.assertEqual(kinds[-1], ('member', None, None))
        self.assertTrue(any(h.get('reason') == 'client NDA' for h in history))
        events = [e['action'] for e in self.ok(self.c['engineer'].get(f'/api/projects/{P}/events'))]
        self.assertIn('visibility_changed', events); self.assertIn('member_removed', events)
        with raw(self.database) as db:   # the SQLite file, or its PostgreSQL schema under scripts/run_tests_postgres.py
            for table in ('project_members', 'project_visibility'):
                self.assertGreater(db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0], 0)
                with self.assertRaisesRegex(INTEGRITY, 'append-only'):
                    db.execute(f'UPDATE {table} SET project_id=project_id')
                with self.assertRaisesRegex(INTEGRITY, 'append-only'):
                    db.execute(f'DELETE FROM {table}')
        self.assertEqual(self.admin.post(f'/api/projects/{P}/members', json={'user_id': 'nobody', 'project_role': 'reader'}).status_code, 404)
        self.assertEqual(self.admin.delete(f"/api/projects/{P}/members/{self.ids['outsider']}").status_code, 404)

    def test_firm_visible_projects_behave_as_before(self):
        lead, outsider = self.c['lead'], self.c['outsider']
        project = self.ok(lead.post('/api/projects', json={'name': 'Firm project'}), 201)
        P = project['id']
        draft = self.ok(outsider.post('/api/drafts', json={'project_id': P, 'title': 'x', 'basis': BASIS, 'calculation': calculation()}), 201)
        run = self.ok(outsider.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': 1}), 201)
        self.ok(self.c['reader'].post(f"/api/comments/assessment/{run['id']}", json={'body': 'x', 'author_name': 'x'}), 201)
        self.ok(outsider.patch(f'/api/projects/{P}', json={'name': 'Firm project 2'}))
        self.ok(outsider.get(f'/api/projects/{P}/members'))
        self.assertEqual(outsider.put(f'/api/projects/{P}/visibility', json={'visibility': 'restricted'}).status_code, 403)
        self.ok(self.admin.post(f'/api/projects/{P}/members', json={'user_id': self.ids['outsider'], 'project_role': 'lead'}))
        self.ok(outsider.put(f'/api/projects/{P}/visibility', json={'visibility': 'restricted'}))
        self.assertEqual(self.c['reader'].get(f"/api/assessments/{run['id']}").status_code, 404)
        self.ok(outsider.put(f'/api/projects/{P}/visibility', json={'visibility': 'firm'}))
        self.ok(self.c['reader'].get(f"/api/assessments/{run['id']}"))
        # a project restricted before it has a lead is refused; a disabled account cannot join
        bare = self.ok(self.admin.post('/api/projects', json={'name': 'No lead'}), 201)
        self.ok(self.admin.delete(f"/api/projects/{bare['id']}/members/{bare_lead(self)}"))
        self.assertEqual(self.admin.put(f"/api/projects/{bare['id']}/visibility", json={'visibility': 'restricted'}).status_code, 409)
        self.ok(self.admin.post(f"/api/users/{self.ids['reader']}/disable"))
        self.assertEqual(self.admin.post(f"/api/projects/{bare['id']}/members", json={'user_id': self.ids['reader'], 'project_role': 'lead'}).status_code, 422)
        # standalone records stay visible to every account
        standalone = self.ok(outsider.post('/api/assessments', json={**full_pressure(), 'name': 'standalone'}), 201)
        self.ok(lead.get(f"/api/assessments/{standalone['id']}"))


def bare_lead(test):
    return test.ok(test.admin.get('/api/auth/session'))['user']['id']


class StorageTests(unittest.TestCase):
    @sqlite_only
    def test_schema_14_upgrade_keeps_every_project_visible_to_the_firm(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'old.sqlite'
            store = Store(path)
            project = store.create_project({'name': 'Old', 'description': ''})
            with sqlite3.connect(path) as db:   # make it a schema-13 workspace: no membership tables
                db.execute('DROP TABLE project_members'); db.execute('DROP TABLE project_visibility'); db.execute('PRAGMA user_version = 13')
            store = Store(path)
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], SCHEMA_VERSION)
            self.assertEqual(store.project_access(project['id']), {'visibility': 'firm', 'members': {}})
            self.assertEqual(store.hidden_project_ids('anyone'), set())
            self.assertEqual(store.record_project('project', project['id']), (True, project['id']))
            self.assertEqual(store.record_project('assessment', 'nope'), (False, None))

    def test_local_mode_anonymous_reads_never_see_a_restricted_project(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'local.sqlite'
            app = create_app(path, access='local')
            with TestClient(app) as open_client:
                self.assertEqual(open_client.post('/api/users', json={'username': 'first', 'display_name': 'First', 'role': 'approver',
                                                                       'password': 'first-pass-2026!'}).status_code, 201)
                self.assertEqual(open_client.post('/api/auth/login', json={'username': 'first', 'password': 'first-pass-2026!'}).status_code, 200)
                project = open_client.post('/api/projects', json={'name': SECRET}).json()
                self.assertEqual(open_client.put(f"/api/projects/{project['id']}/visibility", json={'visibility': 'restricted'}).status_code, 200)
                draft = open_client.post('/api/drafts', json={'project_id': project['id'], 'title': 'x', 'basis': BASIS, 'calculation': calculation()}).json()
            with TestClient(app) as anonymous:
                self.assertEqual(anonymous.get(f"/api/drafts/{draft['id']}").status_code, 404)
                self.assertEqual(anonymous.get(f"/api/projects/{project['id']}/report").status_code, 404)
                self.assertNotIn(SECRET, anonymous.get('/api/projects').text)
                self.assertNotIn(draft['id'], anonymous.get('/api/drafts').text)


if __name__ == '__main__':
    unittest.main()
