"""Annex 2C cylinder values and Part 3 brittle fracture steps (backend.ffs.component) and the engine `component` block."""
import copy
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.component import brittle_fracture, cylinder, figure_3_5, figure_3_7_curve, temperature_reduction
from backend.ffs.engine import calculate
from backend.ffs.examples import EXAMPLES
from backend.ffs.models import CalculationRequest

PSI = 0.006894757293168361


def bf_spec(**overrides):
    spec = dict(cet=-10.0, thickness_nominal=1.0, loss=0.0, fca=0.125, e_longitudinal=1.0, start='curve', curve='B', governing_thickness=1.0,
                impact_test_temperature=None, pwht=True, p1_group=True, weld_thickness=1.0, allowable_room=18600.0, rts_basis='thickness',
                rating_pressure=None, assessment_pressure=250.0, construction_code='div1', specified_yield=None)
    spec.update(overrides)
    return SimpleNamespace(**spec)


class AnnexTwoCTests(unittest.TestCase):
    def test_demethanizer_cylinder_matches_the_source_report(self):
        # Source report printed pp. 2 and 16 (VIII-2 4.3 forms, identical to Annex 2C (b)/(d)).
        shell = cylinder(500, 120.0625, 2.6175, 26700, formula='exponential')
        self.assertAlmostEqual(shell['circumferential']['tmin'], 2.2695, places=4)
        self.assertAlmostEqual(shell['mawp'], 575.84, places=2)
        self.assertAlmostEqual(shell['circumferential']['sigma_m'], 23183.68, places=2)
        self.assertAlmostEqual(shell['longitudinal']['sigma_m'], 11343.64, places=2)
        nozzle = cylinder(500, 4.0625, 2.21875, 25000, formula='exponential')   # Do/2 − D/2 = 6.28125 − 4.0625
        self.assertAlmostEqual(nozzle['mawp'], 10894.26, delta=0.005)  # printed p. 60

    def test_branch_selection_follows_the_printed_limits(self):
        thin = cylinder(250, 45.125, 0.875, 18600)
        self.assertEqual((thin['circumferential']['branch'], thin['longitudinal']['branch']), ('(a)', '(c)'))
        self.assertAlmostEqual(thin['tmin'], 0.611, places=3)  # PTB-14 Example 3.4, Eq. 2C.9
        thick = cylinder(9000, 10, 9, 20000)
        self.assertEqual(thick['circumferential']['branch'], '(b)')
        with self.assertRaises(ValueError):
            cylinder(100, 10, 1, 20000, t_sl=1.0)


class PartThreeTests(unittest.TestCase):
    def test_table_3_4_curves_and_figure_3_7(self):
        self.assertAlmostEqual(figure_3_5('B', 1.0), 30.6, places=1)   # PTB-14 Example 3.4: 31 °F
        self.assertEqual(figure_3_5('A', 0.3), 18.0)
        self.assertEqual(figure_3_5('D', 0.5), -55.0)
        self.assertAlmostEqual(temperature_reduction(0.699)[0], 30.1, places=1)
        self.assertAlmostEqual(temperature_reduction(0.6)[0], 40.0, places=6)
        self.assertAlmostEqual(temperature_reduction(0.5999)[0], 40.0, delta=0.5)   # continuity at Rts = 0.6
        self.assertAlmostEqual(temperature_reduction(0.40)[0], 104.6, delta=1.0)    # Figure 3.7 knee ≈ 105 °F
        self.assertEqual(figure_3_7_curve(17500), ('Note 2', 0.40))
        self.assertEqual(figure_3_7_curve(18600), ('Note 3', 0.35))
        self.assertEqual(figure_3_7_curve(25000), ('Note 4', 0.30))
        self.assertEqual(figure_3_7_curve(26700), (None, None))

    def test_ptb14_example_3_4_mat_versus_pressure(self):
        # PTB-14:2023 Table E3.4-1 (printed p. 3-9). The printed TR at 150 psi (58 °F) disagrees with Table 3.4 (≈ 94 °F);
        # the printed MAT −85 °F is consistent with 94 °F (register EDR-A16).
        for pressure, expected in ((250, -29), (240, -32), (200, -43), (150, -85), (100, -155), (50, -155)):
            with self.subTest(pressure):
                shell = cylinder(pressure, 45.125, 0.875, 18600)
                record = brittle_fracture(bf_spec(assessment_pressure=pressure), shell)
                self.assertAlmostEqual(record['steps']['level_2_method_a']['mat'], expected, delta=1.0)
        level_1 = brittle_fracture(bf_spec(), cylinder(250, 45.125, 0.875, 18600))['steps']['level_1']
        self.assertAlmostEqual(level_1['mat'], 0.6, places=1)  # Example 3.4 Level 1 with Eq. 3.1: 1 °F
        self.assertFalse(level_1['satisfied'])

    def test_impact_test_start_threshold_and_guard(self):
        shell = cylinder(500, 120.0625, 2.6175, 26700, formula='exponential')
        shell['sigma_max_e1'] = shell['sigma_max']
        demo = brittle_fracture(bf_spec(start='impact_test', impact_test_temperature=-200.0, cet=-200.0, allowable_room=26700.0,
                                        thickness_nominal=2.68, fca=0.0625, construction_code='div2_2007_or_later'), shell)
        self.assertTrue(demo['screening']['required'])
        self.assertEqual((demo['mat'], demo['satisfied']), (-200.0, True))
        self.assertFalse(demo['steps']['level_2_method_a']['applicable'])
        self.assertIn('VIII-2', demo['notes'][0])
        guarded = brittle_fracture(bf_spec(start='impact_test', impact_test_temperature=-200.0, cet=-200.0, allowable_room=20000.0,
                                           thickness_nominal=2.68, fca=0.0625), shell)
        level_2 = guarded['steps']['level_2_method_a']
        self.assertEqual(level_2['equation'], '3.6')
        self.assertTrue(level_2['guard_applied'])           # max(−200 − TR, −155) = −155 would be warmer than −200
        self.assertEqual(level_2['mat'], -200.0)
        low = brittle_fracture(bf_spec(assessment_pressure=50), cylinder(50, 45.125, 0.875, 18600))
        self.assertIsNone(low['steps']['level_2_method_a']['tr'])
        stress = cylinder(250, 45.125, 0.875, 18600)
        stress['sigma_max_e1'] = stress['sigma_max']
        by_stress = brittle_fracture(bf_spec(rts_basis='stress'), stress)['steps']['level_2_method_a']
        self.assertAlmostEqual(by_stress['rts'], stress['sigma_max']/18600, places=9)
        rating = brittle_fracture(bf_spec(rts_basis='pressure_rating', rating_pressure=500.0), stress)['steps']['level_2_method_a']
        self.assertAlmostEqual(rating['rts'], 0.5)
        thick = brittle_fracture(bf_spec(governing_thickness=4.5, cet=20.0), stress)
        self.assertFalse(thick['steps']['level_1']['curves_permitted'])


class EngineComponentTests(unittest.TestCase):
    def body(self, **component):
        data = {'allowable_stress': 26700, 'thickness_nominal': 2.68, 'fca': 0.0625, 'formula': 'exponential',
                'brittle_fracture': {'start': 'impact_test', 'impact_test_temperature': -200, 'allowable_room': 26700}}
        data.update(component)
        return {'example_id': 'demethanizer-cd1-1', 'inputs': copy.deepcopy(EXAMPLES['demethanizer-cd1-1']['inputs']), 'component': data}

    def test_block_units_hash_and_default_payload(self):
        us = calculate(CalculationRequest.model_validate(self.body()))
        plain = calculate(CalculationRequest.model_validate({k: v for k, v in self.body().items() if k != 'component'}))
        self.assertNotIn('component', plain)
        self.assertNotEqual(us['input_hash'], plain['input_hash'])
        self.assertEqual(us['points'], plain['points'])
        self.assertAlmostEqual(us['component']['display']['mawp'], 575.84, places=2)
        si_body = self.body(allowable_stress=26700*PSI, thickness_nominal=2.68*25.4, fca=0.0625*25.4,
                            brittle_fracture={'start': 'impact_test', 'impact_test_temperature': (-200-32)*5/9, 'allowable_room': 26700*PSI})
        i = si_body['inputs']
        i.update(unit_system='SI', inside_radius=i['inside_radius']*25.4, thickness=i['thickness']*25.4, depth=i['depth']*25.4,
                 half_length=i['half_length']*25.4, pressure=i['pressure']*PSI, primary_stress=[v*PSI for v in i['primary_stress']],
                 residual_stress=i['residual_stress']*PSI, yield_strength=i['yield_strength']*PSI, toughness=i['toughness']*PSI*0.0254**0.5,
                 temperature=(i['temperature']-32)*5/9)
        si = calculate(CalculationRequest.model_validate(si_body))['component']
        self.assertAlmostEqual(si['display']['mawp'], us['component']['display']['mawp']*PSI, places=8)
        self.assertAlmostEqual(si['display']['tmin'], 2.269545525*25.4, places=5)
        self.assertAlmostEqual(si['brittle_fracture']['mat'], -200.0, places=6)
        self.assertEqual(si['brittle_fracture']['temperature_unit'], '°C')

    def test_validation_and_api(self):
        with self.assertRaises(ValidationError):
            CalculationRequest.model_validate(self.body(brittle_fracture={'start': 'curve', 'allowable_room': 20000}))
        with self.assertRaises(ValidationError):
            CalculationRequest.model_validate(self.body(e_longitudinal=1.2))
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'w.sqlite')) as client:
            response = client.post('/api/calculate', json=self.body())
            self.assertEqual(response.status_code, 200, response.text)
            self.assertIn('Annex 2C shell values', ' '.join(response.json()['limitations']))
            self.assertEqual(client.post('/api/calculate', json=self.body(thickness_nominal=-1)).status_code, 422)


if __name__ == '__main__':
    unittest.main()
