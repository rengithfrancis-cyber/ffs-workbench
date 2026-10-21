"""0.99.16 (EDR-H55): the Table 9.1 datasheet and the 9.3 data requirements recorded with the assessment basis, their completeness by
level, the API check and the engineering-report band (supplied 2021 PDF 459–462, 484)."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.datasheet import FIELDS, check
from backend.workspace_models import AssessmentBasis
from test_pressure_solution import full_pressure
import test_embedded_engine as emb

LEVEL1 = {'equipment_type': 'pressure_vessel', 'component_location': 'Shell course 2, longitudinal seam', 'flaw_location': 'base_metal',
          'orientation_to_weld': 'parallel', 'pwht': 'no', 'design_code': 'ASME VIII-1', 'base_material_spec': 'SA-516-70',
          'weld_material_spec': 'E7018', 'mawp': '300 psig', 'process_environment': 'Wet H2S', 'design_conditions': '350 psig at 650 °F',
          'cyclic_loading': 'Start-up/shut-down, 20 per year', 'inspection_length': 'MT', 'inspection_depth': 'UT TOFD',
          'history_mechanism': 'Wet H2S cracking', 'history_growth': 'Not growing since 2019', 'history_prior_flaws': 'None in this vessel',
          'history_failure_mode': 'Leak', 'history_remediation': 'Monitoring',
          'sizing_uncertainty': '±1 mm depth (TOFD)', 'inaccessible_region': 'none'}
LEVEL2 = {'stress_method': 'handbook', 'stress_linearization': 'not_required', 'elastic_plastic_stress': 'no', 'joint_efficiency': 'one',
          'secondary_classification': 'none', 'strength_basis': 'specified_minimum', 'residual_yield_basis': 'adjusted_9d',
          'strength_adjustment': 'None needed at 70 °F', 'toughness_basis': 'annex_9f', 'toughness_degradation': 'No embrittlement',
          'physical_constants': 'Annex 2E', 'uncertainty_treatment': 'sensitivity', 'pof_category': 'Not used'}


class DatasheetModelTests(unittest.TestCase):
    def test_basis_shape_and_validation(self):
        self.assertNotIn('datasheet', AssessmentBasis().model_dump())
        self.assertNotIn('datasheet', AssessmentBasis(datasheet={'design_code': '', 'pwht': None}).model_dump())
        self.assertEqual(AssessmentBasis(datasheet={'pwht': 'yes', 'mawp': ''}).model_dump()['datasheet'], {'pwht': 'yes'})
        with self.assertRaises(ValidationError):
            AssessmentBasis(datasheet={'pwht': 'maybe'})
        with self.assertRaises(ValidationError):
            AssessmentBasis(datasheet={'unknown_field': 'x'})

    def test_completeness_by_level_and_conditions(self):
        req = full_pressure()
        empty = check(req, {})
        self.assertFalse(empty['recorded']); self.assertFalse(empty['complete'])
        partial = check(req, {'datasheet': LEVEL1})
        self.assertEqual(partial['level'], 2)
        self.assertEqual({m['key'] for m in partial['missing']}, set(LEVEL2))                       # Level 1 complete, Level 2 items missing
        done = check(req, {'datasheet': {**LEVEL1, **LEVEL2}})
        self.assertTrue(done['complete'], done['missing'])
        self.assertIn('inspection_depth_below_surface', {n['key'] for n in done['not_applicable']})  # not embedded
        self.assertIn('weld_properties', {n['key'] for n in done['not_applicable']})                 # flaw in base metal
        weld = check(req, {'datasheet': {**LEVEL1, **LEVEL2, 'flaw_location': 'weld_metal'}})
        self.assertEqual([m['key'] for m in weld['missing']], ['weld_properties'])
        e = emb.body(emb.BRANCHES['plate KPECE1'])
        self.assertIn('inspection_depth_below_surface', {m['key'] for m in check(e, {'datasheet': {**LEVEL1, **LEVEL2}})['missing']})
        growing = {**req, 'remaining_life': {'mechanism': 'fatigue'}}
        self.assertIn('growth_model', {m['key'] for m in check(growing, {'datasheet': {**LEVEL1, **LEVEL2}})['missing']})
        notes = check(req, {'datasheet': {**LEVEL1, **LEVEL2, 'joint_efficiency': 'other', 'secondary_classification': 'justified_secondary'}})['notes']
        self.assertTrue(any('1.0' in n for n in notes)); self.assertTrue(any('primary' in n for n in notes))
        self.assertEqual(len(FIELDS), len({f[0] for f in FIELDS}))


class DatasheetWorkflowTests(unittest.TestCase):
    def test_api_draft_run_and_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'d.sqlite'))
            calc = full_pressure()
            r = client.post('/api/datasheet', json={'calculation': calc, 'basis': {'datasheet': LEVEL1}})
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(len(r.json()['missing']), len(LEVEL2))
            self.assertTrue(any(row['label'] == 'Wall thickness' for row in r.json()['from_calculation']))
            self.assertEqual(client.post('/api/datasheet', json={'calculation': calc, 'basis': {'datasheet': {'pwht': 'maybe'}}}).status_code, 422)
            self.assertIn('datasheet_fields', client.get('/api/catalog').json())
            project = client.post('/api/projects', json={'name': 'Datasheet'}).json()
            draft = client.post('/api/drafts', json={'project_id': project['id'], 'title': 'With datasheet', 'calculation': calc,
                                                     'basis': {'datasheet': {**LEVEL1, **LEVEL2}}}).json()
            run = client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']}).json()
            self.assertEqual(run['context']['basis']['datasheet']['design_code'], 'ASME VIII-1')
            html = client.get(f"/api/assessments/{run['id']}/engineering-report").text
            self.assertIn('Datasheet (Table 9.1) and Data Requirements (9.3)', html)
            self.assertIn('ASME VIII-1', html); self.assertIn('Complete', html)
            plain = client.post('/api/assessments', json={**calc, 'name': 'no datasheet'}).json()
            self.assertIn('Not recorded with this assessment', client.get(f"/api/assessments/{plain['id']}/engineering-report").text)
            client.close()


if __name__ == '__main__':
    unittest.main()
