"""0.99.47 (EDR-H88): repair of Codex's closure review of 0.99.46 (docs/CODEX_REVIEW_09946.md), R-71: a list with fewer or more members
than the model allows (an empty five-coefficient row) was saved as a consistent template whose editor rendered no field for the missing
positions. A list's length is now structure: refused when out of the model's bounds, wherever a template is read. A blank member keeps its
position and is an incomplete number."""
import copy
import json
import tempfile
import typing
import unittest
from pathlib import Path

from pydantic import BaseModel, ValidationError

from backend.ffs import partial
from backend.ffs.models import CalculationRequest
from test_review_repair_09946 import ALL, client, one_per_route, store_of

EVIDENCE = Path(__file__).resolve().parents[1]/'docs/evidence/codex-review-09946-20261025'
LENGTH = ('too_short', 'too_long')


def vector_template(values):
    body = json.loads((EVIDENCE/'empty-vector-template.json').read_text())
    body['calculation']['inputs']['primary_stress'] = values
    return body


class R71CodexCasesTests(unittest.TestCase):
    def test_codex_vector_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            c, _ = client(tmp)
            for name, values in (('empty', []), ('short', [1, 2, 3, 4]), ('long', [1, 2, 3, 4, 5, 6])):
                with self.subTest(case=name):
                    r = c.post('/api/templates', json={**vector_template(values), 'name': name})
                    self.assertEqual(r.status_code, 422, r.text)                       # 0.99.46: 201 and consistent
                    self.assertIn(f'inputs.primary_stress has {len(values)} members but must have exactly 5', r.json()['detail'])
            r = c.post('/api/templates', json={**vector_template([None]*5), 'name': 'blank-five'})
            self.assertEqual(r.status_code, 201, r.text)                               # five blank numbers: an editable incomplete row
            t = c.get('/api/templates/' + r.json()['id']).json()
            self.assertTrue(t['route_check']['consistent'])
            self.assertEqual(t['route_check']['calculation']['inputs']['primary_stress'], [None]*5)
            self.assertEqual([x['name'] for x in c.get('/api/templates').json()], ['blank-five'])


def bounded_lists():
    """(label, annotation, field metadata) of every list reachable from CalculationRequest whose length the model bounds, including a list
    nested in a list (an [x, σ] point)."""
    found, seen = [], set()

    def annotation(a, meta, label):
        kind, args, _ = partial._parts(a)
        if kind == 'model':
            model(args, label)
        elif kind == 'union':
            for x in args:
                annotation(x, (), label)
        elif kind in ('list', 'dict') and args:
            if kind == 'list' and partial._bounds(a, meta) != (0, None):
                found.append((label, a, meta))
            annotation(args[0] if kind == 'list' else args[1], (), label + '[]')

    def model(m, label):
        if m in seen:
            return
        seen.add(m)
        for k, info in m.model_fields.items():
            annotation(info.annotation, info.metadata, f'{label}.{k}')
    model(CalculationRequest, 'calculation')
    return found


class R71EveryBoundedListTests(unittest.TestCase):
    """Every length bound the model states is enforced: one member short and one over are refused, the bounds themselves are not."""

    def test_every_bound_is_enforced(self):
        rows = bounded_lists()
        self.assertGreaterEqual(len(rows), 20)
        labels = {r[0] for r in rows}
        for label in ('calculation.inputs.primary_stress', 'calculation.coefficients.a0', 'calculation.coefficients.a1',
                      'calculation.load_cases.cases', 'calculation.arbitrary.stress_points[]', 'calculation.nozzle.stress'):
            self.assertTrue(any(x.startswith(label) for x in labels), label)
        for label, a, meta in rows:
            least, most = partial._bounds(a, meta)
            with self.subTest(field=label):
                for n in {least, most} - {None}:
                    self.assertNotIn('members but must', partial._error([None]*n, a, ['f'], meta))
                if least:
                    self.assertIn(f'has {least - 1} members but must', partial._error([None]*(least - 1), a, ['f'], meta))
                if most is not None:
                    self.assertIn(f'has {most + 1} members but must', partial._error([None]*(most + 1), a, ['f'], meta))

    def test_a_fixed_tuple_takes_one_member_per_position(self):
        a = tuple[float, float]
        self.assertEqual(partial._bounds(a), (2, 2))
        self.assertIn('has 3 members but must have exactly 2', partial._error([1, 2, 3], a, ['p']))
        self.assertEqual(partial._error([1, None], a, ['p']), '')


def list_paths(node, path=()):
    """Every list in a calculation, at any depth (every member of a list of lists or blocks is followed)."""
    if isinstance(node, list):
        yield path
    items = node.items() if isinstance(node, dict) else enumerate(node) if isinstance(node, list) else ()
    for k, v in items:
        yield from list_paths(v, path + (k,))


class R71LengthSweepTests(unittest.TestCase):
    """Each list of one sample per route emptied, one member short and one member over: refused, or the stored template has no length
    error the model would report."""

    def test_length_sweep(self):
        from backend import templates
        count = refused = 0
        for s in one_per_route():
            for path in list_paths(s['request']):
                original = s['request']
                for k in path:
                    original = original[k]
                for how, value in (('empty', []), ('short', original[:-1]), ('long', original + original[-1:] if original else [None])):
                    broken = copy.deepcopy(s['request'])
                    node = broken
                    for k in path[:-1]:
                        node = node[k]
                    node[path[-1]] = copy.deepcopy(value)
                    count += 1
                    with self.subTest(sample=s['id'], path=path, how=how):
                        try:
                            t = templates.build({'name': 'T', 'calculation': broken, 'declaration': s['declaration'], 'keep_steps': ALL})
                        except ValueError as exc:
                            refused += 'members but must' in str(exc)
                            continue
                        try:
                            CalculationRequest.model_validate(t['calculation'])
                        except ValidationError as exc:
                            self.assertEqual([e for e in exc.errors() if e['type'] in LENGTH], [])   # 0.99.46: too_short / too_long
        self.assertGreater(count, 150)
        self.assertGreater(refused, 50)


class R71LegacyTests(unittest.TestCase):
    def test_a_stored_template_with_an_empty_vector_is_listed_as_unusable(self):
        from backend import templates
        body = vector_template([])
        with tempfile.TemporaryDirectory() as tmp:
            c, app = client(tmp)
            store_of(app).add_library_item(templates.KIND, {'name': 'empty', 'declaration': body['declaration'], 'route': '',
                                                            'calculation': body['calculation']}, created_by='test')   # as 0.99.46 stored it
            [t] = c.get('/api/templates').json()
            self.assertFalse(t['route_check']['consistent'])                                  # 0.99.46: true
            self.assertIn('inputs.primary_stress has 0 members but must have exactly 5', t['route_check']['reason'])
            self.assertIsNone(t['route_check']['calculation'])
            self.assertEqual(t['calculation'], body['calculation'])                           # stored revision unchanged


if __name__ == '__main__':
    unittest.main()
