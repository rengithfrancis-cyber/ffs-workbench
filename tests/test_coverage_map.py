"""The coverage map (0.98.3) names, for every covered inventory item, how it is reproduced and where the evidence is."""
import ast
from functools import lru_cache
from pathlib import Path
import unittest

from backend.ffs.coverage import coverage_export
from backend.ffs.coverage_map import COVERAGE, MODES, default_mode

ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=None)
def test_names(path):
    """{'Class::method', ...} of a unittest module, read from its syntax tree."""
    tree = ast.parse((ROOT/path).read_text())
    names = set()
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            names |= {f'{node.name}::{f.name}' for f in node.body if isinstance(f, ast.FunctionDef) and f.name.startswith('test')}
    return names


class CoverageMapTests(unittest.TestCase):
    def test_every_record_names_existing_files_and_tests(self):
        self.assertGreaterEqual(len(COVERAGE), 52)
        for key, record in COVERAGE.items():
            with self.subTest(item=key):
                self.assertIn(record['coverage_mode'], MODES)
                self.assertIn(record['implementation_status'], ('implemented_pending_review', 'partial', 'reference_only'))
                self.assertTrue(record['remaining'].strip())
                self.assertTrue(record['implementation_files'])
                for file in record['implementation_files']:
                    self.assertTrue((ROOT/file).is_file(), file)
                self.assertTrue(record['validation_evidence'])
                for evidence in record['validation_evidence']:
                    path, _, name = evidence.partition('::')
                    self.assertTrue((ROOT/path).is_file(), path)
                    self.assertIn(name, test_names(path), evidence)

    def test_inventory_applies_the_map_and_every_covered_row_has_a_mode(self):
        rows = {r['id']: r for r in coverage_export()['entries']}
        for key, record in COVERAGE.items():
            with self.subTest(item=key):
                self.assertIn(key, rows)
                for field in ('implementation_status', 'coverage_mode', 'implementation_files', 'validation_evidence', 'remaining'):
                    self.assertEqual(rows[key][field], record[field])
        for row in rows.values():
            covered = row['implementation_status'] in ('implemented_pending_review', 'partial', 'reference_only')
            self.assertEqual(bool(row['coverage_mode']), covered, row['id'])
            if row['coverage_mode']:
                self.assertIn(row['coverage_mode'], MODES)
            if row['id'] not in COVERAGE:
                self.assertEqual(row['coverage_mode'], default_mode(row), row['id'])
            self.assertEqual(row['qualification_status'], 'not_qualified')

    def test_annex_9e_is_covered_completely(self):
        data = coverage_export()
        rows = [r for r in data['entries'] if r['area'] == '9E']
        self.assertEqual(len(rows), 60)
        for row in rows:
            with self.subTest(item=row['id']):
                self.assertIn(row['implementation_status'], ('implemented_pending_review', 'reference_only'))
        self.assertEqual(data['summary']['9E']['statuses'], {'implemented_pending_review': 58, 'reference_only': 2})
        self.assertEqual(data['summary']['9E']['coverage_modes'],
                         {'guidance': 6, 'rule_check': 2, 'calculation': 23, 'data': 7, 'verification': 20, 'reference': 2})
        for other in ('9', '9A', '9B', '9C', '9D', '9F'):
            self.assertIn('coverage_modes', data['summary'][other])


if __name__ == '__main__':
    unittest.main()
