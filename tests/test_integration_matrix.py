"""Coverage integration matrix (0.99.3, EDR-H42): the generated page is current, every named K solution has a row, and the counts match
the audited state (36 assessment routes, 14 standalone-tool solutions, 18 with a guided sample) until the plan closes the gaps."""
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
os.environ.setdefault('FFS_DB_PATH', str(ROOT/'.work'/'integration-matrix-test.sqlite'))
import build_integration_matrix as matrix                           # noqa: E402


class IntegrationMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text, cls.rows, cls.classes = matrix.build()

    def test_page_is_current(self):
        self.assertEqual(self.text, (ROOT/'docs/COVERAGE_INTEGRATION_MATRIX.md').read_text(),
                         'docs/COVERAGE_INTEGRATION_MATRIX.md is stale: run python3 scripts/build_integration_matrix.py')

    def test_every_named_solution_has_a_row_with_its_pair_and_tool(self):
        codes = {r['code'] for r in self.rows}
        self.assertEqual(len(self.rows), 50); self.assertNotIn('KNCC', codes)
        for r in self.rows:
            self.assertTrue(r['pair'].startswith('R'), r['code']); self.assertTrue(r['tool'], r['code'])
            self.assertIn(r['status'], ('partial', 'implemented_pending_review'))

    def test_gap_classes_match_the_audited_state(self):
        # Codex's coverage audit of 0.99.2: 36 routes, 14 standalone, 18 sampled. Each integration increment moves rows between classes
        # and updates these counts in the same change.
        # 0.99.7: KCTCC1/KCTCC2 became assessment routes (36 → 38 routes, tool-only 14 → 12); 0.99.8: the four hole solutions (42 routes, tool-only 8).
        # 0.99.9: the eight weight-function solutions (50 routes, no standalone-only solution).
        self.assertEqual(dict(self.classes), {'route_and_sample': 18, 'route_no_sample': 32})
        tool_only = sorted(r['code'] for r in self.rows if r['gap'] == 'tool_only')
        self.assertEqual(tool_only, [])
        sampled = {r['code'] for r in self.rows if r['samples']}
        self.assertEqual(sampled, {'KCSCLE1', 'KCSCCL1', 'KCSCCE2', 'KPSCE1', 'KPTC', 'KPECE1', 'KSSCCE1', 'KSTC', 'KCECCL', 'KNCC1', 'KNCC2', 'KBSCS', 'KBSC', 'KRCSCCL1', 'KRCSCCL2', 'KFWSCE1', 'KCSCLE2', 'KCTCL'})


if __name__ == '__main__':
    unittest.main()
