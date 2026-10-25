"""0.99.41 (EDR-H82): route-identity repairs of review findings R-59 (docs/CODEX_REVIEW_09933_09940.md and its applicability evidence):
the Annex 9D residual clause follows the physical geometry and crack orientation of every route, including the arbitrary-stress families.
0.99.42 (EDR-H83): R-57 (component check by physical shell), R-61 (extent on every guide branch), R-62 (load-case field semantics),
R-63 (tee-joint residual directions) and R-60 (template route facts without numerical completeness)."""
import copy
import json
import unittest
from pathlib import Path
from types import SimpleNamespace

from backend.ffs.engine import calculate
from backend.ffs.journey import samples
from backend.ffs.models import CalculationRequest
from backend.ffs.properties import annex_9d_choices, annex_9d_geometry

SEAM = {'mode': 'annex_9d', 'weld': 'longitudinal_seam', 'yield_strength': 38000, 'source': 'Independent closure WPS',
        'applicability_note': 'Independent as-welded basis'}


def sample(sid):
    return copy.deepcopy(next(s for s in samples() if s['id'] == sid)['request'])


def with_seam(req, direction):
    req['stress_profiles']['residual'] = {**SEAM, 'direction': direction}
    return CalculationRequest.model_validate(req)


class CircumferentialArbitraryResidualTests(unittest.TestCase):
    """R-59: samples 53 (cyl_circ_360, KCSCCL3) and 52 (cyl_circ_semi, KCSCCE3) — Codex's applicability finding C."""

    def test_the_seam_parallel_profile_is_used_and_the_longitudinal_one_refused(self):
        for sid in ('sample-53', 'sample-52'):
            with self.subTest(sample=sid):
                with self.assertRaisesRegex(ValueError, 'longitudinal flaw'):
                    calculate(with_seam(sample(sid), 'perpendicular'))                       # 0.99.40 accepted it (9D.6.1, Eq. 9D.22)
                calculate(with_seam(sample(sid), 'parallel'))                                # 0.99.40 refused it (422)

    def test_sample_53_reproduces_the_independent_eq_9d_25_result(self):
        r = calculate(with_seam(sample('sample-53'), 'parallel'))
        self.assertAlmostEqual(r['fad']['points'][0]['kr'], 1.5753037, delta=5e-7)          # Codex: Kres 50.1823 ksi√in, Kr 1.5753037
        self.assertEqual(r['fad']['status'], 'outside_envelope')

    def test_the_menu_offers_what_the_guard_accepts(self):
        for sid in ('sample-53', 'sample-52'):
            choices = annex_9d_choices(CalculationRequest.model_validate(sample(sid)))
            self.assertEqual(choices['longitudinal_seam']['directions'], ['parallel'])
            self.assertEqual(choices['circumferential_girth']['directions'], ['perpendicular'])
            self.assertNotIn('repair', choices)


BLOCKS = ('bar', 'fillet', 'ring', 'nozzle', 'plate', 'sphere', 'embedded', 'circumferential', 'hole', 'arbitrary', 'tee_junction')


def route(**blocks):
    """The route namespace /api/input-relevance builds (every block, None where absent)."""
    return SimpleNamespace(**{g: blocks.get(g) for g in BLOCKS})


class GeometryNormalisationTests(unittest.TestCase):
    def test_every_arbitrary_family_maps_to_its_physical_geometry(self):
        expected = {'plate_infinite': 'plate', 'plate_semi': 'plate', 'sphere_360': 'sphere', 'sphere_semi': 'sphere',
                    'cyl_circ_360': 'circumferential', 'cyl_circ_semi': 'circumferential', 'cyl_long_infinite': 'longitudinal',
                    'cyl_long_semi': 'longitudinal'}
        for family, geometry in expected.items():
            self.assertEqual(annex_9d_geometry(SimpleNamespace(arbitrary=SimpleNamespace(family=family))), geometry, family)

    def test_plate_sphere_and_hole_routes_take_their_own_clauses(self):
        plate = annex_9d_choices(route(arbitrary=SimpleNamespace(family='plate_semi')))
        self.assertNotIn('corner_joint', plate)
        self.assertIn('tee_joint', plate)
        sphere = annex_9d_choices(route(arbitrary=SimpleNamespace(family='sphere_semi')))
        self.assertEqual(sphere['longitudinal_seam']['shells'], ['sphere'])
        self.assertNotIn('tee_joint', sphere)
        hole = annex_9d_choices(route(hole=SimpleNamespace(shape='sc2')))             # 0.99.40: read as a longitudinal cylinder
        self.assertIn('tee_joint', hole)
        self.assertNotIn('corner_joint', hole)


CONTROLS = Path(__file__).resolve().parents[1]/'docs/evidence/codex-review-09933-09940-20261024/controls'


class ComponentGeometryTests(unittest.TestCase):
    """R-57: Codex's KSSCCE1 sphere (Ri 100 in, t 2 in, 300 psi, S 20 ksi) got the cylinder Eqs. 2C.9–2C.11 (MAWP 395.26 psi)."""

    def sphere(self):
        req = copy.deepcopy(json.loads((CONTROLS/'numeric.json').read_text())['sphere_component']['request'])
        req.setdefault('component', {'allowable_stress': 20000, 'thickness_nominal': 2})
        return req

    def test_a_sphere_is_refused_with_the_reason(self):
        with self.assertRaisesRegex(ValueError, 'spherical shell, not a cylindrical shell'):
            calculate(CalculationRequest.model_validate(self.sphere()))

    def test_the_capability_names_the_physical_shell_of_every_route(self):
        from backend.ffs.component_engine import component_geometry
        cases = {'plate': {'plate': SimpleNamespace()}, 'sphere': {'sphere': SimpleNamespace()}, 'bar': {'bar': SimpleNamespace()},
                 'cylinder': {}}
        for expected, blocks in cases.items():
            self.assertEqual(component_geometry(route(**blocks)), expected)
        self.assertEqual(component_geometry(route(nozzle=SimpleNamespace(shell='sphere'))), 'sphere')
        self.assertEqual(component_geometry(route(embedded=SimpleNamespace(component='cylinder'))), 'cylinder')
        self.assertEqual(component_geometry(route(arbitrary=SimpleNamespace(family='sphere_semi'))), 'sphere')
        self.assertEqual(component_geometry(route(arbitrary=SimpleNamespace(family='cyl_circ_360'))), 'cylinder')

    def test_a_cylinder_template_still_runs_the_check(self):
        req = sample('sample-01')
        req['component'] = {'allowable_stress': 20000, 'thickness_nominal': req['inputs']['thickness']}
        req['inputs']['temperature'] = 70 if req['inputs']['unit_system'] == 'US' else 20          # the component check takes the temperature
        r = calculate(CalculationRequest.model_validate(req))
        self.assertIn('2C.9', r['component']['us']['shell']['circumferential']['equations'])


class ExtentTests(unittest.TestCase):
    """R-61: a full-extent tee, hole surface/corner or nozzle corner declaration has no finite semi-elliptical route."""

    def test_full_extent_tee_declarations_are_not_available(self):
        from backend.ffs.solution_guide import guide
        orient = {'flat_plate': 'longitudinal', 'longitudinal_cylinder': 'longitudinal', 'circumferential_cylinder': 'circumferential', 'sphere': 'longitudinal'}
        for att, o in orient.items():
            for loading in ('polynomial', 'membrane_bending', 'pressure'):
                d = dict(component='fillet_tee_joint', crack='surface', orientation=o, extent='full', surface='inside', loading=loading,
                         attachment=att, joint='none')
                with self.subTest(attachment=att, loading=loading):
                    self.assertNotIn('available', [c['status'] for c in guide(d)['candidates']])
                    d['extent'] = 'finite'
                    self.assertIn('fillet_general', guide(d)['available'])

    def test_hole_and_nozzle_finite_cracks_need_a_finite_extent(self):
        from backend.ffs.solution_guide import guide
        base = dict(orientation='longitudinal', surface='inside', loading='membrane_bending', joint='none', extent='full')
        for d in (dict(component='plate_with_hole', crack='surface'), dict(component='plate_with_hole', crack='corner'),
                  dict(component='nozzle', crack='corner', nozzle_position='G')):
            self.assertEqual(guide({**base, **d})['available'], [], d)


class LoadCaseSemanticsTests(unittest.TestCase):
    """R-62: Codex's capped indexed KIC plate (300 °F, cap 100 ksi√in): temperature stays a load-case field; hot and cold cases both run."""

    def test_temperature_is_used_at_the_toughness_cap(self):
        from backend.ffs.engine import load_case_fields
        req = CalculationRequest.model_validate(json.loads((CONTROLS/'numeric.json').read_text())['temperature_saturation']['request'])
        self.assertTrue(load_case_fields(req, calculate)['temperature']['used'])                     # 0.99.40: false
        cases = calculate(req)['load_cases']['cases']
        self.assertIsNone(cases[1]['blocked'])                                                        # hot 350 °F, unchanged at the cap
        self.assertIsNone(cases[2]['blocked'])                                                        # cold −100 °F
        self.assertAlmostEqual(cases[0]['kr'], 0.2252311096, places=8)
        self.assertAlmostEqual(cases[2]['kr'], 0.6255377148, places=8)

    def test_an_unused_field_is_still_refused(self):
        req = json.loads((CONTROLS/'numeric.json').read_text())['temperature_saturation']['request']
        req['material'] = {'mode': 'supplied'}
        req['load_cases'] = {'basis': 'probe', 'cases': [{'label': 'hot', 'temperature': 350}, {'label': 'pressure', 'pressure': 500}]}
        cases = calculate(CalculationRequest.model_validate(req))['load_cases']['cases']
        self.assertIn('temperature', cases[1]['blocked'])                                              # supplied toughness: no temperature
        self.assertIn('pressure', cases[2]['blocked'])                                                 # a plate takes no pressure


class TeeDirectionTests(unittest.TestCase):
    """R-63: the tee joint's two directions (9D.11.1.1 / 9D.11.1.2) are offered and both calculate (ring, fillet toe, plate samples)."""

    def test_both_directions_are_offered_and_calculate(self):
        for sid in ('sample-16', 'sample-18', 'sample-34'):
            req = sample(sid)
            self.assertEqual(annex_9d_choices(CalculationRequest.model_validate(req))['tee_joint']['directions'], ['parallel', 'perpendicular'])
            for direction in ('perpendicular', 'parallel'):
                req['stress_profiles']['residual'] = {'mode': 'annex_9d', 'weld': 'tee_joint', 'direction': direction, 'yield_strength': 38000,
                                                      'source': 'Repair test WPS', 'applicability_note': 'As-welded'}
                with self.subTest(sample=sid, direction=direction):
                    calculate(CalculationRequest.model_validate(req))


class TemplateRouteFactTests(unittest.TestCase):
    """R-60: Codex's TR-1 fixture — a cylinder declaration over a plate calculation with thickness blank."""
    TR1 = Path(__file__).resolve().parents[1]/'docs/evidence/codex-review-09933-09940-20261024/transitions/incomplete-template-request.json'

    def test_the_incomplete_and_the_complete_contradiction_are_both_refused(self):
        from backend import templates
        body = json.loads(self.TR1.read_text())
        for thickness in (None, 1):
            b = copy.deepcopy(body); b['calculation']['inputs']['thickness'] = thickness
            with self.subTest(thickness=thickness), self.assertRaisesRegex(ValueError, 'does not describe the route'):
                templates.build(b)                                                                    # 0.99.40 accepted the incomplete one

    def test_a_stored_template_is_reconciled_on_reading(self):
        from backend import templates
        body = json.loads(self.TR1.read_text())
        old = {**body, 'route': ''}                                                                   # as 0.99.39–0.99.41 stored it
        check = templates.route_check(old)
        self.assertFalse(check['consistent'])
        self.assertIn('does not follow a route', check['reason'])
        good = templates.build({'name': 'T', 'declaration': {**body['declaration'], 'component': 'plate', 'loading': 'membrane_bending'},
                                'calculation': body['calculation'], 'keep_steps': ['geometry']})
        self.assertTrue(templates.route_check(good)['consistent'])


if __name__ == '__main__':
    unittest.main()
