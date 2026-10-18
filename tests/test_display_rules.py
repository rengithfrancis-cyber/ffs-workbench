"""Display language for engineering-firm users (0.96.0, EDR-H33): the shared display rules drop internal register IDs and PDF page
numbers, reword development terms, are idempotent, behave identically in Python and JavaScript, and are applied to every printed report
while the stored records keep their original text."""
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend import display
from backend.app import create_app

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ['Cylinder – Surface Crack, Semi-Elliptical Shape; PDF 772, printed 9B-248). Stress',
           'Figure 9B.33 · PDF 772', 'Tables 9B.16/9B.17 · PDF 554, 717–718) with reference stress',
           'Lr cut-off per EDR-H12 (0.89.0)', 'see the register (EDR-C40/C41).', 'Leak-rate procedures are not implemented.',
           "The template's cylinder hoop polynomial is not used", 'growth of a nozzle corner crack is not implemented.',
           '(9.3.6.2; PDF 462–466); multiple and branched flaws not implemented', 'This prototype supports a/c <= 1 only.',
           'Supplied API 579-1/ASME FFS-1:2021 Table 9.3 · provisional source', 'Interpolation pending independent review.',
           '**Open owner decision** — sub-size Charpy (recorded 2026-10-18 at the owner\'s instruction "proceed")',
           'below Table 9B.14 (0.03125).', 'Workbook toughness routes (0.92.0)']
FORBIDDEN = re.compile(r"EDR-[A-Z]\d|\bPDF \d|not implemented|[Pp]rototype|template's|owner's instruction|provisional source|"
                       r"[Pp]ublication status unverified|COMMITTEE USE|Owner confirmed|Sample\.pptx|template(?:'|&#x27;)s|\(0\.\d{2,}\.\d+\)")


def visible(html):
    return re.sub(r'<[^>]+>', ' ', re.sub(r'<(style|script)\b.*?</\1>', '', html, flags=re.S))


def items(data):
    return data.get('items', data) if isinstance(data, dict) else data


class DisplayRuleTests(unittest.TestCase):
    def test_samples_clean_and_idempotent(self):
        for text in SAMPLES:
            cleaned = display.clean(text)
            self.assertIsNone(FORBIDDEN.search(cleaned), cleaned)
            self.assertEqual(display.clean(cleaned), cleaned)
        for kept in ('below Table 9B.14 (0.03125).', 'Level 3 Assessment (9.4.4)', 'Recorded flaw characterization (9.3.6)'):
            self.assertEqual(display.clean(kept), kept)
        self.assertEqual(display.clean('Figure 9B.33 · PDF 772'), 'Figure 9B.33')

    @unittest.skipUnless(shutil.which('node'), 'node is not installed')
    def test_javascript_applies_the_same_rules(self):
        script = ("const [rules,texts]=JSON.parse(require('fs').readFileSync(0,'utf8'));"
                  "const rs=rules.map(([p,r])=>[new RegExp(p,'g'),r]);"
                  "process.stdout.write(JSON.stringify(texts.map(t=>rs.reduce((s,[p,r])=>s.replace(p,r),t))));")
        out = subprocess.run(['node', '-e', script], input=json.dumps([display.rule_list(), SAMPLES]), capture_output=True, text=True,
                             check=True).stdout
        self.assertEqual(json.loads(out), [display.clean(t) for t in SAMPLES])

    def test_journey_serves_the_rules(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'w.sqlite')) as client:
            self.assertEqual(client.get('/api/journey').json()['display_rules'], display.rule_list())

    def test_every_demo_project_report_is_clean(self):
        module = runpy.run_path(str(ROOT/'scripts/seed_demo_workspace.py'))
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory)/'demo.sqlite'
            projects = module['seed'](database)
            with TestClient(create_app(database)) as client:
                urls = [f"/api/projects/{project['id']}/report" for project in projects]
                urls += [f"/api/studies/{s['id']}/report" for s in items(client.get('/api/studies').json())]
                urls += [f"/api/assessments/{a['id']}/report" for a in items(client.get('/api/assessments').json())]
                self.assertGreater(len(urls), 30)
                for url in urls:
                    text = visible(client.get(url).text)
                    hit = FORBIDDEN.search(text)
                    self.assertIsNone(hit, f"{url}: {hit and text[hit.start()-80:hit.end()+40]}")


if __name__ == '__main__':
    unittest.main()
