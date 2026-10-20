"""Annex 9B.1–9B.2 and 9C.1–9C.2: stress distributions, surface correction factors, load ratio and collapse (0.98.4; PDF 525–528, 773–780, 817)."""
import json
import math
from pathlib import Path
import tempfile
import unittest
import uuid

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs import stress_analysis as sa
from backend.ffs.coverage import coverage_export
from backend.ffs.fad import fad_ordinate
from backend.ffs.models import StressAnalysisRequest
from backend.ffs.sphere import mt_sphere
from backend.ffs.through_wall import folias_mt


def request(**values):
    return StressAnalysisRequest.model_validate({'unit_system': 'US', **values})


class DistributionTests(unittest.TestCase):
    def test_eqs_9b_1_and_9b_2_integrate_a_linear_profile_exactly(self):
        # σ(x) = a + b·x/t: Eq. 9B.1 gives a + b/2 and Eq. 9B.2 gives −b/2 (the Eq. 9B.4/9B.5 values of a linear distribution).
        a, b, t = 120.0, -40.0, 2.5
        points = [[x, a + b*x/t] for x in (0, 0.5, 1.0, 1.75, 2.5)]
        r = sa.membrane_bending_from_points(points, t)
        self.assertAlmostEqual(r['membrane'], a + b/2, places=12)
        self.assertAlmostEqual(r['bending'], -b/2, places=12)
        self.assertEqual(r['equations'], ['9B.1', '9B.2'])
        with self.assertRaisesRegex(ValueError, 'span the wall'):
            sa.membrane_bending_from_points([[0, 1], [2.0, 1]], t)
        with self.assertRaisesRegex(ValueError, 'distinct'):
            sa.membrane_bending_from_points([[0, 1], [1, 2], [1, 3], [t, 1]], t)

    def test_eqs_9b_4_and_9b_5_equal_the_analytical_integrals_of_eq_9b_3(self):
        coefficients = [50.0, -30.0, 12.0, 7.0, -3.0]
        pm, pb = sa.equivalent_membrane_bending(coefficients)
        self.assertAlmostEqual(pm, 50 - 15 + 4 + 7/4 - 3/5, places=12)                        # Eq. 9B.4
        self.assertAlmostEqual(pb, -(-15 + 6 + 63/20 - 18/15), places=12)                    # Eq. 9B.5
        im, ib = sa.polynomial_integrals(coefficients)
        self.assertAlmostEqual(im, pm, places=12); self.assertAlmostEqual(ib, pb, places=12)
        # A fine trapezoidal integration of the polynomial converges to the same values (Eqs. 9B.1/9B.2 of Eq. 9B.3).
        t, n = 3.0, 4000
        points = [[t*i/n, sa.polynomial_value(coefficients, i/n)] for i in range(n + 1)]
        r = sa.membrane_bending_from_points(points, t)
        self.assertAlmostEqual(r['membrane'], pm, places=6); self.assertAlmostEqual(r['bending'], pb, places=5)

    def test_eq_9b_6_and_eq_9b_7(self):
        c = [10.0, 5.0, 0.0, 0.0, 0.0]
        value = sa.net_section_distribution(c, sigma5=8.0, sigma6=-4.0, x_over_t=0.5, xg=1.0, yg=2.0, inside_radius=9.0, thickness=1.0)
        self.assertAlmostEqual(value, 12.5 + 8*2/10 - 4*1/10, places=12)                     # Eq. 9B.6
        self.assertAlmostEqual(sa.misalignment_bending(100.0, 0.3), 30.0, places=12)          # Eq. 9B.7

    def test_profile_block_points_fit_and_polynomial(self):
        t = 1.0
        points = [[0, 100], [0.25, 70], [0.5, 40], [0.75, 20], [1, 10]]
        r = sa.stress_profile(request(profile={'thickness': t, 'points': points, 'net_section': {'inside_radius': 10, 'sigma5': 3, 'yg': 11},
                                               'misalignment_rb': 0.2}).profile)
        self.assertAlmostEqual(r['integrated']['membrane'], 46.25, places=12)
        self.assertIn('fit', r); self.assertEqual(r['fit']['max_abs_error'] < 1e-9, True)
        self.assertEqual(r['equations'], ['9B.1', '9B.2', '9B.3', '9B.4', '9B.5', '9B.6', '9B.7'])
        self.assertAlmostEqual(r['net_section']['value'], sa.polynomial_value(r['fit']['coefficients'], 0.0) + 3*11/11, places=9)
        self.assertAlmostEqual(r['misalignment']['bending'], 0.2*46.25, places=12)
        few = sa.stress_profile(request(profile={'thickness': t, 'points': [[0, 100], [1, 0]]}).profile)
        self.assertNotIn('fit', few); self.assertTrue(any('Fewer than five' in n for n in few['notes']))
        poly = sa.stress_profile(request(profile={'kind': 'polynomial', 'thickness': t, 'coefficients': [100, -90, 0, 0, 0]}).profile)
        self.assertAlmostEqual(poly['membrane'], 55, places=12); self.assertAlmostEqual(poly['bending'], 45, places=12)
        self.assertEqual(len(poly['samples']), 11)
        with self.assertRaisesRegex(ValueError, 'Eq. 9B.6 needs'):
            sa.stress_profile(request(profile={'thickness': t, 'points': [[0, 1], [1, 1]], 'net_section': {'inside_radius': 10}}).profile)
        with self.assertRaisesRegex(Exception, 'five coefficients'):
            request(profile={'kind': 'polynomial', 'thickness': t, 'coefficients': [1, 2]})


class SurfaceCorrectionTests(unittest.TestCase):
    def test_through_wall_factors_against_the_printed_forms(self):
        lam = 2.0
        self.assertAlmostEqual(sa.mt_cylinder_longitudinal(lam, 'fit'), math.sqrt((1.02 + 0.4411*4 + 0.006124*16)/(1 + 0.02642*4 + 1.533e-6*16)), places=14)  # 9C.8
        self.assertEqual(sa.mt_cylinder_longitudinal(lam, 'fit'), folias_mt(lam))
        self.assertAlmostEqual(sa.mt_cylinder_longitudinal(lam, 'approximate'), math.sqrt(1 + 0.3797*4 - 0.001236*16), places=14)   # 9C.9
        self.assertAlmostEqual(sa.mt_cylinder_longitudinal(10.0, 'approximate'), 0.01936*100 + 3.3, places=14)                    # 9C.10
        self.assertAlmostEqual(sa.mt_cylinder_longitudinal(lam, 'upper_bound'), math.sqrt(1 + 0.4845*4), places=14)               # 9C.11
        self.assertAlmostEqual(sa.mt_cylinder_circumferential(lam), math.sqrt((1.0078 + 0.10368*4 + 3.7894e-4*16)/(1 + 0.021979*4 + 1.5742e-6*16)), places=14)  # 9C.14
        self.assertAlmostEqual(sa.mt_sphere_approximate(lam), math.sqrt(1 + 0.427*4 + 0.00666*8), places=14)                      # 9C.16
        self.assertAlmostEqual(sa.shell_parameter(2.0, 60.0, 1.0), 1.818*2/math.sqrt(60), places=14)                              # 9C.7
        self.assertAlmostEqual(sa.shell_parameter_depth(2.0, 60.0, 0.5), 1.818*2/math.sqrt(30), places=14)                         # 9C.19
        # Continuity of the approximate expression at λ = 9.1 is not claimed by the source; the two branches are printed as given.
        self.assertEqual(sa.mt_cylinder_longitudinal(9.1, 'approximate'), math.sqrt(1 + 0.3797*9.1**2 - 0.001236*9.1**4))

    def test_surface_crack_factors(self):
        mt = 1.3
        self.assertAlmostEqual(sa.ms_local(0.4, mt, 0.85), (1 - 0.85*0.4/mt)/(1 - 0.85*0.4), places=14)                              # 9C.17
        self.assertAlmostEqual(sa.ms_net_section(0.4, mt), 1/(1 - 0.4 + 0.4/mt), places=14)                                          # 9C.18
        self.assertAlmostEqual(sa.ms_net_section(0.4, mt, 'elliptical'), 1/(1 - 0.4*math.pi/4 + 0.4*math.pi/4/mt), places=14)        # 9C.20
        self.assertAlmostEqual(sa.ms_net_section_areas(2.0, 5.0, mt), 1/(1 - 0.4 + 0.4/mt), places=14)                                # 9C.21
        self.assertEqual(sa.ms_net_section_areas(2.0, 5.0, mt), sa.ms_net_section(0.4, mt))
        with self.assertRaises(ValueError):
            sa.ms_local(0.5, mt, 1.2)
        with self.assertRaises(ValueError):
            sa.ms_net_section_areas(5.0, 5.0, mt)

    def test_shell_block_matches_the_engine_and_sphere_inline_forms(self):
        ri, t, c, a = 60.0, 1.0, 2.0, 0.5
        r = sa.surface_correction(request(shell={'inside_radius': ri, 'thickness': t, 'half_length': c, 'depth': a}).shell)
        lam_a = 1.818*c/math.sqrt(ri*a)
        mt = math.sqrt((1.02 + 0.4411*lam_a**2 + 0.006124*lam_a**4)/(1 + 0.02642*lam_a**2 + 1.533e-6*lam_a**4))
        self.assertAlmostEqual(r['surface']['net_section']['value'], 1/(1 - a/t + (a/t)/mt), places=14)   # engine.py line: ms = 1/(1-a/t+(a/t)/mt)
        self.assertEqual(r['surface']['recommended'], 'net_section'); self.assertEqual(r['surface']['ms'], r['surface']['net_section']['value'])
        self.assertTrue(r['through_wall']['general']['inside']['available']); self.assertIn('9C.13', r['equations'])
        sphere = sa.surface_correction(request(shell={'component': 'sphere', 'inside_radius': 60, 'thickness': 1, 'half_length': 3, 'depth': 0.6}).shell)
        self.assertEqual(sphere['through_wall']['fit']['value'], mt_sphere(sphere['lambda']))
        alpha = 0.6
        self.assertAlmostEqual(sphere['surface']['net_section']['value'], 1/(1 - alpha + alpha/mt_sphere(sphere['surface']['lambda_a'])), places=14)  # sphere.py 9C.18
        self.assertIn('9C.16', sphere['equations'])
        circ = sa.surface_correction(request(shell={'component': 'cylinder_circumferential', 'inside_radius': 10, 'thickness': 1, 'half_length': 2}).shell)
        self.assertEqual(circ['through_wall']['fit']['equation'], '9C.14'); self.assertNotIn('surface', circ)
        self.assertIn('Gp is not tabulated', circ['through_wall']['general']['inside'].get('note', ''))
        deep = sa.surface_correction(request(shell={'inside_radius': ri, 'thickness': t, 'half_length': c, 'depth': 0.8}).shell)
        self.assertIn('above a/t = 0.5', deep['surface']['comparison'])
        with self.assertRaisesRegex(ValueError, 'a < t'):
            sa.surface_correction(request(shell={'inside_radius': ri, 'thickness': t, 'half_length': c, 'depth': 1.0}).shell)


class CollapseTests(unittest.TestCase):
    def test_load_ratio_equations(self):
        self.assertAlmostEqual(sa.load_ratio(19000, 38000), 0.5, places=14)                                  # 9C.25
        self.assertAlmostEqual(sa.reference_stress_from_loads(300, 500, 38000), 38000*0.6, places=12)      # 9C.24/9C.26
        r = sa.collapse_block(request(collapse={'yield_strength': 38000, 'load': 300, 'yield_load': 500}).collapse)
        self.assertAlmostEqual(r['lr'], 0.6, places=14); self.assertAlmostEqual(r['load_ratio_from_loads'], 0.6, places=14)
        self.assertEqual(r['equations'], ['9C.24', '9C.26', '9C.25'])
        with self.assertRaisesRegex(ValueError, 'reference stress'):
            sa.collapse_block(request(collapse={'yield_strength': 38000}).collapse)

    def test_figure_9c_1_zones(self):
        b = sa.zone_boundaries(1.5)
        self.assertAlmostEqual(b['zone_1_slope'], fad_ordinate(0.32)/0.32, places=14)
        self.assertAlmostEqual(b['zone_3_slope'], fad_ordinate(1.5)/1.5, places=14)
        self.assertAlmostEqual(fad_ordinate(1.5), 0.2, delta=0.01)        # the figure's Zone 3 ray ends near Kr = 0.2 at Lr(max) = 1.5
        self.assertEqual(sa.fad_zone(0.9, 0.2, 1.5)['zone'], 1)
        self.assertEqual(sa.fad_zone(0.5, 0.8, 1.5)['zone'], 2)
        self.assertEqual(sa.fad_zone(0.1, 1.4, 1.5)['zone'], 3)
        self.assertEqual(sa.fad_zone(0.5, 0.0, 1.0)['zone'], 1)
        inside = sa.fad_zone(0.5, 0.8, 1.0); outside = sa.fad_zone(0.95, 0.8, 1.0)
        self.assertTrue(inside['acceptable']); self.assertFalse(outside['acceptable'])
        self.assertAlmostEqual(inside['plasticity_enhancement'], 1 - fad_ordinate(0.8), places=14)
        self.assertFalse(sa.fad_zone(0.1, 1.2, 1.0)['acceptable'])
        with self.assertRaises(ValueError):
            sa.fad_zone(-0.1, 0.5, 1.0)

    def test_collapse_type_and_structural_cutoff(self):
        self.assertEqual(sa.collapse_type('RPSCE1')['type'], 'local')
        self.assertEqual(sa.collapse_type('KPSCE1')['solution'], 'RPSCE1')
        self.assertEqual(sa.collapse_type('RBSC')['type'], 'net_section')
        self.assertEqual(sa.collapse_type('RCSCLE1')['type'], 'depends_on_ms')
        self.assertEqual(sa.collapse_type('RCTCL')['type'], 'net_section')
        with self.assertRaisesRegex(ValueError, 'No collapse classification'):
            sa.collapse_type('RXYZ')
        inventory = {r['source_id'] for r in coverage_export()['entries'] if r['kind'] == 'solution' and r['area'] == '9C'}
        self.assertEqual(set(sa.COLLAPSE_TYPES), inventory)
        self.assertAlmostEqual(sa.structural_cutoff(8, 10), 0.8, places=14)
        r = sa.collapse_block(request(collapse={'yield_strength': 38000, 'sigma_ref': 34200, 'kr': 0.6, 'lr_max': 1.0, 'solution': 'RCTCL',
                                                 'gross_collapse_load': 8, 'cracked_section_collapse_load': 10}).collapse)
        self.assertAlmostEqual(r['lr'], 0.9, places=12)
        self.assertTrue(r['structural_cutoff']['governs']); self.assertTrue(any('exceeds the structural cut-off' in n for n in r['notes']))
        self.assertEqual(r['zone']['zone'], 2); self.assertEqual(r['collapse_type']['type'], 'net_section')


class TableAndApiTests(unittest.TestCase):
    def test_table_9b_1_matches_the_inventory_pairs_and_clauses(self):
        table = sa.solution_index()
        rows = table['rows']
        self.assertEqual(len(rows), 55)
        solutions = {r['source_id']: r for r in coverage_export()['entries'] if r['kind'] == 'solution'}
        coded = [r for r in rows if r['sif_solution']]
        self.assertEqual(len(coded), 50)
        for row in coded:
            with self.subTest(code=row['sif_solution']):
                k, r = solutions[row['sif_solution']], solutions[row['reference_stress_solution']]
                self.assertEqual(k['parent_clause'], row['sif_clause']); self.assertEqual(r['parent_clause'], row['reference_stress_clause'])
                self.assertEqual(k['paired_solution'], row['reference_stress_solution'])
        self.assertEqual({r['sif_solution'] for r in coded} | {'KNCC'}, {c for c in solutions if c.startswith('K')})
        general = [r for r in rows if not r['sif_solution']]
        self.assertEqual([r['sif_clause'] for r in general], ['9B.7', '9B.8.3', '9B.10', '9B.12.2', '9B.13'])
        raw = Path('backend/ffs/data/table_9b_1_2021.json').read_bytes()
        import hashlib
        self.assertEqual(hashlib.sha256(raw).hexdigest(), sa.TABLE_9B_1[1])

    def test_guidance_covers_the_general_clauses(self):
        for clause in ('9B.1.1', '9B.1.2', '9B.1.3', '9B.1.4', '9B.1.5', '9B.2.1.1', '9B.2.1.2', '9B.2.1.3', '9B.2.2.1', '9B.2.2.2', '9B.2.2.5',
                       '9B.2.3.1', '9B.2.3.2', '9C.1.1', '9C.1.2', '9C.1.3', '9C.1.4', '9C.1.5', '9C.1.6', '9C.2.1.1', '9C.2.1.2', '9C.2.1.3',
                       '9C.2.2.1', '9C.2.2.2', '9C.2.2.5', '9C.2.3.1', '9C.2.4.2', '9C.2.5.1', '9C.2.5.3', '9C.2.5.4'):
            self.assertIn(clause, sa.GUIDANCE)
        from backend.ffs.solution_guide import guide
        g = guide({'component': 'cylinder', 'crack': 'surface', 'orientation': 'longitudinal', 'extent': 'semi_elliptical', 'surface': 'inside',
                   'loading': 'pressure', 'weld': 'seam'})
        self.assertEqual([x['clause'] for x in g['general']][:4], ['9B.1.2', '9B.1.3', '9B.1.4', '9B.1.5'])

    def test_api_and_tool_run_save(self):
        with tempfile.TemporaryDirectory() as directory:
            with TestClient(create_app(Path(directory)/'test.sqlite')) as client:
                body = request(profile={'kind': 'polynomial', 'thickness': 1, 'coefficients': [100, -90, 0, 0, 0]},
                               shell={'inside_radius': 60, 'thickness': 1, 'half_length': 2, 'depth': 0.5},
                               collapse={'yield_strength': 38000, 'sigma_ref': 19000, 'kr': 0.4, 'solution': 'RCSCLE1'}).model_dump()
                ok = client.post('/api/stress-analysis', json=body)
                self.assertEqual(ok.status_code, 200, ok.text)
                data = ok.json()
                self.assertEqual(data['disposition'], 'not_evaluated'); self.assertEqual(data['stress_analysis_version'], '1.0.0')
                self.assertEqual(data['collapse']['zone']['zone'], 2); self.assertIn('fingerprint', data)
                self.assertEqual(data['equations'][:5], ['9B.3', '9B.4', '9B.5', '9B.1', '9B.2'])
                self.assertEqual(client.post('/api/stress-analysis', json={'unit_system': 'US'}).status_code, 422)
                project = client.post('/api/projects', json={'name': 'SA'}).json()
                saved = client.post('/api/tool-runs', json={'tool': 'stress_analysis', 'request': body, 'title': 'sa', 'project_id': project['id'],
                                                            'expected_fingerprint': data['fingerprint'], 'idempotency_key': str(uuid.uuid4())})
                self.assertEqual(saved.status_code, 201, saved.text)
                record = client.get(f"/api/tool-runs/{saved.json()['id']}").json()
                self.assertEqual(record['tool'], 'stress_analysis')
                self.assertEqual(client.get('/api/development').json()['versions']['stress_analysis_calculator'], '1.0.0')
                report = client.get(f"/api/tool-runs/{saved.json()['id']}/report")
                self.assertEqual(report.status_code, 200); self.assertIn('9C.18', report.text)


if __name__ == '__main__':
    unittest.main()
