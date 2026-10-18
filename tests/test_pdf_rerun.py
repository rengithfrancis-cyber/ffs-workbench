"""Server-side PDF and record re-run (0.91.0): PDFs from headless Chromium for every report; re-run on the current engine with a
difference table; the stored record is never changed."""
import io
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.pdf import PdfUnavailable, find_browser, html_to_pdf
from backend.rerun import compare, same
from test_pressure_solution import full_pressure
from test_tool_runs import ENDPOINTS, PAYLOADS, save_body

BROWSER = find_browser()


class CompareTests(unittest.TestCase):
    def test_leaf_comparison(self):
        a = {'lr': 0.5, 'kr': 0.80, 'points': [{'kr': 1.0}], 'input_hash': 'x', 'note': 's', 'gone': 1}
        b = {'lr': 0.5 + 1e-12, 'kr': 0.81, 'points': [{'kr': 1.0}, {'kr': 2.0}], 'input_hash': 'y', 'note': 's', 'flag': True}
        d = compare(a, b)
        self.assertEqual([r['path'] for r in d['changed']], ['kr']); self.assertAlmostEqual(d['changed'][0]['relative'], 0.0125)
        self.assertEqual([r['path'] for r in d['added']], ['flag', 'points/1/kr']); self.assertEqual([r['path'] for r in d['removed']], ['gone'])
        self.assertEqual([r['path'] for r in d['identity']], ['input_hash']); self.assertFalse(d['identical'])
        self.assertTrue(compare(a, dict(a))['identical'])
        self.assertTrue(same(True, True)); self.assertFalse(same(True, 1)); self.assertTrue(same(float('nan'), float('nan')))


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/'pdf.sqlite'
        self.client = TestClient(create_app(self.path))

    def tearDown(self):
        self.client.close(); self.tmp.cleanup()

    def test_rerun_identical_changed_and_refused_without_overwriting(self):
        rec = self.client.post('/api/assessments', json={**full_pressure(), 'name': 'r'}).json()
        r = self.client.get(f"/api/rerun/assessment/{rec['id']}").json()
        self.assertTrue(r['rerunnable']); self.assertTrue(r['difference']['identical']); self.assertFalse(r['overwritten'])
        self.assertTrue(all(x['same'] for x in r['summary']))
        # a record whose stored result differs from today's engine (as an older engine would have produced)
        from backend.storage import Store
        store = Store(self.path)
        old = dict(rec['result']); old['lr'] = rec['result']['lr']*1.02; old['engine_version'] = '0.1.0'
        saved = store.save('older', rec['request'], old)
        d = self.client.get(f"/api/rerun/assessment/{saved['id']}").json()
        self.assertFalse(d['difference']['identical']); self.assertEqual([c['path'] for c in d['difference']['changed']], ['lr'])
        self.assertAlmostEqual(d['difference']['changed'][0]['relative'], 1/1.02 - 1, places=9)
        self.assertEqual(d['difference']['counts']['identity'], 1)                       # engine_version
        self.assertEqual(self.client.get(f"/api/assessments/{saved['id']}").json()['result']['lr'], old['lr'])   # never overwritten
        html = self.client.get(f"/api/rerun/assessment/{saved['id']}/report").text
        self.assertIn('1 result values changed', html); self.assertIn('The stored record is unchanged', html)
        bad = store.save('unrunnable', {**rec['request'], 'inputs': {**rec['request']['inputs'], 'depth': 5}}, rec['result'])
        refused = self.client.get(f"/api/rerun/assessment/{bad['id']}").json()
        self.assertFalse(refused['rerunnable']); self.assertIn('not accepted by the current engine', refused['refusal'])
        self.assertEqual(self.client.get('/api/rerun/assessment/nope').status_code, 404)
        self.assertEqual(self.client.get('/api/rerun/other/x').status_code, 404)
        # tool runs and studies
        project = self.client.post('/api/projects', json={'name': 'P'}).json()
        res = self.client.post(ENDPOINTS['plate'], json=PAYLOADS['plate']).json()
        tool = self.client.post('/api/tool-runs', json=save_body('plate', res, project['id'])).json()
        self.assertTrue(self.client.get(f"/api/rerun/tool_run/{tool['id']}").json()['difference']['identical'])
        from test_saved_studies import command
        body, _ = command(project_id=project['id'])
        study = self.client.post('/api/studies', json=body).json()
        sr = self.client.get(f"/api/rerun/study/{study['id']}").json()
        self.assertTrue(sr['rerunnable']); self.assertEqual(sr['difference']['counts']['changed'], 0, sr['difference']['changed'][:3])

    def test_pdf_unavailable_is_a_clear_503(self):
        rec = self.client.post('/api/assessments', json={**full_pressure(), 'name': 'r'}).json()
        with mock.patch.dict(os.environ, {'FFS_PDF_BROWSER': '/nonexistent/browser'}):
            r = self.client.get(f"/api/assessments/{rec['id']}/engineering-report.pdf")
            self.assertEqual(r.status_code, 503); self.assertIn('Print / Save as PDF remains available', r.json()['detail'])
            self.assertFalse(self.client.get('/api/pdf/status').json()['available'])
            with self.assertRaises(PdfUnavailable):
                html_to_pdf('<p>x</p>')

    @unittest.skipUnless(BROWSER, 'no Chromium-based browser on this machine')
    def test_every_report_has_a_pdf_matching_the_print_pagination(self):
        from PyPDF2 import PdfReader
        project = self.client.post('/api/projects', json={'name': 'P'}).json()
        body = full_pressure(); body['fad'] = {**body['fad'], 'lr_max_basis': 'unknown'}
        body['stress_profiles'] = {'residual': {'mode': 'uniform', 'source': 'source'}, 'secondary': {'mode': 'none'}}
        draft = self.client.post('/api/drafts', json={'project_id': project['id'], 'title': 'd', 'basis': {}, 'calculation': body}).json()
        run = self.client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']}).json()
        html = self.client.get(f"/api/assessments/{run['id']}/engineering-report").text
        pdf = self.client.get(f"/api/assessments/{run['id']}/engineering-report.pdf")
        self.assertEqual(pdf.status_code, 200); self.assertEqual(pdf.headers['content-type'], 'application/pdf')
        reader = PdfReader(io.BytesIO(pdf.content))
        self.assertEqual(len(reader.pages), len(re.findall(r'class="sheet"', html)))      # one sheet per page, as printed
        self.assertEqual((float(reader.pages[0].mediabox.width), float(reader.pages[0].mediabox.height)), (612.0, 792.0))   # Letter
        self.assertIn('engineering report.pdf', pdf.headers['content-disposition'])
        res = self.client.post(ENDPOINTS['plate'], json=PAYLOADS['plate']).json()
        tool = self.client.post('/api/tool-runs', json=save_body('plate', res, project['id'])).json()
        for url in (f"/api/assessments/{run['id']}/report.pdf", f"/api/tool-runs/{tool['id']}/report.pdf", f"/api/projects/{project['id']}/report.pdf",
                    f"/api/rerun/assessment/{run['id']}/report.pdf"):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, url); self.assertTrue(r.content.startswith(b'%PDF'), url)
        # the policy print gate applies to PDFs too
        self.client.put('/api/policy', json={'name': 'Strict print', 'print_unaccepted': 'block'})
        self.assertEqual(self.client.get(f"/api/assessments/{run['id']}/engineering-report.pdf").status_code, 409)


if __name__ == '__main__':
    unittest.main()
