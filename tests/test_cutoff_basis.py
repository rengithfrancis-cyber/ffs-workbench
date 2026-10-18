"""STEP 12.1 Lr cut-off by Figure 9.19 note 2, STEP 3 tensile strength, the Level 2 step order in reports, and the
9D.5.1(a) heat input from welding parameters (application 0.78.0)."""
import re
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.engine import calculate, request_record
from backend.ffs.models import Annex9DResidual, CalculationRequest, FadOptions
from backend.ffs.residual_9d import annex_9d_profile, heat_input_class
from test_pressure_solution import full_pressure
import test_fillet_engine as fw


def with_fad(**fad):
    body = full_pressure()
    body['fad'] = {**body['fad'], **fad}
    return body


class CutoffTests(unittest.TestCase):
    def test_entered_cutoff_keeps_the_record_shape_and_text(self):
        body = full_pressure()
        r = calculate(CalculationRequest(**body))
        self.assertEqual(r['fad']['lr_max'], 1.0); self.assertEqual(r['fad']['lr_max_basis'], 'entered')
        self.assertIn('Entered Lr cut-off 1', r['fad']['cutoff_basis'])
        record = request_record(CalculationRequest(**body))
        self.assertNotIn('lr_max_basis', record['fad']); self.assertNotIn('tensile_strength', record['fad'])

    def test_material_classes_and_flow_stress(self):
        for basis, expected in (('yield_plateau', 1.0), ('a508', 1.15), ('c_mn', 1.25), ('austenitic', 1.8), ('unknown', 1.0)):
            with self.subTest(basis=basis):
                extra = {} if basis == 'unknown' else {'cutoff_source': 'SA-516-70 plate, mill certificate'}
                r = calculate(CalculationRequest(**with_fad(lr_max_basis=basis, **extra)))
                self.assertAlmostEqual(r['fad']['lr_max'], expected); self.assertIn('Figure 9.19 note 2', r['fad']['cutoff_basis'])
        body = with_fad(lr_max_basis='flow_stress', tensile_strength=70000, cutoff_source='Mill certificate: σuts 70 ksi at 70 °F')
        r = calculate(CalculationRequest(**body))
        sy = body['inputs']['yield_strength']
        self.assertAlmostEqual(r['fad']['lr_max'], (sy + 70000)/(2*sy)); self.assertEqual(r['fad']['tensile_strength'], 70000)
        self.assertIn('σf = (σys + σuts)/2', r['fad']['cutoff_basis'])
        record = request_record(CalculationRequest(**body))
        self.assertEqual(record['fad']['lr_max_basis'], 'flow_stress'); self.assertEqual(record['fad']['tensile_strength'], 70000)
        # The envelope now extends past Lr = 1 for the recorded class; an Lr between 1 and the cap is inside the cut-off.
        self.assertGreater(r['fad']['lr_max'], 1.0)

    def test_refusals(self):
        with self.assertRaisesRegex(ValidationError, 'tensile strength'):
            FadOptions(lr_max_basis='flow_stress')
        with self.assertRaisesRegex(ValidationError, 'basis'):
            FadOptions(lr_max_basis='c_mn')
        with self.assertRaises(ValidationError):
            FadOptions(lr_max=1.2)


class HeatInputTests(unittest.TestCase):
    def option(self, **values):
        return Annex9DResidual.model_validate({'weld': 'circumferential_girth', 'direction': 'perpendicular', 'yield_strength': 38000,
                                               'source': 'WPS', 'applicability_note': 'as-welded', **values})

    def test_class_from_parameters_us_and_si(self):
        # Eq. 9D.6: q = 0.06·I·V/u kJ/in with u in in/min; 1 in plate: 0.06·600·30/35 = 30.9 kJ/in → q/t = 30.9 ≤ 32.3 → low.
        cls, rec = heat_input_class(self.option(arc_current=600, arc_voltage=30, travel_speed=35), 1.0, False)
        self.assertEqual(cls, 'low'); self.assertAlmostEqual(rec['heat_input_rate'], 0.06*600*30/35); self.assertEqual(rec['heat_input_equation'], '9D.6')
        # The same weld on a 0.5 in plate: q/t = 61.7 → medium (ferritic) or low (austenitic).
        self.assertEqual(heat_input_class(self.option(arc_current=600, arc_voltage=30, travel_speed=35), 0.5, False)[0], 'medium')
        cls, rec = heat_input_class(self.option(arc_current=600, arc_voltage=30, travel_speed=35, weld_material='austenitic'), 0.5, False)
        self.assertEqual(cls, 'low'); self.assertIn('austenitic', rec['heat_input_note'])
        # Eq. 9D.5 in SI: q = I·V/u J/mm with u in mm/s; 10 mm plate: 600·30/8 = 2250 J/mm → q/t = 225 > 120 → high.
        cls, rec = heat_input_class(self.option(arc_current=600, arc_voltage=30, travel_speed=8), 10/25.4, True)
        self.assertEqual(cls, 'high'); self.assertEqual(rec['heat_input_equation'], '9D.5'); self.assertEqual(rec['heat_input_unit'], 'J/mm')
        # q entered directly, replacing a stated class.
        cls, rec = heat_input_class(self.option(heat_input='low', heat_input_rate=80.0), 1.0, False)
        self.assertEqual(cls, 'high'); self.assertIn('replaced by the computed class', rec['heat_input_note'])
        vector, record = annex_9d_profile(self.option(arc_current=600, arc_voltage=30, travel_speed=35), 1.0, False)
        self.assertEqual(record['heat_input'], 'low'); self.assertIn('9D.6', record['equations']); self.assertIn('9D.9', record['equations'])

    def test_table_9d_1_by_process(self):
        # Table 9D.1 (kJ/in): SAW ferritic upper bound 49.3 on a 1 in plate → 49.3 kJ/in² → medium; GMAW average 9.9 → low.
        cls, rec = heat_input_class(self.option(welding_process='SAW', heat_input_bound='upper_bound'), 1.0, False)
        self.assertEqual((cls, rec['heat_input_rate'], rec['heat_input_bound']), ('medium', 49.3, 'upper_bound'))
        self.assertIn('Table 9D.1', rec['heat_input_basis'])
        self.assertEqual(heat_input_class(self.option(welding_process='GMAW'), 1.0, False)[0], 'low')
        # Table 9D.1M (J/mm): SMAW stainless average 940 on a 6 mm plate → 157 J/mm² → high (austenitic high stays high).
        cls, rec = heat_input_class(self.option(welding_process='SMAW', weld_material='austenitic'), 6/25.4, True)
        self.assertEqual((cls, rec['heat_input_rate']), ('high', 940))
        # Stainless SAW upper bound 1920 on a 25 mm plate → 76.8 → medium → low for austenitic.
        self.assertEqual(heat_input_class(self.option(welding_process='SAW', heat_input_bound='upper_bound', weld_material='austenitic'), 25/25.4, True)[0], 'low')
        with self.assertRaisesRegex(ValueError, 'Table 9D.1'):
            self.option(welding_process='SAW', heat_input_rate=20)
        with self.assertRaisesRegex(ValueError, 'welding process'):
            self.option(heat_input_bound='average')

    def test_parameter_refusals(self):
        with self.assertRaisesRegex(ValueError, 'together'):
            self.option(arc_current=600, arc_voltage=30)
        with self.assertRaisesRegex(ValueError, 'not both'):
            self.option(arc_current=600, arc_voltage=30, travel_speed=35, heat_input_rate=20)
        with self.assertRaisesRegex(ValueError, 'girth-weld'):
            Annex9DResidual.model_validate({'weld': 'longitudinal_seam', 'yield_strength': 38000, 'source': 's', 'applicability_note': 'n', 'heat_input_rate': 20})


class StepOrderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = TestClient(create_app(Path(self.tmp.name)/'steps.sqlite'))

    def tearDown(self):
        self.client.close(); self.tmp.cleanup()

    def report(self, body, name):
        saved = self.client.post('/api/assessments', json={**body, 'name': name})
        self.assertEqual(saved.status_code, 201, saved.text)
        html = self.client.get(f"/api/assessments/{saved.json()['id']}/engineering-report").text
        return html

    def test_steps_run_in_the_order_of_9_4_3_2(self):
        html = self.report(full_pressure(), 'ORDER')
        steps = [int(n) for n in re.findall(r'<p class="step">Step (\d+)</p>', html)]
        self.assertEqual(steps, list(range(1, 13)))
        self.assertLess(html.index('Operating Conditions'), html.index('Stress Profiles'))
        self.assertLess(html.index('Stress Profiles'), html.index('Material Strength'))
        self.assertIn('Crack-Like Flaw Dimensions', html)
        self.assertIn('No inspection evidence recorded', html)
        self.assertIn('Not recorded. STEP 3 asks for yield and tensile strength', html)
        self.assertIn('Cut-off basis (STEP 12.1, Figure 9.19 note 2)', html)
        self.assertNotIn('Not used by the selected chain', html)
        self.assertNotIn('Stress Profiles (STEP 2)', html)

    def test_fillet_report_in_order_with_flow_stress_cutoff(self):
        opt, inputs = fw.BRANCHES['shallow pin']
        body = fw.body(opt, inputs)
        body['fad'] = {**body['fad'], 'lr_max_basis': 'flow_stress', 'tensile_strength': 70000, 'cutoff_source': 'Mill certificate'}
        html = self.report(body, 'FW-ORDER')
        steps = [int(n) for n in re.findall(r'<p class="step">Step (\d+)</p>', html)]
        self.assertEqual(steps, list(range(1, 13)))
        self.assertIn('Tensile strength at assessment temperature', html)
        self.assertIn('Flow stress', html)
        self.assertIn('worked equations reproduced from the record', html)


if __name__ == '__main__':
    unittest.main()
