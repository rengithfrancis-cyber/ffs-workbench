"""0.99.52 (EDR-H95): repair of Codex's closure review of 0.99.51 (docs/CODEX_REVIEW_09951.md): R-80 an embedded crack's `shape == 'infinite'`
is dispatched on the component and orientation for the Master Curve length: a plate or longitudinal cylinder crack (KPECL, KCECLL) is an
infinite-length crack (literal); a circumferential cylinder crack or a sphere crack (KCECCL, KSECCL) is a 360° ring inside the wall, read in
the crack plane at the farther of its two possible radii, warned as pending PE confirmation and recorded with the toughness. R-79 is frontend
behaviour (tests/browser/repair-09952.spec.cjs). Codex's embedded probe rows are read unchanged from docs/evidence/codex-review-09951-20261028/."""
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

EVIDENCE = Path(__file__).resolve().parents[1]/'docs/evidence/codex-review-09951-20261028'
MASTER = {'mode': 'master_curve', 't0_method': 'supplied', 'reference_temperature': 0.0, 'probability': 0.05,
          'reference_source': 'ASTM E1921 report', 'applicability_note': 'Ferritic material'}


def with_master(request):
    r = copy.deepcopy(request)
    r['material'] = {**MASTER, 'reference_temperature': -18.0 if r['inputs']['unit_system'] == 'SI' else 0.0}
    if r['inputs'].get('temperature') is None:
        r['inputs']['temperature'] = 20.0 if r['inputs']['unit_system'] == 'SI' else 68.0
    return r


def sample(sid):
    return next(s for s in samples() if s['id'] == sid)['request']


def ring_length(body):
    i, e = body['inputs'], body['embedded']
    return 2*math.pi*(i['inside_radius'] + max(e['d1'], i['thickness'] - e['d1']))


class R80EmbeddedRingTests(unittest.TestCase):
    def test_codex_rows_are_read_as_rings_in_the_crack_plane_and_warned(self):
        rows = json.loads((EVIDENCE/'embedded-length.json').read_text())
        self.assertEqual([(r['sample'], r['scale']) for r in rows], [('sample-11', 1), ('sample-11', 0.02), ('sample-42', 1)])
        for row in rows:
            with self.subTest(sample=row['sample'], scale=row['scale']):
                request = CalculationRequest.model_validate(row['request'])
                length, basis, literal = crack_front_length(request)
                self.assertAlmostEqual(length, ring_length(row['request']), places=9)       # 0.99.51: (4.0, 'infinite-length crack …', True)
                self.assertFalse(literal)
                self.assertTrue(basis.startswith('embedded 360° crack'), basis)
                self.assertIn('KSECCL' if row['request']['embedded']['component'] == 'sphere' else 'KCECCL', basis)
                self.assertIn('EDR-C48', basis)                                             # the datum surface is not recorded
                run = calculate(request)
                self.assertEqual(run['material']['crack_front_basis'], basis)
                self.assertTrue(any('EDR-H95' in w and 'crack plane' in w for w in run['limitations']))   # 0.99.51: no warning
                check = request_check(row['request'])
                self.assertAlmostEqual(check['material']['toughness'], run['material']['toughness'], places=6)
                cap = 4.0
                if row['scale'] == 1:                                                        # both rings are longer than the cap: Kmat unchanged
                    self.assertGreater(length, cap)
                    self.assertEqual(run['material']['crack_front_length'], cap)
                    self.assertAlmostEqual(run['material']['toughness'], row['material']['toughness'], places=6)
                else:                                                                        # Codex's 0.02 scale: the whole shell is shorter than the cap
                    self.assertLess(length, cap)
                    self.assertAlmostEqual(run['material']['crack_front_length'], length, places=9)
                    self.assertGreater(run['material']['toughness'], row['material']['toughness'])   # 0.99.51 asserted the cap for a 2.6 in shell

    def test_the_ring_lies_inside_the_wall_and_is_symmetric_in_the_datum(self):
        rows = json.loads((EVIDENCE/'embedded-length.json').read_text())
        base = next(r['request'] for r in rows if r['scale'] == 0.02)
        i = base['inputs']
        lengths = {}
        for ratio in (0.1, 0.25, 0.4, 0.5, 0.6, 0.75, 0.9):                                  # 9B.3.7.2(d): 0.1 ≤ d1/t ≤ 0.9
            b = copy.deepcopy(base)
            b['embedded']['d1'] = ratio*i['thickness']
            b['inputs']['depth'] = 0.5*min(b['embedded']['d1'], i['thickness'] - b['embedded']['d1'])
            request = CalculationRequest.model_validate(b)
            length = crack_front_length(request)[0]
            with self.subTest(d1_over_t=ratio):
                self.assertGreaterEqual(length, 2*math.pi*i['inside_radius'] - 1e-9)
                self.assertLessEqual(length, 2*math.pi*(i['inside_radius'] + i['thickness']) + 1e-9)
                self.assertAlmostEqual(calculate(request)['material']['crack_front_length'], length, places=9)   # below the cap: never assumed
            lengths[ratio] = length
        for ratio in (0.1, 0.25, 0.4):
            self.assertAlmostEqual(lengths[ratio], lengths[round(1 - ratio, 2)], places=9)   # Ri + d1 or Ri + t − d1: the farther, either way
        self.assertAlmostEqual(lengths[0.5], 2*math.pi*(i['inside_radius'] + 0.5*i['thickness']), places=9)

    def test_the_genuinely_infinite_embedded_cracks_stay_literal(self):
        for sid in ('sample-37', 'sample-39'):                                               # plate KPECL, longitudinal cylinder KCECLL
            request = CalculationRequest.model_validate(with_master(sample(sid)))
            length, basis, literal = crack_front_length(request)
            with self.subTest(sample=sid):
                self.assertEqual((length, literal), (4.0, True))
                self.assertIn('infinite-length embedded crack', basis)
                run = calculate(request)
                self.assertFalse(any('EDR-H94' in w or 'EDR-H95' in w for w in run['limitations']))

    def test_elliptical_embedded_cracks_read_2c_as_entered(self):
        for sid in ('sample-08', 'sample-38', 'sample-40', 'sample-41'):
            request = CalculationRequest.model_validate(with_master(sample(sid)))
            length, basis, literal = crack_front_length(request)
            with self.subTest(sample=sid):
                self.assertEqual((length, literal), (2*request.inputs.half_length, True))
                self.assertTrue(basis.startswith('elliptical embedded crack'), basis)       # 0.99.51 labelled it semi-elliptical
        r = with_master(sample('sample-40'))
        r['inputs']['half_length'] = None
        self.assertIsNone(request_check(r)['material'])

    def test_every_embedded_sample_previews_exactly_the_run(self):
        checked = 0
        for s in samples():
            if not s['request'].get('embedded'):
                continue
            r = with_master(s['request'])
            with self.subTest(sample=s['id']):
                c = request_check(r)
                self.assertIsNotNone(c['material'], c['material_error'])
                run = calculate(CalculationRequest.model_validate(r))
                self.assertAlmostEqual(run['material']['toughness'], c['material']['toughness'], places=6)
                self.assertEqual(c['material']['crack_front_basis'], run['material']['crack_front_basis'])
                checked += 1
        self.assertEqual(checked, 9)


if __name__ == '__main__':
    unittest.main()
