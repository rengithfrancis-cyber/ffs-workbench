"""Every alternative crack geometry evaluates the tensile interaction branch only: a negative secondary SIF is refused rather than
credited (Codex review 0.53.0, finding F1). Signed coefficients whose resulting SIF is non-negative remain valid."""
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest
from backend.studies import StudyRequest, preview_study

US = dict(unit_system='US', inside_radius=30, thickness=1, depth=0.2, half_length=0.4, pressure=0, primary_stress=[0]*5,
          residual_stress=10000, yield_strength=40000, toughness=28000, temperature=70)
NEGATIVE = {'residual': {'mode': 'uniform'}, 'secondary': {'mode': 'polynomial', 'coefficients': [-5000, 0, 0, 0, 0], 'source': 'review reproduction'}}
CASES = {
    'nozzle KNCC1': ({'nozzle': {'nozzle_thickness': 0.8, 'nozzle_diameter': 12, 'nominal_stress': 15000, 'scf': 2.5, 'crack_face_pressure': 100, 'stress_source': 't'}}, US),
    'nozzle KNCC2': ({'nozzle': {'loading': 'cubic', 'nozzle_thickness': 0.8, 'nozzle_diameter': 12, 'stress': [30000, -20000, 0, 0], 'stress_source': 't'}}, US),
    'embedded KPECE1': ({'embedded': {'component': 'plate', 'd1': 0.35, 'membrane_stress': 10000, 'bending_stress': 2000, 'stress_source': 't'}}, dict(US, depth=0.1)),
    'embedded KPECE2': ({'embedded': {'component': 'plate', 'd1': 0.35, 'loading': 'polynomial', 'stress': [10000, 0, 0, 0, 0], 'stress_source': 't'}}, dict(US, depth=0.1)),
    'bar KBSCS': ({'bar': {'shape': 'straight', 'membrane_stress': 20000, 'bending_stress': 5000, 'stress_source': 't'}}, dict(US, thickness=2, depth=0.4)),
    'plate KPSCE1': ({'plate': {'shape': 'semi_elliptical', 'membrane_stress': 20000, 'stress_source': 't'}}, US),
    'sphere KSSCCE1': ({'sphere': {'shape': 'semi_elliptical', 'surface': 'inside', 'loading': 'pressure'}}, dict(US, pressure=500, inside_radius=60)),
}


def body(block, inputs, **change):
    return json.loads(json.dumps({'example_id': 'sample-9-5', 'inputs': inputs, 'fad': {'interaction_mode': 'table_9_3'}, **block, **change}))


class TensileBranchTest(unittest.TestCase):
    def test_negative_secondary_is_refused_everywhere(self):
        for name, (block, inputs) in CASES.items():
            with self.subTest(name=name):
                calculate(CalculationRequest(**body(block, inputs)))                 # the case itself is valid
                with self.assertRaisesRegex(ValueError, '[Nn]egative'):
                    calculate(CalculationRequest(**body(block, inputs, stress_profiles=NEGATIVE)))

    def test_review_reproduction_through_the_api_and_studies(self):
        block, inputs = CASES['nozzle KNCC1']
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            plain = client.post('/api/calculate', json=body(block, inputs))
            self.assertEqual(plain.status_code, 200, plain.text)
            self.assertEqual(plain.json()['fad']['status'], 'outside_envelope')
            refused = client.post('/api/calculate', json=body(block, inputs, stress_profiles=NEGATIVE))
            self.assertEqual(refused.status_code, 422)
            self.assertIn('egative', refused.text)
        cases = [{'id': 'c0', 'label': 'no secondary', 'calculation': body(block, inputs)},
                 {'id': 'c1', 'label': 'negative secondary', 'calculation': body(block, inputs, stress_profiles=NEGATIVE)}]
        self.assertEqual([c['status'] for c in preview_study(StudyRequest(name='Review', cases=cases))['cases']], ['calculated', 'blocked'])

    def test_signed_coefficients_with_a_positive_result_stay_valid(self):
        signed = {'residual': {'mode': 'uniform'}, 'secondary': {'mode': 'polynomial', 'coefficients': [4000, -1500, 0, 0, 0], 'source': 't'}}
        for name in ('nozzle KNCC2', 'embedded KPECE2'):
            with self.subTest(name=name):
                block, inputs = CASES[name]
                r = calculate(CalculationRequest(**body(block, inputs, stress_profiles=signed)))
                self.assertTrue(all(p['k_secondary'] > 0 for p in r['points']))


if __name__ == '__main__':
    unittest.main()
