"""0.99.6 (EDR-H45): the plate tool's options (0.98.5, EDR-C109–C111) in saved assessments — the Table 9B.3 coefficient route, the
Eq. 9B.41/9B.42 membrane width factor and the 9B.3.4.2(d) shell modification (the assessment's inside radius as the shell radius) —
reproduce the plate calculator, print in both reports and re-derive in the worked equations; records made without them keep their shape."""
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.engineering_report import derive
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest, PlateRequest
from backend.ffs.plate import plate
from backend.ffs.relevance import input_relevance

US = dict(unit_system='US', inside_radius=30, thickness=1, depth=0.3, half_length=1.2, pressure=0, primary_stress=[0]*5,
          residual_stress=10000, yield_strength=40000, toughness=80000, temperature=70)
OPTIONS = {
    'table 9B.3 polynomial': {'shape': 'semi_elliptical', 'loading': 'polynomial', 'stress': [20000, -1000, 0, 0, 0], 'coefficients': 'table_9b_3', 'stress_source': 't'},
    'table 9B.3 below a/c 0.2': {'shape': 'semi_elliptical', 'loading': 'polynomial', 'stress': [20000, 0, 0, 0, 0], 'coefficients': 'table_9b_3', 'stress_source': 't', '_inputs': {'half_length': 2.0}},
    'eq 9B.41 width factor': {'shape': 'semi_elliptical', 'membrane_stress': 20000, 'bending_stress': 2000, 'half_width': 8, 'width_correction': 'eq_9b_41', 'stress_source': 't'},
    'shell cylinder membrane': {'shape': 'semi_elliptical', 'membrane_stress': 20000, 'bending_stress': 4000, 'crack_face_pressure': 500, 'shell': 'cylinder_longitudinal', 'stress_source': 't'},
    'shell sphere polynomial table 9B.3': {'shape': 'semi_elliptical', 'loading': 'polynomial', 'stress': [20000, 0, 0, 0, 0], 'shell': 'sphere', 'coefficients': 'table_9b_3', 'stress_source': 't'},
    'shell circumferential residual': {'shape': 'semi_elliptical', 'membrane_stress': 15000, 'shell': 'cylinder_circumferential', 'stress_source': 't'},
}


def body(option, **change):
    inputs = {**US, **option.get('_inputs', {})}
    opt = {k: v for k, v in option.items() if k != '_inputs'}
    return json.loads(json.dumps({'example_id': 'sample-9-5', 'inputs': inputs, 'fad': {'interaction_mode': 'table_9_3'}, 'plate': opt, **change}))


def tool(option):
    inputs = {**US, **option.get('_inputs', {})}
    kw = {k: v for k, v in option.items() if k not in ('stress_source', '_inputs')}
    extra = {'inside_radius': inputs['inside_radius']} if kw.get('shell', 'none') != 'none' else {}
    return plate(PlateRequest(unit_system='US', thickness=inputs['thickness'], depth=inputs['depth'], half_length=inputs['half_length'],
                              residual_profile=[inputs['residual_stress'], 0, 0, 0, 0], yield_strength=inputs['yield_strength'], toughness=inputs['toughness'], **kw, **extra))


class PlateOptionTests(unittest.TestCase):
    def test_assessment_options_reproduce_the_plate_tool(self):
        for name, option in OPTIONS.items():
            with self.subTest(name=name):
                request = CalculationRequest.model_validate(body(option))
                r, t = calculate(request), tool(option)
                self.assertEqual(r['lr'], t['lr'])
                self.assertEqual([p['kp'] for p in r['points']], [p['kp']*0.001 for p in t['points']])
                self.assertEqual([round(p['kr'], 12) for p in r['fad']['points']], [round(p['fad']['kr'], 12) for p in t['points']])
                sol = r['plate_solution']
                self.assertEqual((sol['coefficients_route'], sol['width_correction'], sol['shell']),
                                 (option.get('coefficients', 'note_h_table_9b_12'), option.get('width_correction', 'eq_9b_19'), option.get('shell', 'none')))
                if option.get('shell', 'none') != 'none':
                    self.assertEqual(sol['shell_correction']['ms'], t['coefficients']['shell_correction']['ms'])
                    self.assertTrue(any(row['symbol'] == 'Ms' for row in r['trace']))
                    self.assertIn('shell radius', r['primary_loading']['description'])
                if option.get('coefficients') == 'table_9b_3':
                    self.assertIn('9B.3' if option.get('_inputs') is None else '9B.46', sol['g_source'])
                self.assertIsNotNone(derive(request.model_dump(), json.loads(json.dumps(r))), f'{name}: worked equations must reproduce the record')
        # records without the options keep their earlier shape
        plain = CalculationRequest.model_validate(body({'shape': 'semi_elliptical', 'membrane_stress': 20000, 'bending_stress': 2000, 'half_width': 8, 'stress_source': 't'}))
        self.assertEqual(set(plain.model_dump()['plate']) & {'coefficients', 'width_correction', 'shell'}, set())
        self.assertEqual(set(CalculationRequest.model_validate(body(OPTIONS['shell cylinder membrane'])).model_dump()['plate']) & {'coefficients', 'width_correction', 'shell'}, {'shell'})

    def test_relevance_refusals_and_tampering(self):
        self.assertFalse(input_relevance(body(OPTIONS['eq 9B.41 width factor']))['fields']['inside_radius']['used'])
        self.assertTrue(input_relevance(body(OPTIONS['shell cylinder membrane']))['fields']['inside_radius']['used'])
        for change, message in [({'shape': 'through_wall', 'coefficients': 'table_9b_3'}, 'semi-elliptical'),
                                ({'width_correction': 'eq_9b_41'}, 'half-width W'),
                                ({'loading': 'polynomial', 'stress': [1, 0, 0, 0, 0], 'membrane_stress': 0, 'bending_stress': 0, 'half_width': 8, 'width_correction': 'eq_9b_41'}, 'KPSCE1 membrane term'),
                                ({'half_width': 8, 'shell': 'sphere'}, 'leave the half-width blank')]:
            with self.subTest(change=change), self.assertRaisesRegex(ValidationError, message):
                CalculationRequest.model_validate(body({'shape': 'semi_elliptical', 'membrane_stress': 20000, 'bending_stress': 2000, 'stress_source': 't', **change}))
        with self.assertRaisesRegex(ValueError, 'Ri/t > 10'):
            calculate(CalculationRequest.model_validate(body({**OPTIONS['shell cylinder membrane'], '_inputs': {'inside_radius': 8}})))
        record = json.loads(json.dumps(calculate(CalculationRequest.model_validate(body(OPTIONS['shell cylinder membrane'])))))
        request = CalculationRequest.model_validate(body(OPTIONS['shell cylinder membrane'])).model_dump()
        record['plate_solution']['shell_correction']['ms'] *= 1.001
        self.assertIsNone(derive(request, record))

    def test_saved_runs_reports_and_the_stress_analysis_inputs(self):
        with tempfile.TemporaryDirectory() as tmp, TestClient(create_app(Path(tmp)/'w.sqlite')) as client:
            for name in ('table 9B.3 polynomial', 'eq 9B.41 width factor', 'shell cylinder membrane'):
                with self.subTest(name=name):
                    saved = client.post('/api/assessments', json={**body(OPTIONS[name]), 'name': name})
                    self.assertEqual(saved.status_code, 201, saved.text)
                    record = saved.json()
                    report = client.get(f"/api/assessments/{record['id']}/engineering-report").text
                    self.assertIn('worked equations reproduced from the record', report)
                    self.assertIn({'table 9B.3 polynomial': 'Table 9B.3 Fits', 'eq 9B.41 width factor': '9B.41/9B.42', 'shell cylinder membrane': 'Shell modification 9B.3.4.2(d)'}[name], report)
                    evidence = client.get(f"/api/assessments/{record['id']}/report").text
                    self.assertIn('Plate crack solution', evidence)
            # the stress-analysis API inputs the form now exposes (Codex coverage audit gap 4)
            sa = client.post('/api/stress-analysis', json={'unit_system': 'US', 'profile': {'kind': 'polynomial', 'thickness': 1, 'coefficients': [10, 5, 0, 0, 0],
                                                            'net_section': {'sigma5': 8, 'sigma6': -4, 'inside_radius': 9, 'x_over_t': 0.5, 'xg': 1, 'yg': 2}},
                                                            'shell': {'inside_radius': 60, 'thickness': 1, 'half_length': 2, 'depth': 0.5, 'crack_area': 2, 'reference_area': 5}})
            self.assertEqual(sa.status_code, 200, sa.text)
            self.assertAlmostEqual(sa.json()['profile']['net_section']['value'], 13.7, places=12)
            self.assertEqual(sa.json()['shell']['surface']['net_section_areas']['equation'], '9C.21')


if __name__ == '__main__':
    unittest.main()
