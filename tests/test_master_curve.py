"""9F.4.3 Master Curve toughness (supplied 2021 PDF 882–888)."""
import copy
import math
import unittest

from types import SimpleNamespace
from backend.ffs.master_curve import C_T0, charpy_t28, master_curve_kjc, option_a_t0, t0_from_charpy_reference, t0_from_toughness_test
from backend.ffs.models import CalculationRequest
from backend.ffs.applicability import evaluate_applicability
from test_manual_fad import payload, run, to_si


def material(**values):
    return {'mode': 'master_curve', 'reference_temperature': 0, 'reference_source': 'ASTM E1921 report 7',
            'applicability_note': 'Ferritic plate, no service degradation', **values}


class EquationTests(unittest.TestCase):
    def test_kjc_by_hand_and_the_median_notes(self):
        # Eq. 9F.85: T = 50 °F, T0 = 0, Pf = 0.05, L = 3.2 in.
        expected = 18.2 + (9.9+70.1*math.exp(0.53))*(math.log(1/0.95)/3.2)**0.25
        self.assertAlmostEqual(master_curve_kjc(50, 0, 0.05, 3.2, False)[0], expected, places=12)
        # Eq. 9F.84 at T = T0, Pf = 0.5, L = 25 mm: about 100 MPa√m (PDF 883 note).
        self.assertAlmostEqual(master_curve_kjc(0, 0, 0.5, 25, True)[0], 20+88*math.log(2)**0.25, places=12)
        self.assertAlmostEqual(master_curve_kjc(0, 0, 0.5, 25, True)[0], 100, delta=0.5)
        self.assertAlmostEqual(master_curve_kjc(0, 0, 0.5, 1, False)[0], 91, delta=0.5)   # 91 ksi√in for 1 in

    def test_length_cap_probability_and_temperature_trends(self):
        long_crack = master_curve_kjc(50, 0, 0.05, 10, False)
        self.assertEqual(long_crack[1], 4.0)                                              # Eq. 9F.83: L ≤ 4 in
        self.assertEqual(long_crack[0], master_curve_kjc(50, 0, 0.05, 4, False)[0])
        self.assertEqual(master_curve_kjc(20, 0, 0.05, 200, True)[1], 100.0)               # L ≤ 100 mm
        values = [master_curve_kjc(50, 0, p, 2, False)[0] for p in (0.01, 0.05, 0.5, 0.95)]
        self.assertEqual(values, sorted(values))
        self.assertLess(master_curve_kjc(-50, 0, 0.05, 2, False)[0], master_curve_kjc(50, 0, 0.05, 2, False)[0])
        self.assertLess(master_curve_kjc(50, 0, 0.05, 4, False)[0], master_curve_kjc(50, 0, 0.05, 1, False)[0])  # size effect

    def test_option_a_t0_constants_and_unit_consistency(self):
        self.assertAlmostEqual(option_a_t0('B', 'low', 38000, False)[0], -40.2+1.1899*38, places=12)
        self.assertAlmostEqual(option_a_t0('A', 'high', 262, True)[0], -14.8+0.1021*262, places=12)
        self.assertEqual(option_a_t0('C', 'high', 262, True)[1], ['9F.57', '9F.59'])
        for sulfur, curves in C_T0.items():
            for curve, (c_si, c_us) in curves.items():
                self.assertAlmostEqual(c_si*9/5+32, c_us, delta=0.2, msg=(sulfur, curve))  # printed °C/°F pairs agree


class EngineTests(unittest.TestCase):
    def test_kmat_follows_the_master_curve_and_enters_kr(self):
        data = payload(); data['material'] = material()
        result = run(data)
        expected = (18.2 + (9.9+70.1*math.exp(0.0106*50))*(math.log(1/0.95)/3.2)**0.25)*1000
        self.assertAlmostEqual(result['material']['toughness'], expected, places=6)
        self.assertEqual(result['material']['crack_front_length'], 3.2)
        point = result['fad']['points'][0]
        self.assertAlmostEqual(point['kr'], (result['points'][0]['kp']+point['phi']*result['points'][0]['k_sr'])/(expected/1000), places=10)
        row = next(c for c in result['applicability']['checks'] if c['id'] == 'scope_material_family')
        self.assertEqual(row['status'], 'requires_review')

    def test_upper_shelf_cap_and_override(self):
        hot = payload(); hot['inputs']['temperature'] = 300; hot['material'] = material()
        capped = run(hot)['material']
        self.assertTrue(capped['cap_applied']); self.assertEqual(capped['toughness'], 100000.0)
        hot['material'] = material(upper_shelf_toughness=150000)
        override = run(hot)['material']
        self.assertEqual(override['upper_shelf_toughness'], 150000); self.assertIn('engineering review', override['cap_basis'])

    def test_option_a_in_a_request_and_us_si_printed_equations(self):
        data = payload(); data['material'] = material(t0_method='exemption_curve', reference_temperature=None,
                                                         exemption_curve='B', sulfur='low', specified_yield=38000)
        result = run(data)['material']
        self.assertAlmostEqual(result['reference_temperature'], -40.2+1.1899*38, places=12)
        self.assertEqual(result['t0_equations'], ['9F.55', '9F.56'])
        us = payload(); us['material'] = material()
        si = to_si(payload()); si['material'] = material(reference_temperature=-160/9)  # 0 °F in °C
        k_us = run(us)['material']['toughness']; k_si = run(si)['material']['toughness']
        # Separate printed SI and US equations: close but not identical.
        from backend.ffs.units import MPA_ROOT_M_PER_PSI_ROOT_IN
        ratio = k_si/(k_us*MPA_ROOT_M_PER_PSI_ROOT_IN)                       # display units: MPa√m and psi√in
        self.assertNotEqual(ratio, 1); self.assertAlmostEqual(ratio, 1, delta=0.02)

    def test_validation(self):
        for bad in [material(reference_temperature=None), material(probability=0), material(probability=1),
                    material(t0_method='exemption_curve', exemption_curve='A')]:
            data = payload(); data['material'] = bad
            with self.assertRaises(Exception):
                CalculationRequest.model_validate(data)



def charpy(**values):
    base = dict(cv=15, cv_temperature=0, specified_yield=38000, cv_lower_shelf=None, cv_upper_shelf=None, shear_area=None,
                microstructure='ferritic', sulfur='low', tanh_c=None)
    return SimpleNamespace(**{**base, **values})


def tests(**values):
    base = dict(test_input='k', test_temperature=0, test_toughness=80, test_thickness=1, test_j=None, test_modulus=None,
                test_poisson=0.3, test_ctod=None, test_m=None, test_yield=None, test_tensile=None)
    return SimpleNamespace(**{**base, **values})


class CharpyOptionTests(unittest.TestCase):
    def test_option_b_us_by_hand_both_beta_branches(self):
        lower = 1.84+0.738*(38/66.7)**2; upper = 147.6; c = 61+38/2.83-147.6/5.86              # Eqs. 9F.61, 9F.65, 9F.69
        for cv, beta in [(15, 1.0), (40, 0.25)]:
            t20, detail, equations, _ = charpy_t28(charpy(cv=cv), False)
            expected = 0 - beta*c*math.log((cv-lower)*(upper-20)/((20-lower)*(upper-cv)))   # Eq. 9F.71
            self.assertAlmostEqual(t20, expected, places=10); self.assertEqual(detail['beta'], beta)
            self.assertEqual(equations, ['9F.61', '9F.65', '9F.69', '9F.71'])
        t0, equation = t0_from_charpy_reference(18, 38000, 147.6, False)
        self.assertAlmostEqual(t0, 18-142+38/0.725-147.6/24.2+32.4, places=10); self.assertEqual(equation, '9F.75')

    def test_option_b_si_shear_area_duplex_and_upper_shelf_only(self):
        t28, detail, equations, _ = charpy_t28(charpy(cv=20, specified_yield=262, shear_area=30), True)
        self.assertAlmostEqual(detail['cv_upper_shelf'], 20/(0.05+0.95*0.3**0.72), places=10)    # Eq. 9F.62
        self.assertAlmostEqual(detail['cv_lower_shelf'], 2.5+(262/460)**2, places=12)           # Eq. 9F.60
        self.assertAlmostEqual(detail['tanh_c'], 34+262/35.1-detail['cv_upper_shelf']/14.3, places=10)  # Eq. 9F.68
        self.assertIn('9F.70', equations)
        duplex = charpy_t28(charpy(cv=20, specified_yield=262, shear_area=30, microstructure='duplex'), True)[1]
        self.assertAlmostEqual(duplex['cv_upper_shelf'], 20/(0.05+0.95*0.3**2), places=10)        # Eq. 9F.63
        top, detail, equations, notes = charpy_t28(charpy(cv=210, cv_temperature=20, specified_yield=262, sulfur='low'), True)
        self.assertEqual(equations[-1], '9F.72')                                                 # cv ≥ 200 J upper shelf
        self.assertAlmostEqual(top, 20-(detail['tanh_c']/4)*math.log(19*(200-28)/28), places=10)
        with self.assertRaisesRegex(ValueError, 'lower shelf'):
            charpy_t28(charpy(cv=2), False)
        notes = charpy_t28(charpy(cv=8), False)[3]
        self.assertTrue(any('13.5 J' in n for n in notes))
        notes = charpy_t28(charpy(cv=60, cv_upper_shelf=160), False)[3]
        self.assertTrue(any('not validated' in n for n in notes))

    def test_option_b_recovers_an_exact_tanh_curve_when_c_is_known(self):
        # Independent model: CV(T) = LS + (US − LS)/2·[1 + tanh((T − Tm)/C)]; its exact T28 inverts the tanh.
        lower, upper, c, tm = 3.0, 180.0, 30.0, -10.0
        y = 2*(28-lower)/(upper-lower)-1; exact = tm + c*math.atanh(y)
        for t in (-40, -20, 0, 15):
            cv = lower+(upper-lower)/2*(1+math.tanh((t-tm)/c))
            t28 = charpy_t28(charpy(cv=cv, cv_temperature=t, cv_lower_shelf=lower, cv_upper_shelf=upper, tanh_c=c, specified_yield=262), True)[0]
            self.assertAlmostEqual(t28, exact, places=9)

    def test_option_d_k_j_ctod_and_size_adjustment(self):
        t0, detail, equations = t0_from_toughness_test(tests(), False)
        self.assertAlmostEqual(t0, -(1/0.0106)*math.log((80-27)/64), places=10); self.assertEqual(equations, ['9F.80', '9F.82'])
        thick = t0_from_toughness_test(tests(test_thickness=2), False)[1]
        self.assertAlmostEqual(thick['size_adjusted_toughness'], 18.2+(80-18.2)*2**0.25, places=12)   # Eq. 9F.80
        j = t0_from_toughness_test(tests(test_input='j', test_j=50, test_modulus=207000, test_thickness=25, test_toughness=None), True)
        k = math.sqrt(0.05*207000/(1-0.09))                                                       # Eq. 9F.76, J in MPa·m
        self.assertAlmostEqual(j[1]['test_toughness'], k, places=10)
        self.assertAlmostEqual(j[0], -(1/0.0190)*math.log((k-30)/70), places=10)                  # Eq. 9F.81
        ctod = t0_from_toughness_test(tests(test_input='ctod', test_ctod=0.004, test_m=1.5, test_yield=40000, test_tensile=70000,
                                            test_modulus=29e6, test_toughness=None), False)
        self.assertAlmostEqual(ctod[1]['test_toughness'], math.sqrt(1.5*55000*29e6*0.004/0.91)/1000, places=10)  # Eqs. 9F.77/78
        with self.assertRaisesRegex(ValueError, 'median floor'):
            t0_from_toughness_test(tests(test_toughness=25), False)

    def test_options_in_requests(self):
        for extra, equations in [(dict(t0_method='cvn_single', cv=15, cv_temperature=0, specified_yield=38000, sulfur='low'),
                                  ['9F.61', '9F.65', '9F.69', '9F.71', '9F.75']),
                                 (dict(t0_method='cvn_t28', t_reference=-20, cv_upper_shelf=100, specified_yield=38000), ['9F.75']),
                                 (dict(t0_method='toughness_tests', test_temperature=0, test_toughness=80, test_thickness=1), ['9F.80', '9F.82'])]:
            data = payload(); data['material'] = material(reference_temperature=None, **extra)
            self.assertEqual(run(data)['material']['t0_equations'], equations)
        for bad in [dict(t0_method='cvn_single', cv=15), dict(t0_method='cvn_t28', t_reference=0),
                    dict(t0_method='toughness_tests', test_input='j', test_temperature=0, test_thickness=1, test_j=50)]:
            data = payload(); data['material'] = material(reference_temperature=None, **bad)
            with self.assertRaises(Exception):
                CalculationRequest.model_validate(data)


if __name__ == '__main__':
    unittest.main()
