"""9D.12 repair-weld residual stress (supplied 2021 PDF 833, Eqs. 9D.64/9D.65; yield basis 9D.3.3, PDF 822)."""
import copy
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.applicability import evaluate_applicability
from backend.ffs.crack_growth import crack_growth
from backend.ffs.models import Annex9DResidual, CalculationRequest, CrackGrowthRequest
from backend.ffs.residual_9d import repair_profile, repair_stress
from backend.storage import Store
from test_manual_fad import run
from test_pressure_solution import full_pressure

ROOT = Path(__file__).resolve().parents[1]


def option(**values):
    return {'mode': 'annex_9d', 'weld': 'repair', 'yield_strength': 38000, 'repair_depth': 0.3, 'source': 'Repair WPS-7',
            'applicability_note': 'Repair from inside, last pass inside', **values}


def profile(a, tw, fit='crack_depth_fit', **values):
    spec = Annex9DResidual.model_validate(option(repair_depth=tw, repair_fit=fit, **values))
    return repair_profile(spec, 48000, 1.0, a, tw)


def with_repair(data=None, **values):
    data = copy.deepcopy(data or full_pressure())
    data['stress_profiles'] = {'residual': option(**values), 'secondary': {'mode': 'none'}}
    return data


def evaluate(coefficients, u):
    return sum(c*u**i for i, c in enumerate(coefficients))


class RepairProfileTests(unittest.TestCase):
    def test_equations_9d64_9d65(self):
        self.assertEqual(repair_stress(0.0, 0.3), 1.0); self.assertEqual(repair_stress(0.3, 0.3), 1.0)       # Eq. 9D.64
        self.assertAlmostEqual(repair_stress(0.65, 0.3), 0.35/0.7, places=15)                                 # Eq. 9D.65
        self.assertEqual(repair_stress(1.0, 0.3), 0.0)

    def test_crack_within_repair_is_exactly_uniform(self):
        vector, record = profile(0.2, 0.3)
        self.assertEqual(vector, [48000, 0.0, 0.0, 0.0, 0.0]); self.assertEqual(record['fit_max_error'], 0.0)

    def test_fit_over_crack_face_and_recorded_error(self):
        for a in (0.4, 0.5, 0.8):
            vector, record = profile(a, 0.3)
            self.assertEqual(record['fit_range_x_over_t'], a)
            worst = max(abs(evaluate(vector, k/1000*a) - 48000*repair_stress(k/1000*a, 0.3)) for k in range(1001))/48000
            self.assertLessEqual(worst, record['fit_max_error']*1.02 + 1e-9)        # dense check vs the recorded 401-point error
            self.assertLess(record['fit_max_error'], 0.05)
            # Least squares: the fitted mean over the crack face equals the exact mean.
            mean_fit = sum(c*a**i/(i+1) for i, c in enumerate(vector))
            n = 20000
            exact = sum(48000*repair_stress((k+0.5)/n*a, 0.3) for k in range(n))/n
            self.assertAlmostEqual(mean_fit/exact, 1, delta=2e-4)
        upper, record = profile(0.8, 0.3, 'uniform_upper_bound')
        self.assertEqual(upper, [48000, 0.0, 0.0, 0.0, 0.0]); self.assertEqual(record['fit_range_x_over_t'], 0.8)
        with self.assertRaisesRegex(ValueError, 'cannot exceed the wall thickness'):
            profile(0.5, 1.2)

    def test_validation(self):
        for values, message in [({'repair_depth': None}, 'repair depth'), ({'condition': 'pwht_uniform'}, 'as-welded'),
                                ({'weld_width': 1.0, 'distance': 1.5}, 'original weld')]:
            with self.assertRaisesRegex(ValidationError, message):
                Annex9DResidual.model_validate(option(**values))
        with self.assertRaisesRegex(ValidationError, 'repair welds only'):
            Annex9DResidual.model_validate(option(weld='longitudinal_seam'))
        with self.assertRaisesRegex(ValueError, 'last repair pass'):
            run(with_repair(reference_surface='outside'))


class OriginalModifiedTests(unittest.TestCase):
    """9D.12.1(a): shallow repairs and flaws opposite the repair use the original distribution modified by yield."""

    def seam(self, u):
        return 48000*(1.230 - 9.269*u + 17.641*u**2 - 8.660*u**3)          # Eq. 9D.22, inside reference

    def test_inside_repair_envelope_over_seam_profile(self):
        vector, record = profile(0.5, 0.1, repair_basis='original_modified', original_weld='longitudinal_seam')
        self.assertEqual(record['repair_basis'], 'original_modified'); self.assertIn('9D.22', record['equations'])
        exact = lambda u: max(self.seam(u), 48000) if u <= 0.1 else self.seam(u)
        worst = max(abs(evaluate(vector, k/500*0.5) - exact(k/500*0.5)) for k in range(501))
        self.assertLessEqual(worst/max(exact(k/500*0.5) for k in range(501)), record['fit_max_error']*1.05 + 1e-9)
        upper, _ = profile(0.5, 0.1, 'uniform_upper_bound', repair_basis='original_modified', original_weld='longitudinal_seam')
        self.assertAlmostEqual(upper[0], 1.230*48000, places=6)          # the seam peak exceeds σys_r at the surface

    def test_flaw_opposite_the_repair_and_girth_original(self):
        # Repair from the outside, flaw at the inside surface: the crack face sees the original girth profile only.
        vector, record = profile(0.3, 0.2, reference_surface='outside', repair_basis='original_modified',
                                 original_weld='circumferential_girth')
        inside = 48000*(1 - 0.0143*(25.4 - 15))                          # Eq. 9D.17 at t* = 25.4 mm, σo = σys_r (9D.15)
        for u in (0.0, 0.15, 0.3):
            self.assertAlmostEqual(evaluate(vector, u), inside + (48000 - inside)*u, delta=1e-6*48000)
        self.assertLess(record['fit_max_error'], 1e-9)                    # linear profile: the quartic fit is exact
        # The same repair seen from a deep inside crack reaches the yield zone near the outside surface.
        deep, deep_record = profile(0.8, 0.3, reference_surface='outside', repair_basis='original_modified', original_weld='circumferential_girth')
        self.assertGreater(deep_record['fit_max_error'], 0)

    def test_dominant_basis_still_refuses_opposite_side_and_needs_original(self):
        with self.assertRaisesRegex(ValueError, 'modified by yield'):
            profile(0.3, 0.2, reference_surface='outside')
        with self.assertRaisesRegex(ValidationError, 'needs the original seam or girth'):
            Annex9DResidual.model_validate(option(repair_basis='original_modified'))
        with self.assertRaisesRegex(ValidationError, 'repair welds only'):
            Annex9DResidual.model_validate(option(weld='longitudinal_seam', repair_depth=None, repair_basis='original_modified'))

    def test_engine_with_flaw_opposite_the_repair(self):
        result = run(with_repair(repair_depth=0.3, reference_surface='outside', repair_basis='original_modified',
                                 original_weld='longitudinal_seam'))
        record = result['stress_profiles']['residual']['annex_9d']
        self.assertEqual(record['repair_basis'], 'original_modified'); self.assertEqual(record['original_clause'], '9D.6.1')
        self.assertIn('outside surface', record['reference_note'])


class RepairEngineTests(unittest.TestCase):
    def test_residual_k_bounds_and_attenuation(self):
        within = run(with_repair(repair_depth=0.3))                      # Example 9.5 a = 0.2 in < tw: uniform 48 ksi
        upper = run(with_repair(repair_depth=0.3, repair_fit='uniform_upper_bound'))
        for p, q in zip(within['points'], upper['points']):
            self.assertAlmostEqual(p['k_residual'], q['k_residual'], places=12)
        shallow = run(with_repair(repair_depth=0.05))                    # kink on the crack face: below the upper bound
        for p, q in zip(shallow['points'], upper['points']):
            self.assertLess(p['k_residual'], q['k_residual'])
        record = shallow['stress_profiles']['residual']['annex_9d']
        self.assertEqual(record['clause'], '9D.12.1'); self.assertEqual(record['equations'], ['9D.64', '9D.65'])
        self.assertGreater(record['fit_max_error'], 0)
        attenuated = run(with_repair(repair_depth=0.3, original_weld='longitudinal_seam', weld_width=1.0, distance=1.5))
        self.assertAlmostEqual(attenuated['points'][0]['k_residual'], 0.5*within['points'][0]['k_residual'], places=12)  # 9D.24
        self.assertIn('original longitudinal seam', attenuated['stress_profiles']['residual']['annex_9d']['attenuation_note'])

    def test_applicability_row_and_growth_refits(self):
        screening = evaluate_applicability(CalculationRequest.model_validate(with_repair()))
        row = {c['id']: c for c in screening['checks']}['residual_profile_basis']
        self.assertEqual(row['status'], 'requires_review'); self.assertIn('9D.12.1', row['reason'])
        growth = crack_growth(CrackGrowthRequest.model_validate({'calculation': with_repair(repair_depth=0.25, yield_strength=10000),
                                                                 'growth': {'target_cycles': 2e5}}))
        self.assertGreater(growth['a'], 0.25)              # grew past the repair depth: the profile is refitted at each size
        self.assertIn(growth['stop'], ('target_cycles', 'fad_outside_envelope', 'depth_limit_a_over_t_0.8'))

    def test_api_and_report(self):
        with tempfile.TemporaryDirectory() as directory:
            with TestClient(create_app(Path(directory)/'test.sqlite')) as client:
                saved = client.post('/api/assessments', json={**with_repair(repair_depth=0.05), 'name': 'Repair'})
                self.assertEqual(saved.status_code, 201, saved.text)
                html = client.get('/api/assessments/'+saved.json()['id']+'/report').text
                self.assertIn('9D.64, 9D.65', html); self.assertIn('repair depth', html)
                bad = client.post('/api/calculate', json=with_repair(repair_depth=None))
                self.assertEqual(bad.status_code, 422)
                original = json.loads((ROOT/'docs/fixtures/engine-0300-saved-study-response.json').read_text())
                record, _ = Store(Path(directory)/'test.sqlite').save_study(original['preview'], record_version='1.0.0', project_id=None,
                                                                            source_study_id=None, idempotency_key=str(uuid4()), command_hash='legacy-0300')
                with patch('backend.ffs.engine._calculate', side_effect=AssertionError('No recalculation')):
                    reopened = client.get('/api/studies/'+record['id']).json()
                self.assertEqual(reopened['preview'], original['preview'])


if __name__ == '__main__':
    unittest.main()
