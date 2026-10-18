"""Engine integration of the infinite-length longitudinal crack (KCSCLL1/KCSCLL2, supplied 2021 PDF 547–548, 595–596, 775, 787)."""
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.applicability import evaluate_applicability
from backend.ffs.engine import calculate
from backend.ffs.examples import EXAMPLES
from backend.ffs.infinite_crack import infinite_crack, lookup
from backend.ffs.models import CalculationRequest, InfiniteCrackRequest
from backend.storage import Store

ROOT = Path(__file__).resolve().parents[1]
FAD = {'base_constraint': 'plane_strain', 'edge_constraint': 'plane_strain', 'lr_max': 1, 'interaction_mode': 'table_9_3'}


def payload(example='sample-9-5', **extra):
    return {'example_id': example, 'inputs': dict(EXAMPLES[example]['inputs']), 'crack_length': 'infinite', 'fad': dict(FAD), **extra}


def run(example='sample-9-5', **extra):
    return calculate(CalculationRequest.model_validate(payload(example, **extra)))


class InfiniteEngineTests(unittest.TestCase):
    def test_pressure_template_matches_stateless_calculator(self):
        result = run()
        i = EXAMPLES['sample-9-5']['inputs']
        stateless = infinite_crack(InfiniteCrackRequest(
            unit_system='US', inside_radius=i['inside_radius'], thickness=i['thickness'], depth=i['depth'], pressure=i['pressure'],
            residual_stress=i['residual_stress'], yield_strength=i['yield_strength'], toughness=i['toughness']))
        self.assertEqual(result['method'], 'KCSCLL1'); self.assertEqual(result['crack_length'], 'infinite')
        self.assertEqual(len(result['points']), 1); self.assertEqual(result['points'][0]['location'], 'deepest_point')
        self.assertAlmostEqual(result['points'][0]['kp'], stateless['kp']/1000, places=10)        # ksi√in
        self.assertAlmostEqual(result['lr'], stateless['lr'], places=12)
        self.assertAlmostEqual(result['fad']['points'][0]['kr'], stateless['fad']['kr'], places=10)
        self.assertEqual(result['fad']['status'], stateless['fad']['status'])
        self.assertEqual(result['coefficient_provenance']['mode'], 'table_9b_10')
        self.assertNotIn('lookup', result['coefficient_provenance'])  # the A0/A1 lookup view must not pick it up
        self.assertEqual(result['disposition'], 'not_evaluated')

    def test_polynomial_template_eq_9b178_with_crack_face_pressure_and_secondary(self):
        example = 'demethanizer-cd1-1'
        i = EXAMPLES[example]['inputs']
        secondary = [2000, -1000, 0, 0, 0]
        result = run(example, stress_profiles={'residual': {'mode': 'uniform'},
                                               'secondary': {'mode': 'polynomial', 'coefficients': secondary, 'source': 'test'}})
        self.assertEqual(result['method'], 'KCSCLL2')
        a, t, r = i['depth'], i['thickness'], i['inside_radius']
        g, _ = lookup('9B.10', 'inside', t/r, a/t)
        s = i['primary_stress']
        root = math.sqrt(math.pi*a)
        kp = (g[0]*(s[0]+i['pressure'])+sum(g[k]*s[k]*(a/t)**k for k in range(1, 5)))*root
        self.assertAlmostEqual(result['points'][0]['kp'], kp/1000, places=9)
        self.assertAlmostEqual(result['points'][0]['k_secondary'], (g[0]*2000-g[1]*1000*(a/t))*root/1000, places=9)
        self.assertAlmostEqual(result['points'][0]['k_residual'], g[0]*i['residual_stress']*root/1000, places=9)
        pm = sum(v/(k+1) for k, v in enumerate(s)); pb = -s[1]/2-s[2]/2-9*s[3]/20-6*s[4]/15
        alpha = a/t
        ref = (pb+math.sqrt(pb**2+9*(pm*(1-alpha))**2))/(3*(1-alpha)**2)
        self.assertAlmostEqual(result['lr'], ref/i['yield_strength'], places=12)
        self.assertEqual({row['symbol'] for row in result['trace']} & {'a/c', 'Q'}, set())

    def test_refusals_and_published_interaction(self):
        for extra, message in [({'coefficients': {'mode': 'manual', 'method': 'KCSCLE1', 'surface': 'inside', 'a0': [1]*7, 'a1': None,
                                                  'geometry': {'t_over_ri': 0.5, 'a_over_c': 0.5, 'a_over_t': 0.5}, 'source': 's', 'entered_by': 'e'}},
                                 'Manual A0/A1'),
                                ({'pressure_sif': 'equation_9b_187'}, 'Eq. 9B.176'),
                                ({'pressure_reference': 'neglect_small_bending'}, 'Pb = p/2')]:
            with self.assertRaisesRegex(ValueError, message):
                run(**extra)
        outside = next(k for k, e in EXAMPLES.items() if e['surface'] == 'outside')
        with self.assertRaisesRegex(ValueError, 'inside-surface templates only'):
            run(outside)
        published = run(fad={**FAD, 'interaction_mode': 'published_example'})
        self.assertFalse(published['fad']['complete'])
        self.assertIn('Published ξ', published['fad']['points'][0]['missing'])

    def test_applicability_declarations_and_level2_length(self):
        screening = evaluate_applicability(CalculationRequest.model_validate(payload(applicability={'declarations': {'crack_shape': 'semi_elliptical'}})))
        self.assertIn('infinite length', {c['id']: c for c in screening['checks']}['scope_crack_shape']['reason'])
        self.assertIn('scope_crack_shape', screening['blocking_checks'])
        result = run()
        checks = {c['id']: c for c in result['applicability']['checks']}
        self.assertEqual(checks['level2_crack_length']['status'], 'not_satisfied')
        self.assertIn('Infinite-length', checks['level2_crack_length']['reason'])
        self.assertEqual(checks['coefficient_binding']['status'], 'satisfied')
        self.assertIn('Table 9B.10', checks['coefficient_binding']['title'])
        with self.assertRaisesRegex(ValueError, 'Crack shape'):
            run(applicability={'declarations': {'crack_shape': 'other'}})
        ok = run(applicability={'declarations': {'crack_shape': 'infinite_length'}})
        self.assertEqual({c['id']: c for c in ok['applicability']['checks']}['scope_crack_shape']['status'], 'satisfied')

    def test_finite_requests_keep_their_payload_shape(self):
        base = {'example_id': 'sample-9-5', 'inputs': EXAMPLES['sample-9-5']['inputs']}
        omitted = calculate(CalculationRequest.model_validate(base))
        explicit = calculate(CalculationRequest.model_validate({**base, 'crack_length': 'finite'}))
        self.assertEqual(omitted['input_hash'], explicit['input_hash'])
        self.assertEqual(omitted['applicability']['scope_fingerprint'], explicit['applicability']['scope_fingerprint'])
        infinite = calculate(CalculationRequest.model_validate({**base, 'crack_length': 'infinite'}))
        self.assertNotEqual(infinite['input_hash'], omitted['input_hash'])
        self.assertEqual(len(omitted['points']), 2)

    def test_save_report_and_archived_study_without_recalculation(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory)/'test.sqlite'
            with TestClient(create_app(db)) as client:
                saved = client.post('/api/assessments', json={**payload(), 'name': 'Infinite'})
                self.assertEqual(saved.status_code, 201, saved.text)
                row = saved.json()
                self.assertEqual(row['result']['method'], 'KCSCLL1')
                html = client.get('/api/assessments/'+row['id']+'/report').text
                for text in ('Infinite-length solution influence coefficients', 'Eq. 9B.176', 'Half length (stored, unused by active method)',
                             'Table 9B.10 G0–G4 at the deepest point'):
                    self.assertIn(text, html)
                finite = client.post('/api/assessments', json={'example_id': 'sample-9-5', 'inputs': EXAMPLES['sample-9-5']['inputs'],
                                                               'fad': dict(FAD), 'name': 'Finite'}).json()
                comparison = client.post('/api/compare', json={'assessment_ids': [finite['id'], row['id']]})
                self.assertEqual(comparison.status_code, 200, comparison.text)
                compared = comparison.json()
                self.assertEqual([r['crack_length'] for r in compared['runs']], ['finite', 'infinite'])
                self.assertFalse(any('edge' in r['label'] for r in compared['results']))
                self.assertTrue(any('Crack length' in n for n in compared['notes']))
                bad = client.post('/api/calculate', json=payload(pressure_sif='equation_9b_187'))
                self.assertEqual(bad.status_code, 422)
                original = json.loads((ROOT/'docs/fixtures/engine-0150-saved-study-response.json').read_text())
                record, _ = Store(db).save_study(original['preview'], record_version='1.0.0', project_id=None, source_study_id=None,
                                                 idempotency_key=str(uuid4()), command_hash='legacy-0150')
                with patch('backend.ffs.engine._calculate', side_effect=AssertionError('No recalculation')):
                    reopened = client.get('/api/studies/'+record['id']).json()
                    report = client.get('/api/studies/'+record['id']+'/report').text
                self.assertEqual(reopened['preview'], original['preview'])
                self.assertNotIn('Infinite-length', report)


if __name__ == '__main__':
    unittest.main()
