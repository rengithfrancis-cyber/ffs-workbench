"""Remaining Annex 9F / 9D levers (0.89.0): Master Curve T0 shifts for dynamic loading, crack arrest, hydrogen and temper
embrittlement (9F.4.5–9F.4.7); the 9D.4.2 pressure-test reduction; the Figure 9.19 note 3 cut-off for redundant structures."""
import copy
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest
from backend.ffs.t0_shifts import (J_VINTAGE, arrest_shift, dynamic_shift, fatt_125cr, fatt_225cr_j, fatt_225cr_x, x_bar, j_factor,
                                   zener_hollomon)
from backend.review_flags import review_flags
from test_manual_fad import payload, to_si
from test_master_curve import material
from test_pressure_solution import full_pressure
import test_fillet_engine as fw


def run(data):
    return calculate(CalculationRequest.model_validate(data))


def c_to_f(c):
    return c*9/5 + 32


class EquationTests(unittest.TestCase):
    """SI and US forms are printed separately; each pair must agree (rendered pages PDF 889–895)."""

    def test_dynamic_and_arrest_shifts_agree_between_unit_systems(self):
        t0c, ys = -20.0, 300.0
        t0f, ysk = c_to_f(t0c), ys/6.894757
        self.assertAlmostEqual(zener_hollomon(t0c, ys, True), 1.78*math.exp(((t0c+273.15)/194)**1.9 + (ys/44.2)**0.37), places=12)
        dc, _ = dynamic_shift(t0c, ys, 1000, 1.0, True); df, _ = dynamic_shift(t0f, ysk, 910, 0.91, False)
        self.assertAlmostEqual(dc, df/1.8, delta=0.2)
        for ni in (None, 2.0):
            ac, eq = arrest_shift(t0c, ys, ni, True); af, _ = arrest_shift(t0f, ysk, ni, False)
            self.assertAlmostEqual(ac, af/1.8, delta=0.05); self.assertEqual(eq, '9F.98' if ni is None else '9F.100')
        self.assertAlmostEqual(arrest_shift(t0c, ys, None, True)[0], math.exp(5.25 - (t0c+273.15)/162.6 + ys/1897.4), places=12)
        with self.assertRaisesRegex(ValueError, 'exceed the quasi-static'):
            dynamic_shift(t0c, ys, 0.5, 1.0, True)

    def test_temper_embrittlement_correlations(self):
        self.assertAlmostEqual(x_bar(0.01, 0.002, 0.01, 0.01), (0.1 + 0.01 + 0.04 + 0.01)*100, places=12)
        self.assertAlmostEqual(j_factor(0.5, 0.25, 0.01, 0.005), 0.75*0.015*10000, places=12)
        self.assertEqual(J_VINTAGE, {'post_1990': 100.0, '1975_1990': 146.0, 'pre_1975': 230.0})   # post-1990: errata 23-879 item 19
        for x in (10, 15, 23, 35):
            self.assertAlmostEqual(c_to_f(fatt_125cr(x, True)), fatt_125cr(x, False), delta=0.05)
        for j in (40, 50, 100, 146, 229, 300):
            self.assertAlmostEqual(c_to_f(fatt_225cr_j(j, True)), fatt_225cr_j(j, False), delta=0.05)
        for x in (5, 10, 15, 22, 23, 30):
            self.assertAlmostEqual(c_to_f(fatt_225cr_x(x, True)), fatt_225cr_x(x, False), delta=0.1)
        self.assertEqual((fatt_225cr_j(50, True), fatt_225cr_j(230, True)), (-30.0, 120.0))


class MasterCurveTests(unittest.TestCase):
    def mc(self, adjustments, **inputs):
        data = payload(); data['inputs'].update(inputs)
        data['material'] = material(t0_adjustments={'basis': 'Rapid depressurisation event, chemistry from MTR (test)', **adjustments})
        return run(data)

    def test_adjustments_lower_the_toughness_and_are_recorded(self):
        base = payload(); base['material'] = material()
        k0 = next(r['value'] for r in run(base)['trace'] if r['symbol'] == 'Kmat')
        dyn = self.mc({'loading_rate': 'dynamic', 'k_rate_dynamic': 910})
        arr = self.mc({'loading_rate': 'arrest'})
        kd = next(r['value'] for r in dyn['trace'] if r['symbol'] == 'Kmat'); ka = next(r['value'] for r in arr['trace'] if r['symbol'] == 'Kmat')
        self.assertLess(kd, k0); self.assertLess(ka, k0)
        rec = dyn['material']['t0_adjustment']
        self.assertEqual((rec['t0_static'], rec['loading_rate']), (0, 'dynamic')); self.assertGreater(rec['t0_used'], 0)
        self.assertEqual(dyn['material']['reference_temperature'], rec['t0_used'])
        self.assertTrue(any('T0 adjusted' in w for w in dyn['limitations']))
        te = self.mc({'temper_embrittlement': {'grade': '2.25cr_1mo_base', 'vintage': 'pre_1975'}})
        step = te['material']['t0_adjustment']['steps'][1]
        self.assertEqual(step['value'], 230.0); self.assertAlmostEqual(step['t0_embrittled'], 248 - 90)
        self.assertEqual(te['material']['t0_adjustment']['t0_used'], 158)
        mild = self.mc({'temper_embrittlement': {'grade': '1.25cr_0.5mo', 'x_bar': 10}})
        self.assertEqual(mild['material']['t0_adjustment']['t0_used'], 0)         # 9F.4.7.1(a): no effect when embrittled T0 is lower
        unknown = self.mc({'temper_embrittlement': {'grade': '1.25cr_0.5mo'}})
        self.assertEqual(unknown['material']['t0_adjustment']['steps'][1]['value'], 35.0)
        weld = self.mc({'temper_embrittlement': {'grade': '2.25cr_1mo_weld', 'vintage': 'post_1990'}})
        self.assertIn('no worse than the base metal', weld['material']['t0_adjustment']['steps'][1]['basis'])

    def test_hydrogen_rules(self):
        low = self.mc({'hydrogen': {'concentration_ppm': 0.5, 'material': 'carbon_or_low_chrome'}})
        self.assertEqual(low['material']['t0_adjustment']['loading_rate'], 'static')
        crmo = self.mc({'hydrogen': {'concentration_ppm': 3, 'material': '2.25cr_1mo'}})
        self.assertEqual(crmo['material']['t0_adjustment']['t0_used'], 90)          # 9F.104
        v = self.mc({'hydrogen': {'concentration_ppm': 3, 'material': '2.25cr_1mo_v'}})
        self.assertEqual(v['material']['t0_adjustment']['t0_used'], 0)
        cs = self.mc({'hydrogen': {'concentration_ppm': 3, 'material': 'carbon_or_low_chrome'}})
        self.assertEqual(cs['material']['t0_adjustment']['loading_rate'], 'arrest')   # 9F.4.6.2(a)(3)
        with self.assertRaisesRegex(ValueError, 'arrest'):
            self.mc({'loading_rate': 'dynamic', 'k_rate_dynamic': 910, 'hydrogen': {'concentration_ppm': 3, 'material': 'carbon_or_low_chrome'}})
        with self.assertRaisesRegex(ValueError, 'data it comes from'):
            self.mc({'hydrogen': {'concentration_ppm': 3, 'material': '2.25cr_1mo', 'alternative_shift': 20}})
        with self.assertRaisesRegex(ValueError, 'stress-intensity rate'):
            self.mc({'loading_rate': 'dynamic'})

    def test_si_and_us_runs_agree(self):
        us = payload(); us['material'] = material(t0_adjustments={'loading_rate': 'arrest', 'basis': 'b'})
        si = to_si(payload()); si['material'] = material(reference_temperature=(0-32)/1.8, t0_adjustments={'loading_rate': 'arrest', 'basis': 'b'})
        tu, ts = run(us)['material']['t0_adjustment']['t0_used'], run(si)['material']['t0_adjustment']['t0_used']
        self.assertAlmostEqual((tu-32)/1.8, ts, delta=0.3)

    def test_record_shape_unchanged_without_adjustments(self):
        data = payload(); data['material'] = material()
        self.assertNotIn('t0_adjustments', CalculationRequest.model_validate(data).model_dump()['material'])
        self.assertNotIn('t0_adjustment', run(data)['material'])


class ResidualAndCutoffTests(unittest.TestCase):
    def fillet(self, pressure_test=None, condition='as_welded'):
        opt, inputs = fw.BRANCHES['shallow pin']
        body = fw.body(opt, inputs)
        res = {'mode': 'annex_9d', 'weld': 'tee_joint', 'tee_member': 'main_plate', 'direction': 'perpendicular', 'condition': condition,
               'yield_strength': 38000, 'source': 'WPS', 'applicability_note': 'as-welded'}
        if pressure_test:
            res['pressure_test'] = pressure_test
        body['stress_profiles'] = {'residual': res, 'secondary': {'mode': 'none'}}
        return body

    def test_pressure_test_reduction(self):
        base = run(self.fillet())
        pt = {'factor': 0.6, 'basis': 'Hydrotest at 1.3 × design, shakedown estimate per Annex O of BS 7910 (test)', 'flaw_timing': 'after_test'}
        red = run(self.fillet(pt))
        b0, r0 = base['stress_profiles']['residual']['coefficients'], red['stress_profiles']['residual']['coefficients']
        for b, r in zip(b0, r0):
            self.assertAlmostEqual(r, 0.6*b, places=6)
        self.assertEqual(red['stress_profiles']['residual']['annex_9d']['pressure_test']['factor'], 0.6)
        self.assertNotIn('pressure_test', base['stress_profiles']['residual']['annex_9d'])
        with self.assertRaisesRegex(ValueError, 'not in combination'):
            run(self.fillet(pt, condition='pwht_uniform'))
        with self.assertRaisesRegex(ValueError, 'present before the pressure test'):
            run(self.fillet({**pt, 'flaw_timing': 'unknown'}))
        self.assertIn('pressure_test_reduction', [f['code'] for f in review_flags(self.fillet(pt), {})])
        self.assertNotIn('pressure_test', CalculationRequest.model_validate(self.fillet()).model_dump()['stress_profiles']['residual'])

    def test_redundancy_cutoff(self):
        body = full_pressure(); body['fad'] = {**body['fad'], 'lr_max_basis': 'c_mn', 'cutoff_source': 'SA-516-70 plate'}
        red = {'lr_max': 1.6, 'collapse_basis': 'Limit analysis of the stiffened shell: global collapse at Lr = 1.6 (report X)',
               'constraint_note': 'Upper-shelf temperature; no cleavage under the local constraint (test)'}
        r = run({**body, 'fad': {**body['fad'], 'redundancy_cutoff': red}})
        self.assertEqual(r['fad']['lr_max_assessment'], 1.6); self.assertIn('Figure 9.19 note 3', r['fad']['cutoff_basis'])
        with self.assertRaisesRegex(ValueError, 'does not exceed'):
            run({**body, 'fad': {**body['fad'], 'redundancy_cutoff': {**red, 'lr_max': 1.2}}})
        self.assertIn('cutoff_extended', [f['code'] for f in review_flags({**body, 'fad': {**body['fad'], 'redundancy_cutoff': red}}, {})])
        self.assertNotIn('redundancy_cutoff', CalculationRequest.model_validate(body).model_dump()['fad'])


class ReportTests(unittest.TestCase):
    def test_report_prints_the_adjustments(self):
        with tempfile.TemporaryDirectory() as d:
            client = TestClient(create_app(Path(d)/'r.sqlite'))
            data = payload(); data['material'] = material(t0_adjustments={'loading_rate': 'arrest', 'hydrogen': {'concentration_ppm': 3, 'material': '2.25cr_1mo'},
                                                                          'basis': 'Hydrogen service, crack-arrest check (test)'})
            rec = client.post('/api/assessments', json={**data, 'name': 'adj'}).json()
            html = client.get(f"/api/assessments/{rec['id']}/engineering-report").text
            for needle in ('Master Curve T0 Adjustments (9F.4.5–9F.4.7)', 'Hydrogen, 9F.4.6.2', 'Crack arrest, 9F.4.5.3', '9F.99', 'Hydrogen service'):
                self.assertIn(needle, html)
            client.close()


if __name__ == '__main__':
    unittest.main()
