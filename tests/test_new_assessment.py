"""Assessments started from scratch (0.94.0, EDR-H31): an input the selected route does not use may be blank, the record keeps the
blank, and the calculation is identical whatever stand-in fills it; a blank the route uses is refused with the input named; the two
method families reproduce their template counterparts with Table 9B coefficients."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs import relevance
from backend.ffs.engine import calculate
from backend.ffs.examples import EXAMPLES, FAMILIES
from backend.ffs.models import CalculationRequest
from backend.ffs.relevance import input_relevance
from test_input_relevance import routes

VOLATILE = ('engine_version',)


def blanked(body):
    b = copy.deepcopy(body)
    for field in input_relevance(b)['unused']:
        b['inputs'][field] = None
    return b


def result_with(body, variant):
    with mock.patch.object(relevance, 'NEUTRAL_VARIANT', variant):
        return calculate(CalculationRequest.model_validate(body))


def diff(a, b, path=''):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            yield from diff(a.get(k), b.get(k), f'{path}.{k}')
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            yield from diff(x, y, f'{path}[{i}]')
    elif a != b:
        yield f'{path}: {str(a)[:80]} != {str(b)[:80]}'


class BlankInputTests(unittest.TestCase):
    def test_blank_unused_inputs_never_change_or_enter_a_result_on_any_route(self):
        checked = 0
        for name, body in routes():
            b = blanked(body)
            if b == body:
                continue
            with self.subTest(route=name, blanks=input_relevance(body)['unused']):
                first, second = result_with(b, 0), result_with(b, 1)
                self.assertEqual(list(diff(first, second)), [], f'{name}: a stand-in value reached the result')
                full = calculate(CalculationRequest.model_validate(body))
                self.assertEqual(first['lr'], full['lr'])
                self.assertEqual([p['kr'] for p in first['fad']['points']], [p['kr'] for p in full['fad']['points']])
                self.assertEqual(first['fad']['status'], full['fad']['status'])
                checked += 1
        self.assertGreater(checked, 25)

    def test_a_blank_the_route_uses_is_refused_by_name(self):
        body = dict(routes())['sample-9-5']
        for field, words in (('pressure', 'the pressure'), ('depth', 'the crack depth'), ('toughness', 'the fracture toughness')):
            b = copy.deepcopy(body); b['inputs'][field] = None
            with self.subTest(field=field), self.assertRaisesRegex(ValidationError, f'Enter {words}: the selected route uses it'):
                CalculationRequest.model_validate(b)
        b = copy.deepcopy(body); b['inputs'].update(pressure=None, depth=None)
        with self.assertRaisesRegex(ValidationError, 'Enter the crack depth and the pressure: the selected route uses them'):
            CalculationRequest.model_validate(b)

    def test_records_and_reports_keep_the_blanks(self):
        with tempfile.TemporaryDirectory() as tmp, TestClient(create_app(Path(tmp)/'w.sqlite')) as client:
            for name, body in routes():
                b = blanked(body)
                if b == body or 'published' in name:
                    continue
                with self.subTest(route=name):
                    saved = client.post('/api/assessments', json={**b, 'name': name[:100]})
                    self.assertEqual(saved.status_code, 201, saved.text)
                    record = saved.json()
                    for field in input_relevance(body)['unused']:
                        self.assertIsNone(record['request']['inputs'][field])
                    for report in ('report', 'engineering-report'):
                        html = client.get(f"/api/assessments/{record['id']}/{report}")
                        self.assertEqual(html.status_code, 200, f'{report}: {html.text[:300]}')
                        self.assertNotRegex(html.text, r'None ?(psi|in|mm|MPa|°F|°C|ksi)\b')


class FamilyTests(unittest.TestCase):
    def counterpart(self, family, template, **extra):
        inputs = dict(EXAMPLES[template]['inputs'])
        common = {'inputs': inputs, 'coefficients': {'mode': 'table_9b'}, 'fad': {'base_constraint': 'plane_strain', 'edge_constraint': 'plane_stress',
                  'lr_max': 1, 'interaction_mode': 'table_9_3'}, 'pressure_reference': 'include_bending', **extra}
        a = calculate(CalculationRequest.model_validate({'example_id': family, **common}))
        b = calculate(CalculationRequest.model_validate({'example_id': template, **common}))
        return a, b

    def test_families_reproduce_their_template_counterparts_with_table_coefficients(self):
        for family, template in (('new-pressure', 'sample-9-5'), ('new-stress', 'demethanizer-cd1-1')):
            for extra in ({}, {'crack_type': 'through_wall'}, {'crack_length': 'infinite'}):
                with self.subTest(family=family, extra=extra):
                    a, b = self.counterpart(family, template, **extra)
                    self.assertEqual((a['lr'], [p['kr'] for p in a['fad']['points']], a['fad']['status']),
                                     (b['lr'], [p['kr'] for p in b['fad']['points']], b['fad']['status']))

    def test_families_have_no_source_coefficients_or_template_values(self):
        for family in FAMILIES:
            body = {'example_id': family, 'inputs': dict(EXAMPLES['sample-9-5']['inputs']), 'coefficients': {'mode': 'example'}}
            with self.subTest(family=family), self.assertRaisesRegex(ValueError, 'no source coefficients'):
                calculate(CalculationRequest.model_validate(body))
            self.assertIsNone(FAMILIES[family]['inputs']); self.assertIsNone(FAMILIES[family]['a0'])
        self.assertTrue(set(FAMILIES).isdisjoint(EXAMPLES))

    def test_catalog_lists_families_apart_from_templates(self):
        with tempfile.TemporaryDirectory() as tmp, TestClient(create_app(Path(tmp)/'w.sqlite')) as client:
            catalog = client.get('/api/catalog').json()
        self.assertEqual({f['id'] for f in catalog['families']}, {'new-pressure', 'new-stress', 'new-pressure-outside', 'new-stress-outside'})   # 0.99.5: outside families
        self.assertFalse({e['id'] for e in catalog['examples']} & set(FAMILIES))


if __name__ == '__main__':
    unittest.main()
