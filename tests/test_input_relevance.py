"""Input relevance (0.93.0): every input the form greys out is shown, by perturbation on every route, not to change Lr, Kr, the
FAD status, the toughness or the applicability result; and the inputs it keeps are used on at least one of those routes."""
import copy
import importlib
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.examples import EXAMPLES
from backend.ffs.models import CalculationRequest
from backend.ffs.relevance import input_relevance
from test_circumferential_engine import EX_9_6, EX_9_7
from test_master_curve import material

FAD = {'base_constraint': 'plane_strain', 'edge_constraint': 'plane_stress', 'lr_max': 1, 'interaction_mode': 'table_9_3'}


def routes():
    out = []
    for ex in ('sample-9-5', 'demethanizer-cd1-1', 'demethanizer-cd1-2'):
        base = {'example_id': ex, 'inputs': dict(EXAMPLES[ex]['inputs']), 'fad': dict(FAD)}
        out.append((ex, base))
        published = {'example_id': ex, 'inputs': dict(EXAMPLES[ex]['inputs']),
                     'fad': {**FAD, 'interaction_mode': 'published_example', 'base_constraint': 'plane_strain' if ex == 'sample-9-5' else 'plane_stress'}}
        out.append((ex + ' published interaction', published))
        if ex != 'demethanizer-cd1-2':
            out += [(ex + ' through-wall', {**base, 'crack_type': 'through_wall'}), (ex + ' infinite', {**base, 'crack_length': 'infinite'})]
    out += [('circ 360', copy.deepcopy(EX_9_6)), ('circ semi polynomial', copy.deepcopy(EX_9_7))]
    for mod in ('test_sphere_engine', 'test_plate_engine', 'test_embedded_engine', 'test_nozzle_engine', 'test_bar_engine', 'test_ring_engine', 'test_fillet_engine'):
        m = importlib.import_module(mod)
        for label, val in m.BRANCHES.items():
            opt, inputs = val if isinstance(val, tuple) else (val, None)
            out.append((f'{mod} {label}', m.body(opt, inputs) if inputs is not None else m.body(opt)))
    # material and residual variants on the base template
    mc = {'example_id': 'sample-9-5', 'inputs': dict(EXAMPLES['sample-9-5']['inputs']), 'fad': dict(FAD), 'material': material()}
    out.append(('master curve', mc))
    return out


def signature(body):
    r = calculate(CalculationRequest.model_validate(body))
    a = r.get('applicability') or {}
    return (round(r['lr'], 10), tuple(round(p['kr'], 10) if p['kr'] is not None else None for p in r['fad']['points']), r['fad']['status'], r['fad'].get('complete'),
            tuple(round(p['xi'], 10) if p.get('xi') is not None else None for p in r['fad']['points']),
            round(next(t['value'] for t in r['trace'] if t['symbol'] == 'Kmat'), 6), a.get('status'), tuple(sorted((a.get('counts') or {}).items())))


def perturb(body, field):
    b = copy.deepcopy(body); v = b['inputs'][field]
    b['inputs'][field] = v + 25 if field == 'temperature' else v*1.07 + (100 if field in ('pressure', 'residual_stress') else 0)
    return b


class RelevanceTests(unittest.TestCase):
    def test_greyed_out_inputs_do_not_change_the_result_on_any_route(self):
        seen_used = set()
        for name, body in routes():
            rel = input_relevance(body)
            base = signature(body)
            for field in rel['unused']:
                with self.subTest(route=name, field=field):
                    self.assertEqual(signature(perturb(body, field)), base, f'{field} is greyed out on {name} but changes the result')
            seen_used |= {f for f, v in rel['fields'].items() if v['used']}
        self.assertEqual(seen_used, {'inside_radius', 'thickness', 'depth', 'half_length', 'pressure', 'residual_stress', 'yield_strength', 'toughness', 'temperature'})

    def test_expected_rules(self):
        plate = dict(routes())['test_plate_engine through-wall']
        self.assertEqual(set(input_relevance(plate)['unused']), {'inside_radius', 'pressure', 'depth', 'temperature'})
        self.assertIn('temperature', input_relevance(dict(routes())['sample-9-5'])['unused'])
        self.assertNotIn('temperature', input_relevance(dict(routes())['master curve'])['unused'])
        self.assertIn('toughness', input_relevance(dict(routes())['master curve'])['unused'])
        self.assertNotIn('inside_radius', input_relevance(dict(routes())['test_embedded_engine cylinder KCECLE'])['unused'])   # Ri/t ≥ 5 domain check
        self.assertIn('residual_stress', input_relevance(dict(routes())['circ semi polynomial'])['unused'])
        self.assertEqual(input_relevance({'example_id': 'sample-9-5'})['unused'], ['temperature'])   # works on an incomplete request

    def test_endpoint(self):
        with tempfile.TemporaryDirectory() as d:
            client = TestClient(create_app(Path(d)/'r.sqlite'))
            r = client.post('/api/input-relevance', json=dict(routes())['test_bar_engine KBSCS']).json()
            self.assertEqual(r['geometry'], 'bar'); self.assertFalse(r['fields']['half_length']['used'])
            client.close()


if __name__ == '__main__':
    unittest.main()
