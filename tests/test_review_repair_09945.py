"""0.99.45 (EDR-H86): repairs of Codex's closure review of 0.99.41–0.99.44 (docs/CODEX_REVIEW_09941_09944.md), R-67 and R-68. R-69 (the
validation-record freshness) is tests/test_validation_records.py on the final artifact set."""
import copy
import json
import os
import tempfile
import unittest
from pathlib import Path

from backend.ffs.journey import samples
from backend.ffs.models import CalculationRequest
from backend.ffs.partial import structure_error, with_defaults

EVIDENCE = Path(__file__).resolve().parents[1]/'docs/evidence/codex-review-09941-09944-20261025'


def read(name):
    return json.loads((EVIDENCE/name).read_text())


def client(tmp):
    from fastapi.testclient import TestClient
    from backend.app import create_app
    app = create_app(os.path.join(tmp, 'w.sqlite'))
    return TestClient(app, raise_server_exceptions=False), app


class R67DefaultedTemplateTests(unittest.TestCase):
    """A correctly declared template with an empty route block is stored and applied with the defaults its route was matched on."""

    def test_codex_template_is_stored_and_reconciled_with_its_defaults(self):
        body = read('correct-empty-circ-template.json')
        with tempfile.TemporaryDirectory() as tmp:
            c, _ = client(tmp)
            r = c.post('/api/templates', json=body)
            self.assertEqual(r.status_code, 201, r.text)
            t = r.json()
            self.assertEqual((t['calculation']['circumferential']['surface'], t['calculation']['circumferential']['shape'],
                              t['calculation']['circumferential']['loading']), ('inside', 'semi_elliptical', 'pressure'))   # 0.99.44: {}
            check = c.get('/api/templates/' + t['id']).json()['route_check']
            self.assertEqual((check['consistent'], check['route']), (True, 'cyl_circ_surface'))
            self.assertEqual(check['calculation']['circumferential']['surface'], 'inside')
            self.assertEqual(CalculationRequest.model_validate(check['calculation']).circumferential.surface, 'inside')

    def test_an_old_stored_template_with_an_empty_block_is_applied_with_its_defaults_and_not_rewritten(self):
        body = read('correct-empty-circ-template.json')
        with tempfile.TemporaryDirectory() as tmp:
            c, app = client(tmp)
            from backend import templates
            doc = {**templates.build(body), 'calculation': body['calculation'], 'template_version': '1.0.7'}   # as 0.99.44 stored it
            item = _store(app).add_library_item(templates.KIND, doc, created_by='test')
            listed = next(t for t in c.get('/api/templates').json() if t['id'] == item['id'])
            self.assertEqual(listed['calculation']['circumferential'], {})                                   # stored revision unchanged
            self.assertEqual(listed['route_check']['calculation']['circumferential']['surface'], 'inside')

    def test_defaults_add_no_number_and_no_block(self):
        for s in samples():
            for keep in ([], ['geometry', 'loads', 'material', 'residual']):
                from backend.templates import clear_unkept
                calc = clear_unkept(s['request'], keep)
                filled = with_defaults(calc)
                with self.subTest(sample=s['id'], keep=keep):
                    self.assertEqual({k for k, v in filled.items() if isinstance(v, dict)}, {k for k, v in calc.items() if isinstance(v, dict)})
                    self.assertEqual(_numbers(filled), _numbers(calc))
            self.assertEqual(CalculationRequest.model_validate(with_defaults(s['request'])).model_dump(),
                             CalculationRequest.model_validate(s['request']).model_dump(), s['id'])

    def test_every_empty_route_block_is_matched_on_the_defaults_it_is_applied_with(self):
        from backend.ffs.solution_guide import ROUTE_BLOCKS, entered_route_of
        base = read('correct-empty-circ-template.json')['calculation']
        for g in ROUTE_BLOCKS:
            calc = {**copy.deepcopy(base), 'circumferential': None, g: {}}
            with self.subTest(block=g):
                if g == 'arbitrary':        # 0.99.46 (R-70): its family is a required choice with no default; an empty block states none
                    with self.assertRaisesRegex(ValueError, 'arbitrary.family is missing'):
                        entered_route_of(calc)
                    continue
                self.assertEqual(entered_route_of(calc), entered_route_of(with_defaults(calc)))


class R68MalformedTemplateTests(unittest.TestCase):
    """A malformed template calculation is a 422 that stores nothing; a malformed stored template is listed as unusable."""

    def test_codex_matrix_is_refused_and_stores_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            c, _ = client(tmp)
            for case in read('independent-probe.json')['malformed_templates']:
                with self.subTest(case=case['name'], declared=case['declared']):
                    r = c.post('/api/templates', json=case['request'])
                    self.assertEqual(r.status_code, 422, r.text)                       # 0.99.44: 500 or 201
            self.assertEqual(c.get('/api/templates').json(), [])
            for calc in (m['calc'] for m in read('malformed-exceptions.json')):
                r = c.post('/api/templates', json={'name': 'Bad', 'declaration': None, 'calculation': calc})
                self.assertEqual(r.status_code, 422, r.text)

    def test_a_wrong_type_anywhere_is_a_422_or_a_well_formed_template(self):
        from backend import templates
        seen = set()
        for s in samples():
            route = s['route']
            if route in seen:
                continue
            seen.add(route)
            calc = s['request']
            for path in _paths(calc):
                for bad in (5, [], 'x', {'k': 1}):
                    broken = copy.deepcopy(calc)
                    node = broken
                    for k in path[:-1]:
                        node = node[k]
                    if type(node[path[-1]]) is type(bad):
                        continue
                    node[path[-1]] = bad
                    with self.subTest(sample=s['id'], path=path, bad=bad):
                        try:
                            t = templates.build({'name': 'T', 'calculation': broken, 'declaration': s['declaration']})
                        except ValueError:
                            continue
                        self.assertEqual(structure_error(t['calculation']), '')

    def test_blank_numbers_are_well_formed(self):
        from backend.templates import clear_unkept
        for s in samples():
            self.assertEqual(structure_error(clear_unkept(s['request'], [])), '', s['id'])
        calc = copy.deepcopy(read('correct-empty-circ-template.json')['calculation'])
        calc['inputs'].update(thickness='', depth=None)
        self.assertEqual(structure_error(calc), '')

    def test_a_malformed_stored_template_does_not_break_the_library(self):
        from backend import templates
        good = read('correct-empty-circ-template.json')
        with tempfile.TemporaryDirectory() as tmp:
            c, app = client(tmp)
            store = _store(app)
            for i, calc in enumerate(({'example_id': []}, {'example_id': 'new-pressure', 'inputs': 5}, {**good['calculation'], 'coefficients': 5},
                                      'x', None)):
                store.add_library_item(templates.KIND, {'name': f'Bad {i}', 'declaration': good['declaration'], 'route': '', 'calculation': calc},
                                       created_by='test')
            store.add_library_item(templates.KIND, {'name': 'No declaration', 'declaration': 'x', 'route': '', 'calculation': good['calculation']},
                                   created_by='test')
            r = c.get('/api/templates')
            self.assertEqual(r.status_code, 200, r.text)
            for t in r.json():
                with self.subTest(name=t['name']):
                    self.assertFalse(t['route_check']['consistent'])
                    self.assertTrue(t['route_check']['reason'])
                    self.assertIsNone(t['route_check']['calculation'])
                    self.assertEqual(c.get('/api/templates/' + t['id']).status_code, 200)

    def test_contradictions_and_multiple_blocks_are_still_refused(self):
        from backend import templates
        body = read('correct-empty-circ-template.json')
        with self.assertRaisesRegex(ValueError, 'does not describe the route'):
            templates.build({**body, 'declaration': {**body['declaration'], 'orientation': 'longitudinal'}})
        with self.assertRaisesRegex(ValueError, 'more than one route block'):
            templates.build({**body, 'calculation': {**body['calculation'], 'plate': {}}})



class R69ValidationRecordOrderTests(unittest.TestCase):
    """The validation record is generated with the manifest about to be frozen, and the freeze refuses a record that does not list it."""

    def test_pending_manifest_is_listed_and_the_freeze_refuses_a_stale_record(self):
        import subprocess
        import sys
        root = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(root/'scripts'))
        import build_validation_records as records
        self.assertIn('`docs/evidence/review-repair-99999.json`', records.build(['review-repair-99999.json']))
        self.assertNotIn('review-repair-99999.json', records.build())
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp)/'freeze.json'
            config.write_text(json.dumps({'output': 'docs/evidence/review-repair-99999.json', 'work': '.work/verification/never-written'}))
            out = subprocess.run([sys.executable, str(root/'scripts/freeze_manifest.py'), str(config)], capture_output=True, text=True, cwd=root)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn('does not list review-repair-99999.json', out.stderr)
        self.assertFalse((root/'docs/evidence/review-repair-99999.json').exists())
        self.assertFalse((root/'.work/verification/never-written').exists())

def _store(app):
    for route in app.routes:
        fn = getattr(route, 'endpoint', None)
        cells = dict(zip(fn.__code__.co_freevars, fn.__closure__ or ())) if fn else {}
        if 'store' in cells:
            return cells['store'].cell_contents
    raise AssertionError('no store')


def _numbers(node):
    if isinstance(node, dict):
        return {k: _numbers(v) for k, v in node.items() if _numbers(v) not in (None, {}, [])}
    if isinstance(node, list):
        return [_numbers(v) for v in node]
    return node if isinstance(node, (int, float)) and not isinstance(node, bool) else None


def _paths(node, path=()):
    if isinstance(node, dict):
        for k, v in node.items():
            yield path + (k,)
            if isinstance(v, (dict, list)) and len(path) < 3:
                yield from _paths(v, path + (k,))
    elif isinstance(node, list):
        for i, v in enumerate(node[:2]):
            yield path + (i,)
            if isinstance(v, (dict, list)) and len(path) < 3:
                yield from _paths(v, path + (i,))


if __name__ == '__main__':
    unittest.main()
