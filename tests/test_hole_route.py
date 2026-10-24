"""0.99.8 (EDR-H47): cracks at a hole in a plate (KPHTC1/KPHTC2, KPHSC1/KPHSC2 with RPHTC1/RPHTC2/RPHSC1/RPHSC2) as an assessment route — the
`hole` block routes to the plate-with-hole calculator (0.98.6) in the assessment's units; saved runs, both reports, templates, the solution
guide, relevance and applicability follow; residual and secondary profiles enter through their membrane equivalents (EDR-C76)."""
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
from backend.ffs.hole import hole
from backend.ffs.models import CalculationRequest, HoleRequest
from backend.ffs.relevance import input_relevance
from backend.ffs.solution_guide import guide

US = dict(unit_system='US', inside_radius=60, thickness=1, depth=0.3, half_length=0.5, pressure=0, primary_stress=[0]*5, residual_stress=5000,
          yield_strength=40000, toughness=80000, temperature=70)
SI = dict(unit_system='SI', inside_radius=1524, thickness=25.4, depth=7.62, half_length=12.7, pressure=0, primary_stress=[0]*5, residual_stress=34.5,
          yield_strength=276, toughness=87.9, temperature=21)
FAD = {'interaction_mode': 'table_9_3', 'base_constraint': 'plane_strain', 'edge_constraint': 'plane_stress', 'lr_max': 1}
SECONDARY = {'residual': {'mode': 'uniform'}, 'secondary': {'mode': 'polynomial', 'coefficients': [1000, -400, 0, 0, 0], 'source': 's'}}
CASES = {
    'tc1 biaxial': {'shape': 'tc1', 'cracks': 'one', 'hole_radius': 1.0, 'biaxiality': 0.5, 'membrane_stress': 20000, 'bending_stress': 2000, 'stress_source': 't'},
    'tc2': {'shape': 'tc2', 'hole_radius': 1.0, 'membrane_stress': 20000, 'stress_source': 't'},
    'sc1 bore': {'shape': 'sc1', 'hole_radius': 1.0, 'half_width': 10, 'membrane_stress': 20000, 'stress_source': 't'},
    'sc2 corner one crack': {'shape': 'sc2', 'cracks': 'one', 'hole_radius': 1.0, 'half_width': 10, 'membrane_stress': 20000, 'bending_stress': 3000, 'crack_face_pressure': 100, 'stress_source': 't'},
    'sc2 corner two cracks wide': {'shape': 'sc2', 'hole_radius': 1.5, 'membrane_stress': 18000, 'bending_stress': 1000, 'stress_source': 't'},
}
DECL_TW = {'component': 'plate_with_hole', 'crack': 'through_wall', 'orientation': 'longitudinal', 'extent': 'finite', 'surface': 'inside', 'loading': 'membrane_bending', 'joint': 'none'}
DECL_SURF = {**DECL_TW, 'crack': 'surface'}


def body(h, inputs=US, **extra):
    return json.loads(json.dumps({'example_id': 'sample-9-5', 'inputs': inputs, 'fad': FAD, 'hole': h, **extra}))


def tool(h, inputs=US):
    kw = {k: v for k, v in h.items() if k not in ('stress_source', 'shape')}
    return hole(HoleRequest.model_validate({'unit_system': inputs['unit_system'], 'kind': h['shape'], 'thickness': inputs['thickness'], 'half_length': inputs['half_length'],
                                           'depth': None if h['shape'].startswith('tc') else inputs['depth'], 'residual_stress': inputs['residual_stress'],
                                           'yield_strength': inputs['yield_strength'], 'toughness': inputs['toughness'], **kw}))


class HoleRouteTests(unittest.TestCase):
    def test_the_route_reproduces_the_hole_calculator(self):
        for name, h in CASES.items():
            with self.subTest(name=name):
                request = CalculationRequest.model_validate(body(h, stress_profiles=SECONDARY))
                r, t = calculate(request), tool(h)
                self.assertEqual(r['method'], t['solution'].split(' / ')[0])
                self.assertEqual((r['lr'], [p['kp'] for p in r['points']]), (t['lr'], [p['kp']*0.001 for p in t['points']]))
                self.assertEqual([p['k_residual'] for p in r['points']], [p['k_residual']*0.001 for p in t['points']])
                self.assertTrue(all(p['k_secondary'] > 0 for p in r['points']))        # the secondary polynomial's membrane equivalent (800 psi) through Mm
                self.assertEqual(r['component_geometry'], 'hole'); self.assertEqual(r['coefficient_provenance']['mode'], 'hole_solution')
                self.assertEqual([p['location'] for p in r['points']], ['crack_tip'] if h['shape'].startswith('tc') else ['deepest_point', 'surface_point'])
                self.assertIsNotNone(derive(request.model_dump(), json.loads(json.dumps(r))), f'{name}: worked equations must reproduce the record')
        # FAD agreement without a secondary profile (the tool has no secondary input unless given)
        for name in ('tc1 biaxial', 'sc2 corner one crack'):
            r, t = calculate(CalculationRequest.model_validate(body(CASES[name]))), tool(CASES[name])
            self.assertEqual([round(p['kr'], 12) for p in r['fad']['points']], [round(p['fad']['kr'], 12) for p in t['points']])
        # SI run derives and a tampered factor fails
        h = {'shape': 'sc2', 'hole_radius': 25.4, 'half_width': 254, 'membrane_stress': 138, 'bending_stress': 20, 'stress_source': 't'}
        request = CalculationRequest.model_validate(body(h, inputs=SI))
        r = calculate(request)
        self.assertEqual((r['method'], r['sif_unit']), ('KPHSC2', 'MPa√m'))
        self.assertEqual(r['lr'], tool(h, SI)['lr'])
        self.assertIsNotNone(derive(request.model_dump(), json.loads(json.dumps(r))))
        tampered = json.loads(json.dumps(r)); tampered['hole_solution']['points'][0]['factors']['mm'] *= 1.001
        self.assertIsNone(derive(request.model_dump(), tampered))

    def test_rules_relevance_guide_and_applicability(self):
        rel = input_relevance(body(CASES['tc1 biaxial']))['fields']
        self.assertEqual({k: rel[k]['used'] for k in ('inside_radius', 'pressure', 'depth', 'half_length')}, {'inside_radius': False, 'pressure': False, 'depth': False, 'half_length': True})
        self.assertTrue(input_relevance(body(CASES['sc1 bore']))['fields']['depth']['used'])
        for h, message in [({'shape': 'tc1', 'hole_radius': 1, 'membrane_stress': 1, 'stress_source': 't'}, 'one crack'),
                           ({'shape': 'tc2', 'cracks': 'one', 'hole_radius': 1, 'membrane_stress': 1, 'stress_source': 't'}, 'two symmetric'),
                           ({'shape': 'tc2', 'hole_radius': 1, 'half_width': 5, 'membrane_stress': 1, 'stress_source': 't'}, 'half-width W blank'),
                           ({'shape': 'sc1', 'hole_radius': 1, 'membrane_stress': 1, 'bending_stress': 1, 'stress_source': 't'}, 'membrane-stress solution'),
                           ({'shape': 'sc2', 'hole_radius': 1, 'biaxiality': 0.5, 'membrane_stress': 1, 'stress_source': 't'}, 'through-wall solutions')]:
            with self.subTest(h=h), self.assertRaisesRegex(ValidationError, message):
                CalculationRequest.model_validate(body(h))
        with self.assertRaisesRegex(ValueError, 'Rh/t'):
            calculate(CalculationRequest.model_validate(body({**CASES['sc1 bore'], 'hole_radius': 5.0})))
        with self.assertRaisesRegex(ValueError, 'Choose one component'):
            calculate(CalculationRequest.model_validate(body(CASES['tc2'], plate={'shape': 'through_wall', 'membrane_stress': 1, 'stress_source': 'p'})))
        tw = {c['id']: c for c in guide(DECL_TW)['candidates']}
        self.assertEqual({k: v['status'] for k, v in tw.items()}, {'hole_kphtc1': 'available', 'hole_kphtc2': 'available'})
        self.assertEqual((tw['hole_kphtc1']['route']['cracks'], tw['hole_kphtc2']['route']['shape']), ('one', 'tc2'))
        surf = {c['id']: c for c in guide(DECL_SURF)['candidates']}
        self.assertEqual(sorted(surf), ['hole_kphsc1'])                      # 0.99.38 (UI-010): bore surface crack only
        self.assertEqual([c['id'] for c in guide({**DECL_SURF, 'crack': 'corner'})['candidates']], ['hole_kphsc2'])   # corner crack at the hole
        self.assertEqual(guide({**DECL_TW, 'crack': 'embedded'})['candidates'][0]['status'], 'not_implemented')
        r = calculate(CalculationRequest.model_validate(body(CASES['tc1 biaxial'], solution_selection={'declaration': DECL_TW, 'chosen': 'hole_kphtc1', 'reason': 't'},
                                                             applicability={'declarations': {'component': 'plate_with_hole', 'crack_surface': 'through_wall', 'crack_shape': 'through_wall'}})))
        checks = {c['id']: c['status'] for c in r['applicability']['checks']}
        self.assertEqual(r['solution_selection']['chosen']['id'], 'hole_kphtc1')
        self.assertEqual((checks['scope_component'], checks['scope_crack_surface'], checks['scope_crack_shape']), ('satisfied', 'satisfied', 'satisfied'))
        self.assertEqual(checks['level2_discontinuity_distance'], 'not_satisfied')             # the hole is a major structural discontinuity (Lmsd = 0)
        # 0.99.38 (UI-010): a corner crack at the hole is declared as a corner crack; the old surface declaration no longer finds KPHSC2
        t = templates.build({'name': 'Bolt-hole corner crack', 'declaration': {**DECL_SURF, 'crack': 'corner'}, 'calculation': body(CASES['sc2 corner one crack']), 'keep_steps': ['geometry', 'loads']})
        self.assertEqual((t['route'], t['calculation']['hole']['shape']), ('hole_kphsc2', 'sc2'))

    def test_saved_runs_and_reports(self):
        with tempfile.TemporaryDirectory() as tmp, TestClient(create_app(Path(tmp)/'w.sqlite')) as client:
            for name in ('tc1 biaxial', 'sc2 corner one crack'):
                with self.subTest(name=name):
                    saved = client.post('/api/assessments', json={**body(CASES[name]), 'name': name})
                    self.assertEqual(saved.status_code, 201, saved.text)
                    record = saved.json()
                    report = client.get(f"/api/assessments/{record['id']}/engineering-report").text
                    self.assertIn('worked equations reproduced from the record', report)
                    self.assertIn('Crack at a Hole in a Plate', report)
                    evidence = client.get(f"/api/assessments/{record['id']}/report").text
                    self.assertIn('Crack at a hole in a plate', evidence); self.assertIn('Hole radius', evidence)
                    figure = client.post('/api/flaw-figure', json={'method': record['result']['method'], 'component': 'hole', 'inside_radius': 1.0, 'thickness': 1.0,
                                                                   'depth': None if name.startswith('tc') else 0.3, 'half_length': 0.5, 'unit': 'in',
                                                                   'crack_type': 'through_wall' if name.startswith('tc') else 'surface'})
                    self.assertEqual(figure.status_code, 200, figure.text)


if __name__ == '__main__':
    unittest.main()
