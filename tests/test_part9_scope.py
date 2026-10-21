"""0.99.15 (EDR-H54): Part 9 scope — 9.1.3–9.1.6, 9.2.1, 9.2.2(d) with Level 3, 9.2.3 and 9.2.4 declarations and checks, and the 9.1.1/9.1.2/
9.1.5/9.4.1.2 basis statements in the record and the engineering report (supplied 2021 PDF 456–458, 468)."""
import copy
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.applicability import evaluate_applicability
from backend.ffs.engine import calculate
from backend.ffs.models import ApplicabilityDeclarations, CalculationRequest
from test_pressure_solution import full_pressure

RL = {'mechanism': 'fatigue', 'growth': {'preset': 'custom', 'law': 'paris', 'c': 3.6e-10, 'n': 3.0, 'target_cycles': 1e4},
      'data_basis': 'test data', 'environment': 'air'}
L3 = {'method': 'A', 'uncertainty': 'sensitivity_analysis', 'uncertainty_reference': 'test', 'documentation': 'test'}


def body(**declared):
    d = full_pressure()
    d['applicability'] = {'declarations': declared, 'reviews': {}}
    return d


def checks(d):
    return {c['id']: c for c in evaluate_applicability(CalculationRequest.model_validate(d))['checks']}


class ScopeTests(unittest.TestCase):
    def test_records_keep_their_shape_until_scope_is_declared(self):
        dumped = ApplicabilityDeclarations().model_dump()
        for key in ('flaw_type', 'damage_mechanism', 'predominant_crack', 'design_code', 'high_gradients'):
            self.assertNotIn(key, dumped)
        self.assertEqual(ApplicabilityDeclarations(flaw_type='planar_crack').model_dump()['flaw_type'], 'planar_crack')
        c = checks(body())
        for key in ('flaw_type', 'damage_mechanism', 'design_code'):
            self.assertEqual(c['part9_scope_' + key]['status'], 'requires_review')

    def test_exclusions_block_calculation(self):
        for declared, word in (({'flaw_type': 'groove_notch'}, 'Part 12'), ({'design_code': 'other'}, 'recognized code'),
                               ({'predominant_crack': 'not_identifiable'}, 'damage-mechanics')):
            with self.subTest(declared=declared):
                with self.assertRaisesRegex(ValueError, word):
                    calculate(CalculationRequest.model_validate(body(**declared)))

    def test_declared_scope_and_mechanism_consistency(self):
        c = checks(body(flaw_type='volumetric_as_planar', damage_mechanism='fatigue', crack_growth='no_growth_expected', design_code='recognized_code'))
        self.assertEqual(c['part9_scope_flaw_type']['status'], 'satisfied'); self.assertIn('9.1.4', c['part9_scope_flaw_type']['reason'])
        self.assertIn('crack growth rate', c['part9_scope_damage_mechanism']['reason'])
        self.assertEqual(c['part9_scope_mechanism_growth']['status'], 'requires_review')
        env = checks(body(damage_mechanism='stress_corrosion'))
        self.assertEqual(env['part9_scope_predominant_crack']['status'], 'requires_review')
        self.assertEqual(checks(body(damage_mechanism='stress_corrosion', predominant_crack='identified'))['part9_scope_predominant_crack']['status'], 'satisfied')

    def test_growing_flaw_goes_to_level_3_with_remaining_life(self):
        with self.assertRaisesRegex(ValueError, 'remaining-life evaluation'):
            calculate(CalculationRequest.model_validate(body(crack_growth='growth_expected')))
        rl = {**body(crack_growth='growth_expected', assessment_level='level_3'), 'remaining_life': RL}
        c = checks(rl)
        self.assertEqual(c['part9_crack_growth']['status'], 'requires_review')
        self.assertEqual(c['part9_scope_level3_indicated']['status'], 'requires_review')
        full = {**rl, 'level3': L3}
        c = checks(full)
        self.assertEqual(c['part9_crack_growth']['status'], 'satisfied')
        self.assertEqual(c['part9_scope_level3_indicated']['status'], 'satisfied')
        self.assertEqual(c['scope_assessment_level']['status'], 'satisfied')       # Level 3 declared with the Level 3 record
        result = calculate(CalculationRequest.model_validate(full))
        self.assertIn('remaining_life', result)
        self.assertEqual(checks(body(assessment_level='level_3'))['scope_assessment_level']['status'], 'not_satisfied')   # without the record

    def test_level_3_indicated_by_gradients(self):
        c = checks(body(high_gradients='present'))
        self.assertEqual(c['part9_scope_level3_indicated']['status'], 'requires_review'); self.assertIn('9.2.3(c)', c['part9_scope_level3_indicated']['reason'])
        self.assertEqual(checks(body(high_gradients='none'))['part9_scope_level3_indicated']['status'], 'satisfied')

    def test_basis_statements_and_report(self):
        result = calculate(CalculationRequest.model_validate(body(flaw_type='planar_crack')))
        self.assertEqual([b['clause'] for b in result['applicability']['part9_basis']], ['9.1.1', '9.1.2', '9.1.5', '9.4.1.2'])
        self.assertEqual(result['applicability']['level_2_eligibility']['part_9_2_2_a_to_d'], 'incomplete')
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'s.sqlite'))
            rec = client.post('/api/assessments', json={**body(flaw_type='planar_crack', damage_mechanism='fabrication'), 'name': 'scope'}).json()
            html = client.get(f"/api/assessments/{rec['id']}/engineering-report").text
            client.close()
        for needle in ('Part 9 Scope and Basis (9.1, 9.2)', 'Failure Assessment Diagram (FAD) method', 'Section VIII, Division 2', 'Declared planar crack'):
            self.assertIn(needle, html)


if __name__ == '__main__':
    unittest.main()
