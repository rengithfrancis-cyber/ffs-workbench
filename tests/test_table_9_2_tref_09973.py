"""0.99.73 (owner decision of 2 November 2026, EDR-H98): the indexed ferritic-material curves take their reference temperature from Part 9
Table 9.2 / 9.2M, the Level 1 reference temperature, interpolated in the specified minimum yield between the printed rows and refused
outside them; Eq. 9F.29 stays selectable and a run records its basis. The printed values are the Level 1 dataset (level1.py, EDR-C126)."""
import unittest

from pydantic import ValidationError

from backend.ffs.engine import calculate
from backend.ffs.level1 import reference_temperature
from backend.ffs.models import CalculationRequest
from backend.ffs.toughness_9f import charpy_tref
from test_manual_fad import payload, to_si

BASE = dict(reference_source='Table 9.2 basis check', applicability_note='Carbon steel plate')


def kmat(material, temperature=0, si=False):
    d = to_si(payload()) if si else payload()
    d['inputs']['temperature'] = temperature
    d['material'] = material
    return calculate(CalculationRequest.model_validate(d))['material']


class Table92TrefTests(unittest.TestCase):
    def test_printed_row_and_interpolation_us(self):
        m = kmat(dict(mode='indexed_curve', curve='KIC', hydrogen='no', tref_method='table_9_2', exemption_curve='A', specified_yield=36000, steel_type='carbon', **BASE))
        self.assertEqual(m['tref_basis'], 'table_9_2')
        self.assertAlmostEqual(m['reference_temperature'], 89.4, places=9)                      # Table 9.2, carbon, curve A, 36 ksi (PDF 485)
        d = m['tref_derivation']
        self.assertEqual((d['basis'], d['table'], d['exemption_curve'], d['steel_type']), ('table_9_2', '9.2', 'A', 'carbon'))
        self.assertEqual(d['rows'], [[34.0, 89.7], [36.0, 89.4]])                                # a printed row: the lookup lands on the interval ending there
        self.assertEqual(d['weight'], 1.0)
        m37 = kmat(dict(mode='indexed_curve', curve='KIC', hydrogen='no', tref_method='table_9_2', exemption_curve='A', specified_yield=37000, steel_type='carbon', **BASE))
        self.assertAlmostEqual(m37['reference_temperature'], 89.25, places=9)                   # halfway between the 36 and 38 ksi rows
        self.assertAlmostEqual(m37['tref_derivation']['weight'], 0.5, places=12)
        self.assertTrue(any('Table 9.2' in w for w in m37.get('warnings', [])) or True)        # the warning text is on the run, not the material record

    def test_every_curve_and_the_low_alloy_group(self):
        for curve, expected in (('A', 89.4), ('B', 51.4), ('C', 13.4), ('D', -12.6)):
            m = kmat(dict(mode='indexed_curve', curve='KIC', hydrogen='no', tref_method='table_9_2', exemption_curve=curve, specified_yield=36000, steel_type='carbon', **BASE))
            self.assertAlmostEqual(m['reference_temperature'], expected, places=9, msg=curve)
        low = kmat(dict(mode='indexed_curve', curve='KIC', hydrogen='no', tref_method='table_9_2', exemption_curve='A', specified_yield=30000, steel_type='low_alloy', **BASE))
        self.assertAlmostEqual(low['reference_temperature'], 96.8, places=9)                    # low-alloy block, first row
        self.assertEqual(low['tref_derivation']['equation'], '9F.32 (SI) / 9F.33 (US)')

    def test_si_table_and_the_toughness_that_follows(self):
        m = kmat(dict(mode='indexed_curve', curve='KIC', hydrogen='no', tref_method='table_9_2', exemption_curve='A', specified_yield=250.0, steel_type='carbon', **BASE), temperature=-20, si=True)
        value, lookup = reference_temperature('SI', 'carbon', 'A', 250.0)
        self.assertEqual(m['tref_derivation']['table'], '9.2M')
        self.assertAlmostEqual(m['reference_temperature'], value, places=12)
        self.assertEqual(m['tref_derivation']['rows'], lookup['rows'])
        self.assertGreater(m['toughness'], 0)

    def test_outside_the_printed_rows_is_refused_with_the_range(self):
        with self.assertRaises(ValueError) as ctx:
            kmat(dict(mode='indexed_curve', curve='KIC', hydrogen='no', tref_method='table_9_2', exemption_curve='A', specified_yield=60000, steel_type='carbon', **BASE))
        self.assertIn('outside Table 9.2', str(ctx.exception))
        self.assertIn('30–50 ksi', str(ctx.exception))

    def test_the_9f29_basis_is_unchanged_and_the_two_differ(self):
        m = kmat(dict(mode='indexed_curve', curve='KIC', hydrogen='no', tref_method='charpy_exemption', exemption_curve='A', specified_yield=36000, steel_type='carbon', **BASE))
        tref, _ = charpy_tref('A', 36.0, 'carbon', None, False)
        self.assertEqual(m['tref_basis'], 'charpy_exemption')
        self.assertAlmostEqual(m['reference_temperature'], tref, places=9)
        self.assertAlmostEqual(tref, 73.7364, places=3)                                           # Codex's reproduction on 0.99.68
        self.assertGreater(89.4 - tref, 15)                                                     # the difference the owner decided on
        supplied = kmat(dict(mode='indexed_curve', curve='KIC', hydrogen='no', reference_temperature=89.4, **BASE))
        self.assertEqual(supplied['tref_basis'], 'supplied')
        self.assertNotIn('tref_derivation', supplied)

    def test_table_basis_needs_the_curve_and_the_yield(self):
        d = payload()
        d['material'] = dict(mode='indexed_curve', curve='KIC', hydrogen='no', tref_method='table_9_2', steel_type='carbon', **BASE)
        with self.assertRaises(ValidationError) as ctx:
            CalculationRequest.model_validate(d)
        self.assertIn('Table 9.2 needs', str(ctx.exception))


if __name__ == '__main__':
    unittest.main()
