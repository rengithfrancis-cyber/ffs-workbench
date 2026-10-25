"""0.99.41 (EDR-H82): route-identity repairs of review findings R-59 (docs/CODEX_REVIEW_09933_09940.md and its applicability evidence):
the Annex 9D residual clause follows the physical geometry and crack orientation of every route, including the arbitrary-stress families."""
import copy
import unittest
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


if __name__ == '__main__':
    unittest.main()
