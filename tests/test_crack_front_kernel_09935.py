"""0.99.35 (EDR-H74): the 9B.14.4 / 9B.14.5(c) interior crack-front kernel as adopted by the owner's decision of 24 October 2026
(Eq. 9B.291 with M2 = (3 − M1)/3, Eq. 9B.288 with 910 for the ηz coefficient).

Expected values are computed here independently of backend/ffs/weight_function.py: the exact moments of the weight functions 9B.298/9B.299
by polynomial integration after the substitutions x = z(1 − u²) and x = z(1 + v²) (a = 1), and the PTB-14:2023 Example 9.7 values at 45°
(printed 9-39/9-40, PDF 395–396)."""
import math
import unittest
from fractions import Fraction

from backend.ffs import weight_function as wf


def exact_moment(n, m1, m2, m3, m4, z, q):
    """G_n = sqrt(Q/π)·∫ x^n h dx with a = 1: 2√(Qz)/π·[δ∫_0^1 (z(1−u²))^n (1 + M1u² + M2u⁴) du + ω∫_0^η (z(1+v²))^n (1 + M3v + M4v²) dv]."""
    eta = math.sqrt(1/z - 1)
    p1 = p2 = 0.0
    for k in range(n + 1):                                   # binomial expansion of (1 ∓ s²)^n
        c = math.comb(n, k)*(-1)**k
        p1 += c*(Fraction(1, 2*k + 1) + m1*Fraction(1, 2*k + 3) + m2*Fraction(1, 2*k + 5))
        c2 = math.comb(n, k)
        p2 += c2*(eta**(2*k + 1)/(2*k + 1) + m3*eta**(2*k + 2)/(2*k + 2) + m4*eta**(2*k + 3)/(2*k + 3))
    return 2*math.sqrt(q*z)/math.pi*z**n*(math.sqrt(1 + z)*float(p1) + math.sqrt(1 - z)*p2)


CASES = [(1.0921, 0.5202, 1.5189), (0.6, 0.12, 1.2), (2.0, 1.6, 3.0), (1.15, 0.6, 1.0), (0.4, 0.08, 1.0)]
ANGLES = [0.5, 2, 10, 20, 30, 45, 60, 70, 80, 88, 89.5]


class AdoptedKernelTests(unittest.TestCase):
    def test_moments_reproduce_g0_g1_and_equal_g2_g4(self):
        worst = 0.0
        for g0, g1, q in CASES:
            for deg in ANGLES:
                m = wf.crack_front_coefficients(g0, g1, q, math.radians(deg))
                self.assertAlmostEqual(m['m2'], (3 - m['m1'])/3, places=14)                         # 9B.291 as adopted
                moments = [exact_moment(n, m['m1'], m['m2'], m['m3'], m['m4'], m['z'], q) for n in range(5)]
                expected = [g0, g1, *wf.g2_g4_at_phi(m, q)]
                worst = max(worst, max(abs(a - b) for a, b in zip(moments, expected)))
        # the moments recover the reference loads and the closed forms; exactness is limited only by cancellation in M3·η, M4 near 90°
        self.assertLess(worst, 1e-7)

    def test_stable_near_both_ends_against_60_digit_values(self):
        # 60-digit evaluations of the adopted printed arrangement (docs/evidence/crack-front-stable-form-20261024.py), G0 = 1.0921, G1 = 0.5202, Q = 1.5189
        reference = {89.9999: [0.323730786661, 0.220226741316, 0.154505405992], 0.0001: [0.242732853681, 0.140348751387, 0.0914117609874]}
        for deg, values in reference.items():
            m = wf.crack_front_coefficients(1.0921, 0.5202, 1.5189, math.radians(deg))
            for got, want in zip(wf.g2_g4_at_phi(m, 1.5189), values):
                self.assertAlmostEqual(got, want, places=8)

    def test_g4_diverges_at_the_deepest_point_with_the_printed_909(self):
        # The G42 bracket (819 + k + 1040 + 1248 + 1664 − 5681 at z = 1) vanishes only for k = 910; with 909 G4 grows without bound as φ → π/2.
        self.assertEqual(819 + 910 + 1040 + 1248 + 1664 - 9009 + 3328, 0)
        near = math.radians(89.99)
        printed = wf.crack_front_coefficients(1.0921, 0.5202, 1.5189, near, form='as_printed')
        adopted = wf.crack_front_coefficients(1.0921, 0.5202, 1.5189, near)
        self.assertGreater(abs(wf.g2_g4_at_phi(printed, 1.5189)[2]), 100)
        self.assertLess(abs(wf.g2_g4_at_phi(adopted, 1.5189)[2] - 0.15450541), 1e-6)

    def test_printed_m2_fails_the_reference_loads(self):
        m = wf.crack_front_coefficients(1.0921, 0.5202, 1.5189, math.pi/4, form='as_printed')
        self.assertAlmostEqual(m['m2'], (m['m1'] - 3)/3, places=14)
        ratio0 = exact_moment(0, m['m1'], m['m2'], m['m3'], m['m4'], m['z'], 1.5189)/1.0921
        self.assertAlmostEqual(ratio0, 0.6493, places=3)                                               # the 2021 printing recovers 65 % of G0

    def test_ptb14_example_9_7_at_45_degrees(self):
        # G0, G1 at 45° from the example's rounded A0/A1 rows (PDF 393), Q = 1.5189 (printed 9-38); the example prints M1 = −0.3327, M3 = −0.7720,
        # G2 = 0.3094, G3 = 0.1993, G4 = 0.1339 (printed 9-39/9-40). Its rounding cannot separate 909 from 910 in G4.
        q = 1 + 1.464*(4/7.5)**1.65
        m = wf.crack_front_coefficients(1.09211984375, 0.52019171875, q, math.pi/4)
        self.assertAlmostEqual(m['m1'], -0.3327, places=4); self.assertAlmostEqual(m['m3'], -0.7720, places=4)
        for got, printed in zip(wf.g2_g4_at_phi(m, q), (0.3094, 0.1993, 0.1339)):
            self.assertAlmostEqual(got, printed, places=4)

    def test_endpoints_keep_the_dedicated_9b_14_3_forms(self):
        for phi in (0.0, math.pi/2):
            with self.assertRaisesRegex(ValueError, '0 < φ < π/2'):
                wf.crack_front_coefficients(1.0, 0.5, 1.5, phi)


if __name__ == '__main__':
    unittest.main()
