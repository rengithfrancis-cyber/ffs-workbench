"""0.99.11 (EDR-H50): the printed 9F.5 cyclic laws in the fatigue-growth and remaining-life forms — `annex_law` on the growth settings is evaluated at
every growth step by the laws tool's rate block; the four Paris-type forms and records without the field are unchanged."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.engineering_report import derive
from backend.ffs.crack_growth import crack_growth, growth_rate, resolve_law
from backend.ffs.engine import calculate
from backend.ffs.examples import EXAMPLES
from backend.ffs.growth_laws_9f5 import rate_block
from backend.ffs.models import CalculationRequest, CrackGrowthRequest, GrowthSettings

CALC = {'example_id': 'sample-9-5', 'inputs': {**EXAMPLES['sample-9-5']['inputs'], 'pressure': 150}, 'coefficients': {'mode': 'table_9b'},
        'fad': {'interaction_mode': 'table_9_3', 'base_constraint': 'plane_strain', 'edge_constraint': 'plane_stress', 'lr_max': 1}, 'pressure_reference': 'include_bending'}
BASE = {'preset': 'custom', 'law': 'paris_threshold', 'c': 3.6e-10, 'n': 3.0, 'threshold_mode': 'constant', 'threshold': 5.0, 'target_cycles': 1e6}
LAWS = {
    'paris_temperature': {'c': 3.6e-10, 'n': 3.0, 'threshold': 3.0, 'modulus_ratio': 1.1},
    'modified_paris_temperature': {'c': 3.6e-10, 'n': 3.0, 'threshold': 3.0, 'modulus_ratio': 1.05},
    'bilinear': {'c1': 1e-12, 'n1': 6.0, 'c2': 3.6e-10, 'n2': 3.0, 'transition_1': 8.0, 'threshold': 2.0},
    'trilinear': {'c1': 1e-12, 'n1': 6.0, 'c2': 3.6e-10, 'n2': 3.0, 'c3': 1e-9, 'n3': 3.2, 'transition_1': 8.0, 'transition_2': 60.0, 'threshold': 2.0},
    'modified_forman': {'c': 3.6e-10, 'n': 3.0, 'threshold': 3.0, 'k_ic': 150.0, 'forman_m': -1.5, 'p': 0.5, 'q': 0.5},
    'nasgro': {'c': 3.6e-10, 'n': 3.0, 'threshold': 3.0, 'k_ic': 150.0, 'closure_f': 0.1, 'p': 0.25, 'q': 0.25},
    'collipriest': {'c': 3.6e-10, 'n': 3.0, 'threshold': 3.0, 'k_ic': 150.0},
    'b31_12_hydrogen': {},
}


class AnnexGrowthLawTests(unittest.TestCase):
    def test_the_annex_paris_law_reproduces_the_existing_path_exactly(self):
        a = crack_growth(CrackGrowthRequest.model_validate({'calculation': CALC, 'growth': BASE}))
        b = crack_growth(CrackGrowthRequest.model_validate({'calculation': CALC, 'growth': {**BASE, 'annex_law': {'law': 'paris_threshold', 'c': 3.6e-10, 'n': 3.0, 'threshold': 5.0}}}))
        self.assertEqual((a['cycles'], a['history'][-1]['a'], a['history'][-1]['c'], a['stop']), (b['cycles'], b['history'][-1]['a'], b['history'][-1]['c'], b['stop']))
        self.assertEqual(b['annex_law']['law'], 'paris_threshold')

    def test_every_further_law_grows_with_the_laws_tool_rate(self):
        for law, constants in LAWS.items():
            with self.subTest(law=law):
                settings = GrowthSettings.model_validate({**BASE, 'annex_law': {'law': law, **constants}})
                spec = resolve_law(settings, 'US')
                for dk, r in ((12.0, 0.1), (25.0, 0.3)):
                    expected = rate_block(SimpleNamespace(**settings.annex_law.model_dump(), delta_k=dk, r=r, k_max=None), False)['rate']
                    self.assertEqual(growth_rate(spec, 'US', dk, r), expected)
                r = crack_growth(CrackGrowthRequest.model_validate({'calculation': CALC, 'growth': {**BASE, 'annex_law': {'law': law, **constants}}}))
                self.assertGreater(r['cycles'], 0); self.assertEqual(r['law'], law)

    def test_rules_records_and_reports(self):
        with self.assertRaisesRegex(ValidationError, 'custom crack growth data'):
            GrowthSettings.model_validate({**BASE, 'preset': 'barsom_ferritic_pearlitic', 'annex_law': {'law': 'nasgro', **LAWS['nasgro']}})
        with self.assertRaisesRegex(ValidationError, 'K_IC|needs'):
            GrowthSettings.model_validate({**BASE, 'annex_law': {'law': 'nasgro', 'c': 3.6e-10, 'n': 3.0, 'threshold': 3.0}})
        self.assertNotIn('annex_law', GrowthSettings.model_validate(BASE).model_dump())          # earlier records keep their shape
        rl = {'mechanism': 'fatigue', 'growth': {**BASE, 'min_load_factor': 0.2, 'annex_law': {'law': 'trilinear', **LAWS['trilinear']}}, 'data_basis': 'test data', 'environment': 'air'}
        body = {**CALC, 'remaining_life': rl}
        result = calculate(CalculationRequest.model_validate(body))
        law = result['remaining_life']['law']
        self.assertEqual((law['law'], law['annex_law']['transition_2']), ('trilinear', 60.0))
        self.assertIsNotNone(derive(CalculationRequest.model_validate(body).model_dump(), json.loads(json.dumps(result))))
        with tempfile.TemporaryDirectory() as tmp, TestClient(create_app(Path(tmp)/'w.sqlite')) as client:
            saved = client.post('/api/assessments', json={**body, 'name': 'trilinear life'}); self.assertEqual(saved.status_code, 201, saved.text)
            rid = saved.json()['id']
            self.assertIn('trilinear (9F.5, custom constants', client.get(f'/api/assessments/{rid}/report').text)
            self.assertIn('Growth law (9F.5, any printed law', client.get(f'/api/assessments/{rid}/engineering-report').text)
            grown = client.post('/api/crack-growth', json={'calculation': CALC, 'growth': {**BASE, 'annex_law': {'law': 'b31_12_hydrogen'}}})
            self.assertEqual(grown.status_code, 200, grown.text); self.assertEqual(grown.json()['law'], 'b31_12_hydrogen')


if __name__ == '__main__':
    unittest.main()
