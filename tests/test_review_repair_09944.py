"""0.99.44 (EDR-H85): repairs of the findings of the multi-agent code review of 0.99.43 (docs/REVIEW_REPAIR_09944_INCREMENT.md), one class
per finding, numbered as in that review."""
import copy
import math
import unittest

from backend.ffs.journey import samples
from backend.ffs.models import CalculationRequest
from backend.ffs.properties import annex_9d_choices, check_annex_9d_target, whole_wall_consumer


def sample(sid):
    return copy.deepcopy(next(s for s in samples() if s['id'] == sid)['request'])


class F1RepairProfileGuardTests(unittest.TestCase):
    """The whole-wall guard refuses the 9D.12 repair profile by its weld, not by its recorded fit range (a/t), so guard and menu agree."""

    def test_a_repair_profile_with_a_full_recorded_range_is_refused_on_every_whole_wall_route(self):
        option = type('O', (), {'weld': 'repair', 'shell': None})
        for sid in ('sample-22', 'sample-28', 'sample-10', 'sample-07', 'sample-30', 'sample-32'):
            request = CalculationRequest.model_validate(sample(sid))
            self.assertTrue(whole_wall_consumer(request))
            with self.subTest(sample=sid), self.assertRaisesRegex(ValueError, 'crack face only'):
                check_annex_9d_target(request, option, {'fit_range_x_over_t': 1.0})       # 0.99.43: accepted
            self.assertNotIn('repair', annex_9d_choices(request))

    def test_a_surface_route_keeps_the_repair_profile(self):
        self.assertIn('repair', annex_9d_choices(CalculationRequest.model_validate(sample('sample-21'))))


class F2DerivedDeclarationTests(unittest.TestCase):
    """A derived declaration keeps the engineer's loading and orientation, or refuses; it never takes the first loading the route accepts."""

    def test_the_prior_declaration_is_kept_on_every_sample_route(self):
        from backend.templates import derive_declaration, to_family
        for s in samples():
            calc = to_family(copy.deepcopy(s['request']))
            declaration, route, _ = derive_declaration(calc, s['declaration'])
            with self.subTest(sample=s['id']):
                self.assertEqual(route, s['route'])
                self.assertEqual(declaration['loading'], s['declaration'].get('loading', 'pressure'))
                self.assertEqual(declaration['orientation'], s['declaration'].get('orientation', 'longitudinal'))

    def test_kctcl_is_not_given_a_pressure_declaration(self):
        from backend import templates
        calc = sample('sample-22')                                         # KCTCL, declared membrane and bending
        with self.assertRaisesRegex(ValueError, 'more than one loading'):
            templates.declaration_for(calc)                                # 0.99.43: 'pressure', the first loading the guide offered
        t = templates.build({'name': 'KCTCL', 'calculation': calc, 'declaration': None,
                             'prior_declaration': {'component': 'cylinder', 'crack': 'surface', 'orientation': 'longitudinal', 'loading': 'membrane_bending'}})
        self.assertEqual((t['route'], t['declaration']['loading'], t['declaration_derived']), ('cyl_long_through', 'membrane_bending', True))

    def test_a_single_offered_loading_needs_no_prior(self):
        from backend import templates
        t = templates.build({'name': 'Plate', 'calculation': sample('sample-34'), 'declaration': None,
                             'prior_declaration': {'component': 'cylinder', 'crack': 'surface', 'orientation': 'longitudinal', 'loading': 'pressure'}})
        self.assertEqual((t['route'], t['declaration']['loading'], t['declaration']['orientation']), ('plt_surface', 'polynomial', 'longitudinal'))

    def test_a_stated_declaration_is_not_marked_derived(self):
        from backend import templates
        s = next(x for x in samples() if x['id'] == 'sample-22')
        t = templates.build({'name': 'KCTCL', 'calculation': copy.deepcopy(s['request']), 'declaration': s['declaration']})
        self.assertFalse(t['declaration_derived'])


class F3MalformedCalculationTests(unittest.TestCase):
    """A malformed template calculation is a 422, never a 500."""

    def test_the_api_refuses_malformed_route_blocks(self):
        import os
        import tempfile
        from fastapi.testclient import TestClient
        from backend.app import create_app
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(os.path.join(tmp, 'w.sqlite')))
            for calc in ({'example_id': 'new-stress', 'tee_junction': 'x'}, {'example_id': 'new-stress', 'plate': 5},
                         {'example_id': 'new-stress', 'hole': [1]}, {'example_id': 'new-stress', 'plate': {'family': 7}}):
                with self.subTest(calc=calc):
                    response = client.post('/api/templates', json={'name': 'Bad', 'declaration': None, 'calculation': calc})
                    self.assertEqual(response.status_code, 422, response.text)


class F4MultipleRouteBlockTests(unittest.TestCase):
    """A placeholder block beside the real one no longer decides the route: two route blocks are refused."""

    def test_a_placeholder_block_is_refused(self):
        from backend import templates
        from backend.ffs.solution_guide import entered_route_of
        s = next(x for x in samples() if x['id'] == 'sample-30')
        for extra in ('plate', 'circumferential', 'sphere'):
            calc = {**copy.deepcopy(s['request']), extra: {}}
            with self.subTest(extra=extra):
                with self.assertRaisesRegex(ValueError, 'more than one route block'):
                    entered_route_of(calc)                                 # 0.99.43: classified by the placeholder
                with self.assertRaisesRegex(ValueError, 'more than one route block'):
                    templates.build({'name': 'Two blocks', 'calculation': calc, 'declaration': s['declaration']})

    def test_no_sample_carries_two_route_blocks(self):
        from backend.ffs.solution_guide import ROUTE_BLOCKS
        for s in samples():
            self.assertLessEqual(sum(s['request'].get(g) is not None for g in ROUTE_BLOCKS), 1, s['id'])


class F5SecondPieceMappingTests(unittest.TestCase):
    """A collinear breakpoint anywhere in the second piece of Eq. 9B.300 leaves K unchanged, to the narrowest valid angle."""

    def test_a_collinear_breakpoint_changes_nothing(self):
        from backend.ffs.weight_function import crack_front_coefficients, wf_integrate_at_phi
        a, t, q = 0.6, 1.0, 1.5
        for g0, g1 in ((1.1, 0.68), (1.2, 0.75)):
            for dphi in (1e-2, 1e-4, 1e-6):
                phi = math.radians(90 - dphi)
                m = crack_front_coefficients(g0, g1, q, phi)
                width = a*m['one_minus_z']
                k0 = wf_integrate_at_phi([(0.0, 100.0), (1.0, 40.0)], a, t, m, phi)
                for frac in (0.999999, 0.5, 1e-6):
                    x = (a - frac*width)/t
                    k1 = wf_integrate_at_phi([(0.0, 100.0), (x, 100 - 60*x), (1.0, 40.0)], a, t, m, phi)
                    with self.subTest(dphi=dphi, frac=frac):
                        self.assertAlmostEqual(k1/k0, 1.0, places=12)


class F6GrowthWarningScopeTests(unittest.TestCase):
    """Rate-law warnings come only from evaluations the recorded growth used, never from a trial that ended it."""

    def rates(self, stop_above):
        def rates(a, c):
            if a > stop_above:
                raise StopIteration('solution_domain: test')
            return 1e-4, 0.0, {'law_warnings': {f'warned at {a:.3f}'} if a > 0.5 else set()}
        return rates

    def test_a_rejected_trial_contributes_no_warning(self):
        from backend.ffs.crack_growth import integrate
        # the trial beyond 0.5 raises (as a FAD or domain stop would after the rate was evaluated): nothing recorded warns
        r = integrate((0.4, 1.0), self.rates(0.5), target_cycles=1e9, thickness=1.0, limits=lambda a, c: None, step_fraction=0.2)
        self.assertTrue(r['stop'].startswith('solution_domain'))
        self.assertEqual(r['law_warnings'], [])
        self.assertTrue(all('law_warnings' not in h for h in r['history']))

    def test_recorded_states_and_accepted_predictors_keep_theirs(self):
        from backend.ffs.crack_growth import integrate
        r = integrate((0.4, 1.0), self.rates(0.7), target_cycles=1e9, thickness=1.0, limits=lambda a, c: None, step_fraction=0.2)
        self.assertTrue(r['law_warnings'])
        recorded = {h['a'] for h in r['history']}
        self.assertTrue(all(float(w.split()[-1]) <= 0.7 for w in r['law_warnings']))
        self.assertTrue(any(abs(float(w.split()[-1]) - a) < 1e-3 for w in r['law_warnings'] for a in recorded))

    def test_the_b31_record_still_carries_its_warning(self):
        import json
        from pathlib import Path
        from backend.ffs.engine import calculate
        case = json.loads((Path(__file__).resolve().parents[1]/'docs/evidence/codex-review-09941-09942-partial-20261024/b31-integrated.json').read_text())
        rl = calculate(CalculationRequest.model_validate(case['request']))['remaining_life']
        self.assertEqual(rl['law_warnings'], ['Eq. 9F.170 is applicable for R < 0.5 (9F.5.4.1).'])


class F8ThroughWallRuleTests(unittest.TestCase):
    """One through-wall rule: the input relevance and the residual guard agree on every sample, as entered and validated."""

    def test_relevance_and_guard_agree(self):
        from backend.ffs.relevance import geometry, input_relevance, through_wall
        for s in samples():
            req = s['request']
            model = CalculationRequest.model_validate(req)
            with self.subTest(sample=s['id']):
                self.assertEqual(through_wall(req), through_wall(model))
                self.assertEqual(through_wall(req), not input_relevance(req)['fields']['depth']['used'] and 'through-wall' in
                                 input_relevance(req)['fields']['depth']['reason'])
                self.assertEqual(bool(whole_wall_consumer(model)), through_wall(model) or geometry(model) == 'hole')


if __name__ == '__main__':
    unittest.main()
