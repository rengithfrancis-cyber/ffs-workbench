"""0.99.74 (owner decision of 2 November 2026, EDR-H99): a declared membrane-and-bending loading on the Table 9B.12 longitudinal
cylinder route is taken by the polynomial solution with the first-order profile σ0 = σm + σb, σ1 = −2σb (x from the cracked surface,
bending tension at the cracked surface positive); the builder records σm and σb as the profile basis and the engine re-derives it."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs import primary_profile
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest, PrimaryProfileBasis
from backend.ffs.solution_guide import guide
from test_manual_fad import payload

DECL = {'component': 'cylinder', 'crack': 'surface', 'orientation': 'longitudinal', 'extent': 'finite', 'surface': 'inside', 'joint': 'none'}


class MembraneBendingTests(unittest.TestCase):
    def test_the_guide_offers_membrane_and_bending_on_the_table_9b12_route(self):
        g = guide({**DECL, 'loading': 'membrane_bending'})
        semi = next(c for c in g['candidates'] if c['id'] == 'cyl_long_surface')
        self.assertEqual(semi['status'], 'available')
        self.assertEqual([s['code'] for s in semi['solutions']], ['KCSCLE2'])
        self.assertEqual(semi['route']['template_method'], 'KCSCLE2')
        self.assertIn('σ0 = σm + σb, σ1 = −2σb', semi['note'])
        infinite = next(c for c in guide({**DECL, 'extent': 'full', 'loading': 'membrane_bending'})['candidates'] if c['id'] == 'cyl_long_surface')
        self.assertEqual([s['code'] for s in infinite['solutions']], ['KCSCLL2'])
        circ = next(c for c in guide({**DECL, 'orientation': 'circumferential', 'loading': 'membrane_bending'})['candidates'] if c['id'] == 'cyl_circ_surface')
        self.assertEqual(circ['status'], 'loading_not_supported')                                  # unchanged: the circumferential route keeps its axial polynomial form

    def test_the_first_order_profile_and_its_sign_convention(self):
        built = primary_profile.from_membrane_bending(20000.0, 5000.0)
        self.assertEqual(built['coefficients'], [25000.0, -10000.0, 0.0, 0.0, 0.0])              # σ(0) = σm + σb at the cracked surface, σ(t) = σm − σb
        self.assertEqual((built['method'], built['rms_error'], built['max_abs_error']), ('membrane_bending', 0.0, 0.0))
        self.assertEqual([round(s[1], 6) for s in built['samples']], [25000.0, 20000.0, 15000.0])
        negative = primary_profile.from_membrane_bending(20000.0, -5000.0)                          # compression at the cracked surface
        self.assertEqual(negative['coefficients'][:2], [15000.0, 10000.0])
        checked = primary_profile.check({'method': 'membrane_bending', 'membrane_stress': 20000.0, 'bending_stress': 5000.0},
                                        {'primary_stress': [25000.0, -10000.0, 0.0, 0.0, 0.0], 'pressure': 0.0, 'inside_radius': 60.0, 'thickness': 1.0})
        self.assertTrue(checked['matches_inputs'])
        edited = primary_profile.check({'method': 'membrane_bending', 'membrane_stress': 20000.0, 'bending_stress': 5000.0},
                                       {'primary_stress': [25000.0, -9000.0, 0.0, 0.0, 0.0], 'pressure': 0.0, 'inside_radius': 60.0, 'thickness': 1.0})
        self.assertFalse(edited['matches_inputs'])

    def test_a_run_on_the_recorded_basis_equals_the_same_polynomial_entered_by_hand(self):
        d = payload()
        d['example_id'] = 'new-stress'
        d['coefficients'] = {'mode': 'table_9b'}                                                   # a new assessment has no source coefficients
        d['inputs']['primary_stress'] = [25000.0, -10000.0, 0.0, 0.0, 0.0]
        by_hand = calculate(CalculationRequest.model_validate(d))
        d2 = {**d, 'primary_profile': {'method': 'membrane_bending', 'membrane_stress': 20000.0, 'bending_stress': 5000.0, 'source': 'FEA shell section (test)'}}
        recorded = calculate(CalculationRequest.model_validate(d2))
        self.assertEqual([p['kp'] for p in recorded['points']], [p['kp'] for p in by_hand['points']])
        self.assertEqual(recorded['lr'], by_hand['lr'])
        pp = recorded['primary_profile']
        self.assertEqual((pp['method'], pp['membrane_stress'], pp['bending_stress'], pp['matches_inputs']), ('membrane_bending', 20000.0, 5000.0, True))
        self.assertEqual(pp['coefficients'], [25000.0, -10000.0, 0.0, 0.0, 0.0])

    def test_the_builder_endpoint_and_the_basis_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'m.sqlite'))
            r = client.post('/api/primary-profile', json={'method': 'membrane_bending', 'membrane_stress': 12000, 'bending_stress': -3000})
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()['coefficients'], [9000.0, 6000.0, 0.0, 0.0, 0.0])
            missing = client.post('/api/primary-profile', json={'method': 'membrane_bending', 'membrane_stress': 12000})
            self.assertEqual(missing.status_code, 422)
            self.assertIn('σm and σb', missing.json()['detail'])
        with self.assertRaises(ValidationError):
            PrimaryProfileBasis(method='membrane_bending', membrane_stress=1.0)
        with self.assertRaises(ValidationError):
            PrimaryProfileBasis(method='lame', membrane_stress=1.0, bending_stress=2.0)


if __name__ == '__main__':
    unittest.main()
