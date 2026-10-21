"""0.99.17 (EDR-H56): characterization and inspection — embedded flaws in 9.3.6.5 grouping with the Figure 9.8(b)/(c) limits and the 9.3.6.6(b)(1)
recategorization by Eqs. 9.8/9.9 (Figure 9.9(a)), branched networks (9.3.6.4, Figure 9.6), the embedded-route recategorization check and the
9.3.7 inspection notes (supplied 2021 PDF 462–467, 493–498)."""
import unittest

from backend.datasheet import check
from backend.ffs.characterization import characterize, embedded_recategorization
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest, CharacterizationInput, FlawEntry
from backend.ffs.multiple_flaws import evaluate_flaw_group, must_recategorize, recategorize_embedded
from test_pressure_solution import full_pressure
import test_embedded_engine as emb


def flaws(*rows):
    return [FlawEntry(**row) for row in rows]


class RecategorizationTests(unittest.TestCase):
    def test_eqs_9_8_and_9_9(self):
        # Figure 9.9(a): 2a_b = 0.2, 2c_b = 1.0, d = 0.03 → 2c_s = 1.06, a_s = 0.23; 0.03 < 0.4·0.1 = 0.04 → shall recategorize.
        start, length, depth = recategorize_embedded(5.0, 1.0, 0.2, 0.03)
        self.assertAlmostEqual(length, 1.06); self.assertAlmostEqual(depth, 0.23); self.assertAlmostEqual(start, 4.97)
        self.assertTrue(must_recategorize(0.2, 0.03)); self.assertFalse(must_recategorize(0.2, 0.04))   # d ≥ 0.4a_b stays embedded

    def test_embedded_route_check(self):
        body = emb.body(emb.BRANCHES['plate KPECE1'])                 # a = 0.1, d1 = 0.35, t = 1 → d = 0.25 ≥ 0.04
        rec = embedded_recategorization(CalculationRequest.model_validate(body))
        self.assertAlmostEqual(rec['ligament'], 0.25); self.assertFalse(rec['must'])
        self.assertAlmostEqual(rec['surface_length'], 2*0.4 + 2*0.25); self.assertAlmostEqual(rec['surface_depth'], 2*0.1 + 0.25)
        near = emb.body(emb.BRANCHES['plate KPECE1']); near['embedded']['d1'] = 0.13      # d = 0.03 < 0.04
        from backend.ffs.applicability import evaluate_applicability
        screened = evaluate_applicability(CalculationRequest.model_validate(near))         # reported, not a declaration block
        row = next(c for c in screened['checks'] if c['id'] == 'embedded_recategorization')
        self.assertNotIn('embedded_recategorization', screened['blocking_checks'])
        self.assertEqual(row['status'], 'not_satisfied'); self.assertIn('Eqs. 9.8/9.9', row['reason'])
        self.assertIsNone(embedded_recategorization(CalculationRequest.model_validate(full_pressure())))


class GroupingTests(unittest.TestCase):
    def test_embedded_pairs_use_their_half_height(self):
        # Two embedded flaws in line, heights 0.2 and 0.1 (a = 0.1, 0.05): S ≤ max(a1, a2) = 0.1.
        at = evaluate_flaw_group(flaws(dict(kind='embedded', start=0, length=1, depth=0.2, ligament=0.3),
                                       dict(kind='embedded', start=1.1, length=1, depth=0.1, ligament=0.3)), 'US')
        self.assertEqual(len(at['groups']), 1); g = at['groups'][0]
        self.assertEqual(g['kind'], 'embedded'); self.assertAlmostEqual(g['length'], 2.1); self.assertAlmostEqual(g['depth'], 0.2); self.assertAlmostEqual(g['ligament'], 0.3)
        apart = evaluate_flaw_group(flaws(dict(kind='embedded', start=0, length=1, depth=0.2, ligament=0.3),
                                          dict(kind='embedded', start=1.1001, length=1, depth=0.1, ligament=0.3)), 'US')
        self.assertEqual(len(apart['groups']), 2)

    def test_stacked_and_nonaligned_flaws(self):
        # Surface flaw a = 0.2 above an embedded flaw of height 0.2 (a = 0.1) at d = 0.3: depth gap 0.1 ≤ max(0.5·0.2, 0.1) → surface flaw a = 0.5.
        stacked = evaluate_flaw_group(flaws(dict(start=0, length=1, depth=0.2), dict(kind='embedded', start=0.2, length=0.5, depth=0.2, ligament=0.3)), 'US')
        self.assertEqual(len(stacked['groups']), 1); self.assertEqual(stacked['groups'][0]['kind'], 'surface'); self.assertAlmostEqual(stacked['groups'][0]['depth'], 0.5)
        deeper = evaluate_flaw_group(flaws(dict(start=0, length=1, depth=0.2), dict(kind='embedded', start=0.2, length=0.5, depth=0.2, ligament=0.31)), 'US')
        self.assertEqual(len(deeper['groups']), 2)
        # Figure 9.8(c): offset in both directions; both gaps must be within the limit.
        both = evaluate_flaw_group(flaws(dict(start=0, length=1, depth=0.2), dict(kind='embedded', start=1.05, length=1, depth=0.2, ligament=0.28)), 'US')
        self.assertEqual(len(both['groups']), 1)
        check = both['combination_checks'][0]; self.assertAlmostEqual(check['gap'], 0.05); self.assertAlmostEqual(check['gap_depth'], 0.08)
        one_far = evaluate_flaw_group(flaws(dict(start=0, length=1, depth=0.2), dict(kind='embedded', start=1.2, length=1, depth=0.2, ligament=0.28)), 'US')
        self.assertEqual(len(one_far['groups']), 2)

    def test_near_surface_embedded_flaw_is_recategorized_first(self):
        r = evaluate_flaw_group(flaws(dict(kind='embedded', start=2, length=1, depth=0.2, ligament=0.03)), 'US')
        self.assertEqual(r['recategorized'][0]['flaw'], 0); g = r['groups'][0]
        self.assertEqual(g['kind'], 'surface'); self.assertAlmostEqual(g['length'], 1.06); self.assertAlmostEqual(g['depth'], 0.23)
        with self.assertRaisesRegex(ValueError, 'ligament'):
            evaluate_flaw_group(flaws(dict(kind='embedded', start=0, length=1, depth=0.2)), 'US')
        self.assertNotIn('kind', FlawEntry(start=0, length=1, depth=0.1).model_dump())        # earlier records keep their shape


class BranchedAndInspectionTests(unittest.TestCase):
    def test_branched_network_depth(self):
        rec = characterize(CharacterizationInput(measured_length=2.0, depth_method='branched', measured_depth=0.25), 1.0, 'in')
        self.assertAlmostEqual(rec['depth'], 0.3); self.assertIn('9.3.6.4', rec['clauses']); self.assertAlmostEqual(rec['half_length'], 1.0)
        self.assertTrue(any('9.3.6.1' in n for n in rec['notes']))

    def test_inspection_notes(self):
        notes = check(full_pressure(), {'datasheet': {'inspection_length': 'Visual', 'inspection_depth': 'RT', 'inaccessible_region': 'Behind the saddle'}})['notes']
        self.assertTrue(any('9.3.7.3' in n for n in notes)); self.assertTrue(any('9.3.7.4' in n for n in notes)); self.assertTrue(any('9.3.7.5' in n for n in notes))
        quiet = check(full_pressure(), {'datasheet': {'inspection_length': 'MT', 'inspection_depth': 'UT TOFD', 'inaccessible_region': 'none'}})['notes']
        self.assertEqual(quiet, [])


if __name__ == '__main__':
    unittest.main()
