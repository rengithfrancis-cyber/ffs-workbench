"""0.99.60 (EDR-H97, plan P3): the saved assessment takes the printed a/c domain of the longitudinal semi-elliptical cylinder route,
0 < a/c ≤ 2.0 (Q by Eq. 9B.16 above 1; the 9B.5.10.2(e) long-crack blend below 0.03125), paired with Eq. 9C.85 or Table 9C.2, on both
surfaces, and agrees with the longitudinal crack calculator; every other route keeps a/c ≤ 1; the growth cap follows the route."""
import copy
import math
import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.engine import aspect_limit, calculate, longitudinal_surface_route
from backend.ffs.longitudinal import longitudinal
from backend.ffs.models import CalculationRequest, LongitudinalRequest
from test_pressure_solution import full_pressure

ROOT = Path(__file__).resolve().parents[1]


def engine_case(ri, t, a, c, p, surface='inside'):
    data = full_pressure()
    if surface == 'outside':
        data['example_id'] = 'new-pressure-outside'
    data['inputs'].update(inside_radius=ri, thickness=t, depth=a, half_length=c, pressure=p, residual_stress=0)
    return data


def tool_case(ri, t, a, c, p, surface='inside', inputs=None):
    i = inputs or full_pressure()['inputs']
    return longitudinal(LongitudinalRequest(unit_system='US', surface=surface, loading='pressure', inside_radius=ri, thickness=t, depth=a,
                                            half_length=c, pressure=p, yield_strength=i['yield_strength'], toughness=i['toughness']))


# (surface, Ri, t, a, c, p): thin and heavy wall, inside and outside, a/c = 1, 1.5, 2, exactly 0.03125 and 0.02 (the blend)
GRID = [('inside', 60, 1, 0.2, 0.2, 275), ('inside', 60, 1, 0.3, 0.2, 275), ('inside', 60, 1, 0.4, 0.2, 275),
        ('inside', 60, 1, 0.25, 8.0, 275), ('inside', 60, 1, 0.2, 10.0, 275),
        ('inside', 1, 1.5, 0.6, 0.4, 1000), ('inside', 1, 1.5, 0.6, 0.3, 1000),
        ('outside', 60, 1, 0.3, 0.2, 275), ('outside', 60, 1, 0.2, 10.0, 275), ('outside', 1, 1.5, 0.6, 0.3, 1000)]


class DomainTests(unittest.TestCase):
    def test_engine_equals_the_calculator_across_the_widened_domain(self):
        for surface, ri, t, a, c, p in GRID:
            with self.subTest(surface=surface, a_over_c=a/c, t_over_ri=t/ri):
                data = engine_case(ri, t, a, c, p, surface)
                r = calculate(CalculationRequest.model_validate(data))
                tool = tool_case(ri, t, a, c, p, surface, data['inputs'])
                engine_k = {pt['position']: pt['kp'] for pt in r['points']}                     # ksi√in
                tool_k = {pt['position']: pt['kp']/1000 for pt in tool['points']}               # psi√in → ksi√in
                self.assertAlmostEqual(engine_k['base'], tool_k['deepest'], delta=1e-9*abs(tool_k['deepest']))
                self.assertAlmostEqual(engine_k['edge'], tool_k['surface'], delta=1e-9*abs(tool_k['surface']))
                sigma_ref = r['pressure_solution']['reference_stress']['sigma_ref']               # ksi
                self.assertAlmostEqual(sigma_ref, tool['reference_stress']['sigma_ref']/1000, delta=1e-9*sigma_ref)
                q = next(row for row in r['trace'] if row['symbol'] == 'Q')
                self.assertAlmostEqual(q['value'], tool['q'], places=12)
                self.assertEqual(q['reference'], 'Eq. 9B.16 (a > c)' if a > c else '9B.15, as reproduced in source')
                if a/c < 0.03125:
                    self.assertIn('long_crack', r['coefficient_provenance'])
                    self.assertTrue(any('very long crack' in note for note in r['limitations']))
                if a > c:
                    self.assertTrue(any('a/c > 1' in note for note in r['limitations']))
                self.assertTrue(r['fad']['complete'])

    def test_continuity_at_a_over_c_1_and_at_the_blend_boundary(self):
        for c_ref in (0.2, 0.2/0.03125):
            below = calculate(CalculationRequest.model_validate(engine_case(60, 1, 0.2, c_ref*(1 + 1e-7), 275)))
            above = calculate(CalculationRequest.model_validate(engine_case(60, 1, 0.2, c_ref*(1 - 1e-7), 275)))
            for position in ('base', 'edge'):
                kb = next(pt['kp'] for pt in below['points'] if pt['position'] == position)
                ka = next(pt['kp'] for pt in above['points'] if pt['position'] == position)
                self.assertAlmostEqual(kb, ka, delta=1e-5*abs(kb), msg=f'c = {c_ref}, {position}')
            self.assertAlmostEqual(below['lr'], above['lr'], delta=1e-6)

    def test_refusals_stay_where_the_pairing_is_not_tabulated(self):
        with self.assertRaisesRegex(ValueError, 'tabulated to a/c = 2.0'):
            calculate(CalculationRequest.model_validate(engine_case(60, 1, 0.4002, 0.2, 275)))             # a/c > 2
        with self.assertRaisesRegex(ValueError, 'Table 9C.2'):
            calculate(CalculationRequest.model_validate(engine_case(1, 1.5, 0.6, 30.0, 1000)))            # heavy wall, a/c = 0.02: no node
        data = full_pressure()
        data['inputs'].update(depth=0.2, half_length=10.0, residual_stress=0)
        data['coefficients'] = {'mode': 'manual', 'method': 'KCSCLE1', 'surface': 'inside', 'a0': [1, 0, 0, 0, 0, 0, 0], 'a1': [0.5, 0, 0, 0, 0, 0, 0],
                                'geometry': {'t_over_ri': 1/60, 'a_over_c': 0.02, 'a_over_t': 0.2}, 'source': 'test', 'entered_by': 'test'}
        with self.assertRaisesRegex(ValueError, 'select automatic Table 9B coefficients'):
            calculate(CalculationRequest.model_validate(data))
        circ = full_pressure()
        circ['inputs'].update(depth=0.3, half_length=0.2, residual_stress=0)
        circ['circumferential'] = {'shape': 'semi_elliptical', 'surface': 'inside', 'loading': 'pressure'}
        with self.assertRaisesRegex(ValueError, 'a/c <= 1 only'):
            calculate(CalculationRequest.model_validate(circ))                                              # other routes keep a/c ≤ 1
        self.assertEqual(aspect_limit(CalculationRequest.model_validate(circ)), 1.0)
        self.assertEqual(aspect_limit(CalculationRequest.model_validate(full_pressure())), 2.0)
        self.assertTrue(longitudinal_surface_route(CalculationRequest.model_validate(full_pressure())))

    def test_schema_version_text_names_the_domain(self):
        text = (ROOT / 'web' / 'app.js').read_text()
        self.assertIn("'0 < a/c ≤ 2.0'", text)
        self.assertNotIn('this workbench implements a/c ≤ 1.0', text)

    def test_a_deep_short_crack_saves_and_reports(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp) / 'w.sqlite'))
            body = {**engine_case(60, 1, 0.3, 0.2, 275), 'name': 'Deep short crack'}
            saved = client.post('/api/assessments', json=body)
            self.assertEqual(saved.status_code, 201, saved.text)
            rid = saved.json()['id']
            self.assertEqual(saved.json()['result']['trace'][3]['reference'], 'Eq. 9B.16 (a > c)')
            report = client.get(f'/api/assessments/{rid}/report')
            self.assertEqual(report.status_code, 200)
            self.assertIn('9B.16', report.text)
            self.assertIn('a/c &gt; 1', report.text.replace('a/c > 1', 'a/c &gt; 1'))


if __name__ == '__main__':
    unittest.main()
