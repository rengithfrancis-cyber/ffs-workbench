"""0.99.41 (EDR-H82): repair of review findings R-50, R-51, R-52 and R-55 (docs/CODEX_REVIEW_09933_09940.md, carried from R36-01/02/03/06 of
docs/CODEX_REVIEW_09933_09936.md). The fixtures are Codex's counterexamples (docs/evidence/codex-review-09933-09936-20261024/); the
reference K below is Codex's independent exact-power integration of the two adopted weight-function pieces (independent_moments.py),
transcribed here so it does not use the application's g2_g4_at_phi or wf_integrate_at_phi."""
import copy
import json
import math
import unittest
from pathlib import Path

from backend.ffs.cylinder_tables import lookup_coefficients
from backend.ffs.engine import calculate
from backend.ffs.fad_points import assessed_points, governing_kr
from backend.ffs.models import CalculationRequest, WeightFunctionRequest
from backend.ffs.weight_function import weight_function

EVIDENCE = Path(__file__).resolve().parents[1]/'docs/evidence/codex-review-09933-09936-20261024'
PARTIAL = Path(__file__).resolve().parents[1]/'docs/evidence/codex-review-09941-09942-partial-20261024'   # 0.99.43


def evidence(name):
    return json.loads((EVIDENCE/name).read_text())


def reference_k(degrees, a, c, t, stress, a0, a1):
    """Codex's independent reference (exact integration of h1/h2 with the adopted M2 = (3 − M1)/3 and the M3/M4 forms of 9B.292/9B.293)."""
    q = 1 + 1.464*(a/c)**1.65
    phi, beta = math.radians(degrees), degrees/90
    z = math.sin(phi)
    delta, eta, rq = math.sqrt(1 + z), math.sqrt(1/z - 1), math.sqrt(q)
    g0 = sum(x*beta**i for i, x in enumerate(a0))
    g1 = sum(x*beta**i for i, x in enumerate(a1))
    m1 = ((-1050*math.pi*g1 + 105*math.pi*g0*(3 + 7*z) - 4*rq*(35 - 70*z + 35*z*z + 189*delta*z**.5 + 61*delta*z**1.5))
          / (rq*(168 + 152*z)*math.sqrt(z)*delta))
    m2 = (3 - m1)/3
    m3 = 2*(-105*math.pi*g1 + 45*math.pi*g0*z + rq*(28 + 24*z - 52*z*z + 44*delta*z**1.5))/(rq*(-21 + 2*z + 19*z*z)*eta)
    m4 = (1 + m3*eta)*z/(z - 1)
    moments = []
    for n in range(5):
        left = sum(math.comb(n, k)*(-1)**k*(1/(2*k + 1) + m1/(2*k + 3) + m2/(2*k + 5)) for k in range(n + 1))
        right = sum(math.comb(n, k)*(eta**(2*k + 1)/(2*k + 1) + m3*eta**(2*k + 2)/(2*k + 2) + m4*eta**(2*k + 3)/(2*k + 3)) for k in range(n + 1))
        moments.append(2*math.sqrt(q*z)/math.pi*z**n*(delta*left + math.sqrt(1 - z)*right))
    return sum(stress[n]*moments[n]*(a/t)**n for n in range(5))*math.sqrt(math.pi*a/q)


def run(data):
    return calculate(CalculationRequest.model_validate(data))


class SearchTests(unittest.TestCase):
    """R-50 / R36-01: the near-surface region the 5° grid missed."""

    def setUp(self):
        self.request = evidence('search-confirm.json')['request']
        self.result = run(self.request)

    def test_the_failing_near_surface_region_is_found(self):
        fad, front = self.result['fad'], self.result['crack_front']
        self.assertEqual(fad['status'], 'outside_envelope')
        self.assertEqual(front['governing']['location'], 'interior')
        self.assertLess(front['governing']['angle'], 0.01)
        self.assertGreater(front['governing']['kr'], fad['kr_limit'])                 # 0.99.40 reported 0.98234 (the surface endpoint)

    def test_the_governing_kr_matches_a_dense_independent_scan(self):
        i = self.request['inputs']
        a, c, t, r_i = i['depth'], i['half_length'], i['thickness'], i['inside_radius']
        a0, a1, _ = lookup_coefficients('inside', {'t_over_ri': t/r_i, 'a_over_c': a/c, 'a_over_t': a/t})
        angles = [10**(-4 + 0.05*k) for k in range(80)] + [0.5 + 0.01*k for k in range(8950)] + [90 - 10**(-4 + 0.05*k) for k in range(80)]
        dense = max(reference_k(d, a, c, t, i['primary_stress'], a0, a1) for d in angles)/i['toughness']
        self.assertAlmostEqual(self.result['crack_front']['governing']['kr'], dense, delta=2e-5)
        self.assertGreater(dense, self.result['fad']['kr_limit'])

    def test_every_local_maximum_is_refined_and_reported(self):
        front = self.result['crack_front']
        self.assertEqual([round(m['scan_angle']) for m in front['local_maxima']], [0, 82])
        self.assertTrue(all(m['converged'] for m in front['local_maxima']))
        self.assertIn('surface', front['edge_trend'])

    def test_the_governing_kr_is_never_below_a_found_point(self):
        # 0.99.43 (EDR-H84): the endpoint tie rule is withdrawn. Codex's 0.25° fixture (interior 0.99625203 > limit > edge 0.99625154)
        r = run(json.loads((PARTIAL/'endpoint-tie-confirm.json').read_text())['request'])
        front = r['crack_front']
        self.assertEqual(front['governing']['location'], 'interior')
        self.assertGreater(front['governing']['kr'], r['fad']['kr_limit'])
        self.assertEqual(r['fad']['status'], 'outside_envelope')                      # 0.99.42: within_envelope
        from test_pressure_solution import full_pressure
        shallow = run(full_pressure())                                               # a/t = 0.2: continuous at the deepest point
        base = next(p['kr'] for p in shallow['fad']['points'] if p['position'] == 'base')
        self.assertGreaterEqual(shallow['crack_front']['governing']['kr'], base)
        self.assertAlmostEqual(shallow['crack_front']['governing']['kr'], base, delta=1e-6*base)


class ManualCoefficientTests(unittest.TestCase):
    """R-51 / R36-02: the same A0/A1 rows entered by hand get the same whole-front result."""

    def test_identical_manual_rows_reproduce_the_automatic_front(self):
        fixture = evidence('manual-coefficients-confirm.json')
        auto, manual = run(fixture['automatic_request']), run(fixture['manual_request'])
        self.assertEqual(manual['fad']['status'], 'outside_envelope')                 # 0.99.40: within_envelope, no front
        self.assertAlmostEqual(manual['crack_front']['governing']['kr'], auto['crack_front']['governing']['kr'], places=9)
        self.assertAlmostEqual(manual['crack_front']['governing']['angle'], auto['crack_front']['governing']['angle'], places=6)

    def test_a_g0_only_manual_row_uses_g0_along_the_front(self):
        fixture = evidence('manual-coefficients-confirm.json')
        data = copy.deepcopy(fixture['manual_request'])
        data['coefficients'].update(a1=None)
        data['pressure_sif'] = 'example_g0'
        r = run(data)
        self.assertTrue(r['crack_front']['complete'])
        self.assertTrue(all(p['gi'][1:] == [0.0]*4 for p in r['crack_front']['points']))


class ConsumerTests(unittest.TestCase):
    """R-52 / R36-03: every consumer ranks with the whole front."""

    def test_load_cases_rank_by_the_whole_front(self):
        fixture = evidence('load-case-ranking-confirm.json')
        block = run(fixture['request'])['load_cases']
        self.assertEqual(block['governing']['index'], 1)                              # 0.99.40 ranked the base case first
        self.assertAlmostEqual(block['cases'][0]['utilisation'], fixture['base_actual_utilisation'], places=9)
        self.assertAlmostEqual(block['cases'][1]['utilisation'], fixture['second_case_actual']['utilisation'], places=9)
        self.assertEqual(block['cases'][1]['kr_position'], 'interior')

    def test_assessed_points_include_the_interior_maximum(self):
        r = run(evidence('search-confirm.json')['request'])
        positions = [p['position'] for p in assessed_points(r['fad'])]
        self.assertEqual(positions, ['base', 'edge', 'interior'])
        self.assertEqual(governing_kr(r['fad']), r['crack_front']['governing']['kr'])

    def test_a_result_stored_before_0_99_41_still_yields_its_interior_point(self):
        fad = {'points': [{'position': 'base', 'kr': 0.5}], 'kr_limit': 0.9,
               'crack_front': {'complete': True, 'governing': {'location': 'interior', 'angle': 85.0, 'kr': 0.95}}}
        self.assertEqual(governing_kr(fad), 0.95)
        self.assertFalse(assessed_points(fad)[-1]['within_envelope'])

    def test_studies_reruns_and_reports_use_the_interior_point(self):
        from backend.engineering_report import fad_blocks
        from backend.rerun import assessment_key_rows
        r = run(evidence('search-confirm.json')['request'])
        rows = {q['quantity']: q for q in assessment_key_rows(r, r)}
        self.assertEqual(rows['Kr (governing point)']['current'], r['crack_front']['governing']['kr'])
        html = ''.join(b.html() for b in fad_blocks(r))
        self.assertIn('crack-front interior maximum', html)
        self.assertIn('Front φ', html)


class NearEndpointIntegrationTests(unittest.TestCase):
    """R-55 / R36-06: a narrow second piece near φ = π/2 keeps its finite contribution."""

    def test_the_diagnosed_case_matches_the_exact_reference(self):
        d = evidence('near-endpoint-diagnosis.json')
        k = weight_function(WeightFunctionRequest.model_validate(d['request']))['crack_front']['k_weight_function']
        self.assertAlmostEqual(k/d['reference_k'], 1.0, places=6)                     # 0.99.40: 0.9729

    def test_the_uniform_identity_holds_over_the_64_case_sweep(self):
        for case in evidence('near-endpoint-geometry-sweep.json'):
            cf = weight_function(WeightFunctionRequest.model_validate(case['request']))['crack_front']
            with self.subTest(request=case['request']):
                self.assertAlmostEqual(cf['identity']['uniform_ratio'], 1.0, places=5)
                self.assertAlmostEqual(cf['identity']['linear_ratio'], 1.0, places=5)


class FlawFormEligibilityTests(unittest.TestCase):
    """R-53 / R36-04: 9.2.2(e)(1)(iv) "surface or through-thickness type" (PDF 457) from the route actually taken."""

    def test_the_review_embedded_plate_is_not_eligible(self):
        r = run(evidence('review-probe.json')['embedded_literal_policy']['request'])
        rows = {c['id']: c['status'] for c in r['applicability']['checks']}
        self.assertEqual(rows['level2_flaw_form'], 'not_satisfied')
        self.assertEqual(r['applicability']['level_2_eligibility']['state'], 'not_eligible')    # 0.99.40: eligible

    def test_every_worked_sample_gets_the_row_its_flaw_form_requires(self):
        from backend.ffs.applicability import route_component_and_flaw
        from backend.ffs.journey import samples
        seen = set()
        for s in samples():
            req = CalculationRequest.model_validate(s['request'])
            if req.bar is not None:
                continue
            _, form = route_component_and_flaw(req)
            seen.add(form)
            result = calculate(req)
            rows = {c['id']: c['status'] for c in result['applicability']['checks']}
            with self.subTest(sample=s['id'], form=form):
                self.assertEqual(rows['level2_flaw_form'], {'surface': 'satisfied', 'through_wall': 'satisfied', 'embedded': 'not_satisfied',
                                                            'corner': 'requires_review'}[form])
                self.assertEqual(rows['level2_component'], 'satisfied')
                if form == 'embedded':
                    self.assertNotEqual(result['applicability']['level_2_eligibility']['state'], 'eligible')
        self.assertTrue({'surface', 'through_wall'} <= seen, seen)


if __name__ == '__main__':
    unittest.main()
