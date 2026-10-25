"""Annex 9A validation records (0.98.18, EDR-C129): the generated per-package record is current, names every work package, and the
annex index headings are reference entries; no annex item is left open in the inventory."""
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import build_validation_records as records                      # noqa: E402

from backend.ffs.coverage import coverage_export                  # noqa: E402


class ValidationRecordsTests(unittest.TestCase):
    def test_records_are_current_and_cover_every_package(self):
        # 0.99.45 (Codex R-69, EDR-H86): the record lists the manifest about to be frozen, which hashes it. A release run before the freeze
        # names that manifest in FFS_PENDING_MANIFEST and it must not exist yet; after the freeze (and on a clean archive) the variable is unset.
        pending = os.environ.get('FFS_PENDING_MANIFEST')
        if pending:
            self.assertFalse((ROOT/'docs/evidence'/pending).exists(), f'{pending} is frozen: run without FFS_PENDING_MANIFEST')
        generated = records.build([pending] if pending else [])
        on_disk = (ROOT/'docs/ANNEX9A_VALIDATION_RECORDS.md').read_text()
        self.assertEqual(generated, on_disk, 'docs/ANNEX9A_VALIDATION_RECORDS.md is stale: run python3 scripts/build_validation_records.py')
        inventory = json.loads((ROOT/'backend/ffs/data/coverage_2021.json').read_text())
        for key in inventory['work_packages']:
            if any(r['work_package'] == key for r in inventory['entries']):
                self.assertIn(f'## {key} — ', generated, key)
        self.assertIn('## Technical basis (Annex 9A.1)', generated)
        self.assertIn('Open annex items (9A–9F): **0**', generated)
        self.assertIn('`docs/evidence/annex9f3-09817.json`', generated)
        self.assertIn('PTB-14 Example 9.6', generated)
        self.assertIn('EDR-C128', generated)
        self.assertNotIn('qualified`', generated.replace('no_complete_assessment_method_qualified`', ''))

    def test_annex_index_headings_are_reference_entries_and_nothing_is_open(self):
        rows = {r['id']: r for r in coverage_export()['entries']}
        for identifier in ('9B.17', '9B.18', '9C.17', '9C.18', '9F.8', '9F.9', '9A.1', '9A.2'):
            row = rows[f'clause:{identifier}']
            self.assertEqual(row['implementation_status'], 'reference_only', identifier)
            self.assertEqual(row['coverage_mode'], 'reference', identifier)
        open_items = [r['id'] for r in rows.values() if r['area'] != '9' and r['implementation_status'] in ('not_implemented', 'mapping_pending')]
        self.assertEqual(open_items, [])
        data = coverage_export()
        self.assertGreaterEqual(tuple(int(x) for x in data['version'].split('.')), (2, 0, 0))   # 2.0.0 closed the annex plan; later increments bump it
        self.assertEqual(data['qualification_status'], 'no_complete_assessment_method_qualified')
        self.assertIn('annex', data['inventory_status'])

    def test_generator_runs_as_a_script(self):
        out = subprocess.run([sys.executable, str(ROOT/'scripts/build_validation_records.py'), '/dev/null'], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertRegex(out.stdout, r'\d+ lines')


if __name__ == '__main__':
    unittest.main()
