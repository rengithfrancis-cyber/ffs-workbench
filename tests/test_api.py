import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.examples import EXAMPLES


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/"test.sqlite"
        self.client = TestClient(create_app(self.path))
        self.payload = {"example_id":"sample-9-5", "inputs":EXAMPLES["sample-9-5"]["inputs"]}

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def test_catalog_and_local_app(self):
        self.assertEqual(self.client.get('/api/health').status_code,200)
        self.assertEqual(len(self.client.get('/api/catalog').json()['examples']),9)
        self.assertIn('FFS Workbench',self.client.get('/').text)
        self.assertEqual(self.client.get('/app.js').status_code,200)
        plot_module = self.client.get('/study-plots.mjs')
        self.assertEqual(plot_module.status_code, 200)
        self.assertIn('javascript', plot_module.headers['content-type'])

    def test_calculate_save_restart_load_without_mutating_old_snapshot(self):
        first=self.client.post('/api/assessments',json={**self.payload,"name":"Original"})
        self.assertEqual(first.status_code,201)
        row=first.json()
        with TestClient(create_app(self.path)) as restarted:
            stored=restarted.get('/api/assessments/'+row['id']).json()
            self.assertEqual(stored,row)
            new_inputs={**self.payload['inputs'],"pressure":550}
            second=restarted.post('/api/assessments',json={**self.payload,"inputs":new_inputs,"name":"Updated"}).json()
            self.assertNotEqual(second['id'],row['id'])
            self.assertNotEqual(second['result']['input_hash'],row['result']['input_hash'])
            self.assertEqual(restarted.get('/api/assessments/'+row['id']).json(),row)
            self.assertEqual(len(restarted.get('/api/assessments').json()),2)

    def test_bad_geometry_and_unknown_fields_return_422(self):
        bad={**self.payload,"inputs":{**self.payload['inputs'],"depth":.3}}
        self.assertEqual(self.client.post('/api/calculate',json=bad).status_code,422)
        self.assertEqual(self.client.post('/api/calculate',json={**self.payload,"edition":"2007"}).status_code,422)
        self.assertEqual(self.client.post('/api/assessments',json={**bad,"name":"Invalid"}).status_code,422)
        self.assertEqual(self.client.get('/api/assessments').json(),[])

    def test_missing_snapshot_returns_404(self):
        self.assertEqual(self.client.get('/api/assessments/missing').status_code,404)

    def test_nonfinite_json_input_returns_validation_error_not_server_error(self):
        import json
        for value in (float('nan'),float('inf')):
            body=json.dumps({**self.payload,"inputs":{**self.payload['inputs'],"pressure":value}})
            response=self.client.post('/api/calculate',content=body,headers={'Content-Type':'application/json'})
            self.assertEqual(response.status_code,422)
            self.assertIn('finite',response.text)

    def test_numerical_overflow_returns_validation_error(self):
        response=self.client.post('/api/calculate',json={**self.payload,"inputs":{**self.payload['inputs'],"yield_strength":1e-310}})
        self.assertEqual(response.status_code,422)

    def test_local_reference_files_are_not_public_assets(self):
        self.assertEqual(self.client.get('/API_579-2_ASME_PTB-14_2023.pdf').status_code,404)
        self.assertEqual(self.client.get('/data/workbench.sqlite').status_code,404)
        self.assertEqual(self.client.get('/api/health',headers={'Host':'untrusted.example'}).status_code,400)


if __name__ == '__main__':
    unittest.main()
