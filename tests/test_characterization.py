"""Single surface-flaw characterization, 9.3.6.2/9.3.6.3/9.3.6.6 (supplied 2021 PDF 462–466)."""
import copy
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.characterization import characterize, length_ratio, w_theta
from backend.ffs.models import CharacterizationInput
from backend.storage import Store
from test_manual_fad import payload, run, to_si

ROOT = Path(__file__).resolve().parents[1]


def spec(**values):
    return CharacterizationInput.model_validate({'measured_length': 3.2, 'measured_depth': 0.2, **values})


def check(result, key):
    return next(r for r in result['applicability']['checks'] if r['id'] == key)


class EquationTests(unittest.TestCase):
    def test_length_equations_against_hand_values(self):
        # Eq. 9.1 at α = 45°, B = 0.5: 0.5 + 0.5·0.5/2 + 0.25·0.5 = 0.75.
        self.assertAlmostEqual(length_ratio(45, 0.5, 'sigma1')[0], 0.75, places=14)
        # Eq. 9.1 at α = 30°, B = 0.5: 0.75 + 0.5·0.5·(√3/2)/2 + 0.25·0.25.
        self.assertAlmostEqual(length_ratio(30, 0.5, 'sigma1')[0], 0.75+0.125*math.sqrt(3)/2+0.0625, places=14)
        for alpha in (0, 17, 45, 63, 90):
            self.assertAlmostEqual(length_ratio(alpha, 1, 'sigma1')[0], 1, places=14)  # equal biaxial stress
            self.assertAlmostEqual(length_ratio(alpha, 1, 'sigma2')[0], 1, places=14)
            a = math.radians(alpha)
            self.assertAlmostEqual(length_ratio(alpha, 0, 'sigma1')[0], math.cos(a)**2+math.sin(a)*math.cos(a)/2, places=14)  # Eq. 9.4
        self.assertEqual(length_ratio(30, 0, 'sigma1')[1], '9.4')
        # Eq. 9.2 at α = 60°, B = 0.5: 0.25/0.25 + 0.5·(√3/2)(1/2)/(2·0.25) + 0.75.
        self.assertAlmostEqual(length_ratio(60, 0.5, 'sigma2')[0], 1+0.5*math.sqrt(3)/4/0.5+0.75, places=14)
        with self.assertRaisesRegex(ValueError, 'σ2 > 0'):
            length_ratio(30, 0, 'sigma2')

    def test_oblique_depth_factor_matches_figure_9_5(self):
        self.assertEqual(w_theta(0)[0], 1.0)                       # 0.99999 raised to 1 by Eq. 9.6
        self.assertAlmostEqual(w_theta(30)[0], 1.1849, places=4)
        peak = max(w_theta(t/10)[0] for t in range(0, 901))
        self.assertTrue(1.18 < peak < 1.20)                        # Figure 9.5 peak ≈ 1.19 near 33°
        for theta in (55, 60, 70, 80, 90):
            self.assertEqual(w_theta(theta)[0], 1.0)               # Figure 9.5 flat at 1 beyond ≈ 53°

    def test_characterize_options_categories_and_errors(self):
        record = characterize(spec(), 1, 'in')
        self.assertEqual((record['half_length'], record['depth'], record['category'], record['applicable']), (1.6, 0.2, 'surface', True))
        projected = characterize(spec(length_method='option_2', alpha=45, sigma1=16500, sigma2=8250), 1, 'in')
        self.assertAlmostEqual(projected['half_length'], 1.6*0.75, places=14)
        self.assertEqual(projected['biaxiality'], 0.5)
        compressive = characterize(spec(length_method='option_2', alpha=30, sigma1=16500, sigma2=-2000), 1, 'in')
        self.assertEqual(compressive['biaxiality'], 0.0); self.assertIn('9.4', compressive['equations'])
        oblique = characterize(spec(depth_method='oblique', theta=30), 1, 'in')
        self.assertAlmostEqual(oblique['depth'], 0.2*w_theta(30)[0], places=14)
        default = characterize(spec(depth_method='default_surface', measured_depth=None), 1, 'in')
        self.assertEqual(default['depth'], 1.0); self.assertEqual(default['category'], 'through_wall')
        self.assertFalse(default['applicable'])
        short = characterize(spec(measured_length=0.6, depth_method='default_surface', measured_depth=None), 1, 'in')
        self.assertEqual(short['depth'], 0.3); self.assertTrue(short['applicable'])          # a = min[t, c] = c
        deep = characterize(spec(measured_depth=0.85), 1, 'in')
        self.assertEqual(deep['category'], 'recategorize')
        self.assertAlmostEqual(deep['through_wall_half_length'], 1.6+0.15, places=14)      # Eq. 9.10
        parallel = characterize(spec(length_method='option_2', alpha=90, sigma1=100, sigma2=0), 1, 'in')
        self.assertAlmostEqual(parallel['half_length'], 0, places=14); self.assertFalse(parallel['applicable'])
        for bad in [dict(sigma1=0, sigma2=0), dict(sigma1=100, sigma2=200)]:
            with self.assertRaises(ValueError):
                characterize(spec(length_method='option_2', alpha=30, **bad), 1, 'in')
        for invalid in [dict(length_method='option_2'), dict(depth_method='oblique'), dict(measured_depth=None),
                        dict(length_method='option_2', alpha=91, sigma1=1, sigma2=0)]:
            with self.assertRaises(Exception):
                spec(**invalid)


class RequestTests(unittest.TestCase):
    def test_matching_record_is_satisfied_and_kept_in_the_result(self):
        data = payload(); data['characterization'] = spec(source='PTB-14 Example 9.5').model_dump()
        result = run(data)
        self.assertTrue(result['characterization']['matches_inputs'])
        self.assertEqual(check(result, 'characterization')['status'], 'satisfied')
        plain = run(payload())
        self.assertEqual(result['points'], plain['points']); self.assertEqual(result['fad'], plain['fad'])
        self.assertEqual(check(plain, 'characterization')['status'], 'requires_review')

    def test_mismatch_is_visible_but_non_blocking_and_invalid_input_blocks(self):
        data = payload(); data['characterization'] = spec(length_method='option_2', alpha=30, sigma1=16500, sigma2=8250).model_dump()
        result = run(data)
        row = check(result, 'characterization')
        self.assertEqual(row['status'], 'requires_review'); self.assertIn('differ from the entered', row['reason'])
        self.assertTrue(result['applicability']['calculation_allowed'])
        data['characterization'].update(sigma1=100, sigma2=200)
        with self.assertRaisesRegex(ValueError, 'σ1 ≥ σ2'):
            run(data)
        from backend.ffs.applicability import evaluate_applicability
        from backend.ffs.models import CalculationRequest
        screening = evaluate_applicability(CalculationRequest.model_validate(data))
        self.assertIn('characterization', screening['blocking_checks']); self.assertFalse(screening['calculation_allowed'])

    def test_si_lengths_follow_the_input_unit(self):
        data = to_si(payload()); data['characterization'] = spec(measured_length=3.2*25.4, measured_depth=0.2*25.4).model_dump()
        result = run(data)
        self.assertAlmostEqual(result['characterization']['half_length'], 1.6*25.4, places=10)
        self.assertEqual(result['characterization']['unit'], 'mm')
        self.assertTrue(result['characterization']['matches_inputs'])


class ApiTests(unittest.TestCase):
    def test_preview_report_and_preserved_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory)/'test.sqlite'
            with TestClient(create_app(db)) as client:
                body = {'unit_system': 'US', 'thickness': 1, 'characterization': spec(depth_method='oblique', theta=30).model_dump()}
                preview = client.post('/api/characterization', json=body).json()
                self.assertAlmostEqual(preview['depth'], 0.2*w_theta(30)[0], places=12)
                body['characterization'].update(length_method='option_2', alpha=30, sigma1=1, sigma2=2)
                self.assertEqual(client.post('/api/characterization', json=body).status_code, 422)
                data = payload(); data['characterization'] = spec(source='<b>UT report 7</b>').model_dump()
                saved = client.post('/api/assessments', json=dict(data, name='Characterized')).json()
                html = client.get('/api/assessments/'+saved['id']+'/report').text
                for text in ('Recorded flaw characterization (9.3.6)', 'Assessment half-length c', '1.6 in',
                             'Matches entered a and c', '&lt;b&gt;UT report 7&lt;/b&gt;'):
                    self.assertIn(text, html)
                self.assertNotIn('<b>UT report 7</b>', html)
                original = json.loads((ROOT/'docs/fixtures/engine-0100-saved-study-response.json').read_text())
                record, _ = Store(db).save_study(original['preview'], record_version='1.0.0', project_id=None, source_study_id=None,
                                                 idempotency_key=str(uuid4()), command_hash='legacy-0100')
                with patch('backend.ffs.engine._calculate', side_effect=AssertionError('No recalculation')):
                    reopened = client.get('/api/studies/'+record['id']).json()
                    report = client.get('/api/studies/'+record['id']+'/report').text
                self.assertEqual(reopened['preview'], original['preview'])
                self.assertNotIn('Recorded flaw characterization', report)


if __name__ == '__main__':
    unittest.main()
