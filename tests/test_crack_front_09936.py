"""0.99.36 (EDR-H75): the whole crack front of the longitudinal cylinder table routes (KCSCLE1/KCSCLE2 with RCSCLE1/RCSCLE2).

The dense reference scan below recomputes K-primary along the front from the Table 9B.12 rows (lookup_coefficients), the adopted 9B.14.4
kernel and Eq. 9B.187 written out here, without the engine's search; with no secondary or residual stress Kr = K/Kmat."""
import copy
import math
import unittest

from backend.ffs import weight_function as wf
from backend.ffs.cylinder_tables import lookup_coefficients
from backend.ffs.crack_front import GRID_DEGREES, fad_length
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest
from test_pressure_solution import full_pressure


def run(**inputs):
    data = full_pressure()
    data['inputs'].update(inputs)
    return calculate(CalculationRequest.model_validate(data))


# a/t = 0.6, a/c = 0.4, no residual stress: at 458 psi both endpoints are inside the FAD but the front near φ = 86° is not
INTERIOR = dict(depth=0.6, half_length=1.5, residual_stress=0, pressure=458.0)


class FullFrontTests(unittest.TestCase):
    def test_the_endpoints_alone_miss_the_governing_point(self):
        r = run(**INTERIOR)
        fad, front = r['fad'], r['crack_front']
        self.assertTrue(all(p['within_envelope'] for p in fad['points']))            # deepest and surface points pass
        self.assertTrue(front['complete'])
        self.assertEqual(front['governing']['location'], 'interior')
        self.assertGreater(front['governing']['kr'], fad['kr_limit'])
        self.assertEqual(fad['status'], 'outside_envelope'); self.assertEqual(fad['governing_position'], 'interior')
        self.assertAlmostEqual(fad['governing_angle'], 85.77, delta=0.05)
        outcome = r['level_outcome']
        self.assertEqual(outcome['criterion'], 'not_met')
        self.assertTrue(outcome['points'][-1]['position'].startswith('crack front φ = 85.7'))
        self.assertFalse(outcome['points'][-1]['within'])

    def test_search_agrees_with_an_independent_dense_scan(self):
        a, c, t, r_i, p = 0.6, 1.5, 1.0, 60.0, 458.0
        q = 1 + 1.464*(a/c)**1.65
        a0, a1, _ = lookup_coefficients('inside', {'t_over_ri': t/r_i, 'a_over_c': a/c, 'a_over_t': a/t})
        poly = lambda row, b: sum(v*b**i for i, v in enumerate(row))

        def k(deg):
            phi = math.radians(deg)
            g0, g1 = poly(a0, 2*phi/math.pi), poly(a1, 2*phi/math.pi)
            g = [g0, g1, *wf.g2_g4_at_phi(wf.crack_front_coefficients(g0, g1, q, phi), q)]
            ratio = a/r_i                                                                # Eq. 9B.187
            bracket = 2*g[0] - 2*g[1]*ratio + 3*g[2]*ratio**2 - 4*g[3]*ratio**3 + 5*g[4]*ratio**4
            return p*(r_i + t)**2/((r_i + t)**2 - r_i**2)*bracket*math.sqrt(math.pi*a/q)
        dense = max((k(0.01*i), 0.01*i) for i in range(1, 9000))
        r = run(**INTERIOR)
        governing, kmat = r['crack_front']['governing'], r['resolved_inputs_us']['toughness']
        self.assertAlmostEqual(governing['kr'], dense[0]/kmat, places=6)
        self.assertAlmostEqual(governing['angle'], dense[1], delta=0.02)
        self.assertLessEqual(abs(r['crack_front']['refinement']['kr_change_from_grid']), 0.01)

    def test_deepest_point_governs_a_shallow_crack_and_the_front_is_continuous(self):
        r = calculate(CalculationRequest.model_validate(full_pressure()))                 # a/t = 0.2, a/c = 0.125
        front = r['crack_front']
        # 0.99.43 (EDR-H84): no endpoint tie rule — the governing Kr is the highest found, here at 89.9999° and equal to the deepest point's
        base = next(p['kr'] for p in r['fad']['points'] if p['position'] == 'base')
        self.assertAlmostEqual(front['governing']['kr'], base, delta=1e-6*base)
        self.assertGreaterEqual(front['governing']['kr'], base)
        krs = [p['kr'] for p in front['points']]
        self.assertEqual(krs, sorted(krs))                                               # rising from the surface to the deepest point
        self.assertEqual(r['fad']['status'], 'within_envelope')

    def test_fad_length_meets_both_endpoints(self):
        self.assertAlmostEqual(fad_length(0.2, 1.6, 0.0), 1.6, places=14)
        self.assertAlmostEqual(fad_length(0.2, 1.6, math.pi/2), 0.2, places=14)
        self.assertAlmostEqual(fad_length(4.0, 7.5, math.pi/4), 6.0104, places=4)          # PTB-14 Example 9.7, printed 9-42 (PDF 398)

    def test_residual_stress_is_evaluated_point_by_point_with_table_9_3(self):
        r = run(residual_stress=20000)
        front = r['crack_front']
        self.assertTrue(front['complete'])
        self.assertTrue(all(p['xi'] is not None and p['x'] is not None for p in front['points']))
        self.assertTrue(all(p['k_sr'] > 0 for p in front['points']))

    def test_endpoint_bound_xi_leaves_the_front_incomplete(self):
        data = full_pressure(); data['inputs'].update(residual_stress=20000)
        data['fad']['interaction_mode'] = 'manual'
        r = calculate(CalculationRequest.model_validate(data))
        self.assertFalse(r['crack_front']['complete'])
        self.assertEqual(r['crack_front']['incomplete_angles'], GRID_DEGREES)          # 0.99.41 (EDR-H82): the whole scan
        self.assertFalse(r['fad']['complete']); self.assertNotEqual(r['fad']['status'], 'within_envelope')

    def test_published_example_reproduction_keeps_its_endpoints(self):
        from test_manual_fad import payload
        r = calculate(CalculationRequest.model_validate(payload()))
        self.assertNotIn('crack_front', r)
        self.assertEqual([p['position'] for p in r['points']], ['base', 'edge'])

    def test_interior_uses_the_same_primary_form_as_the_endpoints(self):
        # the G0-only KCSCLE1 pressure form (pressure_sif example_g0): the front approaches each endpoint value continuously
        data = full_pressure(); data['pressure_sif'] = 'example_g0'; data['inputs'].update(depth=0.6, half_length=1.5, residual_stress=0)
        r = calculate(CalculationRequest.model_validate(data))
        g0_ratio = lambda point: point['kp']/point['gi'][0]
        base = next(p for p in r['points'] if p['position'] == 'base')
        for p in r['crack_front']['points']:
            self.assertAlmostEqual(g0_ratio(p), g0_ratio(base), places=9)           # K = 2p(Ro²/(Ro² − Ri²))·G0·√(πa/Q) at every angle

    def test_repeatable(self):
        self.assertEqual(run(**INTERIOR)['crack_front'], run(**INTERIOR)['crack_front'])


if __name__ == '__main__':
    unittest.main()
