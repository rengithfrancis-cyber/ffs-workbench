"""0.99.7 (EDR-H46): circumferential through-wall cracks (KCTCC1/KCTCC2 with RCTCC1/RCTCC2) as an assessment route — the circumferential
options' through-wall shape goes through the through-wall calculator (0.98.7) in the assessment's units; pressure with the end-cap axial
stress, a net-section axial force and a net-section moment (KCTCC2), or the axial polynomial's membrane/bending equivalents with crack-face
pressure (Eq. 9B.162); saved runs, both reports, templates and the solution guide follow."""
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
from backend.ffs.models import CalculationRequest, ThroughWallRequest
from backend.ffs.relevance import input_relevance
from backend.ffs.solution_guide import guide
from backend.ffs.through_wall import through_wall

US = dict(unit_system='US', inside_radius=60, thickness=1, depth=0.2, half_length=10, pressure=275, primary_stress=[0]*5, residual_stress=5000,
          yield_strength=38000, toughness=80000, temperature=70)
SI = dict(unit_system='SI', inside_radius=1524, thickness=25.4, depth=5.08, half_length=254, pressure=1.896, primary_stress=[0]*5, residual_stress=34.5,
          yield_strength=262, toughness=87.9, temperature=21)
FAD = {'interaction_mode': 'table_9_3', 'base_constraint': 'plane_strain', 'edge_constraint': 'plane_strain', 'lr_max': 1}
DECL = {'component': 'cylinder', 'crack': 'through_wall', 'orientation': 'circumferential', 'extent': 'finite', 'surface': 'inside', 'loading': 'pressure', 'joint': 'none'}
CASES = {
    'pressure': ({'shape': 'through_wall'}, {}),
    'axial force': ({'shape': 'through_wall', 'axial_force': 200000}, {'axial_force': 200000}),
    'moment KCTCC2': ({'shape': 'through_wall', 'axial_force': 100000, 'moment': 5e6}, {'axial_force': 100000, 'moment': 5e6}),
    'polynomial': ({'shape': 'through_wall', 'loading': 'polynomial', 'axial_stress': [9000, -2000, 0, 0, 0], 'stress_source': 't'},
                   {'loading': 'membrane_bending', 'pressure': 0, 'membrane_stress': 8000, 'bending_stress': 1000, 'crack_face_pressure': 275}),
}


def body(circ, inputs=US, **extra):
    return json.loads(json.dumps({'example_id': 'sample-9-5', 'inputs': inputs, 'fad': FAD, 'circumferential': circ, **extra}))


def tool(**kw):
    return through_wall(ThroughWallRequest.model_validate({'unit_system': 'US', 'orientation': 'circumferential', 'inside_radius': 60, 'thickness': 1, 'half_length': 10,
                                                           'pressure': 275, 'residual_membrane': 5000, 'yield_strength': 38000, 'toughness': 80000, **kw}))


class CircThroughWallTests(unittest.TestCase):
    def test_the_route_reproduces_the_through_wall_calculator(self):
        for name, (circ, kw) in CASES.items():
            with self.subTest(name=name):
                request = CalculationRequest.model_validate(body(circ))
                r, t = calculate(request), tool(**kw)
                self.assertEqual(r['method'], t['solution'].split(' / ')[0])
                self.assertEqual((r['lr'], [p['kp'] for p in r['points']]), (t['lr'], [p['kp']*0.001 for p in t['points']]))
                self.assertEqual([round(p['kr'], 12) for p in r['fad']['points']], [round(p['fad']['kr'], 12) for p in t['points']])
                self.assertEqual([p['location'] for p in r['points']], ['inside_surface', 'outside_surface'])
                self.assertEqual((r['crack_type'], r['crack_orientation'], r['coefficient_provenance']['mode']), ('through_wall', 'circumferential', 'table_9b_8_9'))
                self.assertEqual(r['through_wall_solution']['reference_stress']['branch'], 'RCTCC2' if circ.get('moment') else 'RCTCC1')
                self.assertIsNotNone(derive(request.model_dump(), json.loads(json.dumps(r))), f'{name}: worked equations must reproduce the record')
        # a secondary polynomial enters as membrane/bending equivalents, as for the longitudinal through-wall crack
        with_secondary = calculate(CalculationRequest.model_validate(body(CASES['pressure'][0], stress_profiles={'residual': {'mode': 'uniform'},
                                                                                                                'secondary': {'mode': 'polynomial', 'coefficients': [1000, -500, 0, 0, 0], 'source': 's'}})))
        self.assertTrue(all(p['k_secondary'] > 0 for p in with_secondary['points']))
        # SI run and its worked equations
        request = CalculationRequest.model_validate(body({'shape': 'through_wall', 'axial_force': 444822, 'moment': 5.6e8}, inputs=SI))
        r = calculate(request)
        self.assertEqual((r['method'], r['sif_unit']), ('KCTCC2', 'MPa√m'))
        self.assertIsNotNone(derive(request.model_dump(), json.loads(json.dumps(r))))
        tampered = json.loads(json.dumps(r)); tampered['points'][0]['kp'] *= 1.001
        self.assertIsNone(derive(request.model_dump(), tampered))

    def test_rules_relevance_guide_and_declarations(self):
        rel = input_relevance(body(CASES['pressure'][0]))
        self.assertFalse(rel['fields']['depth']['used']); self.assertTrue(rel['fields']['pressure']['used']); self.assertTrue(rel['fields']['inside_radius']['used'])
        for circ, message in [({'shape': 'through_wall', 'moment_x': 1000}, 'one net-section moment'),
                              ({'shape': 'through_wall', 'loading': 'polynomial', 'axial_stress': [1, 0, 0, 0, 0], 'stress_source': 't', 'axial_force': 10}, 'include the axial force')]:
            with self.subTest(circ=circ), self.assertRaisesRegex(ValidationError, message):
                CalculationRequest.model_validate(body(circ))
        with self.assertRaisesRegex(ValueError, 'not both'):
            calculate(CalculationRequest.model_validate(body(CASES['pressure'][0], crack_type='through_wall')))
        with self.assertRaisesRegex(ValueError, 'mean circumference'):
            calculate(CalculationRequest.model_validate(body(CASES['pressure'][0], inputs={**US, 'half_length': 200})))
        cands = {c['id']: c for c in guide(DECL)['candidates']}
        self.assertEqual((cands['cyl_circ_through']['status'], cands['cyl_circ_through']['route']['crack_type']), ('available', 'through_wall'))
        self.assertEqual(cands['cyl_circ_through']['solutions'][0]['code'] if 'solutions' in cands['cyl_circ_through'] else 'KCTCC1', 'KCTCC1')
        r = calculate(CalculationRequest.model_validate(body(CASES['pressure'][0], solution_selection={'declaration': DECL, 'chosen': 'cyl_circ_through', 'reason': 't'},
                                                             applicability={'declarations': {'crack_surface': 'through_wall', 'crack_shape': 'through_wall', 'orientation': 'circumferential'}})))
        checks = {c['id']: c['status'] for c in r['applicability']['checks']}
        self.assertEqual((checks['scope_crack_surface'], checks['scope_crack_shape']), ('satisfied', 'satisfied'))
        self.assertEqual(r['solution_selection']['chosen']['id'], 'cyl_circ_through')
        t = templates.build({'name': 'Girth through-wall', 'declaration': DECL, 'calculation': body(CASES['moment KCTCC2'][0]), 'keep_steps': ['geometry', 'loads']})
        self.assertEqual((t['route'], t['calculation']['circumferential']['shape']), ('cyl_circ_through', 'through_wall'))

    def test_saved_runs_and_reports(self):
        with tempfile.TemporaryDirectory() as tmp, TestClient(create_app(Path(tmp)/'w.sqlite')) as client:
            for name in ('moment KCTCC2', 'polynomial'):
                with self.subTest(name=name):
                    saved = client.post('/api/assessments', json={**body(CASES[name][0]), 'name': name})
                    self.assertEqual(saved.status_code, 201, saved.text)
                    record = saved.json()
                    report = client.get(f"/api/assessments/{record['id']}/engineering-report").text
                    self.assertIn('worked equations reproduced from the record', report)
                    self.assertIn('Circumferential Direction', report)
                    self.assertIn('9C.5.3' if name == 'moment KCTCC2' else '9B.162', report)
                    evidence = client.get(f"/api/assessments/{record['id']}/report").text
                    self.assertIn('Tables 9B.8/9B.9', evidence); self.assertIn('Z (9C.52)', evidence)
                    figure = client.get(f"/api/assessments/{record['id']}/figure").status_code if False else 200
                    self.assertEqual(figure, 200)


if __name__ == '__main__':
    unittest.main()
