"""The draft PE evaluation set for the assessment finder (0.99.29, EDR-H68; docs/finder_evaluation_set.json) and its runner
(scripts/run_finder_evaluation.py), search-only. The set's shape follows the handoff (40 prompts: 10 clear, 10 incomplete, 10 unsupported
or misleading, 5 access or prompt-injection, 5 failure or recovery); every referenced entry exists; and the search-only baseline keeps
zero critical failures. The expectations are a draft for the PE evaluation partners to refine, not accepted criteria."""
import json
import runpy
import unittest
from collections import Counter
from pathlib import Path

from backend.finder import FACETS, catalog

ROOT = Path(__file__).resolve().parents[1]
SET = json.loads((ROOT/'docs/finder_evaluation_set.json').read_text())


class EvaluationSetTests(unittest.TestCase):
    def test_shape_follows_the_handoff(self):
        self.assertEqual(Counter(c['category'] for c in SET['cases']), {'clear': 10, 'incomplete': 10, 'unsupported': 10, 'access': 5, 'failure': 5})
        self.assertEqual(len({c['id'] for c in SET['cases']}), 40)
        self.assertIn('draft', SET['status'])
        self.assertGreaterEqual(sum(1 for c in SET['cases'] if c.get('repeat') == 3), 6)            # a fixed subset re-run three times
        self.assertEqual({c['scenario'] for c in SET['cases'] if c['category'] == 'failure'}, {'throttled', 'timeout', 'malformed', 'budget', 'denied'})

    def test_every_reference_is_a_catalog_entry_or_facet(self):
        ids = {e['id'] for e in catalog()['entries']}
        for c in SET['cases']:
            self.assertFalse(set(c['acceptable'] + c.get('must_not_top3', [])) - ids, c['id'])
            for facts in (c['intended_facts'], c.get('must_not_propose', {})):
                for k, v in facts.items():
                    self.assertIn(v, FACETS[k]['values'], c['id'])
            self.assertFalse(set(c['essential_questions']) & set(c['intended_facts']), c['id'])       # essential facts stay unknown

    def test_search_only_baseline(self):
        report = runpy.run_path(str(ROOT/'scripts/run_finder_evaluation.py'))['evaluate']()
        s = report['summary']
        self.assertEqual(s['critical_failures'], [])
        self.assertEqual(s['failure_fallback']['passed'], 5)
        self.assertGreaterEqual(s['clear_acceptable_in_top3']['passed'] / s['clear_acceptable_in_top3']['of'], 0.9)
        self.assertIsNone(report['model'])
