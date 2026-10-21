"""0.99.22 (EDR-H61): Level 3 Method C (Annex 9G.4.2 J-based FAD from finite element results) and Method E (documented alternative procedure)."""
import copy
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.method_c import kj, kr_at_unit_lr
from backend.ffs.models import CalculationRequest, MethodCOptions
from test_pressure_solution import full_pressure

E, NU, FREF, SLOPE = 29e6, 0.3, 1.4, 1.9
L3 = {'uncertainty': 'sensitivity_analysis', 'uncertainty_reference': 't', 'documentation': 't'}


def synthetic(ys, n=40):
    """FE-like steps from a Ramberg–Osgood material (ε = σ/E + 0.002(σ/σys)^8) through Eq. 9.19, whose Kr at Lr = 1 equals the Eq. 9G.4 value, with a
    known F_ref and elastic K per unit stress — so Method C must recover F_ref and the slope."""
    def kr(lr):
        s = lr*ys; eps = s/E + 0.002*(s/ys)**8
        return (E*eps/(lr*ys) + lr**3*ys/(2*E*eps))**-0.5
    steps = []
    for i in range(1, n):
        s = ys/FREF*i/25
        k = SLOPE*s/kr(s*FREF/ys)
        steps.append([s, k**2*(1 - NU**2)/E])
    return steps


def body(**c):
    d = full_pressure(); ys = d['inputs']['yield_strength']
    d['method_c'] = {'modulus': E, 'poisson': NU, 'steps': synthetic(ys), 'operating_stress': 0.6*ys/FREF, 'k_sr': 5000,
                     'k_sr_source': 'weight function (test)', 'source': 'FE model, focused mesh, converged (test)', **c}
    d['level3'] = {'method': 'C', **L3}
    return d


class MethodCTests(unittest.TestCase):
    def test_equations_9g1_and_9g4(self):
        self.assertAlmostEqual(kj(100.0, 29e6, 0.3, False), math.sqrt(100*29e6/0.91))
        self.assertAlmostEqual(kj(10.0, 200000, 0.3, True), math.sqrt(10e-3*200000/0.91))
        er = 0.002 + 38000/29e6
        self.assertAlmostEqual(kr_at_unit_lr(29e6, 38000), (29e6*er/38000 + 38000/(2*29e6*er))**-0.5)

    def test_recovers_the_known_reference_stress_factor(self):
        d = body(); m = calculate(CalculationRequest.model_validate(d))['method_c']
        self.assertAlmostEqual(m['f_ref'], FREF, delta=0.002*FREF)                          # interpolation between steps
        self.assertAlmostEqual(m['k_elastic_per_stress'], SLOPE, delta=0.003*SLOPE)
        op = m['operating']
        self.assertAlmostEqual(op['lr'], d['method_c']['operating_stress']/m['stress_at_unit_lr'])
        self.assertAlmostEqual(op['kr'], (op['kp'] + op['phi']*op['ksr'])/op['kmat'])
        self.assertEqual(m['fad_curve'][0], [0.0, 1.0])
        self.assertEqual(m['status'], 'within_envelope' if op['within_envelope'] else 'outside_envelope')

    def test_rules(self):
        with self.assertRaisesRegex(ValueError, 'Method C needs'):
            d = full_pressure(); d['level3'] = {'method': 'C', **L3}; calculate(CalculationRequest.model_validate(d))
        with self.assertRaisesRegex(ValueError, 'record the method as C'):
            d = body(); d['level3']['method'] = 'A'; calculate(CalculationRequest.model_validate(d))
        with self.assertRaisesRegex(ValueError, 'fully plastic'):
            d = body(); d['method_c']['steps'] = d['method_c']['steps'][:6]; calculate(CalculationRequest.model_validate(d))
        with self.assertRaises(ValidationError):
            MethodCOptions(modulus=1, steps=[[1, 1]]*4, operating_stress=1, k_sr=10, source='s')         # K_I^SR without its source

    def test_method_e_and_report(self):
        with self.assertRaisesRegex(ValueError, 'Method E records'):
            d = full_pressure(); d['level3'] = {'method': 'E', **L3}; calculate(CalculationRequest.model_validate(d))
        d = full_pressure(); d['level3'] = {'method': 'E', **L3, 'method_e_procedure': 'BS 7910:2019 Option 2, inside the FAD (test)'}
        r = calculate(CalculationRequest.model_validate(d))
        self.assertIn('BS 7910', r['level3']['method_e_procedure'])
        with tempfile.TemporaryDirectory() as tmp:
            client = TestClient(create_app(Path(tmp)/'c.sqlite'))
            rec = client.post('/api/assessments', json={**body(), 'name': 'C'}).json()
            html = client.get(f"/api/assessments/{rec['id']}/engineering-report").text
            client.close()
        self.assertIn('J-Based FAD, Level 3 Method C (Annex 9G.4.2)', html); self.assertIn('Figure 9G.7(c)', html)


if __name__ == '__main__':
    unittest.main()
