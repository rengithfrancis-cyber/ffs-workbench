"""A user's own workflow (0.95.0, EDR-H32): own assessment templates (route and set-up kept, values of unkept steps cleared, append-only
revisions, retire) and the company checklist in the workspace policy (confirmations and required basis fields, before saving or
before acceptance)."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.journey import samples
from backend.ffs.models import CalculationRequest
from backend.ffs.request_check import request_check
from backend.policy import DEFAULT_POLICY, acceptance_refusal, evaluate, procedure_checks, refusal
from backend.templates import clear_unkept
from backend.workspace_models import AssessmentBasis

FW1 = next(s for s in samples() if s['code'] == 'FW-1')
CHECKLIST = [{'id': 'cert', 'title': 'Material certificate checked', 'kind': 'confirm', 'gate': 'save'},
             {'id': 'inspection', 'title': 'Inspection report attached', 'kind': 'basis_field', 'basis_field': 'inspection_source', 'gate': 'save'},
             {'id': 'checker', 'title': 'Checked by a second engineer', 'kind': 'confirm', 'gate': 'accept'}]


class TemplateTests(unittest.TestCase):
    def test_kept_steps_keep_values_others_keep_only_the_choices(self):
        calc = clear_unkept(FW1['request'], ['material', 'residual'])
        self.assertEqual((calc['inputs']['thickness'], calc['inputs']['depth']), (None, None))           # geometry cleared
        self.assertIsNone(calc['fillet']['membrane_stress']); self.assertEqual(calc['fillet']['stress_source'], '')    # loads cleared
        self.assertEqual(calc['fillet']['restraint'], 'pin_jointed')                                              # a choice stays
        self.assertEqual(calc['material'], FW1['request']['material'])                                            # kept step
        self.assertEqual(calc['stress_profiles'], FW1['request']['stress_profiles'])
        self.assertEqual(calc['fad'], FW1['request']['fad'])                                                       # solution step always kept
        missing = {tuple(i['loc']) for i in request_check(calc)['items']}
        self.assertTrue({('inputs', 'thickness'), ('fillet', 'weld_toe_radius')} <= missing)
        everything = clear_unkept(FW1['request'], ['geometry', 'loads', 'material', 'residual'])
        self.assertEqual(everything, FW1['request'])
        CalculationRequest.model_validate(everything)

    def test_template_api_create_list_use_and_retire(self):
        with tempfile.TemporaryDirectory() as tmp, TestClient(create_app(Path(tmp)/'w.sqlite')) as client:
            body = {'name': 'Support clip toe crack (company)', 'description': 'KFWSCE1 with KIC and Annex 9D.11.1', 'declaration': FW1['declaration'],
                    'route': FW1['route'], 'route_title': FW1['route_title'], 'calculation': FW1['request'], 'keep_steps': ['material', 'residual', 'basis'],
                    'basis': {**FW1['basis'], 'equipment_tag': 'CLIP-7', 'author': 'A. Engineer'}}
            created = client.post('/api/templates', json=body)
            self.assertEqual(created.status_code, 201, created.text)
            t = created.json()
            self.assertEqual((t['kind'], t['revision'], t['template_version']), ('assessment_template', 1, '1.0.4'))
            self.assertNotIn('equipment_tag', t['basis'])                       # a tag belongs to one assessment
            self.assertEqual(t['calculation']['material']['curve'], 'KIC'); self.assertIsNone(t['calculation']['inputs']['depth'])
            self.assertEqual([x['name'] for x in client.get('/api/templates').json()], ['Support clip toe crack (company)'])
            # completing the template's blanks reproduces the sample exactly
            done = copy.deepcopy(t['calculation'])
            done['inputs'] = FW1['request']['inputs']; done['fillet'] = FW1['request']['fillet']
            run = client.post('/api/calculate', json=done).json()
            self.assertAlmostEqual(run['lr'], FW1['expected']['lr'], places=12)
            retired = client.post(f"/api/templates/{t['id']}/retire").json()
            self.assertEqual((retired['revision'], retired['retired']), (2, True))
            self.assertEqual(client.get('/api/templates').json(), [])
            self.assertEqual(len(client.get(f"/api/templates/{t['id']}").json()['revisions']), 2)
            outside = client.post('/api/templates', json={**body, 'calculation': {**FW1['request'], 'example_id': 'demethanizer-cd1-2'}})
            self.assertEqual(outside.status_code, 422)
            actions = {e['action'] for e in client.get('/api/audit', params={'limit': 50}).json()['items']}
            self.assertTrue({'template_created', 'template_retired'} <= actions)


class ChecklistTests(unittest.TestCase):
    def test_confirmations_and_basis_fields_gate_saving_and_acceptance(self):
        policy = {**DEFAULT_POLICY, 'name': 'Company', 'procedure_steps': CHECKLIST}
        checks = procedure_checks(policy, {})
        self.assertEqual([(c['step'], c['status'], c['gate']) for c in checks],
                         [('cert', 'not_satisfied', 'save'), ('inspection', 'not_satisfied', 'save'), ('checker', 'not_satisfied', 'accept')])
        self.assertIn('Material certificate checked', refusal(policy, evaluate(policy, FW1['request'], {})))
        self.assertNotIn('second engineer', refusal(policy, evaluate(policy, FW1['request'], {})))   # an acceptance step does not block saving
        basis = {'inspection_source': 'UT report 2026-114', 'procedure': {'cert': {'by': 'A. Engineer', 'at': '2026-10-18T12:00:00Z'}}}
        self.assertIsNone(refusal(policy, evaluate(policy, FW1['request'], basis)))
        self.assertIn('second engineer', acceptance_refusal(policy, basis))
        basis['procedure']['checker'] = {'by': 'B. Checker', 'at': '2026-10-19T09:00:00Z', 'note': 'Inputs checked'}
        self.assertIsNone(acceptance_refusal(policy, basis))

    def test_basis_keeps_its_shape_without_confirmations(self):
        self.assertNotIn('procedure', AssessmentBasis().model_dump())
        b = AssessmentBasis(procedure={'cert': {'by': 'A', 'at': '2026-10-18'}})
        self.assertEqual(b.model_dump()['procedure']['cert']['note'], '')

    def test_policy_api_with_checklist_gates_a_draft_run_and_acceptance(self):
        with tempfile.TemporaryDirectory() as tmp, TestClient(create_app(Path(tmp)/'w.sqlite')) as client:
            saved = client.put('/api/policy', json={'name': 'Company', 'procedure_steps': CHECKLIST})
            self.assertEqual(saved.status_code, 200, saved.text)
            bad = client.put('/api/policy', json={'name': 'Bad', 'procedure_steps': [CHECKLIST[0], CHECKLIST[0]]})
            self.assertEqual(bad.status_code, 422)
            project = client.post('/api/projects', json={'name': 'P'}).json()
            draft = client.post('/api/drafts', json={'project_id': project['id'], 'title': 'FW', 'basis': {}, 'calculation': FW1['request']}).json()
            refused = client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': 1})
            self.assertEqual(refused.status_code, 422); self.assertIn('Material certificate checked', refused.json()['detail'])
            basis = {'inspection_source': 'UT report', 'procedure': {'cert': {'by': 'A. Engineer', 'at': '2026-10-18T12:00:00Z'}}}
            updated = client.put(f"/api/drafts/{draft['id']}", json={'expected_revision': 1, 'title': 'FW', 'basis': basis, 'calculation': FW1['request']})
            self.assertEqual(updated.status_code, 200, updated.text)
            run = client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': 2})
            self.assertEqual(run.status_code, 201, run.text)
            self.assertEqual(run.json()['context']['basis']['procedure']['cert']['by'], 'A. Engineer')
            accept = {'state': 'accepted', 'reviewer_name': 'B', 'reviewer_role': 'approver'}
            refused = client.post(f"/api/reviews/assessment/{run.json()['id']}", json=accept)
            self.assertEqual(refused.status_code, 422, refused.text); self.assertIn('second engineer', refused.json()['detail'])


if __name__ == '__main__':
    unittest.main()
