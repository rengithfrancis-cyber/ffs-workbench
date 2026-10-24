"""0.99.12 (EDR-H51): fixes for Codex review findings R-20–R-27 (docs/CODEX_REVIEW_09911.md). Each test reproduces the review's counterexample
or failure shape and checks the corrected behaviour."""
import copy
import itertools
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend import templates
from backend.app import create_app
from backend.ffs.crack_growth import crack_growth
from backend.ffs.engine import COMPONENT_BLOCKS, calculate, through_wall_selected, validate_single_component
from backend.ffs.growth_laws_9f5 import rate_block
from backend.ffs.models import CalculationRequest, CrackGrowthRequest, CyclicLawSpec
from test_master_curve import material
from test_pressure_solution import full_pressure
import test_arbitrary_route as arb
import test_circ_through_wall as ctw
import test_embedded_engine as emb
import test_hole_route as hol
import test_outside_family as out

C9 = {'material_note': 'SA-516-70 in the transition region, no cladding (test)', 'linearity_note': 'Hoop stress linear over the depth (test)'}
SUPPLIED = {'primary_membrane': 27000, 'primary_bending': 600, 'primary_basis': 'Lamé hoop stress linearised over 0 ≤ x ≤ a (test)'}
GROWTH = {'preset': 'custom', 'law': 'paris', 'c': 1e-8, 'n': 3.0, 'target_cycles': 1000}
RL = {'mechanism': 'fatigue', 'growth': GROWTH, 'data_basis': 'test data', 'environment': 'air'}


def run(body):
    return calculate(CalculationRequest.model_validate(body))


def codex_pressure(poly, **c9):
    """R-20's counterexample: full-pressure inside cylinder Ri = 20, t = 1, a = 0.4, c = 0.8 in, p = 1350 psi, −100 °F, T0 = 0 °F."""
    d = full_pressure(); d['example_id'] = 'new-pressure'
    d['inputs'].update(inside_radius=20, thickness=1, depth=0.4, half_length=0.8, pressure=1350, temperature=-100, residual_stress=0, primary_stress=poly)
    d['material'] = material(constraint_9h={**C9, **c9})
    return d


class ConstraintTests(unittest.TestCase):
    def test_r20_pressure_routes_need_a_supplied_primary_linearisation(self):
        for poly in ([0]*5, [100000, 0, 0, 0, 0]):
            with self.assertRaisesRegex(ValueError, 'pressure route takes its primary K from pressure'):
                run(codex_pressure(poly))
        outside = out.body('new-pressure-outside'); outside['material'] = material(constraint_9h=C9)
        with self.assertRaisesRegex(ValueError, 'pressure route'):
            run(outside)
        # With a supplied basis the unused polynomial changes nothing: Kmat, T-stress, Lr, Kr and the verdict are identical.
        a, b = run(codex_pressure([0]*5, **SUPPLIED)), run(codex_pressure([100000, 0, 0, 0, 0], **SUPPLIED))
        self.assertEqual(a['material']['constraint_9h']['t_sigma'], b['material']['constraint_9h']['t_sigma'])
        self.assertEqual(a['material']['toughness'], b['material']['toughness'])
        self.assertEqual((a['lr'], a['fad']['status']), (b['lr'], b['fad']['status']))
        self.assertEqual([p['kr'] for p in a['fad']['points']], [p['kr'] for p in b['fad']['points']])
        self.assertIn('supplied', a['material']['constraint_9h']['stresses']['primary']['basis'])

    def test_r20_polynomial_route_linearises_its_own_primary_stress(self):
        def poly(s0):
            d = codex_pressure([s0, 0, 0, 0, 0]); d['example_id'] = 'new-stress'; d['pressure_sif'] = 'example_g0'; d['inputs']['pressure'] = 0
            return run(d)
        lo, hi = poly(20000), poly(30000)
        self.assertIn('linearised from the primary stress profile', lo['material']['constraint_9h']['stresses']['primary']['basis'])
        self.assertAlmostEqual(lo['material']['constraint_9h']['stresses']['primary']['membrane'], 20000, places=6)
        self.assertNotEqual(lo['material']['constraint_9h']['t_primary'], hi['material']['constraint_9h']['t_primary'])   # the K and 9H share it

    def test_r21_hole_and_arbitrary_routes_are_refused_not_given_a_cylinder_table(self):
        h = hol.body(hol.CASES['sc2 corner two cracks wide']); h['material'] = material(constraint_9h={**C9, **SUPPLIED})
        with self.assertRaisesRegex(ValueError, 'hole route has no T-stress table'):
            run(h)
        for fam in ('plate_semi', 'cyl_long_semi', 'cyl_long_infinite'):
            a = arb.body(fam); a['material'] = material(constraint_9h={**C9, **SUPPLIED})
            with self.assertRaisesRegex(ValueError, 'arbitrary route has no T-stress table'):
                run(a)
        circ360 = ctw.body({'shape': '360'}); circ360['material'] = material(constraint_9h=C9)
        with self.assertRaisesRegex(ValueError, 'semi-elliptical circumferential'):
            run(circ360)
        infinite = codex_pressure([0]*5, **SUPPLIED); infinite['crack_length'] = 'infinite'
        with self.assertRaisesRegex(ValueError, 'not covered'):
            run(infinite)


class GrowthTests(unittest.TestCase):
    def test_r22_through_wall_growth_is_refused_in_every_representation(self):
        cases = {'hole tc1': hol.body(hol.CASES['tc1 biaxial']), 'hole tc2': hol.body(hol.CASES['tc2']),
                 'circumferential through-wall': ctw.body({'shape': 'through_wall'})}
        cyl = full_pressure(); cyl['crack_type'] = 'through_wall'; cyl['pressure_sif'] = 'example_g0'; cases['longitudinal through-wall'] = cyl
        for name, body in cases.items():
            self.assertTrue(through_wall_selected(CalculationRequest.model_validate(body)), name)
            with self.assertRaisesRegex(ValueError, 'through-wall', msg=name):
                run({**body, 'remaining_life': RL})
            with self.assertRaisesRegex(ValueError, 'through-wall', msg=name):
                crack_growth(CrackGrowthRequest.model_validate({'calculation': body, 'growth': GROWTH}))
        for name in ('sc1 bore', 'sc2 corner one crack'):                      # the hole surface cracks are not through-wall
            self.assertFalse(through_wall_selected(CalculationRequest.model_validate(hol.body(hol.CASES[name]))), name)
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'g.sqlite'))
            r = client.post('/api/assessments', json={**cases['hole tc2'], 'remaining_life': RL, 'name': 'tc2 growth'})
            self.assertEqual(r.status_code, 422, r.text)
            client.close()

    def test_r25_collipriest_domain_is_refused_not_a_500(self):
        base = {'law': 'collipriest', 'c': 1e-10, 'n': 3, 'threshold': 10, 'r': 0.5, 'delta_k': 12}
        for kic, word in ((20, 'zero'), (19.99, 'negative')):
            with self.assertRaisesRegex(ValueError, f'is {word}'):
                rate_block(CyclicLawSpec.model_validate({**base, 'k_ic': kic}), False)
        self.assertGreater(rate_block(CyclicLawSpec.model_validate({**base, 'k_ic': 20.01}), False)['rate'], 0)
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'c.sqlite'), raise_server_exceptions=False)
            self.assertEqual(client.post('/api/growth-laws', json={'cyclic': {**base, 'k_ic': 20}}).status_code, 422)
            self.assertEqual(client.post('/api/growth-laws', json={'cyclic': {**base, 'k_ic': 20.01}}).status_code, 200)
            client.close()


class SelectionTests(unittest.TestCase):
    def test_r23_every_pair_of_component_blocks_is_refused(self):
        for a, b in itertools.combinations(COMPONENT_BLOCKS, 2):
            req = SimpleNamespace(**{k: (object() if k in (a, b) else None) for k in COMPONENT_BLOCKS})
            with self.assertRaisesRegex(ValueError, 'carries 2 component blocks', msg=(a, b)):
                validate_single_component(req)
        for k in COMPONENT_BLOCKS:
            validate_single_component(SimpleNamespace(**{j: (object() if j == k else None) for j in COMPONENT_BLOCKS}))
        both = {**hol.body(hol.CASES['sc2 corner two cracks wide']), 'embedded': emb.BRANCHES['plate KPECE1']}
        with self.assertRaisesRegex(ValueError, 'crack at a hole, embedded crack'):
            run(both)
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'s.sqlite'))
            self.assertEqual(client.post('/api/assessments', json={**both, 'name': 'two blocks'}).status_code, 422)
            client.close()

    def test_r26_through_wall_tearing_extends_the_length(self):
        tw = full_pressure(); tw['crack_type'] = 'through_wall'; tw['pressure_sif'] = 'example_g0'
        tear = {'table_material': 'generic_cs_1', 'modulus': 27.0e6, 'max_extension': 0.06, 'steps': 3, 'basis': 'Typical CS curve (test)'}
        level3 = {'method': 'D', 'uncertainty': 'sensitivity_analysis', 'uncertainty_reference': 'test', 'documentation': 'test'}
        with self.assertRaisesRegex(ValueError, 'extends its length'):
            run({**tw, 'ductile_tearing': {**tear, 'apply_to_length': False}, 'level3': level3})
        r = run({**tw, 'ductile_tearing': tear, 'level3': level3})
        t = r['ductile_tearing']; c0, a0 = tw['inputs']['half_length'], tw['inputs']['depth']
        self.assertIn('through-wall', t['extension_applied_to'])
        for p in t['points']:
            self.assertAlmostEqual(p['half_length'], c0 + p['extension'])
            self.assertEqual(p['depth'], a0)
            grown = copy.deepcopy(tw); grown['inputs']['half_length'] = c0 + p['extension']; grown['inputs']['toughness'] = p['k_mat']
            grown['material'] = {'mode': 'supplied'}
            self.assertAlmostEqual(p['lr'], run(grown)['lr'], places=12)          # the reference stress is that of the longer crack
        self.assertGreater(t['points'][-1]['lr'], r['lr'])


class TemplateAndReportTests(unittest.TestCase):
    def test_r24_unkept_nested_loads_are_cleared(self):
        decl = {'component': 'plate', 'crack': 'surface', 'orientation': 'longitudinal', 'extent': 'finite', 'surface': 'inside',
                'loading': 'polynomial', 'joint': 'none'}   # 0.99.38 (UI-007): a declared loading the guide knows
        t = templates.build({'name': 'No loads', 'declaration': decl, 'calculation': arb.body('plate_semi'), 'keep_steps': ['geometry', 'material', 'residual']})
        pts = t['calculation']['arbitrary']['stress_points']
        self.assertEqual(pts, [[None, None]]*4)
        kept = templates.build({'name': 'Loads', 'declaration': decl, 'calculation': arb.body('plate_semi'), 'keep_steps': ['geometry', 'loads', 'material', 'residual']})
        self.assertEqual(kept['calculation']['arbitrary']['stress_points'], arb.PTS)        # a template that keeps the loads round-trips
        from backend.ffs.request_check import request_check
        check = request_check(t['calculation'])
        self.assertFalse(check['complete'])
        self.assertTrue(any(i['loc'][:2] == ['arbitrary', 'stress_points'] for i in check['items']))

    def test_r27_every_sample_saves_and_reports_including_its_project(self):
        samples = json.loads((Path(__file__).resolve().parents[1]/'backend'/'ffs'/'data'/'samples.json').read_text())['samples']
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'r.sqlite'))
            project = client.post('/api/projects', json={'name': 'Starter replay'}).json()
            for s in samples:
                draft = client.post('/api/drafts', json={'project_id': project['id'], 'title': s['name'], 'calculation': s['request']}).json()
                saved = client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']})
                self.assertEqual(saved.status_code, 201, (s['id'], saved.text[:200]))
                rid = saved.json()['id']
                if s['code'] in ('KCTCC1', 'KCTCC2', 'KPHTC1', 'KPHTC2'):
                    self.assertIsNone(saved.json()['request']['inputs']['depth'], s['id'])        # the blank unused depth is kept
                for path in ('report', 'engineering-report'):
                    self.assertEqual(client.get(f'/api/assessments/{rid}/{path}').status_code, 200, (s['id'], s['code'], path))
            self.assertEqual(client.get(f"/api/projects/{project['id']}/report").status_code, 200)
            client.close()


if __name__ == '__main__':
    unittest.main()
