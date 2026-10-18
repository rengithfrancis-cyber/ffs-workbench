"""Report integrity (0.96.1, enterprise review finding E-03, EDR-H34): recorded text prints verbatim and every standalone report
states the source and method qualification.

0.96.0 rewrote whole reports with regular expressions; a reviewer's note was altered and the source caveats disappeared. These
tests use the review's synthetic note and recorded fields that contain every term the old rules removed or rewrote.
"""
from html import escape
import io
from pathlib import Path
import re
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.engineering_report import ENGINEERING_REPORT_VERSION
from backend.ffs.source_registry import GOVERNING_SOURCE
from backend.pdf import find_browser
from backend.reports import RUN_REPORT_VERSION
from backend.rerun import RERUN_VERSION
from backend.study_reports import STUDY_REPORT_VERSION
from backend.tool_report import TOOL_REPORT_VERSION
from test_pressure_solution import full_pressure
from test_saved_studies import command as study_command
from test_tool_runs import ENDPOINTS, PAYLOADS, save_body

ROOT = Path(__file__).resolve().parents[1]
# The enterprise review's synthetic note, stored and printed unchanged.
PROBE_NOTE = 'Probe note: source publication status unverified; pending independent review; PDF 123.'
# Recorded text containing every pattern the 0.96.0 rules removed or rewrote.
TRICKY = ("Loads per EDR-C40 (see EDR-H12/H13); Supplied API 579-1/ASME FFS-1:2021 Table 9.3 · provisional source; "
          "(PDF 772, printed 9B-248); Figure 9B.33 · PDF 772; the template's cylinder hoop polynomial; not implemented; "
          "this prototype (0.89.0); FOR ASME COMMITTEE USE ONLY; Sample.pptx, slides 1–6; Supplied 2021 Annex 9D, PDF 822.")
BASIS = {'equipment_tag': 'T-1', 'component': 'Shell course 2', 'material': 'SA-516-70', 'author': 'A. Author', 'purpose': 'Integrity check',
         'load_source': TRICKY, 'material_source': 'Mill certificate MC-1 (PDF 4)', 'inspection_source': 'UT report 7 · EDR-F02 noted'}
QUALIFICATION_TERMS = ('Governing source', GOVERNING_SOURCE['sha256'], 'Publication status unverified', 'FOR ASME COMMITTEE USE ONLY',
                       'not independent engineering qualification', 'Fitness-for-service disposition not evaluated',
                       'not an issued deliverable')


def flat(text):
    return re.sub(r'\s+', '', text)


class ReportIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = TestClient(create_app(Path(self.tmp.name)/'integrity.sqlite'))
        self.project = self.client.post('/api/projects', json={'name': 'Integrity'}).json()
        body = full_pressure()
        body['fad'] = {**body['fad'], 'lr_max_basis': 'unknown'}
        body['stress_profiles'] = {'residual': {'mode': 'uniform', 'source': TRICKY}, 'secondary': {'mode': 'none'}}
        draft = self.client.post('/api/drafts', json={'project_id': self.project['id'], 'title': 'Integrity draft', 'basis': BASIS,
                                                      'calculation': body}).json()
        self.run = self.client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']}).json()
        review = self.client.post(f"/api/reviews/assessment/{self.run['id']}", json={
            'state': 'reviewed', 'reviewer_name': 'Synthetic reviewer', 'reviewer_role': 'reviewer', 'notes': PROBE_NOTE, 'dispositions': []})
        self.assertEqual(review.status_code, 201, review.text)
        self.assertEqual(review.json()['notes'], PROBE_NOTE)
        self.client.post(f"/api/comments/assessment/{self.run['id']}", json={'body': TRICKY, 'author_name': 'R', 'anchor_step': 2})
        result = self.client.post(ENDPOINTS['plate'], json=PAYLOADS['plate']).json()
        self.tool = self.client.post('/api/tool-runs', json=save_body('plate', result, self.project['id'], source=TRICKY)).json()
        self.client.post(f"/api/comments/tool_run/{self.tool['id']}", json={'body': PROBE_NOTE, 'author_name': 'R'})
        study_body, _ = study_command(project_id=self.project['id'])
        self.study = self.client.post('/api/studies', json=study_body).json()
        self.client.post(f"/api/comments/study/{self.study['id']}", json={'body': TRICKY, 'author_name': 'R'})

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def reports(self):
        rid, tid, sid, pid = self.run['id'], self.tool['id'], self.study['id'], self.project['id']
        return {'engineering': (f'/api/assessments/{rid}/engineering-report', ENGINEERING_REPORT_VERSION),
                'saved run': (f'/api/assessments/{rid}/report', RUN_REPORT_VERSION),
                'tool run': (f'/api/tool-runs/{tid}/report', TOOL_REPORT_VERSION),
                'study': (f'/api/studies/{sid}/report', STUDY_REPORT_VERSION),
                'project': (f'/api/projects/{pid}/report', ENGINEERING_REPORT_VERSION),
                're-run': (f'/api/rerun/assessment/{rid}/report', RERUN_VERSION)}

    def test_recorded_text_prints_verbatim(self):
        html = {name: self.client.get(url).text for name, (url, _) in self.reports().items()}
        tricky, note = escape(TRICKY, quote=True), escape(PROBE_NOTE, quote=True)
        for name in ('engineering', 'saved run', 'project'):
            self.assertIn(tricky, html[name], f'{name}: the recorded load source must print unchanged')
        for name in ('engineering', 'saved run'):
            self.assertIn(note, html[name], f'{name}: the reviewer note must print unchanged')
        self.assertIn(tricky, html['tool run'])   # the tool run's recorded input source
        self.assertIn(note, html['tool run'])     # a comment on the tool run
        self.assertIn(tricky, html['study'])      # a comment on the study
        stored = self.client.get(f"/api/reviews/assessment/{self.run['id']}").json()
        self.assertEqual(stored['current']['notes'], PROBE_NOTE)

    def test_every_report_states_the_source_and_method_qualification(self):
        for name, (url, version) in self.reports().items():
            page = self.client.get(url)
            self.assertEqual(page.status_code, 200, name)
            for term in QUALIFICATION_TERMS:
                self.assertIn(term, page.text, f'{name}: {term}')
            self.assertIn(f'template {version}', page.text, f'{name}: renderer version')
        self.assertIn('Table of Contents', self.client.get(f"/api/projects/{self.project['id']}/report").text)

    def test_no_presentation_rewriting_remains(self):
        self.assertNotIn('display_rules', self.client.get('/api/journey').json())
        self.assertFalse((ROOT/'backend/display.py').exists())
        self.assertFalse((ROOT/'backend/ffs/data/display_rules.json').exists())
        self.assertNotIn('displayClean', (ROOT/'web/app.js').read_text())

    @unittest.skipUnless(find_browser(), 'no Chromium-based browser on this machine')
    def test_pdf_carries_the_note_and_the_qualification(self):
        from PyPDF2 import PdfReader
        pdf = self.client.get(f"/api/assessments/{self.run['id']}/engineering-report.pdf")
        self.assertEqual(pdf.status_code, 200, pdf.text[:200])
        text = flat(''.join(page.extract_text() for page in PdfReader(io.BytesIO(pdf.content)).pages))
        for term in (PROBE_NOTE, 'Source and Method Qualification', 'FOR ASME COMMITTEE USE ONLY', 'not an issued deliverable'):
            self.assertIn(flat(term), text, term)


if __name__ == '__main__':
    unittest.main()
