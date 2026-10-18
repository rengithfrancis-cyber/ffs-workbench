"""Through-wall crack in the assessment engine and the 9.5.2 leak-before-break block (supplied 2021 PDF 477–479, 545–546, 591–592)."""
import math
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.applicability import evaluate_applicability
from backend.ffs.crack_growth import crack_growth
from backend.ffs.engine import calculate
from backend.ffs.examples import EXAMPLES
from backend.ffs.fad import fad_ordinate
from backend.ffs.models import CalculationRequest, CrackGrowthRequest, ThroughWallRequest
from backend.ffs.through_wall import through_wall
from backend.ffs.through_wall_engine import membrane_bending

FAD = {'base_constraint': 'plane_strain', 'edge_constraint': 'plane_strain', 'lr_max': 1, 'interaction_mode': 'table_9_3'}


def payload(example='sample-9-5', **extra):
    return {'example_id': example, 'inputs': dict(EXAMPLES[example]['inputs']), 'fad': dict(FAD), **extra}


def run(example='sample-9-5', **extra):
    return calculate(CalculationRequest.model_validate(payload(example, **extra)))


class ThroughWallEngineTests(unittest.TestCase):
    def test_pressure_template_matches_stateless_calculator(self):
        i = EXAMPLES['sample-9-5']['inputs']
        result = run(crack_type='through_wall')
        stateless = through_wall(ThroughWallRequest.model_validate({
            'unit_system': 'US', 'inside_radius': i['inside_radius'], 'thickness': i['thickness'], 'half_length': i['half_length'],
            'pressure': i['pressure'], 'residual_membrane': i['residual_stress'], 'yield_strength': i['yield_strength'], 'toughness': i['toughness']}))
        self.assertEqual(result['method'], 'KCTCL'); self.assertEqual([p['position'] for p in result['points']], ['base', 'edge'])
        self.assertEqual([p['location'] for p in result['points']], ['inside_surface', 'outside_surface'])
        self.assertAlmostEqual(result['lr'], stateless['lr'], places=12)
        for engine_point, point in zip(result['points'], stateless['points']):
            self.assertAlmostEqual(engine_point['kp'], point['kp']/1000, places=10)
            self.assertAlmostEqual(engine_point['k_residual'], point['k_residual']/1000, places=10)
        for engine_point, point in zip(result['fad']['points'], stateless['points']):
            self.assertAlmostEqual(engine_point['kr'], point['fad']['kr'], places=9)
            self.assertAlmostEqual(engine_point['effective_length'], i['half_length'] + (point['k_residual']/i['yield_strength'])**2/(6*math.pi), places=10)

    def test_polynomial_template_membrane_bending_equivalent(self):
        example = 'demethanizer-cd1-1'
        i = EXAMPLES[example]['inputs']
        result = run(example, crack_type='through_wall')
        pm, pb = membrane_bending(i['primary_stress'])
        self.assertAlmostEqual(pm, sum(v/(k+1) for k, v in enumerate(i['primary_stress'])), places=9)   # Eq. 9B.4
        stateless = through_wall(ThroughWallRequest.model_validate({
            'unit_system': 'US', 'loading': 'membrane_bending', 'inside_radius': i['inside_radius'], 'thickness': i['thickness'],
            'half_length': i['half_length'], 'membrane_stress': pm, 'bending_stress': pb, 'crack_face_pressure': i['pressure'],
            'residual_membrane': i['residual_stress'], 'yield_strength': i['yield_strength'], 'toughness': i['toughness']}))
        for engine_point, point in zip(result['points'], stateless['points']):
            self.assertAlmostEqual(engine_point['kp'], point['kp']/1000, places=10)
        self.assertEqual(result['primary_loading']['equation'], '9B.157')

    def test_refusals_and_applicability(self):
        outside = next(k for k, e in EXAMPLES.items() if e['surface'] == 'outside')
        for example, extra, message in [(outside, {}, 'inside-surface templates only'),
                                        ('sample-9-5', {'pressure_sif': 'equation_9b_187'}, 'Eq. 9B.159'),
                                        ('sample-9-5', {'crack_length': 'infinite'}, 'not both'),
                                        ('sample-9-5', {'lbb': {'modulus': 29e6}}, 'surface-flaw assessment')]:
            with self.assertRaisesRegex(ValueError, message):
                run(example, crack_type='through_wall', **extra)
        with self.assertRaisesRegex(ValueError, 'Crack shape'):
            run(crack_type='through_wall', applicability={'declarations': {'crack_shape': 'semi_elliptical'}})
        screening = evaluate_applicability(CalculationRequest.model_validate(payload(crack_type='through_wall',
                                                                                     applicability={'declarations': {'crack_surface': 'inside'}})))
        checks = {c['id']: c for c in screening['checks']}
        self.assertEqual(checks['scope_crack_surface']['status'], 'not_satisfied')
        self.assertIn('through wall', checks['scope_crack_surface']['reason'])
        self.assertEqual(checks['coefficient_binding']['status'], 'satisfied'); self.assertIn('9B.6/9B.7', checks['coefficient_binding']['title'])
        too_long = evaluate_applicability(CalculationRequest.model_validate(payload(crack_type='through_wall',
                                                                                    inputs={**EXAMPLES['sample-9-5']['inputs'], 'half_length': 40})))
        self.assertEqual({c['id']: c for c in too_long['checks']}['coefficient_binding']['status'], 'not_satisfied')
        with self.assertRaisesRegex(ValueError, 'through-wall crack is not implemented'):
            crack_growth(CrackGrowthRequest.model_validate({'calculation': {**payload(crack_type='through_wall'), 'coefficients': {'mode': 'table_9b'}},
                                                           'growth': {'target_cycles': 1000}}))

    def test_default_options_keep_payload_shape(self):
        base = {'example_id': 'sample-9-5', 'inputs': EXAMPLES['sample-9-5']['inputs']}
        omitted = calculate(CalculationRequest.model_validate(base))
        explicit = calculate(CalculationRequest.model_validate({**base, 'crack_type': 'surface', 'lbb': None, 'crack_length': 'finite'}))
        self.assertEqual(omitted['input_hash'], explicit['input_hash'])
        self.assertEqual(omitted['applicability']['scope_fingerprint'], explicit['applicability']['scope_fingerprint'])


class LbbBlockTests(unittest.TestCase):
    def test_step_1_from_assessment_and_critical_length_on_the_boundary(self):
        result = run(lbb={'modulus': 29e6, 'detectable_area': 0.001})
        block = result['lbb']
        self.assertEqual(block['steps']['step_1']['status'], result['fad']['status'])
        self.assertEqual(block['lbb_flaw']['half_length'], 1.6 + 1.0)                                    # Eq. 9.21
        c = block['steps']['step_2']['critical_half_length']
        i = EXAMPLES['sample-9-5']['inputs']
        at = through_wall(ThroughWallRequest.model_validate({
            'unit_system': 'US', 'inside_radius': i['inside_radius'], 'thickness': i['thickness'], 'half_length': c, 'pressure': i['pressure'],
            'residual_membrane': i['residual_stress'], 'yield_strength': i['yield_strength'], 'toughness': i['toughness']}))
        self.assertAlmostEqual(max(p['fad']['kr'] for p in at['points'])/fad_ordinate(at['lr']), 1, delta=1e-6)
        self.assertIn('pressure form', block['loading_basis'])

    def test_si_equivalence_and_requirements(self):
        us = run(lbb={'modulus': 29e6})['lbb']
        i = EXAMPLES['sample-9-5']['inputs']
        mpa = 0.006894757293168361
        si_inputs = {**i, 'unit_system': 'SI', 'inside_radius': i['inside_radius']*25.4, 'thickness': i['thickness']*25.4, 'depth': i['depth']*25.4,
                     'half_length': i['half_length']*25.4, 'pressure': i['pressure']*mpa, 'residual_stress': i['residual_stress']*mpa,
                     'yield_strength': i['yield_strength']*mpa, 'toughness': i['toughness']*mpa*math.sqrt(0.0254), 'temperature': (i['temperature']-32)/1.8}
        si = calculate(CalculationRequest.model_validate({**payload(), 'inputs': si_inputs, 'lbb': {'modulus': 29e6*mpa}}))['lbb']
        self.assertAlmostEqual(si['steps']['step_2']['critical_half_length']/(us['steps']['step_2']['critical_half_length']*25.4), 1, delta=1e-6)
        self.assertAlmostEqual(si['leak_area_critical']['leak_area']/(us['leak_area_critical']['leak_area']*25.4**2), 1, delta=1e-5)
        with self.assertRaisesRegex(ValueError, 'needs the current-input FAD'):
            calculate(CalculationRequest.model_validate({**payload(lbb={'modulus': 29e6}), 'fad': None}))
        with self.assertRaisesRegex(ValueError, 'automatic Table 9.3'):
            run(lbb={'modulus': 29e6}, fad={**FAD, 'interaction_mode': 'published_example'})

    def test_save_and_report(self):
        with tempfile.TemporaryDirectory() as directory:
            with TestClient(create_app(Path(directory)/'test.sqlite')) as client:
                tw = client.post('/api/assessments', json={**payload(crack_type='through_wall'), 'name': 'Through-wall'})
                self.assertEqual(tw.status_code, 201, tw.text)
                html = client.get('/api/assessments/'+tw.json()['id']+'/report').text
                for text in ('Through-wall crack influence coefficients', 'Mt (9C.8)', 'Depth (stored, unused by active method)', 'inside surface'):
                    self.assertIn(text, html)
                surface = client.post('/api/assessments', json={**payload(lbb={'modulus': 29e6, 'detectable_area': 0.001}), 'name': 'LBB'})
                self.assertEqual(surface.status_code, 201, surface.text)
                html = client.get('/api/assessments/'+surface.json()['id']+'/report').text
                for text in ('Leak-before-break · 9.5.2', 'Eq. 9.21', 'STEP 2', '9.5.2.2(d)'):
                    self.assertIn(text, html)
                compared = client.post('/api/compare', json={'assessment_ids': [surface.json()['id'], tw.json()['id']]}).json()
                self.assertEqual([r['crack_type'] for r in compared['runs']], ['surface', 'through_wall'])


if __name__ == '__main__':
    unittest.main()
