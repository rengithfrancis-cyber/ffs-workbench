"""Demo exemplar rule (0.81.0, postmortem action 1): no seeded demo record may carry a review flag, and every demo report must
reproduce its worked equations. The seed runs into a disposable database; data/demo-workspace.sqlite is not touched."""
import runpy
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app

ROOT = Path(__file__).resolve().parents[1]


class DemoExemplarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name)/'demo.sqlite'
        seed = runpy.run_path(str(ROOT/'scripts'/'seed_demo_workspace.py'))['seed']
        seed(cls.path)
        cls.client = TestClient(create_app(cls.path))

    @classmethod
    def tearDownClass(cls):
        cls.client.close(); cls.tmp.cleanup()

    def test_no_demo_record_carries_a_review_flag(self):
        runs = self.client.get('/api/assessments').json()
        self.assertGreaterEqual(len(runs), 24)
        flagged = {r['name']: [f['code'] for f in r['review_flags']] for r in runs if r['review_flags']}
        self.assertEqual([f['code'] for f in self.client.get(f"/api/assessments/{runs[0]['id']}/review-flags").json()['review_flags']], [])
        self.assertEqual(flagged, {}, 'demo records must be exemplars: every STEP input with a recorded basis')

    def test_every_demo_report_reproduces_its_worked_equations_in_step_order(self):
        import re
        for r in self.client.get('/api/assessments').json():
            with self.subTest(run=r['name']):
                html = self.client.get(f"/api/assessments/{r['id']}/engineering-report").text
                self.assertIn('worked equations reproduced from the record', html)
                self.assertEqual([int(n) for n in re.findall(r'<p class="step">Step (\d+)</p>', html)], list(range(1, 13)))
                self.assertIn('None: every STEP input carries a recorded basis', html)


if __name__ == '__main__':
    unittest.main()
