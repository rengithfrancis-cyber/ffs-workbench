"""Annex 9B.7–9B.13 and 9C.7–9C.13 (0.98.11): the printed notes listed with every nozzle, ring, bar/bolt and fillet-weld result, the
general-solution clauses (elbows, nozzle/sleeve/tee-junction general solutions, clad components) stated in the solution guide with every
listed identifier checked against Table 9B.1, and the tool versions (PDF 557–565, 741–748, 767–772, 795–799)."""
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.bar import bar
from backend.ffs.fillet import fillet, GENERAL_SOLUTION as FILLET_GENERAL
from backend.ffs.general_solutions import GENERAL, IMPLEMENTED, general_clauses
from backend.ffs.models import BarRequest, FilletRequest, NozzleRequest, RingRequest
from backend.ffs.nozzle import nozzle, GENERAL_SOLUTION as NOZZLE_GENERAL
from backend.ffs.ring import ring
from backend.ffs.solution_guide import guide
from backend.ffs.stress_analysis import solution_index

NOZZLE = dict(unit_system='US', thickness=1.0, nozzle_thickness=0.8, nozzle_diameter=12.0, yield_strength=40000.0, toughness=80000.0)
BAR = dict(unit_system='US', radius=1.0, yield_strength=40000.0, toughness=80000.0)
RING = dict(unit_system='US', inside_radius=50.0, thickness=1.0, depth=0.4, ring_area=4.0, pressure=100.0, stress_id=3000.0, stress_od=1500.0,
            yield_strength=40000.0, toughness=80000.0)
FILLET = dict(unit_system='US', thickness=1.0, half_length=0.8, weld_toe_radius=0.03, attachment_length=1.0, weld_angle_degrees=45,
              yield_strength=40000.0, toughness=80000.0)


class LimitsTests(unittest.TestCase):
    def test_nozzle_limits_for_both_forms(self):
        k1 = nozzle(NozzleRequest(**NOZZLE, depth=0.2, nominal_stress=15000, scf=2.5))
        self.assertEqual([l['clause'] for l in k1['limits']], ['9B.8.1.2(a) / 9B.8.2.2(a)', '9B.8.1.2(b)', '9B.8.1 (no printed limits)', '9C.8.1.2(b) / 9C.8.2.2(b)', '9C.8.1.1'])
        self.assertTrue(all(l['satisfied'] for l in k1['limits']))
        self.assertEqual(next(l for l in k1['limits'] if l['clause'] == '9B.8.1.2(b)')['value'], 2.5)
        over = nozzle(NozzleRequest(**NOZZLE, depth=0.45, nominal_stress=15000, scf=2.5))
        self.assertEqual(next(l for l in over['limits'] if l['clause'].startswith('9B.8.1 '))['note'], 'exceeds the KNCC2 range')
        k2 = nozzle(NozzleRequest(**NOZZLE, depth=0.2, loading='cubic', stress=[12000, 0, 0, 0]))
        self.assertEqual([l['clause'] for l in k2['limits']], ['9B.8.1.2(a) / 9B.8.2.2(a)', '9B.8.2.2(b)(1)', '9B.8.2.2(b)(2)', '9B.8.2.2(b)(3)', '9B.8.2.2(c)',
                                                               '9C.8.1.2(b) / 9C.8.2.2(b)', '9C.8.1.1'])
        self.assertTrue(all(l['satisfied'] for l in k2['limits']))
        self.assertIn('EDR-C55', next(l for l in k2['limits'] if l['clause'].startswith('9C.8.1.2'))['note'])
        # The 9B.8.3 lists now mark the weight-function solutions as implemented.
        crack_a = next(g for g in NOZZLE_GENERAL if g['cracks'] == 'A')
        self.assertEqual(crack_a['implemented'], crack_a['solutions'])

    def test_ring_limits_internal_and_external(self):
        internal = ring(RingRequest(**RING))
        clauses = [l['clause'] for l in internal['limits']]
        self.assertEqual(clauses, ['9B.9.1.2(a)', '9B.9.1.2(b) / 9B.9.2.2(b)', '9B.9.1.2(c)(1)', '9B.9.1.2(c)(2)', '9B.9.1.2(c)(3)', '9B.9.1.2(d)', '9B.9.1.2(e)',
                                   '9B.9.1.2(f)', '9C.9.1.2(b)', '9C.9.1.1'])
        self.assertTrue(all(l['satisfied'] for l in internal['limits']))
        clamped = ring(RingRequest(**{**RING, 'inside_radius': 6.0}))
        self.assertEqual(next(l for l in clamped['limits'] if l['clause'] == '9B.9.1.2(c)(3)')['note'], 'entered at Ri/t = 10')
        external = ring(RingRequest(**{**RING, 'configuration': 'external_vacuum'}))
        self.assertFalse(next(l for l in external['limits'] if l['clause'] == '9B.9.1.2(e)')['satisfied'])
        self.assertEqual(next(l for l in external['limits'] if l['clause'] == '9B.9.1.2(f)')['note'], 'applied per EDR-C77')
        both = ring(RingRequest(**{**RING, 'cracks': 'both'}))
        self.assertEqual(next(l for l in both['limits'] if l['clause'].startswith('9B.9.1.2(b)'))['value'], both['points'][0]['mp'])

    def test_bar_and_bolt_limits(self):
        for shape, depth, clauses in (('straight', 0.4, ['9B.11.2.2(a)', '9B.11.2.2(b)', '9B.11.2.2(c)', '9C.11.2.2(a)', '9C.11.2.2(b)']),
                                      ('semi_circular', 0.4, ['9B.11.3.2(a)', '9B.11.3.2(b)', '9B.11.3.2(c)', '9C.11.3.2(a)', '9C.11.3.2(b)']),
                                      ('360', 0.3, ['9B.11.1.2(a)', '9B.11.1.2(b)', '9B.11.1.2(c)', '9C.11.1.2(a)', '9C.11.1.2(b)']),
                                      ('bolt', 0.2, ['9B.11.4.2(a)', '9B.11.4.2(b)', '9B.11.4.2(c)', '9B.11.4.2(d)', '9C.11.4.2(a)', '9C.11.4.1 / 9C.11.4.2(b)'])):
            r = bar(BarRequest(**BAR, shape=shape, depth=depth, membrane_stress=20000, bending_stress=5000))
            self.assertEqual([l['clause'] for l in r['limits']], clauses, shape)
            self.assertTrue(all(l['satisfied'] for l in r['limits']), shape)
            self.assertEqual(next(l for l in r['limits'] if l['clause'].endswith('(b)') and l['clause'].startswith('9B'))['value'], r['points'][0]['factors']['zeta'])
        fm = bar(BarRequest(**BAR, shape='360', depth=0.3, loading='force_moment', axial_force=50000.0, bending_moment=8000.0))
        self.assertEqual(next(l for l in fm['limits'] if l['clause'] == '9B.11.1.2(c)')['note'], 'from the entered force and moment')

    def test_fillet_limits_and_general_lists(self):
        r = fillet(FilletRequest(**FILLET, depth=0.2, membrane_stress=15000, bending_stress=3000))
        self.assertEqual([l['clause'] for l in r['limits']], ['9B.12.1.2(a)', '9B.12.1.2(b)(1)', '9B.12.1.2(b)(2)', '9B.12.1.2(b)(3)', '9B.12.1.2(b)(4)', '9B.12.1.2(b)(5)',
                                                              '9B.12.1.2(c)', '9C.12.1.1 / 9C.12.1.2(b)'])
        self.assertTrue(all(l['satisfied'] for l in r['limits']))
        self.assertEqual(next(l for l in r['limits'] if l['clause'] == '9B.12.1.2(b)(3)')['value'], 0.03)
        self.assertEqual([g['junction'] for g in r['general_solution']], [g['junction'] for g in FILLET_GENERAL])
        for g in FILLET_GENERAL:
            self.assertEqual(g['implemented'], g['solutions'], g['junction'])


class GeneralClausesTests(unittest.TestCase):
    def test_every_listed_identifier_is_in_table_9b_1_and_the_pairs_match(self):
        rows = solution_index()['rows']
        k_ids = {r['sif_solution'] for r in rows}
        pairs = {r['sif_solution']: r['reference_stress_solution'] for r in rows}
        for clause in GENERAL:
            for item in clause['lists']:
                self.assertEqual(len(item['k']), len(item['r']), (clause['clause'], item['label']))
                for k, r in zip(item['k'], item['r']):
                    self.assertIn(k, k_ids, (clause['clause'], k))
                    self.assertEqual(pairs[k], r, (clause['clause'], k))
        self.assertEqual([c['clause'] for c in GENERAL], ['9B.7', '9B.8.3', '9B.10', '9B.12.2', '9B.13'])
        self.assertEqual([c['pair'] for c in GENERAL], ['9C.7', '9C.8.3', '9C.10', '9C.12.1.3', '9C.13'])
        # Every solution the general clauses list is implemented in this product (tools or assessment routes).
        for clause in general_clauses():
            for item in clause['lists']:
                self.assertEqual(item['not_implemented'], [], (clause['clause'], item['label']))
        self.assertLessEqual(IMPLEMENTED, k_ids)

    def test_guide_states_the_general_clauses_and_the_api_versions(self):
        g = guide({'component': 'elbow', 'crack': 'surface', 'loading': 'pressure'})
        self.assertEqual([c['clause'] for c in g['general_solutions']], ['9B.7', '9B.8.3', '9B.10', '9B.12.2', '9B.13'])
        self.assertIn('bend geometry', g['general_solutions'][0]['statement'])
        self.assertEqual(g['guide_version'], '1.5.0')   # 1.5.0: extent on every branch (0.99.42, R-61)
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            r = client.post('/api/nozzle-crack', json={**NOZZLE, 'depth': 0.2, 'nominal_stress': 15000, 'scf': 2.5})
            self.assertEqual(r.status_code, 200, r.text); self.assertEqual(len(r.json()['limits']), 5)
            r = client.post('/api/fillet-crack', json={**FILLET, 'depth': 0.2, 'membrane_stress': 15000, 'bending_stress': 3000})
            self.assertEqual(r.status_code, 200, r.text); self.assertEqual(len(r.json()['general_solution']), 4)
            versions = client.get('/api/development').json()['versions']
            self.assertEqual((versions['nozzle_crack_calculator'], versions['bar_crack_calculator'], versions['ring_crack_calculator'], versions['fillet_crack_calculator']),
                             ('1.1.0', '1.1.0', '1.4.0', '1.2.0'))


if __name__ == '__main__':
    unittest.main()
