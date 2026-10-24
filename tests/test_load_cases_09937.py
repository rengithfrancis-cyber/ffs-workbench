"""0.99.37 (UI-003, EDR-H77): a load case acts on the selected route's own loads, or is refused. The review's plate case (KPSCE2, t = 1 in,
a = 0.3 in, c = 1.2 in, W = 8 in, σ0 = 20 ksi, yield 40 ksi, Kmat 80 ksi√in, no residual stress): a 100 ksi case must give the direct
100 ksi result, not the base result."""
import copy
import unittest

from backend.ffs.engine import calculate, load_case_fields
from backend.ffs.models import CalculationRequest

US = dict(unit_system='US', inside_radius=100, thickness=1, depth=0.3, half_length=1.2, pressure=0, primary_stress=[0]*5,
          residual_stress=0, yield_strength=40000, toughness=80000, temperature=70)
PLATE = {'shape': 'semi_elliptical', 'loading': 'polynomial', 'stress': [20000, 0, 0, 0, 0], 'half_width': 8, 'stress_source': 'test'}


def request(plate=PLATE, cases=None, **change):
    data = {'example_id': 'sample-9-5', 'inputs': copy.deepcopy(US), 'fad': {'interaction_mode': 'table_9_3'}, 'plate': copy.deepcopy(plate), **change}
    if cases:
        data['load_cases'] = {'basis': 'test', 'cases': cases}
    return CalculationRequest.model_validate(data)


class LoadCaseBindingTests(unittest.TestCase):
    def test_review_plate_case_reaches_the_plate_stress(self):
        base = calculate(request())
        self.assertAlmostEqual(base['lr'], 0.726127, places=5)
        case = calculate(request(cases=[{'label': '5x', 'primary_stress': [100000, 0, 0, 0, 0]}]))['load_cases']['cases'][1]
        direct = calculate(request(plate={**PLATE, 'stress': [100000, 0, 0, 0, 0]}))
        self.assertIsNone(case['blocked'])
        self.assertAlmostEqual(case['lr'], direct['lr'], places=12)                       # 3.630635, not the base 0.726127
        self.assertAlmostEqual(case['kr'], max(p['kr'] for p in direct['fad']['points']), places=12)
        self.assertEqual(case['status'], 'outside_envelope')
        self.assertEqual(case['applied_to'], {'primary_stress': 'plate.stress'})

    def test_unused_overrides_are_refused_with_the_reason(self):
        # a plate takes no pressure; supplied toughness takes no temperature
        cases = calculate(request(cases=[{'label': 'P', 'pressure': 500}, {'label': 'T', 'temperature': 400},
                                         {'label': 'mixed', 'pressure': 500, 'primary_stress': [30000, 0, 0, 0, 0]}]))['load_cases']['cases']
        for row in cases[1:]:
            self.assertIn('does not use the load-case', row['blocked'])
            self.assertIsNone(row['lr'])
        self.assertIn('pressure', cases[3]['blocked']); self.assertNotIn('primary stress', cases[3]['blocked'])

    def test_membrane_bending_plate_refuses_a_polynomial_case(self):
        mb = {'shape': 'semi_elliptical', 'membrane_stress': 20000, 'bending_stress': 0, 'half_width': 8, 'stress_source': 'test'}
        row = calculate(request(plate=mb, cases=[{'label': 'poly', 'primary_stress': [100000, 0, 0, 0, 0]}]))['load_cases']['cases'][1]
        self.assertIn('primary stress', row['blocked'])

    def test_cylinder_cases_unchanged(self):
        from test_pressure_solution import full_pressure
        data = full_pressure(); data['load_cases'] = {'basis': 'test', 'cases': [{'label': 'hi', 'pressure': 400}, {'label': 'res', 'residual_stress': 10000}]}
        rows = calculate(CalculationRequest.model_validate(data))['load_cases']['cases']
        self.assertTrue(all(r['blocked'] is None for r in rows))
        self.assertEqual(rows[1]['applied_to'], {'pressure': 'inputs.pressure'})

    def test_field_support_for_the_form(self):
        support = load_case_fields(request(), calculate)
        self.assertTrue(support['primary_stress']['used']); self.assertEqual(support['primary_stress']['applied_to'], 'plate.stress')
        self.assertFalse(support['pressure']['used']); self.assertFalse(support['temperature']['used'])
        self.assertTrue(support['residual_stress']['used'])


if __name__ == '__main__':
    unittest.main()


class ComponentGeometryTests(unittest.TestCase):
    """0.99.37 (UI-004, EDR-H77): the Annex 2C cylinder check never runs on a route without a cylindrical shell."""
    COMPONENT = {'thickness_nominal': 1.0, 'allowable_stress': 20000, 'e_longitudinal': 1.0, 'e_circumferential': 1.0}

    def test_plate_with_blank_radius_is_refused(self):
        data = {'example_id': 'sample-9-5', 'inputs': {**US, 'inside_radius': None}, 'fad': {'interaction_mode': 'table_9_3'}, 'plate': PLATE,
                'component': self.COMPONENT}
        with self.assertRaisesRegex(ValueError, 'cylindrical shell'):
            calculate(CalculationRequest.model_validate(data))

    def test_cylinder_keeps_its_component_check(self):
        from test_pressure_solution import full_pressure
        data = full_pressure(); data['component'] = self.COMPONENT
        r = calculate(CalculationRequest.model_validate(data))
        self.assertGreater(r['component']['us']['shell']['mawp'], 0)
