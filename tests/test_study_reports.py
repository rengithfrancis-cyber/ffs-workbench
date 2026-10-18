"""Saved-study reporting must preserve archived evidence and never run the engine."""
import copy
import json
import tempfile
import unittest
from contextlib import ExitStack
from html import escape
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.reports import number
from backend.storage import Store
from backend.study_reports import render_study_report
from test_manual_fad import bind_xi, payload, to_si
from test_saved_studies import FIXTURES, command, snapshot
from test_studies import study


def section(html, case_id):
    return html.split(f'data-case-id="{case_id}"', 1)[1].split('</section>', 1)[0]


class StudyReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/'reports.sqlite'
        self.client = TestClient(create_app(self.path))

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def save(self, data=None, **context):
        body, _ = command(data, **context)
        response = self.client.post('/api/studies', json=body)
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def report(self, record):
        return self.client.get('/api/studies/'+record['id']+'/report')

    def test_study_and_assessment_reports_use_the_same_restrictive_headers(self):
        study_response = self.report(self.save())
        assessment = self.client.post('/api/assessments', json={**payload(), 'name': 'Header check'})
        self.assertEqual(assessment.status_code, 201, assessment.text)
        assessment_response = self.client.get('/api/assessments/'+assessment.json()['id']+'/report')
        for response in (study_response, assessment_response):
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')
            self.assertEqual(response.headers['Content-Security-Policy'],
                             "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'")

    def test_blocked_pressure_and_empty_settings_are_explicit_without_catalogue_defaults(self):
        for key in ('sample-9-5', 'demethanizer-cd1-2'):
            data = payload(key)
            data['inputs']['depth'] *= 1.1
            record = self.save(study(data, data))
            before = copy.deepcopy(record)
            with patch('backend.ffs.examples.list_examples', side_effect=AssertionError('Do not reinterpret archives')):
                html = render_study_report(record)
            self.assertIn('Recorded assessment pressure (crack-face pressure not inferred)', html)
            self.assertIn('None recorded', html)
            self.assertNotIn('<td>{}</td>', html)
            self.assertEqual(record, before)

    def test_mixed_case_report_survives_restart_without_calculation_or_writes(self):
        record = self.save()
        before = snapshot(self.path)
        with ExitStack() as stack:
            for name in ('backend.app.calculate', 'backend.app.preview_study',
                         'backend.studies.calculate', 'backend.saved_studies.preview_study'):
                stack.enter_context(patch(name, side_effect=AssertionError('Do not recalculate')))
            with TestClient(create_app(self.path)) as restarted:
                response = restarted.get('/api/studies/'+record['id']+'/report')
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/html', response.headers['content-type'])
        html = response.text
        for value in (record['id'], record['created_at'], record['preview']['study_hash'],
                      'Original preview note (before archiving)', 'No calculation was rerun',
                      'fitness-for-service acceptance NOT EVALUATED'):
            self.assertIn(value, html)
        for case in record['preview']['cases']:
            content = section(html, case['id'])
            self.assertIn('data-status="'+case['status']+'"', content)
            if case['result']:
                self.assertIn(case['result']['input_hash'], content)
                self.assertIn(number(case['result']['lr']), content)
            else:
                self.assertIn(escape(case['error']['message']), content)
                self.assertNotIn('<h2>Partial results</h2>', content)
        self.assertIn('Enter manual ξ', section(html, 'pressure-280'))
        self.assertIn('Not available', html)
        self.assertEqual(snapshot(self.path), before)
        self.assertEqual(self.client.get('/api/studies/'+record['id']).json(), record)

    def test_reordered_results_are_paired_by_id_and_mismatches_are_rejected(self):
        record = self.save()
        expected = render_study_report(record)
        reordered = copy.deepcopy(record)
        reordered['preview']['cases'].reverse()
        self.assertEqual(render_study_report(reordered), expected)
        for mutation in ('missing', 'duplicate', 'label', 'status'):
            invalid = copy.deepcopy(record)
            cases = invalid['preview']['cases']
            if mutation == 'missing':
                cases.pop()
            elif mutation == 'duplicate':
                cases[1]['id'] = cases[0]['id']
            elif mutation == 'label':
                cases[0]['label'] = 'Other case'
            else:
                cases[0]['status'] = 'blocked'
            with self.subTest(mutation=mutation), patch.object(Store, 'study', return_value=invalid):
                response = self.report(record)
                self.assertEqual(response.status_code, 409)
                self.assertIn('report unavailable', response.json()['detail'])

    def test_all_blocked_and_omitted_fad_do_not_invent_results(self):
        base = payload()
        blocked = copy.deepcopy(base)
        blocked['inputs']['depth'] = .21
        record = self.save(study(blocked, blocked))
        html = self.report(record).text
        self.assertIn('None available', html)
        self.assertNotIn('<h2>Partial results</h2>', html)
        self.assertIn('No Lr, stress intensity, FAD result', html)
        self.assertIn('Recorded method settings', html)
        base['fad'] = None
        record = self.save(study(base, base))
        html = self.report(record).text
        self.assertIn('FAD evaluation was not requested', html)
        self.assertIn('INCOMPLETE', html)

    def test_known_outside_envelope_stays_visible_with_missing_xi(self):
        data = payload()
        high = copy.deepcopy(data)
        high['inputs']['pressure'] = 800
        record = self.save(study(data, high))
        self.assertEqual(record['preview']['summary']['envelope_status'], 'outside_envelope')
        html = self.report(record).text
        self.assertIn('outside envelope', html)
        self.assertIn('INCOMPLETE', html)
        self.assertIn('Enter manual ξ', html)
        self.assertIn('No missing result is treated as zero', html)

    def test_manual_coefficients_and_xi_remain_bound_and_use_recorded_units(self):
        data = payload(manual=True)
        bind_xi(data)
        record = self.save(study(data, to_si(data)))
        html = self.report(record).text
        for case, requested in zip(record['preview']['cases'], record['preview']['request']['cases']):
            result = case['result']
            content = section(html, case['id'])
            self.assertIn(result['sif_unit'], content)
            self.assertIn(requested['calculation']['inputs']['unit_system'], content)
            self.assertIn('Recorded manual ξ inputs', content)
            self.assertIn('user_supplied_not_independently_verified', content)
            for point in result['fad']['points']:
                for key in ('xi', 'x', 'kr'):
                    self.assertIn(number(point[key]), content)
            for coefficient in requested['calculation']['coefficients']['a0']:
                self.assertIn(number(coefficient), content)
        self.assertIn('ksi√in', html)
        self.assertIn('MPa√m', html)

    def test_zero_results_are_distinct_from_missing_values(self):
        data = payload()
        data['inputs']['pressure'] = 0
        data['inputs']['residual_stress'] = 0
        record = self.save(study(data, data))
        html = self.report(record).text
        overview = html.split('class="study-overview"', 1)[1].split('</table>', 1)[0]
        self.assertIn('<td class="numeric">0</td>', overview)
        self.assertNotIn('Not available', overview)

    def test_outside_case_restrictions_and_zero_face_pressure_are_preserved(self):
        for key in ('cd1-2', 'cd2-2', 'ab1-2', 'ab2-2'):
            with self.subTest(key=key):
                data = payload('demethanizer-'+key)
                blocked = copy.deepcopy(data)
                blocked['inputs']['depth'] *= 1.1
                record = self.save(study(data, blocked))
                html = self.report(record).text
                self.assertIn('9B.13', html)
                self.assertIn('physical coordinate origin unverified', html)
                self.assertIn('Outside-surface physical stress coordinates', html)
                self.assertIn('<td>pc</td><td class="numeric">0</td>', html)
                self.assertEqual(record['preview']['cases'][1]['status'], 'blocked')

    def test_legacy_archives_render_without_new_defaults_or_numerical_changes(self):
        for version in ('040', '050'):
            record = json.loads((FIXTURES/f'engine-{version}-saved-study-response.json').read_text())
            before = copy.deepcopy(record)
            with patch.object(Store, 'study', return_value=record), \
                    patch('backend.studies.calculate', side_effect=AssertionError('No new engine')):
                response = self.report(record)
            self.assertEqual(response.status_code, 200)
            html = response.text
            self.assertIn(record['preview']['study_hash'], html)
            self.assertIn(record['preview']['engine_version'], html)
            self.assertIn('Legacy inside-surface branch', html)
            self.assertNotIn('Primary crack-face pressure', html)
            self.assertEqual(record, before)

    def test_names_evidence_and_blocked_options_are_escaped_and_links_are_safe(self):
        record = self.save()
        injection = '<script>alert("report")</script>'
        record['id'] = 'x/"<script>?'
        record['project_name'] = injection
        record['preview']['name'] = injection
        for requested, case in zip(record['preview']['request']['cases'], record['preview']['cases']):
            case['label'] = requested['label'] = injection
            if case['result']:
                case['result']['coefficient_provenance']['source'] = injection
            else:
                case['error']['message'] = injection
                requested['calculation']['fad']['base'] = {'source': injection}
        html = render_study_report(record)
        self.assertNotIn('<script>', html)
        self.assertIn(escape(injection, quote=True), html)
        self.assertIn('/api/studies/x%2F%22%3Cscript%3E%3F', html)

    def test_project_name_and_copy_lineage_use_archive_not_current_project(self):
        project = self.client.post('/api/projects', json={'name': 'Original project'}).json()
        original = self.save(project_id=project['id'])
        copied = self.save(source_study_id=original['id'])
        self.assertIn('Original project', self.report(original).text)
        self.assertIn(original['id'], self.report(copied).text)
        self.assertIn('Standalone', self.report(copied).text)

    def test_missing_study_is_404_and_unsaved_payloads_cannot_create_reports(self):
        before = snapshot(self.path)
        self.assertEqual(self.client.get('/api/studies/missing/report').status_code, 404)
        self.assertEqual(self.client.post('/api/studies/missing/report', json={}).status_code, 405)
        self.assertEqual(snapshot(self.path), before)

    def test_maximum_study_has_every_case_once_in_request_order(self):
        record = self.save(study(*[payload() for _ in range(25)]))
        html = self.report(record).text
        self.assertEqual(html.count('<section class="study-case"'), 25)
        positions = [html.index(f'data-case-id="{case["id"]}"') for case in record['preview']['request']['cases']]
        self.assertEqual(positions, sorted(positions))
