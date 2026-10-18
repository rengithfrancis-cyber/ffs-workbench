"""PE review of the fillet-weld report (annotated PDF, 2026-10-17): the 9B.12.2 tee-junction route, the Annex 9F upper-shelf and
austenitic toughness estimates, the explicit STEP 9 secondary/residual term and the STEP 10 constraint statement (0.80.0)."""
import math
import re
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.engine import calculate, request_record
from backend.ffs.models import AusteniticTableToughness, CalculationRequest, UpperShelfCharpyToughness
from backend.ffs.properties import estimated_toughness, k_from_j
from test_pressure_solution import full_pressure
import test_fillet_engine as fw
import test_plate_engine as plt
import test_sphere_engine as sph
import test_circumferential_engine as circ

TEE = {'junction': 'flat_plate', 'weld_description': '6 mm fillet weld, 1 in attachment on a 1 in plate', 'stress_basis': 'FE analysis of the uncracked junction with the weld geometry',
       'stiffness_note': 'Shallow crack; junction stiffness unaffected'}


class TeeJunctionRouteTests(unittest.TestCase):
    def test_plate_route_records_the_general_solution(self):
        r = plt.run(plt.BRANCHES['semi membrane pin'], tee_junction=TEE)
        gs = r['general_solution']
        self.assertEqual((gs['clause'], gs['junction'], gs['solution_used']), ('9B.12.2(a)', 'flat_plate', r['method']))
        self.assertIn('KPSCE3', gs['solutions_listed']); self.assertIn('stiffness', r['limitations'][-1])
        body = plt.body(plt.BRANCHES['semi membrane pin'], tee_junction=TEE)
        self.assertEqual(request_record(CalculationRequest(**body))['tee_junction']['junction'], 'flat_plate')
        self.assertNotIn('tee_junction', request_record(CalculationRequest(**plt.body(plt.BRANCHES['semi membrane pin']))))

    def test_sphere_and_circumferential_routes(self):
        r = sph.run(next(iter(sph.BRANCHES.values())), tee_junction={**TEE, 'junction': 'sphere'})
        self.assertEqual(r['general_solution']['clause'], '9B.12.2(d)')
        c = circ.run({**circ.EX_9_7, 'tee_junction': {**TEE, 'junction': 'circumferential_cylinder'}})
        self.assertEqual(c['general_solution']['clause'], '9B.12.2(c)')

    def test_refusals(self):
        opt, inputs = fw.BRANCHES['shallow pin']
        with self.assertRaisesRegex(ValueError, 'replaces KFWSCE1'):
            fw.run(opt, inputs, tee_junction=TEE)
        with self.assertRaisesRegex(ValueError, 'flat-plate tee junction'):
            calculate(CalculationRequest(**{**full_pressure(), 'tee_junction': TEE}))
        from test_manual_fad import payload
        with self.assertRaisesRegex(ValueError, 'uncracked junction'):
            calculate(CalculationRequest(**{**payload(), 'tee_junction': {**TEE, 'junction': 'longitudinal_cylinder'}}))   # example G0 pressure form
        ok = calculate(CalculationRequest(**{**full_pressure(), 'tee_junction': {**TEE, 'junction': 'longitudinal_cylinder'}}))
        self.assertEqual(ok['general_solution']['clause'], '9B.12.2(b)')
        with self.assertRaisesRegex(ValueError, 'sphere tee junction'):
            plt.run(plt.BRANCHES['semi membrane pin'], tee_junction={**TEE, 'junction': 'sphere'})


class ToughnessEstimateTests(unittest.TestCase):
    def test_eq_9f_36(self):
        self.assertAlmostEqual(k_from_j(3840, 28e6, 0.3, False), math.sqrt(3840*28e6/0.91))
        self.assertAlmostEqual(k_from_j(215, 193000, 0.3, True), math.sqrt(215*193000/0.91)/math.sqrt(1000))   # kJ/m² and MPa → MPa√m

    def test_table_9f_2_values_bands_and_interpolation(self):
        base = dict(modulus=28e6, reference_source='mill cert', applicability_note='wrought 304, no degradation')
        for condition, bound, expect in (('wrought', 'mean', 3840), ('wrought', 'lower_bound', 1224), ('gta_weld', 'mean', 2808),
                                         ('gta_weld', 'lower_bound', 1096.8), ('sa_weld', 'mean', 838.8), ('sa_weld', 'lower_bound', 384)):
            with self.subTest(condition=condition, bound=bound):
                k, rec = estimated_toughness(AusteniticTableToughness(condition=condition, bound=bound, **base), {'temperature': 100.0}, False)
                self.assertEqual(rec['j_c'], expect); self.assertAlmostEqual(k, math.sqrt(expect*28e6/0.91))
        k, rec = estimated_toughness(AusteniticTableToughness(condition='wrought', bound='lower_bound', **base), {'temperature': 900.0}, False)
        self.assertEqual(rec['j_c'], 552)
        k, rec = estimated_toughness(AusteniticTableToughness(condition='wrought', bound='mean', **base), {'temperature': (257 + 752)/2}, False)
        self.assertAlmostEqual(rec['j_c'], (3840 + 2400)/2); self.assertIn('interpolation', rec['band_basis'])
        si = dict(modulus=193000, reference_source='s', applicability_note='n')
        k, rec = estimated_toughness(AusteniticTableToughness(condition='gta_weld', bound='lower_bound', **si), {'temperature': 100*9/5 + 32}, True)
        self.assertEqual(rec['j_c'], 192); self.assertEqual(rec['temperature_unit'], '°C')
        with self.assertRaisesRegex(ValueError, 'no submerged-arc'):
            estimated_toughness(AusteniticTableToughness(condition='sa_weld', **base), {'temperature': 800.0}, False)
        with self.assertRaisesRegex(ValueError, 'outside'):
            estimated_toughness(AusteniticTableToughness(condition='wrought', **base), {'temperature': -40.0}, False)

    def test_upper_shelf_charpy_option_a(self):
        base = dict(modulus=29e6, reference_source='CVN report', applicability_note='upper shelf at 70 °F')
        k, rec = estimated_toughness(UpperShelfCharpyToughness(cv_upper_shelf=60, correlation='lower_bound', **base), {'temperature': 70.0}, False)
        self.assertAlmostEqual(rec['j1mm'], 4.482*60**1.28); self.assertAlmostEqual(rec['j_crit'], 0.7*rec['j1mm'])
        self.assertAlmostEqual(k, math.sqrt(rec['j_crit']*29e6/0.91)); self.assertEqual(rec['equations'], ['9F.89', '9F.90', '9F.36'])
        k, rec = estimated_toughness(UpperShelfCharpyToughness(cv_upper_shelf=60, correlation='median', **base), {'temperature': 70.0}, False)
        self.assertAlmostEqual(rec['j1mm'], 6.248*60**1.28); self.assertEqual(rec['equations'][0], '9F.87')
        k, rec = estimated_toughness(UpperShelfCharpyToughness(cv_upper_shelf=80, correlation='median', modulus=200000, reference_source='s', applicability_note='n'), {'temperature': 70.0}, True)
        self.assertAlmostEqual(rec['j1mm'], 0.74*80**1.28); self.assertEqual(rec['equations'][0], '9F.86'); self.assertEqual(rec['j_unit'], 'kJ/m²')

    def test_modes_resolve_in_a_calculation(self):
        body = full_pressure()
        body['material'] = {'mode': 'austenitic_table', 'condition': 'wrought', 'bound': 'lower_bound', 'modulus': 28e6, 'reference_source': 's', 'applicability_note': 'n'}
        r = calculate(CalculationRequest(**body))
        self.assertEqual(r['material']['mode'], 'austenitic_table'); self.assertAlmostEqual(r['material']['toughness'], math.sqrt(1224*28e6/0.91), places=3)
        body['material'] = {'mode': 'upper_shelf_charpy', 'cv_upper_shelf': 60, 'modulus': 29e6, 'reference_source': 's', 'applicability_note': 'n'}
        r = calculate(CalculationRequest(**body))
        self.assertEqual(r['material']['correlation'], 'lower_bound'); self.assertGreater(r['material']['toughness'], 100000)
        with self.assertRaises(ValidationError):
            CalculationRequest(**{**body, 'material': {'mode': 'austenitic_table', 'condition': 'cast'}})


class ReportStatementTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = TestClient(create_app(Path(self.tmp.name)/'pe.sqlite'))

    def tearDown(self):
        self.client.close(); self.tmp.cleanup()

    def report(self, body, name):
        saved = self.client.post('/api/assessments', json={**body, 'name': name})
        self.assertEqual(saved.status_code, 201, saved.text)
        return self.client.get(f"/api/assessments/{saved.json()['id']}/engineering-report").text

    def test_step_9_states_ksr_when_nothing_is_recorded_and_step_10_states_the_choice(self):
        opt, inputs = fw.BRANCHES['shallow pin']
        html = self.report(fw.body(opt, dict(inputs, residual_stress=0)), 'FW-zero')
        self.assertIn('no residual or secondary stress is recorded for this run', html)
        self.assertIn('Crack-tip constraint, selected by the user on Method & coefficients', html)
        self.assertIn('plane strain (Eq. 9.13, 1/(6π))', html); self.assertIn('plane stress (Eq. 9.14, 1/(2π))', html)
        self.assertIn('worked equations reproduced from the record', html)
        cyl = self.report(dict(full_pressure(), inputs=dict(full_pressure()['inputs'], residual_stress=0)), 'CYL-zero')
        self.assertIn('no residual or secondary stress is recorded for this run', cyl)
        self.assertIn('worked equations reproduced from the record', cyl)

    def test_report_prints_the_tee_junction_route_and_the_new_toughness_bases(self):
        body = plt.body(plt.BRANCHES['semi membrane pin'], tee_junction=TEE)
        body['material'] = {'mode': 'austenitic_table', 'condition': 'gta_weld', 'bound': 'lower_bound', 'modulus': 28e6, 'reference_source': 'Table 9F.2', 'applicability_note': '316L GTA weld'}
        html = self.report(body, 'TEE')
        for needle in ('Tee-junction fillet weld, 9B.12.2 general solution', '9B.12.2(a) flat plate', 'FE analysis of the uncracked junction',
                       'Fracture Toughness of Austenitic Stainless Steel – 9F.4.12', 'Table 9F.2: gta weld, lower bound', '(9F.36)', 'worked equations reproduced from the record'):
            self.assertIn(needle, html)
        body['material'] = {'mode': 'upper_shelf_charpy', 'cv_upper_shelf': 60, 'modulus': 29e6, 'reference_source': 'CVN', 'applicability_note': 'upper shelf'}
        html = self.report(body, 'TEE-US')
        self.assertIn('9F.4.4.2 Option A', html); self.assertIn('J<sub>crit</sub> = 0.7·J<sub>1mm</sub>', html)
        saved = self.client.get('/api/assessments').json()
        self.assertTrue(all(r['name'] in ('TEE', 'TEE-US') for r in saved))


if __name__ == '__main__':
    unittest.main()
