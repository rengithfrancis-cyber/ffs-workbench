"""0.99.14 (EDR-H53): the Part 9 Level 2 and FAD equations mapped to the code (Eqs. 9.11–9.18, 9.22) and checked independently from the
printed forms (PDF 470–471, 515); the Figure 9.19 note 4 alternative curve, Eq. 9.23; the Figure 9.20 tearing locus in the report."""
import copy
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.fad import fad_ordinate, fad_ordinate_923
from backend.ffs.interaction_table import lookup_xi
from backend.ffs.models import CalculationRequest
from test_pressure_solution import full_pressure


def run(body):
    return calculate(CalculationRequest.model_validate(body))


def trace(result, symbol):
    return next(r['value'] for r in result['trace'] if r['symbol'] == symbol)


class LevelTwoEquationTests(unittest.TestCase):
    def test_eqs_9_11_to_9_18_by_hand_at_both_points(self):
        d = full_pressure()
        r = run(d)
        i = d['inputs']
        ys = i['yield_strength']
        # Eq. 9.11: Lr = σref/σys (the trace reports σref in ksi for US).
        self.assertAlmostEqual(r['lr'], trace(r, 'σref')*1000/ys, places=12)
        for p, point in zip(r['fad']['points'], r['points']):
            length = i['depth'] if p['position'] == 'base' else i['half_length']
            kp, ksr = point['kp']*1000, point['k_sr']*1000                                   # ksi√in → psi√in
            divisor = 6 if p['constraint'] == 'plane_strain' else 2
            a_eff = length + (ksr/ys)**2/(divisor*math.pi)                                     # Eqs. 9.13 / 9.14
            phi0 = (a_eff/length)**0.5                                                         # Eq. 9.12
            kj = phi0*ksr                                                                      # Eq. 9.15
            x = kj*r['lr']/kp                                                                  # Eq. 9.16
            xi = lookup_xi(r['lr'], x)['xi']                                                   # Table 9.3 (data checked elsewhere)
            phi = phi0*xi                                                                      # Eq. 9.17
            kr = (kp + phi*ksr)/i['toughness']                                                 # Eq. 9.18
            with self.subTest(position=p['position']):
                self.assertAlmostEqual(p['phi0'], phi0, places=12)
                self.assertAlmostEqual(p['kj'], kj/1000, places=9)
                self.assertAlmostEqual(p['x'], x, places=12)
                self.assertAlmostEqual(p['phi'], phi, places=12)
                self.assertAlmostEqual(p['kr'], kr, places=12)

    def test_eq_9_22_printed_form(self):
        for lr in (0.0, 0.3, 0.7, 1.0, 1.25, 1.8):
            self.assertAlmostEqual(fad_ordinate(lr), (1 - 0.14*lr**2)*(0.3 + 0.7*math.exp(-0.65*lr**6)), places=15)
        self.assertEqual(fad_ordinate(0.0), 1.0)
        self.assertAlmostEqual(fad_ordinate(1.0), 0.86*(0.3 + 0.7*math.exp(-0.65)), places=15)


class AlternativeCurveTests(unittest.TestCase):
    def test_eq_9_23_with_lr_max_one(self):
        self.assertEqual(fad_ordinate_923(0.0), 1.0)
        self.assertEqual(fad_ordinate_923(1.0), 0.0)
        for lr in (0.2, 0.5, 0.9):
            self.assertAlmostEqual(fad_ordinate_923(lr), (1 - lr**2.5)**0.2, places=15)
            self.assertLess(fad_ordinate_923(lr), 1.0)
        d = full_pressure()
        base = run(d)
        d['fad'] = {**d['fad'], 'curve': 'eq_9_23'}
        alt = run(d)
        self.assertEqual(alt['fad']['curve'], 'eq_9_23')
        self.assertIn('Eq. 9.23', alt['fad']['curve_reference'])
        self.assertAlmostEqual(alt['fad']['kr_limit'], (1 - alt['lr']**2.5)**0.2, places=15)
        self.assertEqual([p['kr'] for p in alt['fad']['points']], [p['kr'] for p in base['fad']['points']])   # only the envelope changes
        for p in alt['fad']['points']:
            self.assertEqual(p['within_envelope'], p['kr'] <= alt['fad']['kr_limit'])
        self.assertNotIn('curve', CalculationRequest.model_validate(full_pressure()).model_dump()['fad'])        # earlier records keep their shape

    def test_eq_9_23_refusals(self):
        d = full_pressure()
        d['fad'] = {**d['fad'], 'curve': 'eq_9_23', 'lr_max_basis': 'c_mn', 'cutoff_source': 'C-Mn plate (test)'}
        with self.assertRaisesRegex(ValueError, 'only when Lr,max = 1.0'):
            run(d)
        d = full_pressure(); d['fad'] = {**d['fad'], 'curve': 'eq_9_23', 'lr_max': 0.9}
        with self.assertRaisesRegex(ValueError, 'only when Lr,max = 1.0'):
            run(d)

    def test_eq_9_23_in_the_engineering_report(self):
        d = full_pressure(); d['fad'] = {**d['fad'], 'curve': 'eq_9_23'}
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'r.sqlite'))
            rec = client.post('/api/assessments', json={**d, 'name': 'Eq 9.23'}).json()
            html = client.get(f"/api/assessments/{rec['id']}/engineering-report").text
            client.close()
        self.assertIn('Eq. 9.23, Figure 9.19 note 4', html)
        self.assertIn('FAD curve: Part 9 Eq. 9.23', html)


HEADINGS = ('9.1', '9.2', '9.3', '9.3.1', '9.3.2', '9.3.3', '9.3.4', '9.3.5', '9.3.7', '9.4', '9.4.1', '9.5', '9.5.1', '9.6', '9.7')


class HeadingTests(unittest.TestCase):
    def test_part9_headings_are_references_to_mapped_sub_items(self):
        """A heading with no text of its own is a reference entry; its sub-clauses (or, for 9.11/9.12, the tables and figures) carry the
        requirements and each has its own inventory entry."""
        from backend.ffs.coverage import coverage_export
        rows = {r['id']: r for r in coverage_export()['entries']}
        clauses = {r['source_id'] for r in rows.values() if r['area'] == '9' and r['kind'] == 'clause'}
        for h in HEADINGS:
            with self.subTest(heading=h):
                self.assertEqual(rows[f'clause:{h}']['implementation_status'], 'reference_only')
                self.assertTrue([c for c in clauses if c.startswith(h + '.') and c.count('.') == h.count('.') + 1])
        self.assertEqual(len([r for r in rows.values() if r['area'] == '9' and r['kind'] == 'table' and r['source_id'] in ('9.1', '9.2', '9.3')]), 3)
        self.assertGreaterEqual(len([r for r in rows.values() if r['area'] == '9' and r['kind'] == 'figure']), 23)
        for h in ('9.11', '9.12'):
            self.assertEqual(rows[f'clause:{h}']['implementation_status'], 'reference_only')


class TearingLocusTests(unittest.TestCase):
    def test_figure_9_20_locus_is_drawn(self):
        d = {**full_pressure(), 'ductile_tearing': {'table_material': 'generic_cs_1', 'modulus': 27.0e6, 'max_extension': 0.2, 'steps': 4,
                                                    'basis': 'Typical CS curve (test)'},
             'level3': {'method': 'D', 'uncertainty': 'sensitivity_analysis', 'uncertainty_reference': 'test', 'documentation': 'test'}}
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'t.sqlite'))
            rec = client.post('/api/assessments', json={**d, 'name': 'Tearing'}).json()
            html = client.get(f"/api/assessments/{rec['id']}/engineering-report").text
            client.close()
        self.assertIn('Ductile Tearing Locus, Figure 9.20(a)', html)
        self.assertIn('Ductile tearing locus (Figure 9.20)', html)


if __name__ == '__main__':
    unittest.main()
