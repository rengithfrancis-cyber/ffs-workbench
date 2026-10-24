"""0.99.33 (EDR-H72): the issued 2023 errata to API 579-1/ASME FFS-1:2021 (record 23-879, Errata 1, D.A. Osage, 19 July 2023,
version 4). Expected values are written from the errata's corrected equations, read from rendered pages 10, 11, 21 and 24, not from
the application's functions."""
import math
import unittest

from backend.ffs import ENGINE_VERSION
from backend.ffs.source_registry import ERRATA_SOURCES, GOVERNING_SOURCE
from backend.ffs.t0_shifts import J_VINTAGE
from backend.ffs.toughness_9f import subsize_charpy
from backend.ffs.weight_function import plate_closed_form_coefficients


class Errata23879Tests(unittest.TestCase):
    def test_eq_9b_56_and_9b_69_corrected(self):
        """Items 7 and 8: B2 cubic coefficient 5.3462 and γ = 0.976770 − 0.131975(a/t) + 0.484875(a/t)²."""
        for a, c, t in ((0.4, 1.0, 1.0), (0.2, 0.25, 1.0), (0.79, 0.8, 1.0)):
            ac, at = a/c, a/t
            k = plate_closed_form_coefficients(a, c, t)
            q = 1 + 1.464*ac**1.65
            b0 = 1.10190 - 0.019863*ac - 0.043588*ac**2
            b1 = 4.32489 - 14.9372*ac + 19.4389*ac**2 - 8.52318*ac**3
            b2 = -3.03329 + 9.96083*ac - 12.582*ac**2 + 5.3462*ac**3
            y0 = b0 + b1*at**2 + b2*at**4
            y1 = (0.456128 - 0.114206*ac - 0.046523*ac**2) + (3.022 - 10.8679*ac + 14.94*ac**2 - 6.8537*ac**3)*at**2 \
                + (-2.28655 + 7.88771*ac - 11.0675*ac**2 + 5.16354*ac**3)*at**4
            m1 = math.pi/math.sqrt(2*q)*(4*y0 - 6*y1) - 24/5
            self.assertAlmostEqual(k['deepest']['m1'], m1, places=12)
            self.assertAlmostEqual(k['deepest']['m3'], 2*(math.pi/math.sqrt(2*q)*y0 - m1 - 4), places=12)
            f0 = (1.14326 + 0.0175996*at + 0.501001*at**2)*ac**(0.458320 - 0.102985*at - 0.398175*at**2)
            f1 = (0.976770 - 0.131975*at + 0.484875*at**2)*ac**(0.448863 - 0.173295*at - 0.267775*at**2)
            self.assertAlmostEqual(k['surface']['m1'], math.pi/math.sqrt(4*q)*(30*f1 - 18*f0) - 8, places=12)
            self.assertAlmostEqual(k['surface']['m2'], math.pi/math.sqrt(4*q)*(60*f0 - 90*f1) + 15, places=12)

    def test_subsize_shift_is_positive(self):
        """Item 16: T_shift = −92.52·ln[2(2.54·t_ss)^0.25 − 1] °F and −51.4·ln[2(t_ss/10)^0.25 − 1] °C; Eq. 9F.1 unchanged."""
        us = subsize_charpy(30, 0, 0.125, False)
        self.assertAlmostEqual(us['t_shift'], 63.89073039147623, places=9)
        self.assertAlmostEqual(us['tt_std'], 63.89073039147623, places=9)
        self.assertAlmostEqual(us['cv_std'], 94.48818897637796, places=9)
        si = subsize_charpy(30, 0, 3.175, True)
        self.assertAlmostEqual(si['t_shift'], -51.4*math.log(2*(0.3175)**0.25 - 1), places=12)
        self.assertGreater(si['t_shift'], 0)
        self.assertAlmostEqual(si['t_shift']*1.8, us['t_shift'], delta=0.1)          # the two printed constants agree within rounding
        self.assertAlmostEqual(subsize_charpy(30, 0, 10.0, True)['t_shift'], 0.0, places=12)   # a full-size specimen has no shift
        with self.assertRaises(ValueError):
            subsize_charpy(30, 0, 0.6, True)                                         # 2(t/10)^0.25 − 1 ≤ 0: logarithm undefined

    def test_post_1990_j_default(self):
        """Item 19: post 1990 J = 100; the other vintages unchanged."""
        self.assertEqual(J_VINTAGE, {'post_1990': 100.0, '1975_1990': 146.0, 'pre_1975': 230.0})

    def test_errata_source_is_registered(self):
        e = ERRATA_SOURCES[0]
        self.assertEqual(e['sha256'], 'c157363b903ac77e78ae6e276aa2ec5fa54c96dac0c038d265eaa425964ee873')
        self.assertEqual(GOVERNING_SOURCE['errata'], e['id'])
        self.assertEqual(GOVERNING_SOURCE['publication_status'], 'unverified')        # the errata does not verify the base PDF
        self.assertEqual({k for k, v in e['dispositions'].items() if v.startswith('applied')}, {'7', '8', '16', '17', '19'})
        self.assertEqual(ENGINE_VERSION, '0.62.0')


if __name__ == '__main__':
    unittest.main()
