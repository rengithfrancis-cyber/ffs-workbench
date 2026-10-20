"""Annex 9D.1–9D.6 (0.98.13): Table 9D.1/9D.1M against the printed values, the heat-input classes of Eqs. 9D.5/9D.6 at the printed thresholds,
the effective yield (9D.1/9D.2), the PWHT values (9D.3/9D.4), the girth distributions and their attenuation (9D.7–9D.21), the seam
distributions (9D.22–9D.27), and the 9D.2.7 / 9D.2.8 route recorded for a polynomial residual profile (EDR-C124; PDF 820–826, 841–842)."""
import sys
import unittest

from backend.ffs import residual_9d as r9d
from backend.ffs.models import Annex9DResidual, CalculationRequest, PolynomialProfile

sys.path.insert(0, 'tests')
from test_manual_fad import run as engine_run                      # noqa: E402
from test_pressure_solution import full_pressure                   # noqa: E402

PRINTED_US = {'SMAW': (28.7, 46.7, 23.9, 33.8), 'SAW': (31.0, 49.3, 27.4, 48.8), 'GTAW': (12.7, 25.4, 12.7, 24.0), 'GMAW': (9.9, 18.3, 9.9, 18.3)}      # PDF 841
PRINTED_SI = {'SMAW': (1130, 1840, 940, 1330), 'SAW': (1220, 1940, 1080, 1920), 'GTAW': (500, 1000, 500, 944), 'GMAW': (390, 720, 390, 720)}         # PDF 842


def option(**values):
    return Annex9DResidual.model_validate({'weld': 'circumferential_girth', 'yield_strength': 38000, 'source': 'WPS-12',
                                          'applicability_note': 'As-welded girth weld', **values})


class DataAndHeatInputTests(unittest.TestCase):
    def test_table_9d_1_and_9d_1m_match_the_printed_tables(self):
        self.assertEqual(r9d.TABLE_9D_1['US'], PRINTED_US); self.assertEqual(r9d.TABLE_9D_1['SI'], PRINTED_SI)
        for process in PRINTED_US:
            for i, (material, bound) in enumerate((('ferritic', 'average'), ('ferritic', 'upper_bound'), ('austenitic', 'average'), ('austenitic', 'upper_bound'))):
                self.assertEqual(r9d.table_9d_1(process, material, bound, False), PRINTED_US[process][i])
                self.assertEqual(r9d.table_9d_1(process, material, bound, True), PRINTED_SI[process][i])
        # Table note 1 reproduced by Eq. 9D.6: SMAW carbon-steel average 115 A × 25 V at 6 in/min = 0.06·115·25/6 = 28.75 kJ/in (printed 28.7).
        self.assertAlmostEqual(0.06*115*25/6, 28.75, places=9)
        self.assertAlmostEqual(115*25/2.5, 1150, places=9)          # note 1 in SI: 2.5 mm/s → 1150 J/mm (printed 1130; the printed values are rounded conversions)

    def test_eqs_9d_5_9d_6_classes_at_the_printed_thresholds(self):
        # US: q/t in kJ/in²; high above 77.4, low at or below 32.3 (9D.5.1(b)).
        for q, cls in ((77.41, 'high'), (77.4, 'medium'), (32.31, 'medium'), (32.3, 'low'), (10.0, 'low')):
            got, rec = r9d.heat_input_class(option(heat_input_rate=q, direction='perpendicular'), 1.0, False)
            self.assertEqual(got, cls, q); self.assertEqual(rec['heat_input_thresholds'], {'high_above': 77.4, 'low_at_or_below': 32.3, 'unit': 'kJ/in²'})
        for q, cls in ((120.05, 'high'), (119.95, 'medium'), (50.05, 'medium'), (49.95, 'low')):
            got, _ = r9d.heat_input_class(option(heat_input_rate=q, direction='perpendicular'), 1/25.4, True)     # t = 1 mm (to float roundoff)
            self.assertEqual(got, cls, q)
        # Austenitic welds take the low distribution for medium heat input (9D.5.1(b)(2)).
        self.assertEqual(r9d.heat_input_class(option(heat_input_rate=60.0, weld_material='austenitic', direction='perpendicular'), 1.0, False)[0], 'low')
        # Eq. 9D.5 / 9D.6 by hand.
        _, rec = r9d.heat_input_class(option(arc_current=200, arc_voltage=24, travel_speed=4, direction='perpendicular'), 10/25.4, True)
        self.assertAlmostEqual(rec['heat_input_rate'], 200*24/4, places=9); self.assertEqual(rec['heat_input_equation'], '9D.5')
        _, rec = r9d.heat_input_class(option(arc_current=200, arc_voltage=24, travel_speed=9, direction='perpendicular'), 1.0, False)
        self.assertAlmostEqual(rec['heat_input_rate'], 0.06*200*24/9, places=9); self.assertEqual(rec['heat_input_equation'], '9D.6')
        # Distribution polynomials as printed (Eqs. 9D.7–9D.9).
        self.assertEqual(r9d.GIRTH_PERPENDICULAR['high'][0], (1.00, -0.22, -3.06, 1.88, 0.0))
        self.assertEqual(r9d.GIRTH_PERPENDICULAR['medium'][0], (1.00, -4.43, 13.53, -16.93, 7.03))
        self.assertEqual(r9d.GIRTH_PERPENDICULAR['low'][0], (1.00, -6.80, 24.30, -28.68, 11.18))


class DistributionTests(unittest.TestCase):
    def test_effective_yield_pwht_and_seam_equations(self):
        self.assertEqual(r9d.residual_yield(option(), False), (48000.0, 'Eq. 9D.2: σys_r = σys + 10 ksi.'))
        si = r9d.residual_yield(Annex9DResidual.model_validate({'weld': 'longitudinal_seam', 'yield_strength': 262, 'source': 's', 'applicability_note': 'a'}), True)
        self.assertAlmostEqual(si[0], (262 + 69)/r9d.MPA_PER_PSI, places=6); self.assertIn('9D.1', si[1])
        self.assertEqual(r9d.residual_yield(option(yield_basis='actual'), False)[0], 38000.0)
        seam_perp, rec = r9d.annex_9d_profile(Annex9DResidual.model_validate({'weld': 'longitudinal_seam', 'yield_strength': 38000, 'source': 's', 'applicability_note': 'a'}), 1.0, False)
        self.assertEqual(seam_perp, [48000*v for v in (1.230, -9.269, 17.641, -8.660, 0.0)]); self.assertEqual(rec['equations'], ['9D.22'])         # 9D.22
        seam_par, rec = r9d.annex_9d_profile(Annex9DResidual.model_validate({'weld': 'longitudinal_seam', 'direction': 'parallel', 'yield_strength': 38000, 'source': 's', 'applicability_note': 'a'}), 1.0, False)
        self.assertEqual(seam_par, [48000, 0, 0, 0, 0]); self.assertEqual(rec['equations'], ['9D.25']); self.assertEqual(rec['clause'], '9D.6.2')     # 9D.25
        for direction, factor, eq in (('perpendicular', 0.2, '9D.3'), ('parallel', 0.3, '9D.4')):
            vec, rec = r9d.annex_9d_profile(option(condition='pwht_uniform', direction=direction), 1.0, False)
            self.assertEqual(vec, [factor*48000, 0, 0, 0, 0]); self.assertIn(eq, rec['equations'][0]); self.assertEqual(rec['attenuation'], 1.0)
        # Seam attenuation: perpendicular to zero at 2w (9D.24), parallel to zero at 1.5w (9D.27).
        self.assertAlmostEqual(r9d.attenuation('longitudinal_seam', 1.0, 1.5, 'perpendicular')[0], 0.5, places=12)
        self.assertAlmostEqual(r9d.attenuation('longitudinal_seam', 1.0, 1.25, 'parallel')[0], 0.5, places=12)
        self.assertEqual(r9d.attenuation('longitudinal_seam', 1.0, 2.0, 'perpendicular')[0], 0.0)

    def test_girth_parallel_by_thickness_and_perpendicular_attenuation_branches(self):
        # Eqs. 9D.14–9D.19 with t* = t·Cul (mm): σi = σys_r (t* ≤ 15), linear to zero over 15–85 mm, zero beyond.
        for t_mm, factor, eq in ((10, 1.0, '9D.16'), (50, 1 - 0.0143*35, '9D.17'), (100, 0.0, '9D.18')):
            inside, equation, t_star = r9d.girth_inside_value(48000, t_mm/25.4)
            self.assertAlmostEqual(inside, 48000*factor, places=6); self.assertEqual(equation, eq); self.assertAlmostEqual(t_star, t_mm, places=9)
        vec, rec = r9d.annex_9d_profile(option(direction='parallel'), 50/25.4, False)
        self.assertAlmostEqual(vec[0] + vec[1], 48000, places=6)                                                     # σo = σys_r at x = t (9D.15)
        self.assertEqual(rec['equations'], ['9D.14', '9D.15', '9D.17', '9D.19'])
        self.assertAlmostEqual(r9d.attenuation('circumferential_girth', 1.0, 1.25, 'parallel')[0], 0.5, places=12)   # 9D.21: zero at 1.5w
        # 9D.5.1(c): thick wall (> 9.525 mm) linear to zero at 2√(rt); thin wall to −0.5σ at 2w (9D.12) then to zero at 2√(rt) (9D.13).
        r, w = 30.0, 1.0
        thick = 0.5                                                                                                   # 12.7 mm
        end = 2*(r*thick)**0.5
        self.assertEqual(r9d.girth_perpendicular_attenuation(w, 0.5, r, thick)[0], 1.0)
        self.assertAlmostEqual(r9d.girth_perpendicular_attenuation(w, (w + end)/2, r, thick)[0], 0.5, places=12)
        self.assertEqual(r9d.girth_perpendicular_attenuation(w, end, r, thick)[2], ['9D.11'])
        thin = 0.25                                                                                                   # 6.35 mm
        end = 2*(r*thin)**0.5
        self.assertAlmostEqual(r9d.girth_perpendicular_attenuation(w, 2*w, r, thin)[0], -0.5, places=12)
        self.assertEqual(r9d.girth_perpendicular_attenuation(w, 2*w, r, thin)[2], ['9D.12'])
        self.assertAlmostEqual(r9d.girth_perpendicular_attenuation(w, (2*w + end)/2, r, thin)[0], -0.25, places=12)
        self.assertEqual(r9d.girth_perpendicular_attenuation(w, end + 1, r, thin)[0], 0.0)
        with self.assertRaisesRegex(ValueError, 'mean radius'):
            r9d.girth_perpendicular_attenuation(w, 1.5, None, thick)


class AlternativeRouteTests(unittest.TestCase):
    def test_polynomial_residual_records_the_9d_2_7_or_9d_2_8_route(self):
        data = full_pressure()
        data['stress_profiles'] = {'residual': {'mode': 'polynomial', 'coefficients': [20000, -5000, 0, 0, 0], 'source': 'Weld simulation WS-7', 'basis': 'welding_simulation'}}
        rec = engine_run(data)['stress_profiles']['residual']
        self.assertEqual((rec['basis'], rec['basis_clause']), ('welding_simulation', '9D.2.8')); self.assertIn('conservatively', rec['basis_note'])
        data['stress_profiles']['residual'].update(basis='measurement')
        rec = engine_run(data)['stress_profiles']['residual']
        self.assertEqual((rec['basis'], rec['basis_clause']), ('measurement', '9D.2.7')); self.assertIn('documented', rec['basis_note'])
        del data['stress_profiles']['residual']['basis']
        rec = engine_run(data)['stress_profiles']['residual']
        self.assertNotIn('basis', rec)
        # The optional field is dropped from the serialized request when absent, so earlier records keep their shape and hash.
        self.assertNotIn('basis', CalculationRequest.model_validate(data).model_dump()['stress_profiles']['residual'])
        self.assertEqual(PolynomialProfile(coefficients=[1, 0, 0, 0, 0], source='s', basis='other').model_dump()['basis'], 'other')
        with self.assertRaises(ValueError):
            PolynomialProfile(coefficients=[1, 0, 0, 0, 0], source='s', basis='guess')


if __name__ == '__main__':
    unittest.main()
