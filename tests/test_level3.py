"""Level 3 (0.90.0): Method D ductile tearing with Table 9F.3/9F.3M J-R curves and the Level 3 record (9.4.4.1–9.4.4.3)."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest
from backend.ffs.properties import k_from_j
from backend.ffs.tearing import TABLE_9F3, classify, extensions
from test_manual_fad import to_si
from test_pressure_solution import full_pressure

L3 = {'method': 'D', 'uncertainty': 'sensitivity_analysis', 'uncertainty_reference': 'Flaw depth ±20 % and toughness lower bound (test)',
      'documentation': 'Calculation note FFS-001 rev 0 (test)'}


def tearing(**kw):
    return {'table_material': 'generic_cs_1', 'modulus': 27.0e6, 'max_extension': 0.2, 'steps': 5, 'basis': 'Typical CS curve (test)', **kw}


def run(body):
    return calculate(CalculationRequest.model_validate(body))


class TableTests(unittest.TestCase):
    def test_table_9f3_us_and_si_rows_agree(self):
        j_si = 0.17512685   # kJ/m² per in·lb/in²
        for key, (_, us, si) in TABLE_9F3.items():
            self.assertAlmostEqual(us[0], si[0]*9/5 + 32, delta=1.5, msg=key)
            self.assertAlmostEqual(us[1]*25.4, si[1], delta=0.6, msg=key)
            self.assertAlmostEqual(us[2]*j_si, si[2], delta=max(1.0, 0.012*si[2]), msg=key)
            self.assertAlmostEqual(us[3]*j_si/25.4**us[4], si[3], delta=max(1.0, 0.012*si[3]), msg=key)   # C_R with the n_R length power
            self.assertEqual(us[4], si[4])
        self.assertEqual(TABLE_9F3['generic_cs_1'][1], (550, 1.0, 350, 1808, 0.277))

    def test_extensions_classification_and_conversion(self):
        from backend.ffs.models import DuctileTearing
        self.assertEqual(extensions(DuctileTearing.model_validate(tearing(increments=[0.05, 0.05, 0.1]))), [0.05, 0.1, 0.2])
        self.assertEqual(len(extensions(DuctileTearing.model_validate(tearing()))), 5)
        self.assertEqual(classify([True, True])[0], 'no_instability'); self.assertEqual(classify([False, False])[0], 'ductile_instability')
        self.assertEqual(classify([False, True, True])[0], 'stable_tearing'); self.assertEqual(classify([True, False])[0], 'instability_after_tearing')
        self.assertAlmostEqual(k_from_j(100, 200000, 0.3, True)**2*1000*(1-0.09), 100*200000, places=4)


class EngineTests(unittest.TestCase):
    def test_method_d_series(self):
        r = run({**full_pressure(), 'ductile_tearing': tearing(), 'level3': L3})
        t = r['ductile_tearing']
        self.assertEqual(len(t['points']), 5); self.assertEqual(t['outcome'], 'no_instability')
        p0 = t['points'][0]
        self.assertAlmostEqual(p0['j_r'], 1808*0.04**0.277, places=6)
        self.assertAlmostEqual(p0['k_mat'], (p0['j_r']*27e6/0.91)**0.5, places=3)
        self.assertAlmostEqual(p0['depth'], full_pressure()['inputs']['depth'] + 0.04); self.assertAlmostEqual(p0['half_length'], full_pressure()['inputs']['half_length'] + 0.04)
        self.assertEqual(r['level3']['method'], 'D'); self.assertIn('C', r['level3']['not_available']); self.assertIn('E', r['level3']['not_available'])
        fixed_length = run({**full_pressure(), 'ductile_tearing': tearing(apply_to_length=False)})
        self.assertEqual(fixed_length['ductile_tearing']['points'][0]['half_length'], full_pressure()['inputs']['half_length'])
        # a low curve and a high load produce instability; a long extension leaves the solution domain and stops the series
        hot = full_pressure(); hot['inputs']['pressure'] *= 2.2
        low = run({**hot, 'ductile_tearing': tearing(jr_source='supplied', table_material=None, jr_c=150, jr_n=0.3)})
        self.assertIn(low['ductile_tearing']['outcome'], ('ductile_instability', 'instability_after_tearing'))
        long = run({**full_pressure(), 'ductile_tearing': tearing(max_extension=1.0, steps=10)})
        self.assertTrue(long['ductile_tearing']['points'][-1].get('blocked')); self.assertIn('solution domain', long['ductile_tearing']['outcome_text'])
        self.assertTrue(any('Method D' in n for n in r['limitations']))

    def test_si_run_matches_us(self):
        us = run({**full_pressure(), 'ductile_tearing': tearing(steps=3)})
        si_body = to_si(full_pressure())
        si = run({**si_body, 'ductile_tearing': tearing(steps=3, modulus=27.0e6*0.006894757, max_extension=0.2*25.4)})
        for a, b in zip(us['ductile_tearing']['points'], si['ductile_tearing']['points']):
            self.assertAlmostEqual(a['kr'], b['kr'], delta=0.02)

    def test_level3_consistency_rules(self):
        with self.assertRaisesRegex(ValueError, 'needs the ductile tearing'):
            run({**full_pressure(), 'level3': L3})
        with self.assertRaisesRegex(ValueError, 'is Method D'):
            run({**full_pressure(), 'ductile_tearing': tearing(), 'level3': {**L3, 'method': 'A'}})
        with self.assertRaisesRegex(ValueError, 'material-specific FAD'):
            run({**full_pressure(), 'level3': {**L3, 'method': 'B'}})
        a = run({**full_pressure(), 'level3': {**L3, 'method': 'A', 'uncertainty': 'partial_safety_factors'}})
        self.assertEqual(a['level3']['uncertainty']['approach'], 'partial_safety_factors')
        with self.assertRaisesRegex(ValueError, 'Table 9F.3 material'):
            CalculationRequest.model_validate({**full_pressure(), 'ductile_tearing': tearing(table_material=None)})
        bare = run(full_pressure())
        self.assertNotIn('ductile_tearing', bare); self.assertNotIn('level3', bare)


class ApiTests(unittest.TestCase):
    def test_saved_run_study_link_and_report(self):
        with tempfile.TemporaryDirectory() as d:
            client = TestClient(create_app(Path(d)/'l3.sqlite'))
            missing = client.post('/api/assessments', json={**full_pressure(), 'name': 'x', 'ductile_tearing': tearing(), 'level3': {**L3, 'study_id': 'nope'}})
            self.assertEqual(missing.status_code, 422); self.assertIn('not a saved study', missing.json()['detail'])
            from test_saved_studies import command
            project = client.post('/api/projects', json={'name': 'P'}).json()
            body, _ = command(project_id=project['id'])
            study = client.post('/api/studies', json=body).json()
            rec = client.post('/api/assessments', json={**full_pressure(), 'name': 'l3', 'ductile_tearing': tearing(), 'level3': {**L3, 'study_id': study['id']}})
            self.assertEqual(rec.status_code, 201, rec.text)
            html = client.get(f"/api/assessments/{rec.json()['id']}/engineering-report").text
            for needle in ('Level 3 Assessment (9.4.4)', 'Ductile Tearing Analysis, Level 3 Method D', 'Assessment Points (Figure 9.20)', 'Table 9F.3 · Generic CS-1',
                           'Method C', 'Annex 9G', study['id'], 'no instability'):
                self.assertIn(needle, html)
            client.close()


if __name__ == '__main__':
    unittest.main()
