"""Materials library (0.86.0): Table 2E.7 strength curves, library records with append-only revisions, the strength query and
the material reference recorded on a run (edited values recorded, never overwritten)."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.materials import GROUPS, TABLE_2E7, strength_2e7
from backend.storage import SCHEMA_VERSION
from workspace_db import INTEGRITY, raw, schema_version
from test_pressure_solution import full_pressure

PROV = {'source': 'ASME BPVC II-D', 'edition': '2023', 'reference': 'Table Y-1 / U (demo values)', 'note': 'demo'}
SA516 = {'name': 'SA-516 Grade 70', 'specification': 'SA-516-70', 'product_form': 'plate', 'material_group': 'medium_carbon_steel', 'material_class': 'c_mn',
         'unit_system': 'US', 'yield_rt': 38000, 'tensile_rt': 70000, 'modulus': 29.0e6, 'modulus_note': 'II-D TM-1 carbon steel, room temperature', 'provenance': PROV}
WPS = {'name': 'WPS-12 SMAW', 'process': 'SMAW', 'heat_input_bound': 'average', 'arc_current': 150, 'arc_voltage': 24, 'travel_speed': 6, 'unit_system': 'US',
       'pwht': False, 'weld_yield_strength': 60000, 'weld_yield_basis': 'E7018 minimum', 'provenance': {'source': 'Shop WPS-12 rev C'}}


class TableTests(unittest.TestCase):
    def test_every_group_is_unity_at_room_temperature_and_us_si_agree(self):
        self.assertEqual(len(GROUPS), 27)
        for key in GROUPS:
            us = strength_2e7(key, 70, 'US'); si = strength_2e7(key, 21.11, 'SI')
            # the published fits are normalised near room temperature; four groups sit up to 3 % off unity in both unit systems alike
            for r in (us, si):
                self.assertAlmostEqual(r['yield_ratio'], 1.0, delta=0.035, msg=key); self.assertAlmostEqual(r['tensile_ratio'], 1.0, delta=0.035, msg=key)
            self.assertAlmostEqual(us['yield_ratio'], si['yield_ratio'], places=2, msg=key)
            hot_us, hot_si = strength_2e7(key, 600, 'US'), strength_2e7(key, (600-32)*5/9, 'SI')   # independent coefficient sets, same physics
            self.assertAlmostEqual(hot_us['yield_ratio'], hot_si['yield_ratio'], delta=0.02, msg=key)   # the two fits are published separately
            self.assertAlmostEqual(hot_us['tensile_ratio'], hot_si['tensile_ratio'], delta=0.02, msg=key)
        low = strength_2e7('low_carbon_steel', 70, 'US')
        self.assertAlmostEqual(low['yield_strength'], 26000, places=0); self.assertEqual(low['stress_unit'], 'psi')
        self.assertEqual(GROUPS['type_304_304h_ss']['material_class'], 'austenitic'); self.assertEqual(GROUPS['2_25cr_1mo']['material_class'], 'unknown')
        spec = strength_2e7('medium_carbon_steel', 400, 'US', 38000, 70000)
        self.assertAlmostEqual(spec['yield_strength'], 38000*spec['yield_ratio']); self.assertIn('specification minimum', spec['room_temperature_basis'])
        with self.assertRaisesRegex(ValueError, 'outside'):
            strength_2e7('low_carbon_steel', 3000, 'US')
        with self.assertRaisesRegex(ValueError, 'Unknown'):
            strength_2e7('nope', 70, 'US')
        self.assertIn('unverified', TABLE_2E7['transcription'])


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/'library.sqlite'
        self.client = TestClient(create_app(self.path))

    def tearDown(self):
        self.client.close(); self.tmp.cleanup()

    def test_library_records_revisions_strength_query_and_material_reference_on_a_run(self):
        self.assertEqual(len(self.client.get('/api/library/groups').json()['groups']), 27)
        self.assertEqual(self.client.post('/api/library/materials', json={**SA516, 'material_group': 'nope'}).status_code, 422)
        self.assertEqual(self.client.post('/api/library/materials', json={**SA516, 'material_group': None, 'yield_rt': None}).status_code, 422)
        created = self.client.post('/api/library/materials', json=SA516)
        self.assertEqual(created.status_code, 201, created.text); mat = created.json()
        self.assertEqual((mat['revision'], mat['retired'], mat['created_by']), (1, False, 'open workspace'))
        revised = self.client.post(f"/api/library/materials/{mat['id']}", json={**SA516, 'yield_rt': 38500})
        self.assertEqual(revised.status_code, 201); self.assertEqual(revised.json()['revision'], 2)
        detail = self.client.get(f"/api/library/materials/{mat['id']}").json()
        self.assertEqual((detail['yield_rt'], [r['revision'] for r in detail['revisions']]), (38500, [2, 1]))
        self.assertEqual(self.client.get('/api/library/materials/nope').status_code, 404)
        # strength at temperature in US and SI, revision pinning
        us = self.client.post(f"/api/library/materials/{mat['id']}/strength", json={'temperature': 400, 'unit_system': 'US'}).json()
        self.assertAlmostEqual(us['yield_strength'], 38500*strength_2e7('medium_carbon_steel', 400, 'US')['yield_ratio'], places=3)
        self.assertEqual(us['material_class'], 'c_mn'); self.assertIn('revision 2', us['provenance']); self.assertIn('Table 2E.7', us['provenance'])
        si = self.client.post(f"/api/library/materials/{mat['id']}/strength?revision=1", json={'temperature': 204.44, 'unit_system': 'SI'}).json()
        self.assertAlmostEqual(si['yield_strength'], 38000*6.894757*strength_2e7('medium_carbon_steel', 204.44, 'SI')['yield_ratio'], delta=2)
        self.assertAlmostEqual(si['modulus'], 29.0e6*6.894757, delta=1)
        self.assertEqual(self.client.post(f"/api/library/materials/{mat['id']}/strength", json={'temperature': 5000, 'unit_system': 'US'}).status_code, 422)
        # a material with specification minimums only applies them without temperature correction
        plain = self.client.post('/api/library/materials', json={**SA516, 'name': 'Plain', 'material_group': None}).json()
        p = self.client.post(f"/api/library/materials/{plain['id']}/strength", json={'temperature': 400, 'unit_system': 'US'}).json()
        self.assertEqual(p['yield_strength'], 38000); self.assertIn('without temperature correction', p['provenance']); self.assertIsNone(p['table_2e7'])
        # weld procedures
        wps = self.client.post('/api/library/weld-procedures', json=WPS)
        self.assertEqual(wps.status_code, 201, wps.text)
        self.assertEqual(len(self.client.get('/api/library/weld-procedures').json()), 1)
        retired = self.client.post(f"/api/library/weld-procedures/{wps.json()['id']}/retire").json()
        self.assertEqual((retired['revision'], retired['retired']), (2, True))
        self.assertEqual(self.client.get('/api/library/weld-procedures').json(), [])
        self.assertEqual(len(self.client.get('/api/library/weld-procedures?include_retired=true').json()), 1)
        # a run that applies the material records the reference; an edited yield is recorded beside the library value
        body = {**full_pressure(), 'name': 'with library'}
        body['inputs'] = {**body['inputs'], 'yield_strength': us['yield_strength']}
        body['material_reference'] = {k: us[k] for k in ('library_id', 'revision', 'name', 'specification', 'material_group', 'material_class', 'temperature',
                                                          'unit_system', 'yield_strength', 'tensile_strength', 'modulus', 'provenance')}
        saved = self.client.post('/api/assessments', json=body)
        self.assertEqual(saved.status_code, 201, saved.text); rec = saved.json()
        self.assertEqual(rec['request']['material_reference']['revision'], 2); self.assertFalse(rec['result']['material_reference']['yield_edited'])
        html = self.client.get(f"/api/assessments/{rec['id']}/engineering-report").text
        self.assertIn('Material (library, 2E.2.1)', html); self.assertIn('SA-516 Grade 70', html); self.assertIn('applied as entered', html)
        body['inputs']['yield_strength'] = 40000; body['name'] = 'edited'
        edited = self.client.post('/api/assessments', json=body).json()
        self.assertTrue(edited['result']['material_reference']['yield_edited'])
        self.assertTrue(any('library material' in n for n in edited['result']['limitations']))
        self.assertIn('edited: the entered value above governs', self.client.get(f"/api/assessments/{edited['id']}/engineering-report").text)
        mismatched = self.client.post('/api/assessments', json={**body, 'material_reference': {**body['material_reference'], 'unit_system': 'SI'}})
        self.assertEqual(mismatched.status_code, 422)
        bare = self.client.post('/api/assessments', json={**full_pressure(), 'name': 'bare'}).json()
        self.assertIsNone(bare['request'].get('material_reference')); self.assertNotIn('material_reference', bare['result'])   # no reference, no record block
        actions = {e['action'] for e in self.client.get('/api/audit', params={'limit': 100}).json()['items']}
        self.assertTrue({'library_material_created', 'library_material_revised', 'library_weld_procedure_created', 'library_weld_procedure_retired'} <= actions)
        with raw(self.path) as db:
            self.assertEqual(schema_version(db), SCHEMA_VERSION); self.assertGreaterEqual(SCHEMA_VERSION, 10)
            with self.assertRaisesRegex(INTEGRITY, 'append-only'):
                db.execute("UPDATE library_items SET payload='{}'")
            with self.assertRaisesRegex(INTEGRITY, 'append-only'):
                db.execute('DELETE FROM library_items')


if __name__ == '__main__':
    unittest.main()
