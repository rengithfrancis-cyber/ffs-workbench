"""0.99.21 (EDR-H60): remediation (9.6), in-service monitoring (9.7) and documentation (9.8.1–9.8.4)."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest
from backend.remediation import METHODS, documentation_checklist, plans
from backend.workspace_models import AssessmentBasis
from test_pressure_solution import full_pressure

RL = {'mechanism': 'fatigue', 'growth': {'preset': 'custom', 'law': 'paris', 'c': 3.6e-10, 'n': 3.0, 'target_cycles': 1e4}, 'data_basis': 'test data', 'environment': 'air'}


class RemediationTests(unittest.TestCase):
    def test_methods_monitoring_and_documents(self):
        self.assertEqual([c for c, _ in METHODS.values()], [f'9.6.2.{n}' for n in range(1, 8)])
        self.assertNotIn('remediation_plan', AssessmentBasis().model_dump())
        with self.assertRaises(ValidationError):
            AssessmentBasis(remediation_plan={'methods': [{'method': 'sandblast'}]})
        d = {**full_pressure(), 'remaining_life': RL, 'limiting_flaw': {}}
        result = calculate(CalculationRequest.model_validate(d))
        bare = plans(d, result, {'remediation_plan': {'methods': [{'method': 'weld_overlay'}]}})
        self.assertFalse(bare['methods'][0]['documented'])
        self.assertTrue(any('9.8.3' in n for n in bare['notes'])); self.assertTrue(any('9.7.1' in n for n in bare['notes']))
        basis = {'remediation_plan': {'methods': [{'method': 'process_change', 'reason': 'Warm start-up above 100 °F'}]},
                 'monitoring_plan': {'nde_method': 'TOFD', 'interval': 'Each shutdown', 'sizing_allowance': 0.04}}
        p = plans(d, result, basis)
        self.assertTrue(p['methods'][0]['documented'])
        self.assertEqual(p['maximum_size_for_operation']['dimension'], 'depth')
        self.assertAlmostEqual(p['maximum_size_for_operation']['value'], result['limiting_flaw']['depth'] - 0.04)
        self.assertTrue(any('9.7.2' in n for n in p['notes'])); self.assertTrue(any('9.8.4' in n for n in p['notes']))
        full = {**basis, 'monitoring_plan': {**basis['monitoring_plan'], 'validation': 'Demonstrated on a mock-up',
                                             'documents': {k: 'Doc ' + k for k in ('specification', 'installation', 'validation_calibration', 'recording', 'data_location')}}}
        self.assertEqual(plans(d, result, full)['notes'], [])

    def test_documentation_checklist(self):
        d = full_pressure()
        result = calculate(CalculationRequest.model_validate(d))
        empty = documentation_checklist(d, result, {})
        self.assertEqual(empty['level'], 2); self.assertEqual(empty['missing'], ['a', 'b', 'c', 'k'])
        states = {r['id']: r['state'] for r in empty['rows']}
        self.assertEqual((states['d'], states['f'], states['g']), ('calculation', 'calculation', 'calculation'))
        basis = {'load_source': 'Design report', 'material_source': 'MTR', 'inspection_source': 'UT map',
                 'datasheet': {'stress_method': 'handbook', 'base_material_spec': 'SA-516-70', 'sizing_uncertainty': '±1 mm', 'uncertainty_treatment': 'sensitivity'}}
        self.assertTrue(documentation_checklist(d, result, basis)['complete'])

    def test_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'m.sqlite'))
            project = client.post('/api/projects', json={'name': 'Rem'}).json()
            draft = client.post('/api/drafts', json={'project_id': project['id'], 'title': 'R', 'calculation': full_pressure(),
                                                     'basis': {'remediation_plan': {'methods': [{'method': 'leak_monitoring', 'reason': 'Leak detection tape'}]}}}).json()
            run = client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']}).json()
            html = client.get(f"/api/assessments/{run['id']}/engineering-report").text
            api = client.post('/api/datasheet', json={'calculation': full_pressure(), 'basis': {'monitoring_plan': {'nde_method': 'UT'}}}).json()
            client.close()
        for needle in ('Remediation and In-Service Monitoring', 'Leak detection tape', 'Documentation (9.8.2)', '9.8.2(k)'):
            self.assertIn(needle, html)
        self.assertIn('remediation', api)


if __name__ == '__main__':
    unittest.main()
