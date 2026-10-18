"""Heavy-wall reference stress: Eq. 9C.124 with Table 9C.2 (supplied 2021 PDF 799–810)."""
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
from backend.ffs.applicability import evaluate_applicability
from backend.ffs.heavy_wall import HeavyWallUnavailable, _dataset, lookup_f_ref
from backend.ffs.models import CalculationRequest
from backend.ffs.pressure import equation_9b_187
from backend.storage import Store
from test_manual_fad import run, to_si
from test_pressure_solution import full_pressure

ROOT = Path(__file__).resolve().parents[1]
# Values read from the rendered Table 9C.2 pages: (t/Ri, a/c, a/t) -> (internal, external, PDF page).
PRINTED = {(1, 0.03125, 0.2): (1.514, 1.554, 806), (1, 2, 0.8): (1.433, 1.577, 806),
           (1.5, 0.0625, 0.4): (1.340, 1.437, 807), (2, 0.125, 0.6): (1.610, 1.531, 808),
           (2.5, 1, 0.6): (0.752, 1.071, 809), (3, 2, 0.8): (0.711, 1.072, 810)}


def heavy(t_over_ri=1.5, a_over_t=0.4, a_over_c=0.25, r=10.0):
    data = full_pressure(); t = r*t_over_ri; a = t*a_over_t
    data['inputs'].update(inside_radius=r, thickness=t, depth=a, half_length=a/a_over_c)
    return data


class TableTests(unittest.TestCase):
    def test_dataset_structure_and_printed_values(self):
        data, nodes = _dataset()
        self.assertEqual(data['axes'], [[1, 1.5, 2, 2.5, 3], [0.03125, 0.0625, 0.125, 0.25, 0.5, 1, 2], [0.2, 0.4, 0.6, 0.8]])
        self.assertEqual(len(nodes), 140)
        self.assertEqual(data['source']['sha256'], '1935bc585d0e1987a73e60b54d98e26b9c1a53c28dd43de99ff5ce16f8545a66')
        for key, (internal, external, page) in PRINTED.items():
            node = nodes[tuple(map(float, key))]
            self.assertEqual((node['internal'], node['external'], node['pdf_page']), (internal, external, page))
            ratios = dict(zip(('t_over_ri', 'a_over_c', 'a_over_t'), map(float, key)))
            self.assertEqual(lookup_f_ref(ratios)[0], internal)
            self.assertEqual(lookup_f_ref(ratios, 'outside')[0], external)

    def test_trilinear_midpoint_is_the_mean_of_eight_printed_corners(self):
        # Mid-cell between t/Ri 1-1.5, a/c 0.0625-0.125, a/t 0.4-0.6 (PDF 806-807).
        corners = [1.805, 2.703, 1.700, 2.400, 1.340, 2.038, 1.223, 1.875]
        value, evidence = lookup_f_ref({'t_over_ri': 1.25, 'a_over_c': 0.09375, 'a_over_t': 0.5})
        self.assertAlmostEqual(value, sum(corners)/8, places=12)
        self.assertEqual(len(evidence['corners']), 8)
        self.assertAlmostEqual(sum(c['weight'] for c in evidence['corners']), 1, places=12)

    def test_no_extrapolation_but_roundoff_snaps_to_a_node(self):
        for ratios in [{'t_over_ri': 0.999, 'a_over_c': .5, 'a_over_t': .4}, {'t_over_ri': 3.001, 'a_over_c': .5, 'a_over_t': .4},
                       {'t_over_ri': 2, 'a_over_c': .5, 'a_over_t': .1999999}, {'t_over_ri': 2, 'a_over_c': .5, 'a_over_t': .81}]:
            with self.assertRaises(HeavyWallUnavailable):
                lookup_f_ref(ratios)
        value, evidence = lookup_f_ref({'t_over_ri': 2*(1+1e-14), 'a_over_c': .5, 'a_over_t': .4})
        self.assertEqual(value, 0.814); self.assertEqual(evidence['evaluated']['t_over_ri'], 2.0)


class EngineTests(unittest.TestCase):
    def test_reference_stress_is_f_ref_times_pressure_and_sif_is_unchanged(self):
        data = heavy()
        result = run(data)
        solution = result['pressure_solution']
        f_ref = lookup_f_ref({'t_over_ri': 1.5, 'a_over_c': .25, 'a_over_t': .4})[0]
        self.assertEqual(f_ref, 1.090)
        self.assertEqual(solution['reference_branch'], 'heavy_wall_9c14')
        self.assertEqual(solution['reference_stress']['f_ref'], f_ref)
        self.assertAlmostEqual(solution['reference_stress']['sigma_ref'], f_ref*275/1000, places=12)
        self.assertAlmostEqual(result['lr'], f_ref*275/38000, places=14)
        self.assertNotIn('Ms', [row['symbol'] for row in result['trace']])
        self.assertIn('F_ref', [row['symbol'] for row in result['trace']])
        # The SIF does not depend on the reference-stress branch.
        v = data['inputs']; q = 1+1.464*(v['depth']/v['half_length'])**1.65
        point = result['points'][0]
        expected = equation_9b_187(275, v['inside_radius'], v['thickness'], v['depth'], q, point['gi'])[0]
        self.assertAlmostEqual(point['kp'], expected*.001, places=12)

    def test_units_scaling_and_linearity(self):
        base = run(heavy())
        si = run(to_si(heavy()))
        self.assertAlmostEqual(si['lr'], base['lr'], places=12)
        scaled = run(heavy(r=37.0))
        self.assertAlmostEqual(scaled['lr'], base['lr'], places=12)
        for a, b in zip(scaled['points'], base['points']):
            self.assertAlmostEqual(a['kp'], b['kp']*math.sqrt(3.7), places=9)
        doubled = heavy(); doubled['inputs']['pressure'] = 550
        self.assertAlmostEqual(run(doubled)['lr'], 2*base['lr'], places=14)

    def test_branch_boundaries(self):
        self.assertEqual(run(heavy(t_over_ri=1))['pressure_solution']['reference_branch'], 'heavy_wall_9c14')
        self.assertEqual(run(heavy(t_over_ri=0.999999))['pressure_solution']['reference_branch'], 'shell_9c85')
        self.assertEqual(run(heavy(t_over_ri=3, a_over_t=0.8, a_over_c=1))['pressure_solution']['reference_stress']['f_ref'], 0.894)
        self.assertEqual(run(heavy(a_over_t=0.2))['pressure_solution']['reference_stress']['f_ref'], 0.927)
        with self.assertRaisesRegex(ValueError, 'a/t = 0.15 is outside Table 9C.2'):
            run(heavy(a_over_t=0.15))
        screening = evaluate_applicability(CalculationRequest.model_validate(heavy(a_over_t=0.15)))
        binding = next(c for c in screening['checks'] if c['id'] == 'coefficient_binding')
        self.assertEqual(binding['status'], 'not_satisfied'); self.assertFalse(screening['calculation_allowed'])

    def test_default_g0_mode_is_unchanged_by_the_heavy_wall_branch(self):
        data = heavy(); data['pressure_sif'] = 'example_g0'; data['pressure_reference'] = 'include_bending'
        result = run(data)
        self.assertNotIn('pressure_solution', result)
        self.assertIn('9C.4', next(r for r in result['trace'] if r['symbol'] == 'Pm')['reference'])


class ArchiveTests(unittest.TestCase):
    def test_report_prints_lookup_and_previous_archive_is_not_upgraded(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory)/'test.sqlite'
            with TestClient(create_app(db)) as client:
                saved = client.post('/api/assessments', json=dict(heavy(), name='Heavy')).json()
                html = client.get('/api/assessments/'+saved['id']+'/report').text
                for text in ('Recorded Table 9C.2 lookup', 'Heavy-wall geometry factor, F_ref (Table 9C.2)',
                             'Reference stress, σref = F_ref·p (9C.124)', '806–810 (table range)', 'Eq. 9C.124 σref = F_ref·p'):
                    self.assertIn(text, html)
                original = json.loads((ROOT/'docs/fixtures/engine-090-register-060-saved-study-response.json').read_text())
                record, _ = Store(db).save_study(original['preview'], record_version='1.0.0', project_id=None, source_study_id=None,
                                                 idempotency_key=str(uuid4()), command_hash='legacy-090-060')
                with patch('backend.ffs.engine._calculate', side_effect=AssertionError('No recalculation')):
                    reopened = client.get('/api/studies/'+record['id']).json()
                    report = client.get('/api/studies/'+record['id']+'/report').text
                self.assertEqual(reopened['preview'], original['preview'])
                self.assertNotIn('Table 9C.2', report)


if __name__ == '__main__':
    unittest.main()
