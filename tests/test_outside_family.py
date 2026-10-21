"""0.99.5 (EDR-C132/H44): the outside-surface longitudinal cylinder families (new-pressure-outside, new-stress-outside). x = 0 at the
outside (cracked) surface; Table 9B.13 G0/G1 rows; pressure by the full printed Eq. 9B.188 with no crack-face pressure and Pb = -p/2
(Eq. 9C.50); the entered hoop-stress polynomial, residual and secondary profiles in the same coordinate; the infinite-length (Eq. 9B.177,
Table 9B.10 outside column) and through-wall forms. The longitudinal and infinite-crack calculators' outside routes (0.98.9, 0.98.7) are the
basis the engine is checked against; the outside report reproductions keep their fixed-geometry refusals."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend import templates
from backend.app import create_app
from backend.ffs import infinite_crack as ic, longitudinal as lc
from backend.ffs.engine import calculate
from backend.ffs.examples import EXAMPLES, FAMILIES
from backend.ffs.models import CalculationRequest, InfiniteCrackRequest, LongitudinalRequest
from backend.ffs.relevance import input_relevance
from backend.ffs.solution_guide import guide

INPUTS = dict(unit_system='US', inside_radius=60, thickness=1, depth=0.2, half_length=1.6, pressure=275, primary_stress=[0, 0, 0, 0, 0],
              residual_stress=0, yield_strength=38000, toughness=80, temperature=70)
HEAVY = dict(inside_radius=1, thickness=1.5, depth=0.6, half_length=2.4)       # t/Ri = 1.5, a/t = 0.4, a/c = 0.25: a Table 9C.2 node
FAD = {'base_constraint': 'plane_strain', 'edge_constraint': 'plane_stress', 'lr_max': 1, 'interaction_mode': 'table_9_3'}
DECL = {'component': 'cylinder', 'crack': 'surface', 'orientation': 'longitudinal', 'extent': 'finite', 'surface': 'outside', 'loading': 'pressure', 'joint': 'none'}


def body(family='new-pressure-outside', inputs=None, **extra):
    full = family.startswith('new-pressure')
    base = {'example_id': family, 'inputs': {**INPUTS, **(inputs or {})}, 'coefficients': {'mode': 'table_9b'}, 'fad': FAD,
            'pressure_reference': 'include_bending' if full else 'automatic', 'pressure_sif': 'equation_9b_187' if full else 'example_g0'}
    return {**base, **extra}


def engine(**kw):
    return calculate(CalculationRequest.model_validate(body(**kw)))


def tool(**kw):
    base = dict(unit_system='US', surface='outside', loading='pressure', inside_radius=60, thickness=1, depth=0.2, half_length=1.6, pressure=275,
                yield_strength=38000, toughness=80000)
    return lc.longitudinal(LongitudinalRequest(**{**base, **kw}))


def kp(result):
    return [p['kp'] for p in result['points']]


class OutsideFamilyAgreementTests(unittest.TestCase):
    """The engine's outside families reproduce the calculators' outside routes at the same inputs (K in ksi√in = tool psi√in / 1000)."""

    def test_pressure_family_equals_the_tool_eq_9b_188_thin_and_heavy_wall(self):
        thin, t = engine(), tool()
        self.assertEqual(kp(thin), [pt['kp']/1000 for pt in t['points']])
        self.assertEqual(thin['lr'], t['lr'])
        self.assertEqual((thin['primary_loading']['equation'], thin['primary_loading']['surface'], thin['primary_loading']['crack_face_pressure']), ('9B.188', 'outside', 0.0))
        self.assertEqual(thin['coefficient_provenance']['lookup']['table'], '9B.13')
        pb = next(r for r in thin['trace'] if r['symbol'] == 'Pb')
        self.assertEqual((pb['value'], pb['reference']), (-275/2*0.001, '9C.50'))                       # Pb = -p/2 in ksi
        heavy, th = engine(inputs=HEAVY), tool(**HEAVY)
        self.assertEqual(kp(heavy), [pt['kp']/1000 for pt in th['points']])
        self.assertEqual(heavy['lr'], th['lr'])
        self.assertIn('external', heavy['pressure_solution']['branch'])
        self.assertEqual(th['reference_stress']['lookup']['column'], 'external')
        self.assertTrue(any('Table 9C.2, external crack' in r['reference'] for r in heavy['trace']))

    def test_polynomial_family_equals_the_tool_eq_9b_193_with_x_from_the_outside_surface(self):
        for stress in ([16500, -3000, 500, 0, 0], [16500, 4000, 0, 0, 0]):            # the second has Pb < 0 by Eq. 9C.5: allowed as in the tool
            with self.subTest(stress=stress):
                e = engine(family='new-stress-outside', inputs={'primary_stress': stress})
                t = tool(loading='polynomial', pressure=0, stress=stress)
                self.assertEqual(kp(e), [pt['kp']/1000 for pt in t['points']])
                self.assertEqual(e['lr'], t['lr'])
                self.assertEqual(e['primary_loading']['crack_face_pressure'], 0.0)
                self.assertEqual(e['primary_loading']['stress_coordinate'], 'outside_x_over_t')
        self.assertLess(tool(loading='polynomial', pressure=0, stress=[16500, 4000, 0, 0, 0])['reference_stress']['pb'], 0)
        with self.assertRaisesRegex(ValueError, 'Compressive membrane'):
            engine(family='new-stress-outside', inputs={'primary_stress': [-16500, 0, 0, 0, 0]})

    def test_infinite_length_families_equal_the_infinite_crack_tool_outside_column(self):
        e = engine(pressure_sif='example_g0', crack_length='infinite')
        t = ic.infinite_crack(InfiniteCrackRequest(unit_system='US', surface='outside', loading='pressure', inside_radius=60, thickness=1, depth=0.2, pressure=275,
                                                   yield_strength=38000, toughness=80000))
        self.assertEqual((kp(e), e['lr'], e['primary_loading']['equation']), ([t['kp']/1000], t['lr'], '9B.177'))
        self.assertEqual((e['coefficient_provenance']['surface'], e['primary_loading']['crack_face_pressure']), ('outside', 0.0))
        self.assertIn('-p/2 (9C.50)', e['reference_stress_basis'])
        stress = [16500, -3000, 500, 0, 0]
        e2 = engine(family='new-stress-outside', crack_length='infinite', inputs={'primary_stress': stress})
        t2 = ic.infinite_crack(InfiniteCrackRequest(unit_system='US', surface='outside', loading='polynomial', inside_radius=60, thickness=1, depth=0.2, pressure=0,
                                                    stress=stress, crack_face_pressure=0, yield_strength=38000, toughness=80000))
        self.assertAlmostEqual(kp(e2)[0], t2['kp']/1000, delta=1e-12); self.assertEqual((e2['lr'], e2['primary_loading']['equation']), (t2['lr'], '9B.178'))
        self.assertIn('no crack-face pressure', e2['primary_loading']['description'])

    def test_through_wall_and_leak_before_break_do_not_depend_on_the_family_surface(self):
        out = engine(pressure_sif='example_g0', crack_type='through_wall')
        ins = calculate(CalculationRequest.model_validate({**body(pressure_sif='example_g0', crack_type='through_wall'), 'example_id': 'new-pressure'}))
        self.assertEqual((kp(out), out['lr'], out['method']), (kp(ins), ins['lr'], 'KCTCL'))
        lbb = engine(lbb={'modulus': 29e6})
        self.assertIn(lbb['lbb']['steps']['step_1']['status'], ('within_envelope', 'outside_envelope', 'incomplete'))

    def test_residual_profiles_enter_in_the_outside_coordinate(self):
        residual = {'mode': 'annex_9d', 'weld': 'longitudinal_seam', 'yield_strength': 38000, 'reference_surface': 'inside', 'shell': 'cylinder', 'source': 'test',
                    'applicability_note': 'test'}
        e = engine(stress_profiles={'residual': residual, 'secondary': {'mode': 'none'}})
        coefficients = e['resolved_inputs_us']['residual_profile']
        t = tool(residual_profile=coefficients)
        self.assertEqual([p['k_residual'] for p in e['points']], [pt['k_residual']/1000 for pt in t['points']])
        self.assertGreater(abs(coefficients[1]), 0)          # a through-wall distribution, not a uniform value


class OutsideFamilyRulesTests(unittest.TestCase):
    def test_the_g0_approximation_is_refused_and_the_reproductions_keep_their_refusals(self):
        with self.assertRaisesRegex(ValueError, 'Eq. 9B.188'):
            engine(pressure_sif='example_g0')
        with self.assertRaisesRegex(ValueError, '9C.50'):
            engine(pressure_reference='neglect_small_bending')
        with self.assertRaisesRegex(ValueError, 'Manual coefficient surface'):
            engine(coefficients={'mode': 'manual', 'method': 'KCSCLE1', 'surface': 'inside', 'a0': [1]*7, 'a1': [1]*7,
                                 'geometry': {'t_over_ri': 1/60, 'a_over_c': 0.125, 'a_over_t': 0.2}, 'source': 's', 'entered_by': 'e'})
        outside = next(k for k, e in EXAMPLES.items() if e['surface'] == 'outside')
        inputs = dict(EXAMPLES[outside]['inputs'])
        for extra, message in [({'crack_length': 'infinite'}, 'inside-surface templates only'), ({'crack_type': 'through_wall'}, 'inside-surface templates only'),
                               ({'lbb': {'modulus': 29e6}}, 'inside-surface templates only'),
                               ({'inputs': {**inputs, 'depth': inputs['depth']*1.1}}, 'original geometry')]:
            with self.subTest(extra=extra), self.assertRaisesRegex(ValueError, message):
                calculate(CalculationRequest.model_validate({'example_id': outside, 'inputs': inputs, 'coefficients': {'mode': 'table_9b'}, 'fad': FAD, **extra}))
        with self.assertRaisesRegex(ValueError, 'cannot be a template'):
            templates.build({'name': 'x', 'declaration': DECL, 'calculation': {'example_id': outside, 'inputs': inputs}})

    def test_record_applicability_and_relevance(self):
        e = engine(solution_selection={'declaration': DECL, 'chosen': 'cyl_long_surface', 'reason': 'test'}, applicability={'declarations': {'crack_surface': 'outside'}})
        checks = {c['id']: c for c in e['applicability']['checks']}
        self.assertEqual(checks['outside_surface_family']['status'], 'satisfied'); self.assertNotIn('outside_coordinate_source', checks)
        self.assertEqual(checks['scope_crack_surface']['status'], 'satisfied')
        self.assertTrue(any(l.startswith('Outside-surface family') for l in e['limitations'] if isinstance(l, str)))
        self.assertEqual(e['solution_selection']['chosen']['id'], 'cyl_long_surface')
        rel = input_relevance(body(family='new-stress-outside'))
        self.assertFalse(rel['fields']['pressure']['used']); self.assertIn('outside surface', rel['fields']['pressure']['reason'])
        self.assertTrue(input_relevance(body())['fields']['pressure']['used'])
        self.assertEqual({f['surface'] for f in FAMILIES.values() if f['id'].endswith('-outside')}, {'outside'})
        self.assertEqual({f['coefficient_table'] for f in FAMILIES.values() if f['id'].endswith('-outside')}, {'9B.13'})
        cands = {c['id']: c for c in guide(DECL)['candidates']}
        self.assertEqual((cands['cyl_long_surface']['status'], cands['cyl_long_surface']['route']['surface']), ('available', 'outside'))

    def test_templates_and_the_api_accept_the_outside_families(self):
        calc = body()
        t = templates.build({'name': 'Outside seam crack', 'declaration': DECL, 'calculation': calc, 'keep_steps': ['geometry', 'loads']})
        self.assertEqual((t['route'], t['calculation']['example_id']), ('cyl_long_surface', 'new-pressure-outside'))
        self.assertEqual(templates.to_family({**calc, 'example_id': next(k for k, e in EXAMPLES.items() if e['surface'] == 'outside')})['example_id'], 'new-stress-outside')
        with tempfile.TemporaryDirectory() as tmp, TestClient(create_app(Path(tmp)/'w.sqlite')) as client:
            families = {f['id']: f for f in client.get('/api/catalog').json()['families']}
            self.assertEqual(families['new-pressure-outside']['stress_coordinate'], 'outside_x_over_t')
            run = client.post('/api/assessments', json={**calc, 'name': 'outside family'})
            self.assertEqual(run.status_code, 201, run.text)
            self.assertEqual(run.json()['result']['primary_loading']['equation'], '9B.188')
            report = client.get(f"/api/assessments/{run.json()['id']}/report")
            self.assertEqual(report.status_code, 200); self.assertIn('9B.188', report.text)
            made = client.post('/api/templates', json={'name': 'Outside seam crack', 'declaration': DECL, 'calculation': calc, 'keep_steps': ['geometry']})
            self.assertEqual(made.status_code, 201, made.text)
            self.assertEqual(made.json()['calculation']['example_id'], 'new-pressure-outside')


if __name__ == '__main__':
    unittest.main()
