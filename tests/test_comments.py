"""Comments on saved records (0.83.0): append-only, threaded, anchored to a STEP or section, printed as a report appendix."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.comments import anchor_text, appendix_html, summary, threads
from backend.storage import SCHEMA_VERSION
from workspace_db import INTEGRITY, raw, schema_version
from test_pressure_solution import full_pressure
from test_tool_runs import ENDPOINTS, PAYLOADS, save_body


def comment(cid, body, **kw):
    return {'id': cid, 'body': body, 'author_name': 'H. B.', 'author_role': 'reviewer', 'created_at': '2026-10-17T12:00:00+00:00',
            'anchor_step': None, 'anchor_label': None, 'parent_id': None, 'resolves': None, **kw}


class ThreadTests(unittest.TestCase):
    def test_threads_replies_resolution_and_anchors(self):
        rows = [comment('a', 'residual must follow 9D', anchor_step=2), comment('b', 'agreed', parent_id='a'),
                comment('c', 'fixed in rev 2', resolves='a'), comment('d', 'label only', anchor_label='Results Summary')]
        roots = threads(rows)
        self.assertEqual([r['id'] for r in roots], ['a', 'd'])
        self.assertEqual([x['id'] for x in roots[0]['replies']], ['b']); self.assertEqual(roots[0]['resolved_by']['id'], 'c')
        self.assertEqual(summary(rows), {'count': 4, 'threads': 2, 'open': 1})
        self.assertEqual(anchor_text(rows[0]), 'STEP 2'); self.assertEqual(anchor_text(rows[3]), 'Results Summary'); self.assertEqual(anchor_text(rows[1]), 'General')
        html = appendix_html(rows)
        self.assertIn('Review Comments', html); self.assertIn('STEP 2', html); self.assertIn('Resolved by H. B.', html); self.assertIn('2 threads, 1 open', html)
        self.assertEqual(appendix_html([]), '')
        self.assertIn('&lt;b&gt;', appendix_html([comment('x', '<b>unsafe</b>')]))


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/'comments.sqlite'
        self.client = TestClient(create_app(self.path))

    def tearDown(self):
        self.client.close(); self.tmp.cleanup()

    def test_comment_thread_on_a_saved_run_prints_in_the_reports_and_leaves_the_record_unchanged(self):
        saved = self.client.post('/api/assessments', json={**full_pressure(), 'name': 'bare'}).json()
        before = self.client.get(f"/api/assessments/{saved['id']}").json()
        self.assertEqual(self.client.get(f"/api/comments/assessment/{saved['id']}").json()['summary'], {'count': 0, 'threads': 0, 'open': 0})
        self.assertNotIn('Review Comments', self.client.get(f"/api/assessments/{saved['id']}/engineering-report").text)
        root = self.client.post(f"/api/comments/assessment/{saved['id']}", json={'body': 'Residual stress must follow Annex 9D', 'author_name': 'H. B.', 'anchor_step': 2})
        self.assertEqual(root.status_code, 201, root.text); root = root.json()
        self.assertEqual((root['sequence'], root['anchor_step'], root['comment_version']), (1, 2, '1.0.0'))
        reply = self.client.post(f"/api/comments/assessment/{saved['id']}", json={'body': 'Agreed, 9D.11 applies', 'author_name': 'A. N.', 'author_role': 'author', 'parent_id': root['id']})
        self.assertEqual(reply.status_code, 201, reply.text)
        listing = self.client.get(f"/api/comments/assessment/{saved['id']}").json()
        self.assertEqual(listing['summary'], {'count': 2, 'threads': 1, 'open': 1}); self.assertEqual(len(listing['threads'][0]['replies']), 1)
        for url in (f"/api/assessments/{saved['id']}/engineering-report", f"/api/assessments/{saved['id']}/report"):
            html = self.client.get(url).text
            self.assertIn('Review Comments', html); self.assertIn('STEP 2', html); self.assertIn('Agreed, 9D.11 applies', html); self.assertIn('Open', html)
        resolve = self.client.post(f"/api/comments/assessment/{saved['id']}", json={'body': 'Re-run with 9D.11.1', 'author_name': 'H. B.', 'resolves': root['id']})
        self.assertEqual(resolve.status_code, 201, resolve.text)
        listing = self.client.get(f"/api/comments/assessment/{saved['id']}").json()
        self.assertEqual(listing['summary']['open'], 0); self.assertEqual(listing['threads'][0]['resolved_by']['body'], 'Re-run with 9D.11.1')
        self.assertIn('Resolved by H. B.', self.client.get(f"/api/assessments/{saved['id']}/engineering-report").text)
        self.assertEqual(self.client.get(f"/api/assessments/{saved['id']}").json(), before)   # the record itself never changes
        # refusals: unknown parent, parent on another record, both parent and resolves, bad anchor, unknown record
        other = self.client.post('/api/assessments', json={**full_pressure(), 'name': 'other'}).json()
        self.assertEqual(self.client.post(f"/api/comments/assessment/{other['id']}", json={'body': 'x', 'author_name': 'n', 'parent_id': root['id']}).status_code, 422)
        self.assertEqual(self.client.post(f"/api/comments/assessment/{saved['id']}", json={'body': 'x', 'author_name': 'n', 'parent_id': root['id'], 'resolves': root['id']}).status_code, 422)
        self.assertEqual(self.client.post(f"/api/comments/assessment/{saved['id']}", json={'body': 'x', 'author_name': 'n', 'anchor_step': 13}).status_code, 422)
        self.assertEqual(self.client.post(f"/api/comments/assessment/{saved['id']}", json={'body': '', 'author_name': 'n'}).status_code, 422)
        self.assertEqual(self.client.post('/api/comments/assessment/nope', json={'body': 'x', 'author_name': 'n'}).status_code, 404)
        self.assertEqual(self.client.get('/api/comments/nothing/x').status_code, 404)

    def test_tool_runs_studies_and_project_report_carry_comments_and_rows_are_append_only(self):
        project = self.client.post('/api/projects', json={'name': 'P'}).json()
        res = self.client.post(ENDPOINTS['plate'], json=PAYLOADS['plate']).json()
        rec = self.client.post('/api/tool-runs', json=save_body('plate', res, project['id'])).json()
        self.assertEqual(self.client.post(f"/api/comments/tool_run/{rec['id']}", json={'body': 'Check the plate width basis', 'author_name': 'R', 'anchor_label': 'Request'}).status_code, 201)
        html = self.client.get(f"/api/tool-runs/{rec['id']}/report").text
        self.assertIn('Review Comments', html); self.assertIn('Check the plate width basis', html); self.assertIn('Request', html)
        from test_saved_studies import command
        body, _ = command(project_id=project['id'])
        study = self.client.post('/api/studies', json=body).json()
        self.assertEqual(self.client.post(f"/api/comments/study/{study['id']}", json={'body': 'Add a finer temperature step', 'author_name': 'R'}).status_code, 201)
        self.assertIn('Add a finer temperature step', self.client.get(f"/api/studies/{study['id']}/report").text)
        # a draft run in the project: its comment appears in the project report under the flaw
        body = full_pressure(); body['fad'] = {**body['fad'], 'lr_max_basis': 'unknown'}
        body['stress_profiles'] = {'residual': {'mode': 'uniform', 'source': 'source report value'}, 'secondary': {'mode': 'none'}}
        draft = self.client.post('/api/drafts', json={'project_id': project['id'], 'title': 'clean', 'basis': {'equipment_tag': 'T', 'component': 'C', 'material': 'M', 'author': 'A', 'purpose': 'p', 'load_source': 'l', 'material_source': 'm', 'inspection_source': 'i'}, 'calculation': body}).json()
        run = self.client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']}).json()
        self.client.post(f"/api/comments/assessment/{run['id']}", json={'body': 'Project-level remark on STEP 12', 'author_name': 'R', 'anchor_step': 12})
        project_html = self.client.get(f"/api/projects/{project['id']}/report").text
        self.assertIn('Project-level remark on STEP 12', project_html); self.assertIn('STEP 12', project_html)
        with raw(self.path) as db:
            self.assertEqual(schema_version(db), SCHEMA_VERSION); self.assertGreaterEqual(SCHEMA_VERSION, 7)
            with self.assertRaisesRegex(INTEGRITY, 'append-only'):
                db.execute("UPDATE comments SET payload='{}'")
            with self.assertRaisesRegex(INTEGRITY, 'append-only'):
                db.execute('DELETE FROM comments')


if __name__ == '__main__':
    unittest.main()
