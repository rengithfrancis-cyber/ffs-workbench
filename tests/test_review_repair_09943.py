"""0.99.43 (EDR-H84): repairs of the issues Codex named in its incomplete review of 0.99.41–0.99.42 (its working notes and fixtures are copied
unchanged in docs/evidence/codex-review-09941-09942-partial-20261024/)."""
import copy
import json
import re
import unittest
from pathlib import Path

from backend.ffs.engine import calculate
from backend.ffs.journey import samples
from backend.ffs.models import CalculationRequest, WeightFunctionRequest
from backend.ffs.properties import annex_9d_choices
from backend.ffs.weight_function import weight_function

ROOT = Path(__file__).resolve().parents[1]
PARTIAL = ROOT/'docs/evidence/codex-review-09941-09942-partial-20261024'


def read(name):
    return json.loads((PARTIAL/name).read_text())


def sample(sid):
    return copy.deepcopy(next(s for s in samples() if s['id'] == sid)['request'])


class NearEndpointTests(unittest.TestCase):
    """The second piece of Eq. 9B.300 at angles within 10⁻⁶° of π/2 (Codex: 89.999999° gave w = 1.667, K 2 % high)."""

    def test_codex_case_and_sweep_hold_the_identities(self):
        case = read('front-confirm.json')['integration']
        cf = weight_function(WeightFunctionRequest.model_validate(case['request']))['crack_front']
        self.assertAlmostEqual(cf['k_weight_function']/case['reference_k'], 1.0, places=9)
        for c in read('near-endpoint-sweep.json'):
            cf = weight_function(WeightFunctionRequest.model_validate(c['request']))['crack_front']
            with self.subTest(angle=c['request']['crack_front_angle'], family=c['request']['family']):
                self.assertAlmostEqual(cf['identity']['uniform_ratio'], 1.0, places=9)
                self.assertAlmostEqual(cf['identity']['linear_ratio'], 1.0, places=9)


class HoleFitTests(unittest.TestCase):
    """Codex H1: a crack-face residual fit is not valid beyond x = a, so a whole-wall membrane consumer refuses it."""

    def test_the_hole_pair(self):
        full, face = read('hole-fit-regression.json')
        r = calculate(CalculationRequest.model_validate(full['request']))
        self.assertAlmostEqual(r['fad']['points'][0]['kr'], 1.17639696, places=6)                     # Codex's full-thickness value
        self.assertEqual(r['fad']['status'], 'outside_envelope')
        with self.assertRaisesRegex(ValueError, 'crack face only'):
            calculate(CalculationRequest.model_validate(face['request']))                              # 0.99.42: within_envelope
        self.assertEqual(annex_9d_choices(CalculationRequest.model_validate(full['request']))['tee_joint']['fits'], ['full_thickness'])

    def test_every_hole_shape_and_through_wall_route_needs_the_full_thickness_fit(self):
        residual = {'mode': 'annex_9d', 'weld': 'tee_joint', 'profile_fit': 'crack_face', 'direction': 'perpendicular', 'yield_strength': 38000,
                    'source': 'Repair test WPS', 'applicability_note': 'As welded'}
        for sid in ('sample-30', 'sample-31', 'sample-32', 'sample-33', 'sample-07'):
            req = sample(sid)
            req['stress_profiles']['residual'] = dict(residual)
            with self.subTest(sample=sid), self.assertRaisesRegex(ValueError, 'crack face only'):
                calculate(CalculationRequest.model_validate(req))
        repair = {'mode': 'annex_9d', 'weld': 'repair', 'original_weld': 'longitudinal_seam', 'repair_fit': 'crack_depth_fit',
                  'repair_basis': 'repair_dominant', 'yield_strength': 38000, 'source': 'Repair test WPS', 'applicability_note': 'As welded'}
        for sid in ('sample-22', 'sample-28', 'sample-10', 'sample-07'):                               # cylinder, circumferential, sphere, plate through-wall
            req = sample(sid)
            req['stress_profiles']['residual'] = {**repair, 'repair_depth': 0.3*req['inputs']['thickness']}
            with self.subTest(sample=sid), self.assertRaisesRegex(ValueError, 'crack face only'):
                calculate(CalculationRequest.model_validate(req))
            self.assertNotIn('repair', annex_9d_choices(CalculationRequest.model_validate(sample(sid))))   # the menu agrees

    def test_a_surface_crack_on_a_plate_still_takes_the_crack_face_fit(self):
        req = sample('sample-34')
        req['stress_profiles']['residual'] = {'mode': 'annex_9d', 'weld': 'tee_joint', 'profile_fit': 'crack_face', 'direction': 'perpendicular',
                                              'yield_strength': 38000, 'source': 'Repair test WPS', 'applicability_note': 'As welded'}
        calculate(CalculationRequest.model_validate(req))


class LedgerTests(unittest.TestCase):
    """Codex L1: every curved-front solution row states its crack-front scope."""

    def test_every_curved_front_row_has_a_front_statement(self):
        inventory = json.loads((ROOT/'backend/ffs/data/coverage_2021.json').read_text())
        curved = re.compile(r'semi-elliptical|elliptical|quarter-circular|semi-circular', re.I)
        rows = [e for e in inventory['entries'] if e['kind'] == 'solution' and curved.search(e['title']) and e['implementation_status'] != 'reference_only']
        self.assertGreaterEqual(len(rows), 48)
        for e in rows:
            with self.subTest(solution=e['source_id']):
                # a route states either the open P4 work or (0.99.60, the longitudinal rows) that the whole front is evaluated
                self.assertTrue('Crack front (plan P4' in e['remaining'] or 'Crack front (whole front' in e['remaining'], e['source_id'])
        for sid in ('KPHSC1', 'KPHSC2', 'RPHSC1', 'RPHSC2'):
            self.assertIn('Crack front (plan P4', next(e for e in rows if e['source_id'] == sid)['remaining'])


class TemplateTests(unittest.TestCase):
    def test_entered_route_facts_equal_the_validated_route_for_every_sample_and_empty_blocks(self):
        from backend.ffs.solution_guide import entered_route_of, route_of
        from backend.templates import to_family
        for s in samples():
            calc = to_family(copy.deepcopy(s['request']))
            with self.subTest(sample=s['id']):
                self.assertEqual(entered_route_of(calc), route_of(CalculationRequest.model_validate(calc)))
        calc = read('empty-circ-template.json')['calculation']                                         # Codex T42-1
        self.assertEqual(entered_route_of(calc), route_of(CalculationRequest.model_validate(calc)))
        self.assertEqual(entered_route_of(calc)['orientation'], 'circumferential')

    def test_the_empty_block_contradiction_is_refused(self):
        from backend import templates
        with self.assertRaisesRegex(ValueError, 'does not describe the route'):
            templates.build(read('empty-circ-template.json'))                                          # 0.99.42: accepted, consistent

    def test_a_derived_declaration_answers_every_sample_route(self):
        # 0.99.44 (EDR-H85): with no prior declaration a route that more than one loading or orientation can declare is refused, not
        # given the first one; every answer given is the sample's route (tests/test_review_repair_09944.py keeps the prior's statements)
        from backend.templates import declaration_for, matching_route, to_family
        for s in samples():
            calc = to_family(copy.deepcopy(s['request']))
            with self.subTest(sample=s['id']):
                try:
                    declaration = declaration_for(calc)
                except ValueError as exc:
                    self.assertIn('more than one', str(exc))
                    continue
                self.assertEqual(matching_route(declaration, calc)[0], s['route'])

    def test_an_edited_route_saves_with_its_own_declaration(self):
        from backend import templates
        body = read('edited-plate-template.json')                                                      # Codex T42-2
        t = templates.build({**body, 'declaration': None, 'prior_declaration': body['declaration']})   # 0.99.44: the earlier declaration goes with it
        self.assertEqual((t['route'], t['declaration']['loading']), ('plt_surface', 'membrane_bending'))

    def test_a_legacy_alternative_route_is_reconciled(self):
        from backend import templates
        check = templates.route_check(read('legacy-alternative-template.json'))                        # Codex T42-3
        self.assertEqual((check['route'], check['consistent']), ('ring_both', True))


class GrowthLawWarningTests(unittest.TestCase):
    """Eq. 9F.170 (B31.12 hydrogen) is stated for R < 0.5 (9F.5.4.1): an integration that meets R ≥ 0.5 records it."""

    def test_the_remaining_life_record_carries_the_range_warning(self):
        rl = calculate(CalculationRequest.model_validate(read('b31-integrated.json')['request']))['remaining_life']
        self.assertEqual(rl['law_warnings'], ['Eq. 9F.170 is applicable for R < 0.5 (9F.5.4.1).'])
        self.assertTrue(any('outside its stated range' in n for n in rl['notes']))


if __name__ == '__main__':
    unittest.main()
