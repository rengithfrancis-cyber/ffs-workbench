import math
import unittest
from copy import deepcopy
from itertools import product

from pydantic import ValidationError

from backend.ffs.engine import UnsupportedGeometry, calculate, fad_ordinate
from backend.ffs.examples import EXAMPLES
from backend.ffs.interpolation import interpolate_3d
from backend.ffs.models import CalculationRequest
from backend.ffs.units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN


def request(key="sample-9-5", **changes):
    inputs = deepcopy(EXAMPLES[key]["inputs"])
    inputs.update(changes)
    return CalculationRequest(example_id=key, inputs=inputs)


class EngineeringBenchmarks(unittest.TestCase):
    def test_sample_both_positions_against_published_values(self):
        result = calculate(request())
        self.assertAlmostEqual(result["points"][0]["kp"], 15.613141, delta=0.000001)
        self.assertAlmostEqual(result["points"][1]["kp"], 5.426083, delta=0.000001)
        self.assertAlmostEqual(result["points"][0]["k_residual"], 27.250197, delta=0.000001)
        self.assertAlmostEqual(result["lr"], 0.4455, delta=0.00005)

    def test_demethanizer_cd1_1_from_report(self):
        result = calculate(request("demethanizer-cd1-1"))
        self.assertAlmostEqual(result["points"][0]["kp"], 17.03289, delta=0.00001)
        self.assertAlmostEqual(result["points"][1]["kp"], 7.90954, delta=0.00001)
        self.assertAlmostEqual(result["points"][0]["k_residual"], 5.16668, delta=0.00001)
        self.assertAlmostEqual(result["lr"], 0.7374, delta=0.00005)

    def test_demethanizer_ab1_1_with_rounded_geometry(self):
        result = calculate(request("demethanizer-ab1-1"))
        # Report rounds assessment thickness to 2.2188 in; nominal-FCA is 2.21875.
        self.assertAlmostEqual(result["points"][0]["kp"], 21.61571, delta=0.00003)
        self.assertAlmostEqual(result["points"][1]["kp"], 10.25969, delta=0.00003)
        self.assertEqual(result["points"][0]["k_residual"], 0)
        self.assertAlmostEqual(result["lr"], 0.7899, delta=0.00005)

    def test_si_and_us_have_identical_physics(self):
        for key in EXAMPLES:
            with self.subTest(example=key):
                us = request(key)
                si = us.inputs.model_dump()
                for k in ("inside_radius", "thickness", "depth", "half_length"):
                    si[k] *= 25.4
                for k in ("pressure", "residual_stress", "yield_strength"):
                    si[k] *= MPA_PER_PSI
                si["primary_stress"] = [s*MPA_PER_PSI for s in si["primary_stress"]]
                si["toughness"] *= MPA_ROOT_M_PER_PSI_ROOT_IN
                si["temperature"] = (si["temperature"]-32)*5/9
                si["unit_system"] = "SI"
                a, b = calculate(us), calculate(CalculationRequest(example_id=key, inputs=si))
                self.assertAlmostEqual(a["lr"], b["lr"], places=12)
                for i in (0,1):
                    self.assertAlmostEqual(a["points"][i]["kp"]*1000*MPA_ROOT_M_PER_PSI_ROOT_IN,
                                           b["points"][i]["kp"], places=10)

    def test_pressure_scales_primary_but_not_residual(self):
        a, b = calculate(request()), calculate(request(pressure=550))
        for i in (0,1):
            self.assertAlmostEqual(b["points"][i]["kp"], 2*a["points"][i]["kp"])
            self.assertEqual(b["points"][i]["k_residual"], a["points"][i]["k_residual"])

    def test_zero_pressure_and_stress_are_supported(self):
        r = calculate(request(pressure=0, residual_stress=0))
        self.assertEqual(r["lr"],0)
        self.assertTrue(all(p["kp"]==0 for p in r["points"]))

    def test_changed_geometry_cannot_reuse_coefficients(self):
        for field,value in [("depth",.21),("thickness",1.1),("inside_radius",61),("half_length",1.7)]:
            with self.subTest(field=field), self.assertRaises(UnsupportedGeometry):
                calculate(request(**{field:value}))

    def test_invalid_surface_crack_rejected(self):
        for changes in [{"depth":1},{"depth":0},{"depth":-.1},{"yield_strength":0},{"pressure":-1}]:
            with self.subTest(changes=changes), self.assertRaises(ValidationError):
                request(**changes)
        # 0.99.60 (EDR-H97): a/c is a route domain, applied by the engine: 2.0 is the longitudinal route's printed limit (a/c = 2 is taken)
        with self.assertRaisesRegex(ValueError, 'tabulated to a/c = 2.0'):
            calculate(request(half_length=.09))
        deep = CalculationRequest(example_id='sample-9-5', inputs={**EXAMPLES['sample-9-5']['inputs'], 'half_length': .1}, coefficients={'mode': 'table_9b'})
        self.assertEqual(next(r for r in calculate(deep)['trace'] if r['symbol'] == 'Q')['reference'], 'Eq. 9B.16 (a > c)')

    def test_nonfinite_and_invalid_profiles_rejected(self):
        for changes in [{"pressure":float('nan')},{"temperature":float('inf')},
                        {"primary_stress":[1,2,3]},{"primary_stress":[1,2,3,4,float('inf')]},
                        {"temperature":-500}]:
            with self.subTest(changes=changes), self.assertRaises(ValidationError):
                request(**changes)

    def test_negative_branch_is_explicitly_unsupported(self):
        with self.assertRaises(ValueError):
            calculate(request("demethanizer-cd1-1",primary_stress=[-1000,0,0,0,0]))

    def test_partial_engine_never_returns_acceptance(self):
        for key in EXAMPLES:
            r = calculate(request(key))
            self.assertEqual(r["disposition"],"not_evaluated")
            self.assertEqual(r["status"],"partial")
            self.assertNotIn("kr",r)

    def test_fingerprint_is_deterministic_and_input_sensitive(self):
        self.assertEqual(calculate(request())["input_hash"],calculate(request())["input_hash"])
        self.assertNotEqual(calculate(request())["input_hash"],calculate(request(pressure=276))["input_hash"])

    def test_source_fad_ordinate(self):
        self.assertAlmostEqual(fad_ordinate(.4455),.9688,delta=.00005)
        self.assertEqual(fad_ordinate(0),1)


class InterpolationTests(unittest.TestCase):
    def setUp(self):
        self.axes = [[.01,.1,.5],[.1,.3,.8],[.02,.2,.6]]
        self.function = lambda x,y,z: 2+3*x-4*y+5*z+2*x*y-3*y*z+7*x*y*z
        self.values = {idx:self.function(*(self.axes[i][idx[i]] for i in range(3))) for idx in product(range(3),repeat=3)}

    def test_all_grid_nodes_exact(self):
        for index,value in self.values.items():
            p=[self.axes[i][index[i]] for i in range(3)]
            self.assertEqual(interpolate_3d(self.axes,self.values,p)["value"],value)

    def test_interior_and_corner_weights_against_analytic_function(self):
        p=[.04,.22,.4]
        r=interpolate_3d(self.axes,self.values,p)
        self.assertAlmostEqual(r["value"],self.function(*p),places=12)
        self.assertEqual(len(r["corners"]),8)
        self.assertAlmostEqual(sum(c["weight"] for c in r["corners"]),1)

    def test_extrapolation_and_nan_rejected(self):
        for p in [[.001,.2,.2],[.6,.2,.2],[math.nan,.2,.2]]:
            with self.assertRaises(ValueError): interpolate_3d(self.axes,self.values,p)

    def test_bad_table_or_missing_corner_rejected(self):
        with self.assertRaises(ValueError): interpolate_3d([[.1,.1],*self.axes[1:]],self.values,[.1,.2,.2])
        with self.assertRaises(ValueError): interpolate_3d(self.axes,{},[.04,.22,.4])


if __name__ == "__main__":
    unittest.main()
