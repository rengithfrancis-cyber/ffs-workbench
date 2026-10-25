"""0.99.46 (EDR-H87): repair of Codex's closure review of 0.99.45 (docs/CODEX_REVIEW_09945.md), R-70: null or omitted required structures
were saved as consistent templates that failed at Start. The sweeps judge an accepted template by the model itself (CalculationRequest), not
by the structure checker that accepted it."""
import copy
import json
import os
import tempfile
import unittest
from pathlib import Path

from pydantic import ValidationError

from backend.ffs.journey import samples
from backend.ffs.models import CalculationRequest

EVIDENCE = Path(__file__).resolve().parents[1]/'docs/evidence/codex-review-09945-20261025'
ALL = ['geometry', 'loads', 'material', 'residual']


def client(tmp):
    from fastapi.testclient import TestClient
    from backend.app import create_app
    app = create_app(os.path.join(tmp, 'w.sqlite'))
    return TestClient(app, raise_server_exceptions=False), app


def store_of(app):
    for route in app.routes:
        fn = getattr(route, 'endpoint', None)
        cells = dict(zip(fn.__code__.co_freevars, fn.__closure__ or ())) if fn else {}
        if 'store' in cells:
            return cells['store'].cell_contents
    raise AssertionError('no store')


def paths(node, path=()):
    """Every member path to depth 4, list members included (the first two of each list)."""
    if isinstance(node, dict):
        items = node.items()
    elif isinstance(node, list):
        items = list(enumerate(node))[:2]
    else:
        return
    for k, v in items:
        yield path + (k,)
        if isinstance(v, (dict, list)) and len(path) < 3:
            yield from paths(v, path + (k,))


def number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def numeric_lists(v):
    return isinstance(v, list) and all(number(x) or numeric_lists(x) for x in v)


# 0.99.47 (Codex's review of 0.99.46, oracle note): the model rules an accepted template may still break, each named, each stated at Run
# and corrected in the step its field is on. A completeness rule ('Enter the ...', 'Select the ...') or a residual-stress compatibility rule
# of 9D, whose fields are in Material & stress. Any other model rule is a failure, so a new validator is not exempted silently.
EDITABLE = ('Value error, Enter the ', 'Value error, Select the ',
            'Value error, The heat input and mean radius apply to the girth-weld distribution perpendicular to the weld',
            'Value error, The 9D.5.1 girth-weld distribution perpendicular to the weld needs ',
            'Value error, The 9D.10 profiles need the stress direction')


def incomplete(error, path, original):
    """A model error that marks an incomplete template rather than a malformed one: a blank member omitted (its value was blank), an
    empty text (as a cleared template has), or one of the named rules above (EDITABLE)."""
    if error['type'] == 'missing' and tuple(error['loc']) == tuple(path) and original is None:
        return True
    if error['type'] == 'string_too_short' and error.get('input') == '':
        return True
    return error['type'] == 'value_error' and error['msg'].startswith(EDITABLE)


def one_per_route():
    seen = {}
    for s in samples():
        seen.setdefault(s['route'], s)
    return list(seen.values())


class R70CodexCasesTests(unittest.TestCase):
    def test_codex_matrix(self):
        rows = json.loads((EVIDENCE/'partial-probe.json').read_text())
        expected = {'null_load_case': 'load_cases.cases.0 is empty', 'missing_cases': 'load_cases.cases is missing',
                    'null_cases': 'load_cases.cases is empty', 'null_declarations': 'applicability.declarations is empty',
                    'null_profile': 'stress_profiles.residual is empty', 'empty_inputs': 'inputs.unit_system is missing'}
        with tempfile.TemporaryDirectory() as tmp:
            c, _ = client(tmp)
            for row in rows:
                with self.subTest(case=row['name']):
                    r = c.post('/api/templates', json=row['request'])
                    if row['name'] in expected:
                        self.assertEqual(r.status_code, 422, r.text)                    # 0.99.45: 201 and consistent
                        self.assertIn(expected[row['name']], r.json()['detail'])
                    else:                                                               # blank depth, empty route block: positive controls
                        self.assertEqual(r.status_code, 201, r.text)
                        self.assertTrue(c.get('/api/templates/' + r.json()['id']).json()['route_check']['consistent'])
            self.assertEqual(sorted(t['name'] for t in c.get('/api/templates').json()), ['blank_depth', 'empty_route'])
            body = json.loads((EVIDENCE/'null-load-case-template.json').read_text())
            self.assertEqual(c.post('/api/templates', json=body).status_code, 422)


class R70SweepTests(unittest.TestCase):
    """Null and omission at every member path of one sample per route: refused, or the stored template is a valid calculation."""

    def sweep(self, mutate):
        from backend import templates
        count = accepted = 0
        for s in one_per_route():
            base = templates.build({'name': 'T', 'calculation': copy.deepcopy(s['request']), 'declaration': s['declaration'], 'keep_steps': ALL})
            CalculationRequest.model_validate(base['calculation'])               # the unchanged sample is valid
            for path in paths(s['request']):
                broken = copy.deepcopy(s['request'])
                node = broken
                for k in path[:-1]:
                    node = node[k]
                original = node[path[-1]]
                if not mutate(node, path[-1]) or path == ('example_id',):
                    continue
                count += 1
                try:
                    t = templates.build({'name': 'T', 'calculation': broken, 'declaration': s['declaration'], 'keep_steps': ALL})
                except ValueError:
                    continue
                accepted += 1
                if number(original) or numeric_lists(original):
                    continue                                                     # a blank number is an incomplete template
                with self.subTest(sample=s['id'], path=path):
                    try:
                        CalculationRequest.model_validate(t['calculation'])
                    except ValidationError as exc:
                        structural = [e for e in exc.errors() if not incomplete(e, path, original)]
                        if structural:
                            self.fail(f'accepted but not a valid calculation: {structural[:2]}')
        return count, accepted

    def test_null_anywhere(self):
        def null(node, k):
            if node[k] is None:
                return False
            node[k] = None
            return True
        count, accepted = self.sweep(null)
        self.assertGreater(count, 1000)
        self.assertGreater(accepted, 100)                                        # optional blocks and blank numbers stay accepted

    def test_omission_anywhere(self):
        def omit(node, k):
            if isinstance(node, list):
                return False                                                     # list members are nulled above, not removed
            del node[k]
            return True
        count, accepted = self.sweep(omit)
        self.assertGreater(count, 1000)
        self.assertGreater(accepted, 100)

    def test_a_null_member_of_a_list_of_blocks_is_refused(self):
        from backend import templates
        s = next(x for x in samples() if x['id'] == 'sample-21')
        for calc in ({**copy.deepcopy(s['request']), 'load_cases': {'basis': 'b', 'cases': [{'label': 'one'}, None]}},
                     {**copy.deepcopy(s['request']), 'applicability': {'declarations': {}, 'reviews': {'component': None}}}):
            with self.subTest(calc=list(calc)[-1]), self.assertRaisesRegex(ValueError, 'is empty'):
                templates.build({'name': 'T', 'calculation': calc, 'declaration': s['declaration']})


class R70DefaultsTests(unittest.TestCase):
    """A missing collection or block with a model default is filled as the model fills it; a required text becomes an empty text."""

    def test_defaulted_members_are_filled_and_round_trip(self):
        from backend import templates
        s = next(x for x in samples() if x['id'] == 'sample-21')
        calc = copy.deepcopy(s['request'])
        calc['applicability'] = {}
        calc['stress_profiles'] = {}
        t = templates.build({'name': 'T', 'calculation': calc, 'declaration': s['declaration'], 'keep_steps': ALL})['calculation']
        model = CalculationRequest.model_validate(calc)
        self.assertEqual(t['applicability'], model.applicability.model_dump(mode='json'))
        self.assertEqual(t['stress_profiles'], model.stress_profiles.model_dump(mode='json'))
        CalculationRequest.model_validate(t)

    def test_an_empty_route_block_gets_an_empty_required_text(self):
        from backend.ffs.partial import structure_error, with_defaults
        calc = json.loads((Path(__file__).resolve().parents[1]/'docs/evidence/codex-review-09941-09944-20261025/correct-empty-circ-template.json')
                          .read_text())['calculation']
        calc = {**calc, 'circumferential': None, 'plate': {}}
        self.assertEqual(structure_error(calc), '')
        self.assertEqual(with_defaults(calc)['plate']['stress_source'], '')

    def test_every_optional_block_may_be_null(self):
        from backend import templates
        optional = [k for k, f in CalculationRequest.model_fields.items() if not f.is_required() and f.get_default() is None]
        for s in samples():
            calc = {**copy.deepcopy(s['request']), **{k: None for k in optional if s['request'].get(k) is None}}
            with self.subTest(sample=s['id']):
                templates.build({'name': 'T', 'calculation': calc, 'declaration': s['declaration']})


class R70LegacyTests(unittest.TestCase):
    def test_a_stored_unusable_template_is_listed_as_unusable(self):
        from backend import templates
        rows = {r['name']: r['request'] for r in json.loads((EVIDENCE/'partial-probe.json').read_text())}
        with tempfile.TemporaryDirectory() as tmp:
            c, app = client(tmp)
            store = store_of(app)
            for name in ('null_load_case', 'missing_cases', 'null_cases', 'null_declarations'):
                req = rows[name]
                store.add_library_item(templates.KIND, {'name': name, 'declaration': req['declaration'], 'route': '',
                                                        'calculation': req['calculation']}, created_by='test')     # as 0.99.45 stored it
            listed = c.get('/api/templates')
            self.assertEqual(listed.status_code, 200)
            for t in listed.json():
                with self.subTest(name=t['name']):
                    self.assertFalse(t['route_check']['consistent'])                                   # 0.99.45: true
                    self.assertIn('not well formed', t['route_check']['reason'])
                    self.assertIsNone(t['route_check']['calculation'])
                    self.assertEqual(t['calculation'], rows[t['name']]['calculation'])                 # stored revision unchanged


if __name__ == '__main__':
    unittest.main()
