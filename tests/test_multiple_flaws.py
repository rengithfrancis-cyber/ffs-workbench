"""9.3.6.5 multiple surface flaws (supplied 2021 PDF 464–465; Figure 9.8, PDF 495–497)."""
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.models import FlawEntry
from backend.ffs.multiple_flaws import evaluate_flaw_group
from test_manual_fad import payload, run


def flaws(*rows):
    return [FlawEntry(**row) for row in rows]


def groups(result):
    return [(r['members'], round(r['length'], 12), r['depth']) for r in result['groups']]


class GroupingTests(unittest.TestCase):
    def test_coplanar_spacing_is_inclusive_and_unit_specific(self):
        near = evaluate_flaw_group(flaws(dict(start=0, length=1, depth=0.2), dict(plane_offset=0.5, start=0.5, length=1, depth=0.1)), 'US')
        self.assertEqual(groups(near), [([0, 1], 1.5, 0.2)])                       # overlap after projection
        far = evaluate_flaw_group(flaws(dict(start=0, length=1, depth=0.2), dict(plane_offset=0.51, start=0.5, length=1, depth=0.1)), 'US')
        self.assertEqual(len(far['groups']), 2)
        si = evaluate_flaw_group(flaws(dict(start=0, length=25, depth=5), dict(plane_offset=13, start=10, length=25, depth=3)), 'SI')
        self.assertEqual(groups(si), [([0, 1], 35, 5)]); self.assertEqual(si['coplanar_spacing'], 13.0)
        chained = evaluate_flaw_group(flaws(dict(start=0, length=1, depth=0.1), dict(plane_offset=0.4, start=2, length=1, depth=0.1),
                                            dict(plane_offset=0.8, start=0.5, length=1, depth=0.1)), 'US')
        self.assertEqual(chained['groups'][0]['coplanar_members'], [0, 1, 2])      # chain of planes ≤ 0.5 in apart

    def test_overlap_and_touching_projections_combine(self):
        touching = evaluate_flaw_group(flaws(dict(start=0, length=1, depth=0.2), dict(start=1, length=0.5, depth=0.3)), 'US')
        self.assertEqual(groups(touching), [([0, 1], 1.5, 0.3)])
        self.assertIn('overlap', touching['groups'][0]['rule'])

    def test_combination_criterion_boundary(self):
        at = evaluate_flaw_group(flaws(dict(start=0, length=1, depth=0.2), dict(start=1.1, length=1, depth=0.1)), 'US')
        self.assertEqual(groups(at), [([0, 1], 2.1, 0.2)])                         # S = 0.1 = max(0.5·0.2, 0.5·0.1)
        above = evaluate_flaw_group(flaws(dict(start=0, length=1, depth=0.2), dict(start=1.1001, length=1, depth=0.1)), 'US')
        self.assertEqual(len(above['groups']), 2)
        self.assertFalse(above['combination_checks'][0]['combined'])

    def test_pairs_chain_but_the_combined_flaw_is_not_retested(self):
        chain = evaluate_flaw_group(flaws(dict(start=0, length=1, depth=0.2), dict(start=1.1, length=1, depth=0.1),
                                          dict(start=2.14, length=1, depth=0.1)), 'US')
        self.assertEqual(groups(chain), [([0, 1, 2], 3.14, 0.2)])                  # 0.1 ≤ 0.1 and 0.04 ≤ 0.05
        kept = evaluate_flaw_group(flaws(dict(start=0, length=1, depth=0.4), dict(start=1.1, length=1, depth=0.1),
                                         dict(start=2.25, length=1, depth=0.1)), 'US')
        # A–B combine (0.1 ≤ 0.2). B–C gap 0.15 > 0.05 stays separate, although the combined depth 0.4 would allow it.
        self.assertEqual(groups(kept), [([0, 1], 2.1, 0.4), ([2], 1, 0.1)])


class CharacterizationTests(unittest.TestCase):
    def base(self, length=1.85, depth=0.2, **spec):
        data = payload(); data['coefficients'] = {'mode': 'table_9b'}; data['fad']['interaction_mode'] = 'table_9_3'
        data['inputs'].update(half_length=length/2, depth=depth)
        data['characterization'] = {'measured_length': length, 'measured_depth': depth, 'source': 'UT map 3',
                                    'flaw_group': {'flaws': [{'start': 0, 'length': 1, 'depth': 0.2}, {'start': 1.05, 'length': 0.8, 'depth': 0.15}],
                                                   'selected': 0}, **spec}
        return data

    def test_selected_group_is_recorded_and_must_match(self):
        result = run(self.base())
        record = result['characterization']
        self.assertEqual(record['clauses'][0], '9.3.6.5'); self.assertEqual(record['multiple_flaws']['selected'], 0)
        self.assertEqual(next(c for c in result['applicability']['checks'] if c['id'] == 'characterization')['status'], 'satisfied')
        with self.assertRaisesRegex(ValueError, 'selected 9.3.6.5 resulting flaw'):
            run(self.base(length=1.9))
        with self.assertRaisesRegex(ValueError, 'characterize each flaw first'):
            run(self.base(length_method='option_2', alpha=30, sigma1=1, sigma2=0.5))

    def test_api_preview_and_report(self):
        with tempfile.TemporaryDirectory() as directory:
            with TestClient(create_app(Path(directory)/'test.sqlite')) as client:
                preview = client.post('/api/multiple-flaws', json={'unit_system': 'US', 'flaws': [
                    {'start': 0, 'length': 1, 'depth': 0.2}, {'start': 1.05, 'length': 0.8, 'depth': 0.15}]}).json()
                self.assertEqual(len(preview['groups']), 1); self.assertAlmostEqual(preview['groups'][0]['length'], 1.85, places=12)
                self.assertEqual(client.post('/api/multiple-flaws', json={'unit_system': 'US', 'flaws': []}).status_code, 422)
                saved = client.post('/api/assessments', json=dict(self.base(), name='Grouped')).json()
                html = client.get('/api/assessments/'+saved['id']+'/report').text
                for text in ('Multiple flaws (9.3.6.5)', 'Resulting flaw', 'Figure 9.8(b)', 'Coplanar spacing 0.5 in'):
                    self.assertIn(text, html)


if __name__ == '__main__':
    unittest.main()
