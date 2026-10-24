"""0.99.38 (UI review U3, EDR-H78): the guide, the finder, the residual choices and the server agree about what each route supports.
Findings UI-005, UI-006, UI-010–UI-014, UI-025, UI-026 of docs/CODEX_UI_APPLICABILITY_REVIEW_09931.md."""
import copy
import itertools
import unittest
from types import SimpleNamespace

from backend.finder import search
from backend.ffs.engine import calculate
from backend.ffs.journey import samples
from backend.ffs.models import CalculationRequest
from backend.ffs.properties import annex_9d_choices
from backend.ffs.solution_guide import LOADINGS, guide

BASE = dict(component='cylinder', crack='surface', orientation='longitudinal', extent='finite', surface='inside', loading='pressure', joint='none')


def status(**d):
    return {c['id']: c['status'] for c in guide({**BASE, **d})['candidates']}


class RingTests(unittest.TestCase):
    def test_ring_needs_the_360_circumferential_inside_toe_crack(self):
        ok = dict(component='ring_stiffened_cylinder', orientation='circumferential', extent='full', surface='inside')
        self.assertEqual(status(**ok), {'ring_one': 'available', 'ring_both': 'available'})
        for change in ({'orientation': 'longitudinal'}, {'extent': 'finite'}, {'surface': 'outside'}):
            with self.subTest(change=change):
                self.assertEqual(set(status(**{**ok, **change}).values()), {'not_implemented'})

    def test_ring_pressure_method_is_not_offered_for_other_loading(self):
        ok = dict(component='ring_stiffened_cylinder', orientation='circumferential', extent='full', surface='inside')
        for loading in ('membrane_bending', 'polynomial', 'force_moment'):
            self.assertEqual(set(status(**ok, loading=loading).values()), {'loading_not_supported'})

    def test_server_refuses_a_contradictory_ring_declaration(self):
        s = next(x for x in samples() if x['id'] == 'sample-16')
        req = copy.deepcopy(s['request'])
        req['solution_selection'] = {'declaration': {**s['declaration'], 'orientation': 'longitudinal', 'extent': 'finite', 'surface': 'outside'},
                                     'chosen': 'ring_one', 'reason': 'review UI-005 reproduction'}
        with self.assertRaisesRegex(ValueError, 'not available|not implemented|not a candidate'):
            calculate(CalculationRequest.model_validate(req))


class HoleNozzleTeeCircTests(unittest.TestCase):
    def test_hole_bore_surface_and_corner_are_distinct(self):
        self.assertEqual(status(component='plate_with_hole', crack='surface', loading='membrane_bending'), {'hole_kphsc1': 'available'})
        self.assertEqual(status(component='plate_with_hole', crack='corner', loading='membrane_bending'), {'hole_kphsc2': 'available'})

    def test_circumferential_through_wall_offers_force_and_moment(self):
        self.assertEqual(status(crack='through_wall', orientation='circumferential', loading='force_moment'), {'cyl_circ_through': 'available'})
        self.assertNotIn('available', status(crack='through_wall', orientation='longitudinal', loading='force_moment').values())

    def test_no_listed_method_is_tool_only_and_lists_respect_extent_and_orientation(self):
        seen = set()
        for comp, crack, orient, extent, loading in itertools.product(('nozzle', 'fillet_tee_joint'), ('surface', 'through_wall', 'embedded'),
                                                                       ('longitudinal', 'circumferential'), ('finite', 'full'), LOADINGS):
            extras = ([{'nozzle_position': p} for p in ('A', 'B', 'C_E', 'D_F')] if comp == 'nozzle' else
                      [{'attachment': a} for a in ('flat_plate', 'longitudinal_cylinder', 'circumferential_cylinder', 'sphere')])
            for extra in extras:
                for c in guide({**BASE, 'component': comp, 'crack': crack, 'orientation': orient, 'extent': extent, 'loading': loading, **extra})['candidates']:
                    seen.add(c['status'])
                    for s in c['solutions']:
                        code = s['code']
                        if code.endswith(('L', 'LL', 'CL', 'L2', 'L3')) and code not in ('KCTCL',) and c['status'] == 'available':
                            self.assertEqual(extent, 'full', (code, extent))
                        if code.startswith(('KCECC', 'KCSCC', 'KCTCC')) and c['status'] == 'available':
                            self.assertEqual(orient, 'circumferential', code)
        self.assertNotIn('tool_only', seen)

    def test_nozzle_a_finite_embedded_offers_only_the_elliptical_method(self):
        rows = guide({**BASE, 'component': 'nozzle', 'nozzle_position': 'A', 'crack': 'embedded', 'orientation': 'circumferential', 'loading': 'polynomial'})
        self.assertEqual([s['code'] for c in rows['candidates'] for s in c['solutions']], ['KCECCE'])


class ObjectiveAndSearchTests(unittest.TestCase):
    def test_remaining_life_objective_matches_the_engine_for_every_worked_sample(self):
        rl = next(s['request']['remaining_life'] for s in samples() if s['request'].get('remaining_life'))
        for s in samples():
            req = copy.deepcopy(s['request']); req['remaining_life'] = copy.deepcopy(rl)
            if req['inputs'].get('temperature') is None:
                req['inputs']['temperature'] = 70 if req['inputs']['unit_system'] == 'US' else 20
            req['fad'] = {**(req.get('fad') or {}), 'interaction_mode': 'table_9_3'}
            try:
                runs = bool(calculate(CalculationRequest.model_validate(req)).get('remaining_life'))
            except ValueError:
                runs = False
            row = next(c for c in guide(s['declaration'])['candidates'] if c['id'] == s['route'])
            with self.subTest(sample=s['id'], route=s['route']):
                self.assertEqual('remaining_life' in row['objectives'], runs)

    def test_an_ordinary_word_does_not_hide_the_routes(self):
        ids = [r['id'] for r in search('ring', {'component': 'ring_stiffened_cylinder'})['results']]
        self.assertTrue(any(i.startswith('route:ring_one') for i in ids))
        self.assertEqual([r['id'] for r in search('tool:ring', {})['results']], ['tool:ring'])
        self.assertEqual(search('ring', {'component': 'ring_stiffened_cylinder', 'objective': 'remaining_life'})['results'], [])


class ResidualChoiceTests(unittest.TestCase):
    ROUTES = {'bar': {'bar': {}}, 'fillet': {'fillet': {}}, 'ring': {'ring': {}}, 'nozzle': {'nozzle': {}}, 'plate': {'plate': {}},
              'sphere': {'sphere': {}}, 'circumferential': {'circumferential': {}}, 'cylinder': {}}

    def choices(self, route):
        blocks = {g: SimpleNamespace(**v) for g, v in self.ROUTES[route].items()}
        return annex_9d_choices(SimpleNamespace(**{g: blocks.get(g) for g in ('bar', 'fillet', 'ring', 'nozzle', 'plate', 'sphere', 'embedded', 'circumferential')}))

    def test_the_ten_refused_combinations_of_the_review_are_not_offered(self):
        self.assertEqual(self.choices('bar'), {})                                                # any joint on a bar or bolt
        self.assertNotIn('longitudinal_seam', self.choices('fillet'))                             # seam on a fillet toe
        self.assertEqual(self.choices('fillet')['tee_joint']['fits'], ['full_thickness'])         # crack-face fit on a fillet toe
        self.assertNotIn('circumferential_girth', self.choices('ring'))                           # girth on a ring
        self.assertEqual(list(self.choices('ring')), ['tee_joint'])
        self.assertNotIn('longitudinal_seam', self.choices('nozzle'))                             # seam on a nozzle
        self.assertNotIn('corner_joint', self.choices('plate'))                                   # corner joint on a plate
        self.assertEqual(self.choices('sphere')['circumferential_girth']['shells'], ['sphere'])   # cylinder-shell girth on a sphere
        self.assertNotIn('tee_joint', self.choices('cylinder'))                                   # tee on an ordinary cylinder
        self.assertNotIn('repair', self.choices('circumferential'))                               # repair on a circumferential cylinder crack
        self.assertEqual(self.choices('circumferential')['longitudinal_seam']['directions'], ['parallel'])   # seam ⊥ on a circumferential flaw


if __name__ == '__main__':
    unittest.main()
