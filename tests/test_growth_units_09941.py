"""0.99.41 (R-56, EDR-H82): the unit rule of web/property-options.mjs convertGrowthLaw checked against the backend's own 9F.5 rate equations
(growth_laws_9f5.rate_block) and a complete remaining-life run. The rule: every C_i converts as length/cycle·K^−n_i with its own exponent;
threshold, transitions and K_IC as K; every other constant is dimensionless. It is restated here, not imported from the JavaScript."""
import copy
import json
import unittest
from pathlib import Path

from backend.ffs.engine import calculate
from backend.ffs.growth_laws_9f5 import rate_block
from backend.ffs.models import CalculationRequest, CyclicLawSpec
from backend.ffs.units import MPA_ROOT_M_PER_PSI_ROOT_IN

KF = MPA_ROOT_M_PER_PSI_ROOT_IN*1000                       # ksi√in → MPa√m
RATES = (('c', 'n'), ('c1', 'n1'), ('c2', 'n2'), ('c3', 'n3'))
INTENSITIES = ('threshold', 'transition_1', 'transition_2', 'k_ic')
LIFE = Path(__file__).resolve().parents[1]/'docs/evidence/codex-review-09933-09940-20261024/controls/life.json'


def to_si(law):
    out = dict(law)
    for c, n in RATES:
        if out.get(c) is not None:
            out[c] = out[c]*25.4/KF**out[n]
    for k in INTENSITIES:
        if out.get(k) is not None:
            out[k] = out[k]*KF
    return out


LAWS = {
    'paris_temperature': dict(c=1e-10, n=3, threshold=5, modulus_ratio=1.2),
    'modified_paris_temperature': dict(c=1e-10, n=3, threshold=5, modulus_ratio=1.1),
    'bilinear': dict(c1=1e-11, n1=4, c2=2e-10, n2=3, threshold=3, transition_1=12),
    'trilinear': dict(c1=1e-11, n1=4, c2=2e-10, n2=3, c3=5e-9, n3=2.2, threshold=3, transition_1=8, transition_2=25),
    'modified_forman': dict(c=2e-10, n=3.1, threshold=4, k_ic=90, forman_m=.4, p=.5, q=.5),
    'nasgro': dict(c=2e-10, n=3.1, threshold=4, k_ic=90, closure_f=.2, p=.5, q=.5),
    'collipriest': dict(c=2e-10, n=3.1, threshold=4, k_ic=90, collipriest_a=1.0),
}


class GrowthUnitTests(unittest.TestCase):
    def test_every_offered_law_gives_the_same_physical_rate(self):
        for law, constants in LAWS.items():
            for dk in (2.5, 6.0, 10.0, 20.0, 40.0):               # below the threshold, in each bilinear/trilinear stage
                us = rate_block(CyclicLawSpec(law=law, delta_k=dk, r=.1, **constants), False)['rate']
                si = rate_block(CyclicLawSpec(law=law, delta_k=dk*KF, r=.1, **to_si(constants)), True)['rate']
                with self.subTest(law=law, delta_k=dk):
                    self.assertAlmostEqual(si, us*25.4, delta=1e-12*max(si, us*25.4, 1e-300))

    def test_codex_life_case_is_the_same_life_in_both_unit_systems(self):
        us = json.loads(LIFE.read_text())['us']
        req = copy.deepcopy(us['request'])
        v = req['inputs']
        for k in ('inside_radius', 'thickness', 'depth', 'half_length'):
            v[k] *= 25.4
        for k in ('pressure', 'residual_stress', 'yield_strength'):
            v[k] *= .006894757293168361
        v['primary_stress'] = [s*.006894757293168361 for s in v['primary_stress']]
        v['toughness'] *= MPA_ROOT_M_PER_PSI_ROOT_IN
        v['temperature'] = (v['temperature'] - 32)*5/9
        v['unit_system'] = 'SI'
        g = req['remaining_life']['growth']
        g['annex_law'] = to_si(g['annex_law'])
        self.assertAlmostEqual(g['annex_law']['c'], 1.914371380335531e-9, delta=1e-21)       # Codex's expected SI constants
        self.assertAlmostEqual(g['annex_law']['threshold'], 5.494217470543774, places=12)
        rl_us = calculate(CalculationRequest.model_validate(us['request']))['remaining_life']
        rl_si = calculate(CalculationRequest.model_validate(req))['remaining_life']
        life_us, life_si = rl_us['steps']['step_6']['life'], rl_si['steps']['step_6']['life']
        self.assertAlmostEqual(life_us, us['life'], delta=1e-6*us['life'])
        self.assertAlmostEqual(life_si/life_us, 1.0, places=6)                               # 0.99.40: 19.1437


if __name__ == '__main__':
    unittest.main()
