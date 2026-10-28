"""0.99.51 (EDR-H94): repair of Codex's closure review of 0.99.50 (docs/CODEX_REVIEW_09950.md): R-77 the Master Curve length parameter is
read from Eq. 9F.83 literally (2c = the flaw's length at the surface it breaks), a bolt or a nozzle corner crack is refused because the
standard defines no 2c for them, and every non-semi-elliptical reading is marked as pending PE confirmation; R-78 is frontend behaviour
(tests/browser/repair-09951.spec.cjs). Codex's bolt sweep is read unchanged from docs/evidence/codex-review-09950-20261028/."""
import copy
import json
import math
import unittest
from pathlib import Path

from backend.ffs.engine import calculate
from backend.ffs.journey import samples
from backend.ffs.master_curve import crack_front_length
from backend.ffs.models import CalculationRequest
from backend.ffs.request_check import request_check

EVIDENCE = Path(__file__).resolve().parents[1]/'docs/evidence/codex-review-09950-20261028'
MASTER = {'mode': 'master_curve', 't0_method': 'supplied', 'reference_temperature': 0.0, 'probability': 0.05,
          'reference_source': 'ASTM E1921 report', 'applicability_note': 'Ferritic material'}


def with_master(request):
    r = copy.deepcopy(request)
    r['material'] = {**MASTER, 'reference_temperature': -18.0 if r['inputs']['unit_system'] == 'SI' else 0.0}
    if r['inputs'].get('temperature') is None:
        r['inputs']['temperature'] = 20.0 if r['inputs']['unit_system'] == 'SI' else 68.0
    return r


def by_route(route):
    return next(s for s in samples() if s['route'] == route)['request']


class R77BoltTests(unittest.TestCase):
    def test_codex_bolt_sweep_is_refused_at_every_depth_with_the_reason(self):
        rows = json.loads((EVIDENCE/'bolt-length.json').read_text())
        self.assertEqual([round(r['ratio'], 2) for r in rows], [0.1, 0.4, 0.49, 0.5])
        for row in rows:
            with self.subTest(ratio=row['ratio']):
                c = request_check(row['request'])                                 # 0.99.50: L = 2π(D/2 − a), zero at a/D = 0.5
                self.assertIsNone(c['material'])
                self.assertIn('bolt solution (KBSC, 9B.11.4, Figure 9B.32)', c['material_error'])
                self.assertIn('Eq. 9F.83', c['material_error'])
                [item] = [i for i in c['items'] if i['loc'] == ['material']]
                self.assertEqual(item['tab'], 'properties')
                with self.assertRaisesRegex(ValueError, 'Figure 9B.32'):
                    crack_front_length(CalculationRequest.model_validate(row['request']))
                supplied = copy.deepcopy(row['request'])
                supplied['material'] = {'mode': 'supplied'}
                supplied['inputs']['toughness'] = 90000.0
                self.assertGreater(calculate(CalculationRequest.model_validate(supplied))['material']['toughness'], 0)   # the geometry itself is fine

    def test_a_nozzle_corner_crack_is_refused_too(self):
        r = with_master(by_route('nozzle_corner'))
        with self.assertRaisesRegex(ValueError, 'two surfaces'):
            crack_front_length(CalculationRequest.model_validate(r))
        c = request_check(r)
        self.assertIsNone(c['material'])
        self.assertIn('Eq. 9F.83', c['material_error'])


class R77LiteralLengthTests(unittest.TestCase):
    """2c read as the flaw's length at the surface it breaks, from the figure of each solution; finite and non-zero over each route's own
    depth range, with the 4 in cap left to the KJc equation."""

    def test_round_bar_fronts(self):
        straight = with_master(by_route('bar_straight'))
        d = straight['inputs']['thickness']
        for ratio in (0.0625, 0.25, 0.5, 0.625):                                  # 9B.11.2.2(b): 0.0625 ≤ a/2Ro ≤ 0.625
            r = copy.deepcopy(straight)
            r['inputs']['depth'] = ratio*d
            request = CalculationRequest.model_validate(r)
            length, basis, literal = crack_front_length(request)
            with self.subTest(front='straight', ratio=ratio):
                self.assertAlmostEqual(length, 2*math.sqrt(ratio*d*(d - ratio*d)), places=12)
                self.assertGreater(length, 0)
                self.assertFalse(literal)
                run = calculate(request)
                self.assertTrue(any('EDR-H94' in w for w in run['limitations']))
                self.assertIn('Figure 9B.31', run['material']['crack_front_basis'])
        semi = with_master(by_route('bar_semi_circular'))
        for ratio in (0.05, 0.3, 0.6):                                           # 9B.11.3.2(b): a/2Ro ≤ 0.6
            r = copy.deepcopy(semi)
            r['inputs']['depth'] = ratio*semi['inputs']['thickness']
            length, basis, _ = crack_front_length(CalculationRequest.model_validate(r))
            with self.subTest(front='semi_circular', ratio=ratio):
                self.assertAlmostEqual(length, 2*r['inputs']['depth'], places=12)   # 0.99.50 read the arc πa
        full = with_master(by_route('bar_360'))
        length, basis, _ = crack_front_length(CalculationRequest.model_validate(full))
        self.assertAlmostEqual(length, math.pi*full['inputs']['thickness'], places=12)
        self.assertIn('Figure 9B.30', basis)

    def test_shell_360_cracks_read_the_cracked_surface(self):
        circ = next(s for s in samples() if (s['request'].get('circumferential') or {}).get('shape') == '360')
        r = with_master(circ['request'])
        request = CalculationRequest.model_validate(r)
        length, basis, literal = crack_front_length(request)
        i = request.inputs
        expected = 2*math.pi*(i.inside_radius if request.circumferential.surface == 'inside' else i.inside_radius + i.thickness)
        self.assertAlmostEqual(length, expected, places=9)                       # 0.99.50 read the circumference at the crack front
        self.assertFalse(literal)
        for s in samples():
            if s['request'].get('ring'):
                rr = CalculationRequest.model_validate(with_master(s['request']))
                length, basis, _ = crack_front_length(rr)
                self.assertAlmostEqual(length, 2*math.pi*rr.inputs.inside_radius, places=9)
                self.assertIn('inside surface', basis)
                break

    def test_the_semi_elliptical_and_infinite_readings_are_literal(self):
        r = CalculationRequest.model_validate(with_master(by_route('cyl_long_surface')))
        self.assertEqual(crack_front_length(r), (2*r.inputs.half_length, 'semi-elliptical crack: 2c', True))
        run = calculate(r)
        self.assertFalse(any('EDR-H94' in w for w in run['limitations']))
        r = CalculationRequest.model_validate(with_master(by_route('plt_surface_infinite')))
        length, basis, literal = crack_front_length(r)
        self.assertEqual((length, literal), (4.0 if r.inputs.unit_system == 'US' else 100.0, True))

    def test_every_other_sample_previews_and_the_preview_equals_the_run(self):
        checked = 0
        for s in samples():
            if s['request'].get('nozzle') or (s['request'].get('bar') or {}).get('shape') == 'bolt':
                continue
            r = with_master(s['request'])
            with self.subTest(sample=s['id'], route=s['route']):
                c = request_check(r)
                self.assertIsNotNone(c['material'], c['material_error'])
                run = calculate(CalculationRequest.model_validate(r))
                self.assertAlmostEqual(run['material']['toughness'], c['material']['toughness'], places=6)
                self.assertGreater(run['material']['crack_front_length'], 0)
                checked += 1
        self.assertGreater(checked, 40)


if __name__ == '__main__':
    unittest.main()
