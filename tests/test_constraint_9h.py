"""Annex 9H (0.90.1): T-stress tables, linearisation, the constraint shift of T0 and the constraint-modified toughness."""
import copy
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.constraint_9h import TABLES, linearise, tau
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest
from backend.review_flags import review_flags
from test_manual_fad import payload, to_si
from test_master_curve import material
import test_plate_engine as plt

C9 = {'material_note': 'SA-516-70 in the transition region, no cladding (test)', 'linearity_note': 'Hoop membrane stress, linear over the crack depth (test)'}


def poly(si=False):
    """Example 9.5 inputs on the polynomial family (KCSCLE2): its primary K is the polynomial, so 9H linearises it (0.99.12, Codex R-20)."""
    d = payload(); d['example_id'] = 'new-stress'; d['coefficients'] = {'mode': 'table_9b'}
    return to_si(d) if si else d


def run(d):
    return calculate(CalculationRequest.model_validate(d))


class TableTests(unittest.TestCase):
    def test_printed_nodes_floor_and_interpolation(self):
        self.assertEqual(tau('plate', 1, 0.2)[:2], (-0.5348, -0.2102))                       # Table 9H.1, PDF 962
        self.assertEqual(tau('axial_internal', 2, 0.4, 0.05)[:2], (-0.5466, 0.1278))         # Table 9H.3
        self.assertEqual(tau('circumferential_external', 32, 0.8, 0.01)[:2], (0.118, 1.2902))  # Table 9H.4
        self.assertEqual(tau('circumferential_internal', 4, 0.8, 0.2)[0], -1.0)              # printed below −1: floored (STEP 2)
        m, b, _ = tau('plate', 1, 0.3)
        self.assertAlmostEqual(m, (-0.5348 - 0.5512)/2, places=12); self.assertAlmostEqual(b, (-0.2102 + 0.1024)/2, places=12)
        m2, _, _ = tau('plate', 2**0.5, 0.2)
        self.assertAlmostEqual(m2, (-0.5348 - 0.5056)/2, places=12)                          # linear in ln(c/a)
        with self.assertRaisesRegex(ValueError, 'outside the table range'):
            tau('axial_internal', 2, 0.1, 0.05)
        with self.assertRaisesRegex(ValueError, 'break the trend'):
            tau('circumferential_external', 2, 0.7, 0.05)
        with self.assertRaisesRegex(ValueError, 'no printed value'):
            tau('circumferential_external', 32, 0.4, 0.1)
        self.assertEqual(len(TABLES['plate']['a_over_t']), 5); self.assertEqual(TABLES['axial_internal']['t_over_ri'], [0.01, 0.05, 0.2])

    def test_linearisation_eqs_9h1_9h2(self):
        sm, sb, dev = linearise([100, -50, 0, 0, 0], 0.25, 1.0)                          # linear profile: exact through-wall values
        self.assertAlmostEqual(sm, 100 - 25, places=12); self.assertAlmostEqual(sb, 25, places=12); self.assertAlmostEqual(dev, 0, places=12)
        _, _, dev2 = linearise([0, 0, 400, 0, 0], 0.5, 1.0)
        self.assertGreater(dev2, 0.2)


class ToughnessTests(unittest.TestCase):
    def mc(self, si=False, pressure=False, **c9):
        d = (to_si(payload()) if si else payload()) if pressure else poly(si)
        d['material'] = material(reference_temperature=(-17.7778 if si else 0), constraint_9h={**C9, **c9})
        return run(d)

    def test_us_and_si_and_hand_check(self):
        us, si = self.mc(), self.mc(si=True)
        cu, cs = us['material']['constraint_9h'], si['material']['constraint_9h']
        self.assertAlmostEqual(cu['delta_t0'], cs['delta_t0']*1.8, delta=0.1)
        self.assertAlmostEqual(us['material']['toughness']/1000*1.0988, si['material']['toughness'], delta=0.01*si['material']['toughness'])
        d = poly(); i = d['inputs']
        tm, tb, _ = tau('axial_internal', i['half_length']/i['depth'], i['depth']/i['thickness'], i['thickness']/i['inside_radius'])
        sm, sb, _ = linearise(i['primary_stress'], i['depth'], i['thickness'])
        rm, rb, _ = linearise(us['stress_profiles']['residual']['coefficients'], i['depth'], i['thickness'])
        t_sigma = tm*sm + tb*sb + max(tm*rm + tb*rb, -0.4*i['yield_strength'])
        self.assertAlmostEqual(cu['t_sigma'], t_sigma, places=6)
        d_t0 = t_sigma/1000/0.806 if t_sigma < 0 else 0
        k_med = 27 + 64*math.exp(0.0106*(i['temperature'] - d_t0))
        L = min(2*i['half_length'], 4)
        k = 18 + (k_med - 18)*((1/L)*math.log(1/0.95)/math.log(2))**0.25
        self.assertAlmostEqual(cu['k_mat'], k*1000, places=4)
        base = poly(); base['material'] = material()
        self.assertGreater(us['material']['toughness'], run(base)['material']['toughness'])   # constraint loss raises the toughness
        self.assertIn('constraint_9h', [f['code'] for f in review_flags({**payload(), 'material': material(constraint_9h=C9)}, {})])

    def test_rules(self):
        with self.assertRaisesRegex(ValueError, 'not combined with the dynamic'):
            self.mc_with_adjust()
        tw = payload(); tw['crack_type'] = 'through_wall'; tw['material'] = material(constraint_9h=C9)
        with self.assertRaisesRegex(ValueError, 'surface flaws'):
            run(tw)
        with self.assertRaisesRegex(ValueError, 'needs its basis'):
            CalculationRequest.model_validate({**payload(), 'material': material(constraint_9h={**C9, 'primary_membrane': 1000})})
        supplied = self.mc(pressure=True, primary_membrane=20000, primary_bending=0, primary_basis='hand linearisation (test)')
        self.assertIn('supplied', supplied['material']['constraint_9h']['stresses']['primary']['basis'])
        opt, inputs = plt.BRANCHES['semi membrane pin'] if isinstance(plt.BRANCHES['semi membrane pin'], tuple) else (plt.BRANCHES['semi membrane pin'], None)
        pbody = plt.body(opt, inputs) if inputs is not None else plt.body(opt)
        pbody['material'] = material(constraint_9h=C9)
        pr = run(pbody)
        self.assertIn('9H.1', pr['material']['constraint_9h']['table'])
        self.assertNotIn('constraint_9h', CalculationRequest.model_validate({**payload(), 'material': material()}).model_dump()['material'])

    def mc_with_adjust(self):
        d = payload(); d['material'] = material(constraint_9h=C9, t0_adjustments={'loading_rate': 'arrest', 'basis': 'b'})
        return run(d)


class ReportTests(unittest.TestCase):
    def test_report_band(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'c.sqlite'))
            d = payload(); d['material'] = material(constraint_9h={**C9, 'primary_membrane': 20000, 'primary_bending': 0,
                                                                   'primary_basis': 'hand linearisation of the hoop stress (test)'})
            rec = client.post('/api/assessments', json={**d, 'name': '9h'}).json()
            html = client.get(f"/api/assessments/{rec['id']}/engineering-report").text
            for needle in ('Constraint-Modified Toughness, Annex 9H', 'Table 9H.3', 'T<sub>0</sub><sup>CM</sup>', '9H.1.2'):
                self.assertIn(needle, html)
            client.close()


if __name__ == '__main__':
    unittest.main()
