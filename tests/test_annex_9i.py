"""0.99.19 (EDR-H58): Annex 9I crack-front averaged K for Kr (9.4.3.4; supplied 2021 PDF 969–972)."""
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.annex_9i import average
from backend.ffs.constraint_9h import linearise
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest
from test_constraint_9h import poly
from test_pressure_solution import full_pressure
import test_hole_route as hol

C9I = {'material_note': 'SA-516-70 in the transition region, no cladding (test)', 'linearity_note': 'Hoop and residual stresses linear over the depth (test)'}


def body(**extra):
    d = poly(); d['fad']['interaction_mode'] = 'table_9_3'; d['annex_9i'] = {**C9I, **extra}
    return d


def run(d):
    return calculate(CalculationRequest.model_validate(d))


class Annex9ITests(unittest.TestCase):
    def test_closed_form_average_equals_numerical_integration(self):
        coeffs = [0.95, 0.31, -0.42, 0.88, -0.71, 0.29, -0.05]
        simpson = lambda f, n=2000: sum((1 if k in (0, n) else 4 if k % 2 else 2)*f(k/n) for k in range(n + 1))/(3*n)
        self.assertAlmostEqual(average(coeffs), simpson(lambda b: sum(c*b**i for i, c in enumerate(coeffs))), places=12)

    def test_k_by_hand(self):
        d = body(); r = run(d); a9 = r['annex_9i']
        i = d['inputs']; a, t, c = i['depth'], i['thickness'], i['half_length']
        q = 1 + 1.464*(a/c)**1.65
        g0, g1 = a9['g0_average'], a9['g1_average']
        self.assertAlmostEqual(a9['gb_average'], g0 - 2*(a/t)*g1, places=14)
        pm, pb, _ = linearise([s + (i['pressure'] if k == 0 else 0) for k, s in enumerate(i['primary_stress'])], a, t)
        kp = (pm*g0 + pb*a9['gb_average'])*math.sqrt(math.pi*a/q)
        self.assertAlmostEqual(a9['kp'], kp/1000, places=9)                    # ksi√in
        base, edge = (p['kp'] for p in r['points'])
        self.assertLess(edge, a9['kp']); self.assertLess(a9['kp'], base)          # the average lies between the surface and deepest values
        self.assertIsNotNone(a9['kr']); self.assertLessEqual(a9['kr'], a9['peak_kr'])
        self.assertEqual(r['fad']['points'][0]['kr'], run(poly() | {'fad': {**poly()['fad'], 'interaction_mode': 'table_9_3'}})['fad']['points'][0]['kr'])  # peak FAD unchanged

    def test_pressure_route_and_refusals(self):
        fp = full_pressure(); fp['annex_9i'] = C9I
        with self.assertRaisesRegex(ValueError, 'σm\\^P and σb\\^P'):
            run(fp)
        fp['annex_9i'] = {**C9I, 'primary_membrane': 27000, 'primary_bending': 600, 'primary_basis': 'Lamé hoop stress linearised (test)'}
        self.assertIn('supplied', run(fp)['annex_9i']['primary']['basis'])
        h = hol.body(hol.CASES['sc2 corner two cracks wide']); h['annex_9i'] = C9I
        with self.assertRaisesRegex(ValueError, 'semi-elliptical surface flaws on the longitudinal cylinder routes'):
            run(h)
        tw = full_pressure(); tw['crack_type'] = 'through_wall'; tw['pressure_sif'] = 'example_g0'; tw['annex_9i'] = C9I
        with self.assertRaisesRegex(ValueError, 'surface-breaking'):
            run(tw)
        with self.assertRaises(Exception):
            CalculationRequest.model_validate({**poly(), 'annex_9i': {**C9I, 'primary_membrane': 1000}})   # basis required

    def test_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'i.sqlite'))
            rec = client.post('/api/assessments', json={**body(), 'name': '9I'}).json()
            html = client.get(f"/api/assessments/{rec['id']}/engineering-report").text
            client.close()
        self.assertIn('Crack-Front Averaged K, Annex 9I (9.4.3.4)', html); self.assertIn('peak-value K<sub>r</sub>', html)


if __name__ == '__main__':
    unittest.main()
