"""Part 9 eligibility: 9.2.2(a)-(d) declarations and the literal 9.4.3.1 -> 9.2.2(e)(1) limits.

Source: supplied API 579-1/ASME FFS-1:2021, PDF 457 (9.2.2) and PDF 469 (9.4.3.1).
Benchmark: PTB-14:2023 Example 9.5, PDF 370 (1.8√(Dt) = 19.718 in for D = 120 in, t = 1 in).
"""
import copy
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.applicability import REVIEW_RULES, evaluate_applicability, scope_fingerprint
from backend.ffs.models import CalculationRequest
from backend.storage import Store
from test_manual_fad import payload, run, to_si
from test_pressure_solution import full_pressure

ROOT = Path(__file__).resolve().parents[1]
PART9 = {'design_basis': ('part_2_2_2_3', 'other'), 'creep_range': ('below_creep_range', 'in_creep_range'),
         'dynamic_loading': ('not_significant', 'significant'), 'crack_growth': ('no_growth_expected', 'growth_expected')}


def check(result, key):
    return next(r for r in result['checks'] if r['id'] == key)


def with_declarations(data, **values):
    data = copy.deepcopy(data)
    data.setdefault('applicability', {'declarations': {}, 'reviews': {}})
    data['applicability'].setdefault('declarations', {}).update(values)
    return data


def screen(data):
    return evaluate_applicability(CalculationRequest.model_validate(data))


class LiteralCrossReferenceTests(unittest.TestCase):
    def test_example_9_5_matches_ptb14_level_1_check(self):
        result = screen(with_declarations(payload(), discontinuity_distance=30))
        row = check(result, 'level2_discontinuity_distance')
        self.assertEqual(row['status'], 'satisfied')
        self.assertIn('19.718 in', row['reason'])
        self.assertAlmostEqual(1.8*math.sqrt(120*1), 19.718, places=3)
        for key in ('radius_thickness', 'wall_thickness', 'crack_length'):
            self.assertEqual(check(result, 'level2_'+key)['status'], 'satisfied')
        self.assertEqual(result['level_2_eligibility']['literal_9_4_3_1_cross_reference'], 'met')
        self.assertEqual(result['level_2_eligibility']['interpretation'], 'owner_policy_literal')
        self.assertEqual(result['level_2_eligibility']['state'], 'eligible')
        self.assertEqual(check(result, 'level2_eligibility')['status'], 'satisfied')

    def test_us_boundaries_are_inclusive_or_strict_as_printed(self):
        cases = [  # (inputs, row, expected status)
            ({'inside_radius': 5, 'thickness': 1, 'depth': .2, 'half_length': 1.6}, 'radius_thickness', 'satisfied'),
            ({'inside_radius': 4.999, 'thickness': 1, 'depth': .2, 'half_length': 1.6}, 'radius_thickness', 'not_satisfied'),
            ({'thickness': 1.5, 'depth': .2}, 'wall_thickness', 'not_satisfied'),
            ({'thickness': 1.4999, 'depth': .2}, 'wall_thickness', 'satisfied'),
            ({'half_length': 4.0}, 'crack_length', 'satisfied'),
            ({'half_length': 4.0001}, 'crack_length', 'not_satisfied'),
        ]
        for inputs, key, expected in cases:
            with self.subTest(inputs=inputs, key=key):
                data = payload(); data['inputs'].update(inputs)
                self.assertEqual(check(screen(data), 'level2_'+key)['status'], expected)
        required = 1.8*math.sqrt(2*60*1)
        self.assertEqual(check(screen(with_declarations(payload(), discontinuity_distance=required)), 'level2_discontinuity_distance')['status'], 'satisfied')
        self.assertEqual(check(screen(with_declarations(payload(), discontinuity_distance=required*(1-1e-9))), 'level2_discontinuity_distance')['status'], 'not_satisfied')

    def test_si_uses_the_printed_metric_limits(self):
        base = to_si(payload())
        for thickness, expected in [(38.0, 'not_satisfied'), (37.99, 'satisfied')]:
            data = copy.deepcopy(base); data['inputs'].update(thickness=thickness)
            self.assertEqual(check(screen(data), 'level2_wall_thickness')['status'], expected)
        for half, expected in [(100.0, 'satisfied'), (100.01, 'not_satisfied')]:
            data = copy.deepcopy(base); data['inputs'].update(half_length=half)
            self.assertEqual(check(screen(data), 'level2_crack_length')['status'], expected)
        # 38.02 mm = 1.4969 in: the printed metric and US values differ slightly; each system uses its own.
        us = payload(); us['inputs'].update(thickness=38.02/25.4, depth=.2)
        si = copy.deepcopy(base); si['inputs'].update(thickness=38.02)
        self.assertEqual(check(screen(us), 'level2_wall_thickness')['status'], 'satisfied')
        self.assertEqual(check(screen(si), 'level2_wall_thickness')['status'], 'not_satisfied')
        row = check(screen(with_declarations(base, discontinuity_distance=30*25.4)), 'level2_discontinuity_distance')
        self.assertEqual(row['status'], 'satisfied'); self.assertIn('mm', row['reason'])

    def test_missing_lmsd_requires_review_and_summary_stays_incomplete(self):
        result = screen(payload())
        self.assertEqual(check(result, 'level2_discontinuity_distance')['status'], 'requires_review')
        self.assertEqual(result['level_2_eligibility']['literal_9_4_3_1_cross_reference'], 'incomplete')

    def test_literal_failure_is_visible_but_does_not_block_or_change_numbers(self):
        data = with_declarations(payload('demethanizer-cd1-1'), discontinuity_distance=0)
        result = run(data)
        screening = result['applicability']
        self.assertEqual(check(screening, 'level2_wall_thickness')['status'], 'not_satisfied')
        self.assertEqual(check(screening, 'level2_discontinuity_distance')['status'], 'not_satisfied')
        self.assertEqual(check(screening, 'level2_wall_thickness')['kind'], 'level_2_eligibility')
        self.assertEqual(screening['status'], 'not_satisfied')
        self.assertTrue(screening['calculation_allowed'])
        self.assertEqual(screening['blocking_checks'], [])
        self.assertEqual(screening['level_2_eligibility']['literal_9_4_3_1_cross_reference'], 'not_met')
        # 0.99.34 (EDR-H73): the literal policy makes the component ineligible for Level 2 and names Level 3; numbers are unchanged
        self.assertEqual(screening['level_2_eligibility']['state'], 'not_eligible')
        self.assertEqual(screening['level_2_eligibility']['required_level'], 3)
        self.assertEqual(check(screening, 'level2_eligibility')['status'], 'not_satisfied')
        self.assertEqual(result['level_outcome']['required_level'], 3)
        self.assertEqual(result['level_outcome']['actions'], ['Perform a Level 3 Assessment'])
        self.assertTrue(result['level_outcome']['text'].startswith('Level 2 does not apply'))
        plain = run(payload('demethanizer-cd1-1'))
        self.assertEqual(result['points'], plain['points']); self.assertEqual(result['fad'], plain['fad'])
        self.assertFalse(screening['assessment_complete']); self.assertEqual(screening['disposition'], 'not_evaluated')

    def test_reviews_cannot_close_literal_limits(self):
        data = with_declarations(payload('demethanizer-ab1-1'), discontinuity_distance=4.6019)
        scope = scope_fingerprint(CalculationRequest.model_validate(data))
        data['applicability']['reviews'] = {r['id']: {'status': 'satisfied', 'reviewer': 'Reviewer', 'evidence': 'Evidence',
                                                      'bound_scope': scope} for r in REVIEW_RULES}
        result = screen(data)
        for key in ('radius_thickness', 'wall_thickness', 'discontinuity_distance'):
            self.assertEqual(check(result, 'level2_'+key)['status'], 'not_satisfied')
        self.assertEqual(check(result, 'discontinuities')['status'], 'satisfied')

    def test_negative_lmsd_is_rejected(self):
        with self.assertRaises(Exception):
            CalculationRequest.model_validate(with_declarations(payload(), discontinuity_distance=-1))


class Part9ConditionTests(unittest.TestCase):
    def test_unknown_met_and_failed_declarations(self):
        result = screen(payload())
        for field in PART9:
            self.assertEqual(check(result, 'part9_'+field)['status'], 'requires_review')
        self.assertEqual(result['level_2_eligibility']['part_9_2_2_a_to_d'], 'incomplete')
        met = screen(with_declarations(payload(), **{k: v[0] for k, v in PART9.items()}))
        for field in PART9:
            self.assertEqual(check(met, 'part9_'+field)['status'], 'satisfied')
        self.assertEqual(met['level_2_eligibility']['part_9_2_2_a_to_d'], 'met')
        for field, (_, failed) in PART9.items():
            with self.subTest(field=field):
                result = screen(with_declarations(payload(), **{field: failed}))
                self.assertEqual(check(result, 'part9_'+field)['status'], 'not_satisfied')
                self.assertIn('part9_'+field, result['blocking_checks'])
                self.assertFalse(result['calculation_allowed'])
                self.assertEqual(result['level_2_eligibility']['part_9_2_2_a_to_d'], 'not_met')
                with self.assertRaisesRegex(ValueError, 'Applicability check not satisfied'):
                    run(with_declarations(payload(), **{field: failed}))

    def test_growth_and_creep_reasons_name_the_unimplemented_route(self):
        growth = check(screen(with_declarations(payload(), crack_growth='growth_expected')), 'part9_crack_growth')
        self.assertIn('Level 3', growth['reason']); self.assertIn('9.5', growth['reason'])
        creep = check(screen(with_declarations(payload(), creep_range='in_creep_range')), 'part9_creep_range')
        self.assertIn('4.2.3', creep['reason'])

    def test_new_declarations_and_lmsd_change_the_review_scope(self):
        base = CalculationRequest.model_validate(payload())
        for change in [{'creep_range': 'below_creep_range'}, {'discontinuity_distance': 30}]:
            self.assertNotEqual(scope_fingerprint(base), scope_fingerprint(CalculationRequest.model_validate(with_declarations(payload(), **change))))


class EligibilityWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.db = Path(self.directory.name)/'test.sqlite'
        self.client = TestClient(create_app(self.db)); self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None); self.directory.cleanup()

    def test_catalog_offers_source_context_without_applying_it(self):
        catalog = self.client.get('/api/catalog').json()
        example = next(e for e in catalog['examples'] if e['id'] == 'sample-9-5')
        self.assertEqual(example['eligibility_context']['discontinuity_distance'], 30.0)
        self.assertIn('PTB-14', example['eligibility_context']['source'])
        cd = next(e for e in catalog['examples'] if e['id'] == 'demethanizer-ab2-1')
        self.assertEqual(cd['eligibility_context']['discontinuity_distance'], 4.65)
        self.assertEqual(cd['eligibility_context']['declarations'], {})
        self.assertEqual([d['id'] for d in catalog['applicability_register']['numeric_declarations']], ['discontinuity_distance'])
        self.assertIsNone(example['inputs'].get('discontinuity_distance'))

    def test_declared_failure_blocks_calculation_save_and_study_case(self):
        failed = with_declarations(payload(), crack_growth='growth_expected')
        self.assertEqual(self.client.post('/api/calculate', json=failed).status_code, 422)
        self.assertEqual(self.client.post('/api/assessments', json=dict(failed, name='Growth')).status_code, 422)
        study = {'name': 'Eligibility', 'cases': [{'id': 'ok', 'label': 'OK', 'calculation': payload()},
                                                  {'id': 'growth', 'label': 'Growth', 'calculation': failed}]}
        preview = self.client.post('/api/studies/preview', json=study).json()
        self.assertEqual([c['status'] for c in preview['cases']], ['calculated', 'blocked'])
        self.assertIn('crack growth', preview['cases'][1]['error']['message'].lower())

    def test_reports_show_summary_and_old_archives_infer_nothing(self):
        data = with_declarations(payload('demethanizer-cd1-1'), discontinuity_distance=0)
        saved = self.client.post('/api/assessments', json=dict(data, name='Eligibility')).json()
        report = self.client.get('/api/assessments/'+saved['id']+'/report').text
        for text in ('Literal 9.4.3.1 → 9.2.2(e)(1) limits', 'not met', 'Level 2 cross-reference interpretation',
                     'Wall thickness at the flaw · 9.2.2(e)(1)(iii)', 'Lmsd = 0 in'):
            self.assertIn(text, report)
        original = json.loads((ROOT/'docs/fixtures/engine-090-register-050-saved-study-response.json').read_text())
        store = Store(self.db)
        record, _ = store.save_study(original['preview'], record_version='1.0.0', project_id=None, source_study_id=None,
                                     idempotency_key=str(uuid4()), command_hash='legacy-090-050')
        with patch('backend.ffs.engine._calculate', side_effect=AssertionError('No recalculation')):
            reopened = self.client.get('/api/studies/'+record['id']).json()
            html = self.client.get('/api/studies/'+record['id']+'/report').text
        self.assertEqual(reopened['preview'], original['preview'])
        self.assertNotIn('Literal 9.4.3.1', html)
        self.assertNotIn('level2_', json.dumps(reopened))
        self.assertIn('0.5.0', html)


if __name__ == '__main__':
    unittest.main()


class LiteralLevel2PolicyTests(unittest.TestCase):
    """0.99.34 (EDR-H73): 9.4.3.1 applies 9.2.2(e)(1) literally; one verdict drives the applicability row, the summary and the level outcome."""

    def verdict(self, data):
        result = run(data)
        return result['applicability']['level_2_eligibility']['state'], result['level_outcome']

    def test_each_limit_on_both_sides_decides_the_verdict(self):
        required = 1.8*math.sqrt(2*60*1)
        cases = [({'inside_radius': 5, 'thickness': 1, 'depth': .2, 'half_length': 1.6}, 'eligible'),
                 ({'inside_radius': 4.999, 'thickness': 1, 'depth': .2, 'half_length': 1.6}, 'not_eligible'),
                 ({'thickness': 1.4999, 'depth': .2}, 'eligible'), ({'thickness': 1.5, 'depth': .2}, 'not_eligible'),
                 ({'half_length': 4.0}, 'eligible'), ({'half_length': 4.0001}, 'not_eligible')]
        for inputs, expected in cases:
            with self.subTest(inputs=inputs):
                data = with_declarations(full_pressure(), discontinuity_distance=1000); data['inputs'].update(inputs)
                state, outcome = self.verdict(data)
                self.assertEqual(state, expected)
                self.assertEqual(outcome.get('required_level'), 3 if expected == 'not_eligible' else None)
        self.assertEqual(self.verdict(with_declarations(full_pressure(), discontinuity_distance=required))[0], 'eligible')
        self.assertEqual(self.verdict(with_declarations(full_pressure(), discontinuity_distance=required*(1-1e-9)))[0], 'not_eligible')

    def test_si_and_us_agree_away_from_the_printed_rounding(self):
        for thickness_in, expected in ((1.0, 'eligible'), (2.0, 'not_eligible')):
            us = with_declarations(full_pressure(), discontinuity_distance=1000); us['inputs'].update(thickness=thickness_in, depth=.2)
            si = to_si(us)
            self.assertEqual(self.verdict(us)[0], expected); self.assertEqual(self.verdict(si)[0], expected)

    def test_unrecorded_lmsd_is_indeterminate_not_eligible(self):
        state, outcome = self.verdict(full_pressure())
        self.assertEqual(state, 'indeterminate')
        self.assertIsNone(outcome.get('required_level'))
        self.assertIn('Level 2 eligibility is not established', outcome['text'])

    def test_level_3_record_or_level_1_declaration_takes_the_level_2_verdict_out(self):
        data = with_declarations(payload(), discontinuity_distance=1000, assessment_level='level_1')
        self.assertEqual(screen(data)['level_2_eligibility']['state'], 'not_applicable')
        self.assertIsNone(next((r for r in screen(data)['checks'] if r['id'] == 'level2_eligibility'), None))

