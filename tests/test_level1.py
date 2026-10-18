"""Level 1 assessment (9.4.2): Figures 9.12–9.18 screening curves, Table 9.2 reference temperature, 9.2.2(e)(1) limits."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.level1 import allowable_length, dataset, depth_curve, figure_for, level1, material_curve, reference_temperature
from backend.ffs.models import Level1Request

EX_9_1 = dict(component='cylinder', joint='longitudinal', orientation='parallel', location='weld', pwht='yes', thickness=1.15,
              inside_radius=48, depth=0.25, length=1.1, temperature=100, material_class='carbon', exemption_curve='B', smys=38,
              lmsd=60, allowable_stress=20, smys_base=38, smts_base=70)
EX_9_2 = dict(unit_system='SI', component='sphere', orientation='perpendicular', location='weld', pwht='yes', thickness=27.5,
              inside_radius=1200, depth=10, length=30, temperature=30, material_class='carbon', exemption_curve='B', smys=260,
              lmsd=1500, allowable_stress=138, smys_base=260, smts_base=485)


def run(**body):
    return level1(Level1Request.model_validate(body))


class DatasetTests(unittest.TestCase):
    def test_curves_are_consistent_between_us_and_si_and_well_formed(self):
        data = dataset()
        self.assertEqual(sorted(data['figures']), ['9.12', '9.13', '9.14', '9.15', '9.16', '9.17', '9.18'])
        worst = 0.0
        for fig in data['figures'].values():
            for depth in ('quarter_t', 'one_t'):
                for letter in 'ABC':
                    us, si = fig['US']['curves'][depth][letter], fig['SI']['curves'][depth][letter]
                    self.assertEqual(len(us), 50)
                    self.assertTrue(all(b[0] >= a[0] - 1e-9 for a, b in zip(us, us[1:])))
                    self.assertTrue(all(0 <= y <= 8.0001 for _, y in us))
                    for x in (5, 30, 60, 90, 110):
                        worst = max(worst, abs(allowable_length(us, 1.8*x)*25.4 - allowable_length(si, x)))
            for depth in ('quarter_t', 'one_t'):  # A ≥ B ≥ C at the start of each figure
                starts = [fig['US']['curves'][depth][k][0][1] for k in 'ABC']
                self.assertGreaterEqual(starts[0], starts[1] - 1e-9)
                self.assertGreaterEqual(starts[1], starts[2] - 1e-9)
        self.assertLess(worst, 0.25)

    def test_table_9_2_and_interpolation(self):
        self.assertEqual(reference_temperature('US', 'carbon', 'D', 40)[0], -13.3)           # Demethanizer CD1-1 (source report p. 17)
        self.assertAlmostEqual(reference_temperature('US', 'carbon', 'D', 37.5)[0], -12.825)  # AB1-1: the report's -12.82 °F
        self.assertEqual(reference_temperature('US', 'carbon', 'B', 38)[0], 51.1)            # PTB-14 Example 9.1
        self.assertEqual(reference_temperature('SI', 'carbon', 'B', 260)[0], 10.3)           # PTB-14 Example 9.2
        self.assertEqual(reference_temperature('US', 'low_alloy', 'A', 80)[0], 90.7)
        with self.assertRaisesRegex(ValueError, 'outside Table 9.2'):
            reference_temperature('US', 'carbon', 'B', 52)


class ProcedureTests(unittest.TestCase):
    def test_ptb14_example_9_1(self):
        r = run(**EX_9_1)
        self.assertEqual((r['figure'], r['depth_curve'], r['material_curve']), ('9.13', 'quarter_t', 'B'))
        self.assertAlmostEqual(r['x'], 148.9)
        self.assertAlmostEqual(r['allowable_length'], 8.0, places=3)                          # PTB-14 p. 9-4: 8.00 in
        self.assertEqual(r['status'], 'within_screening')
        self.assertEqual(r['blocking'], [])
        self.assertEqual(r['disposition'], 'not_evaluated')

    def test_ptb14_example_9_2_cases_a_and_b(self):
        a = run(**EX_9_2)
        self.assertEqual((a['figure'], a['depth_curve'], a['material_curve']), ('9.18M', 'one_t', 'B'))
        self.assertAlmostEqual(a['x'], 75.7)
        self.assertAlmostEqual(a['allowable_length'], 33.0, delta=0.1)                       # PTB-14 p. 9-7: 33.0 mm
        self.assertEqual(a['status'], 'within_screening')
        self.assertEqual(a['blocking'], [])                                                    # 485 MPa = SI value of 70 ksi
        b = run(**{**EX_9_2, 'depth': 8, 'length': 40})
        self.assertEqual(b['status'], 'exceeds_screening')

    def test_selection_rules(self):
        self.assertEqual(figure_for('plate', None, 'parallel'), '9.12')
        self.assertEqual(figure_for('cylinder', 'circumferential', 'perpendicular'), '9.16')
        with self.assertRaisesRegex(ValueError, 'flat plate'):
            figure_for('plate', None, 'perpendicular')
        self.assertEqual(depth_curve('US', 0.8, 0.2, True)[0], 'quarter_t')
        self.assertEqual(depth_curve('US', 0.8, 0.21, True)[0], 'one_t')
        self.assertEqual(depth_curve('US', 1.2, 0.25, True)[0], 'quarter_t')
        self.assertEqual(depth_curve('US', 1.2, 0.26, True)[0], 'one_t')
        self.assertEqual(depth_curve('US', 0.8, 0.1, False)[0], 'one_t')
        self.assertEqual(depth_curve('SI', 30, 6, True)[0], 'quarter_t')
        self.assertEqual((material_curve('base', 'no')[0], material_curve('weld', 'yes')[0], material_curve('weld', 'uncertain')[0]), ('A', 'B', 'C'))

    def test_ranges_limits_and_validation(self):
        cold = run(**{**EX_9_1, 'temperature': -60})
        self.assertEqual(cold['status'], 'below_figure')
        self.assertIsNone(cold['allowable_length'])
        hot = run(**{**EX_9_1, 'temperature': 400})
        self.assertAlmostEqual(hot['allowable_length'], 8.0, places=3)
        self.assertIn('beyond the figure', ' '.join(hot['notes']))
        thick = run(**{**EX_9_1, 'thickness': 1.6, 'inside_radius': 6, 'lmsd': 2, 'length': 9, 'smys_base': 45})
        for item in ('R/t ≥ 5', 'less than 1.5 in', '2c ≤ 8 in', '1.8√(Dt)', 'SMYS ≤ 40 ksi'):
            self.assertTrue(any(item in b for b in thick['blocking']), item)
        self.assertFalse(thick['level1_limits_met'])
        supplied = run(**{**EX_9_1, 'tref_mode': 'supplied', 'tref': 20, 'smys': None})
        self.assertEqual(supplied['reference_temperature'], 20)
        self.assertIn('Low-alloy', ' '.join(run(**{**EX_9_1, 'material_class': 'low_alloy'})['notes']))
        with self.assertRaises(ValidationError):
            Level1Request.model_validate({**EX_9_1, 'joint': None})
        with self.assertRaises(ValidationError):
            Level1Request.model_validate({**EX_9_1, 'smys': None})
        with self.assertRaisesRegex(ValueError, 'cannot exceed'):
            run(**{**EX_9_1, 'depth': 2})

    def test_api(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'w.sqlite')) as client:
            ok = client.post('/api/level1', json=EX_9_1)
            self.assertEqual(ok.status_code, 200, ok.text)
            self.assertEqual(len(ok.json()['curves']['quarter_t']['A']), 50)
            self.assertEqual(client.post('/api/level1', json={**EX_9_1, 'component': 'plate', 'orientation': 'perpendicular'}).status_code, 422)
            self.assertEqual(client.post('/api/level1', json={**EX_9_1, 'smys': 99}).status_code, 422)


if __name__ == '__main__':
    unittest.main()
