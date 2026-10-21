"""0.99.9 (EDR-H48): the eight 9B.14 arbitrary-stress solutions (KPSCL2, KPSCE3, KCSCLL3, KCSCLE3, KCSCCL3, KCSCCE3, KSSCCL3, KSSCCE3) as an
assessment route — the `arbitrary` block routes to the weight-function calculator (0.98.4/0.98.12) in the assessment's units; the residual and
secondary profiles are integrated through the same weight function; saved runs, both reports, templates, the guide, relevance and applicability follow."""
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend import templates
from backend.app import create_app
from backend.engineering_report import derive
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest, WeightFunctionRequest
from backend.ffs.relevance import input_relevance
from backend.ffs.solution_guide import guide
from backend.ffs.weight_function import weight_function

US = dict(unit_system='US', inside_radius=10, thickness=1, depth=0.25, half_length=0.8, pressure=200, primary_stress=[0]*5, residual_stress=4000,
          yield_strength=40000, toughness=80000, temperature=70)
SF = 0.006894757293168361
SI = dict(unit_system='SI', inside_radius=254, thickness=25.4, depth=6.35, half_length=20.32, pressure=200*SF, primary_stress=[0]*5, residual_stress=4000*SF,
          yield_strength=40000*SF, toughness=80000*SF*0.0254**0.5, temperature=21)
FAD = {'interaction_mode': 'table_9_3', 'base_constraint': 'plane_strain', 'edge_constraint': 'plane_stress', 'lr_max': 1}
PTS = [[0, 12000], [0.25, 9000], [0.5, 7000], [1, 4000]]
RADIUS = {'plate_infinite': None, 'plate_semi': None, 'cyl_long_infinite': 10, 'cyl_long_semi': 10, 'cyl_circ_360': 10, 'cyl_circ_semi': 10, 'sphere_360': 60, 'sphere_semi': 60}
CODES = {'plate_infinite': 'KPSCL2', 'plate_semi': 'KPSCE3', 'cyl_long_infinite': 'KCSCLL3', 'cyl_long_semi': 'KCSCLE3', 'cyl_circ_360': 'KCSCCL3',
         'cyl_circ_semi': 'KCSCCE3', 'sphere_360': 'KSSCCL3', 'sphere_semi': 'KSSCCE3'}
PROFILES = {'residual': {'mode': 'polynomial', 'coefficients': [4000, -2000, 500, 0, 0], 'source': 's'},
            'secondary': {'mode': 'polynomial', 'coefficients': [1000, -400, 0, 0, 0], 'source': 's'}}


def body(fam, inputs=US, pts=PTS, **extra):
    inp = {**inputs, 'inside_radius': (RADIUS[fam] or 10)*(inputs['thickness'])}
    return json.loads(json.dumps({'example_id': 'sample-9-5', 'inputs': inp, 'fad': FAD,
                                  'arbitrary': {'family': fam, 'stress_points': pts, 'stress_source': 't', **extra.pop('arb', {})}, **extra}))


def tool(fam):
    return weight_function(WeightFunctionRequest.model_validate({'unit_system': 'US', 'family': fam, 'inside_radius': RADIUS[fam], 'thickness': 1, 'depth': 0.25,
                                                                 'half_length': 0.8 if fam.endswith('semi') else None, 'pressure': 200 if fam.startswith('cyl_circ') else 0,
                                                                 'stress_points': PTS, 'residual_stress': 4000, 'yield_strength': 40000, 'toughness': 80000}))


class ArbitraryRouteTests(unittest.TestCase):
    def test_every_family_reproduces_the_weight_function_calculator(self):
        for fam in CODES:
            with self.subTest(family=fam):
                r, t = calculate(CalculationRequest.model_validate(body(fam))), tool(fam)
                self.assertEqual((r['method'], r['component_geometry']), (CODES[fam], 'arbitrary'))
                self.assertEqual((r['lr'], [p['kp'] for p in r['points']]), (t['lr'], [p['kp']*0.001 for p in t['points']]))
                # a uniform residual profile through the weight function equals the calculator's uniform-residual identity
                self.assertEqual([round(p['k_residual'], 9) for p in r['points']], [round(p['k_residual']*0.001, 9) for p in t['points']])
                self.assertEqual([round(p['kr'], 10) for p in r['fad']['points']], [round(p['fad']['kr'], 10) for p in t['points']])
                self.assertEqual(len(r['points']), 2 if fam.endswith('semi') else 1)

    def test_profiles_through_the_weight_function_and_worked_equations(self):
        for fam in CODES:
            for inputs, pts in ((US, PTS), (SI, [[x, s*SF] for x, s in PTS])):
                with self.subTest(family=fam, units=inputs['unit_system']):
                    request = CalculationRequest.model_validate(body(fam, inputs, pts, stress_profiles=PROFILES))
                    r = calculate(request)
                    self.assertTrue(all(p['k_residual'] > 0 and p['k_secondary'] > 0 for p in r['points']))
                    self.assertIsNotNone(derive(request.model_dump(), json.loads(json.dumps(r))), 'worked equations must reproduce the record')
        request = CalculationRequest.model_validate(body('cyl_circ_semi', stress_profiles=PROFILES))
        tampered = json.loads(json.dumps(calculate(request))); tampered['arbitrary_solution']['points'][0]['wf']['m1'] *= 1.001
        self.assertIsNone(derive(request.model_dump(), tampered))
        # a linear residual profile through the weight function: K_R = σ0·G0·√(πa/Q) + σ1·G1·(a/t)·√(πa/Q) (the identities), to sampling accuracy
        import math
        r = calculate(CalculationRequest.model_validate(body('cyl_long_semi', stress_profiles={'residual': {'mode': 'polynomial', 'coefficients': [3000, -1200, 0, 0, 0], 'source': 's'},
                                                                                               'secondary': {'mode': 'none'}})))
        p, sol = r['points'][0], r['arbitrary_solution']['points'][0]
        q = r['arbitrary_solution']['q']
        expected = (3000*sol['g0'] - 1200*sol['g1']*0.25)*math.sqrt(math.pi*0.25/q)*0.001
        self.assertAlmostEqual(p['k_residual'], expected, delta=abs(expected)*1e-6)

    def test_rules_guide_relevance_applicability_and_templates(self):
        for arb, message in [({'half_width': 5}, 'semi-elliptical plate family'), ({'surface': 'outside'}, 'no inside or outside surface')]:
            with self.subTest(arb=arb), self.assertRaisesRegex(ValidationError, message):
                CalculationRequest.model_validate(body('plate_infinite', arb=arb))
        with self.assertRaisesRegex(ValidationError, 'span the full wall'):
            CalculationRequest.model_validate(body('cyl_long_semi', pts=[[0, 1], [0.6, 1]]))
        with self.assertRaisesRegex(ValueError, 'carries 2 component blocks'):
            calculate(CalculationRequest.model_validate(body('cyl_long_semi', hole={'shape': 'sc2', 'hole_radius': 1, 'membrane_stress': 1, 'stress_source': 'h'})))
        rel = input_relevance(body('plate_infinite'))['fields']
        self.assertEqual({k: rel[k]['used'] for k in ('inside_radius', 'pressure', 'half_length', 'depth')}, {'inside_radius': False, 'pressure': False, 'half_length': False, 'depth': True})
        self.assertTrue(input_relevance(body('cyl_circ_semi'))['fields']['pressure']['used'])
        for d, cid, fam in [({'component': 'cylinder', 'crack': 'surface', 'orientation': 'longitudinal', 'extent': 'finite'}, 'cyl_long_surface_arbitrary', 'cyl_long_semi'),
                            ({'component': 'cylinder', 'crack': 'surface', 'orientation': 'circumferential', 'extent': 'full'}, 'cyl_circ_surface_arbitrary', 'cyl_circ_360'),
                            ({'component': 'sphere', 'crack': 'surface', 'extent': 'finite'}, 'sph_surface_arbitrary', 'sphere_semi'),
                            ({'component': 'plate', 'crack': 'surface', 'extent': 'full'}, 'plt_surface_infinite_arbitrary', 'plate_infinite'),
                            ({'component': 'plate', 'crack': 'surface', 'extent': 'finite'}, 'plt_surface_arbitrary', 'plate_semi')]:
            decl = {'surface': 'inside', 'loading': 'polynomial', 'joint': 'none', 'orientation': 'longitudinal', **d}
            c = {x['id']: x for x in guide(decl)['candidates']}[cid]
            self.assertEqual((c['status'], c['route']['family']), ('available', fam))
        decl = {'component': 'cylinder', 'crack': 'surface', 'orientation': 'longitudinal', 'extent': 'finite', 'surface': 'inside', 'loading': 'polynomial', 'joint': 'none'}
        r = calculate(CalculationRequest.model_validate(body('cyl_long_semi', solution_selection={'declaration': decl, 'chosen': 'cyl_long_surface_arbitrary', 'reason': 't'},
                                                             applicability={'declarations': {'component': 'cylinder', 'crack_surface': 'inside', 'crack_shape': 'semi_elliptical', 'orientation': 'longitudinal'}})))
        checks = {c['id']: c['status'] for c in r['applicability']['checks']}
        self.assertEqual(r['solution_selection']['chosen']['id'], 'cyl_long_surface_arbitrary')
        self.assertEqual((checks['scope_component'], checks['scope_crack_surface'], checks['scope_crack_shape'], checks['coefficient_binding']), ('satisfied',)*4)
        t = templates.build({'name': 'Seam with σ(x)', 'declaration': decl, 'calculation': body('cyl_long_semi'), 'keep_steps': ['geometry', 'loads']})
        self.assertEqual((t['route'], t['calculation']['arbitrary']['family']), ('cyl_long_surface_arbitrary', 'cyl_long_semi'))

    def test_saved_runs_and_reports(self):
        with tempfile.TemporaryDirectory() as tmp, TestClient(create_app(Path(tmp)/'w.sqlite')) as client:
            for fam in ('cyl_circ_semi', 'plate_infinite'):
                with self.subTest(family=fam):
                    saved = client.post('/api/assessments', json={**body(fam), 'name': fam})
                    self.assertEqual(saved.status_code, 201, saved.text)
                    rid = saved.json()['id']
                    report = client.get(f'/api/assessments/{rid}/engineering-report').text
                    self.assertIn('worked equations reproduced from the record', report); self.assertIn('9B.14 weight function', report)
                    evidence = client.get(f'/api/assessments/{rid}/report').text
                    self.assertIn('Arbitrary-stress solution (9B.14 weight function)', evidence); self.assertIn('Entered stress distribution', evidence)


if __name__ == '__main__':
    unittest.main()
