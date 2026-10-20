"""Annex 9B.4 / 9C.4 plates with holes (0.98.6): the printed limits and notes recorded with every result (PDF 539–545, 753–755, 784–785)."""
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.hole import hole
from backend.ffs.models import HoleRequest

BASE = dict(unit_system='US', thickness=1.0, hole_radius=1.0, half_length=0.4, membrane_stress=15000, yield_strength=40000, toughness=80000)


def run(**kw):
    return hole(HoleRequest(**{**BASE, **kw}))


class HoleLimitsTests(unittest.TestCase):
    def test_through_wall_limits(self):
        r = run(kind='tc1', cracks='one', half_length=0.5, biaxiality=0.5, bending_stress=2000)
        self.assertEqual([l['clause'] for l in r['limits']][:2], ['9B.4.1.2(b)', '9B.4.1.2(c)'])
        self.assertAlmostEqual(r['limits'][1]['value'], 0.5); self.assertTrue(all(l['satisfied'] for l in r['limits']))
        r2 = run(kind='tc2', cracks='two', half_length=0.5)
        self.assertEqual(r2['limits'][0]['clause'], '9B.4.2.2(b)'); self.assertIn('9B.8(b)', r2['limits'][0]['condition'])

    def test_surface_and_corner_limits(self):
        sc1 = run(kind='sc1', depth=0.3, half_width=6.0)
        clauses = [l['clause'] for l in sc1['limits']]
        self.assertEqual(clauses[:5], ['9B.4.3.2(b)(1)', '9B.4.3.2(b)(2)', '9B.4.3.2(b)(3)', '9B.4.3.2(b)(4)', '9B.4.3.2(b)(5)'])
        self.assertAlmostEqual(next(l for l in sc1['limits'] if l['clause'] == '9B.4.3.2(b)(4)')['value'], 1.4/6.0)
        self.assertTrue(all(l['satisfied'] for l in sc1['limits']))
        sc2 = run(kind='sc2', depth=0.3, bending_stress=3000, cracks='one')
        self.assertEqual(next(l for l in sc2['limits'] if l['clause'] == '9B.4.4.2(b)(2)')['satisfied'], True)
        self.assertEqual(next(l for l in sc2['limits'] if l['clause'] == '9B.4.4.2(c)')['note'], 'applied')
        tension_only = run(kind='sc2', depth=0.9, half_length=0.6, bending_stress=0)
        self.assertEqual(next(l for l in tension_only['limits'] if l['clause'] == '9B.4.4.2(b)(2)')['note'], 'no bending entered')
        self.assertTrue(next(l for l in tension_only['limits'] if l['clause'] == '9B.4.4.2(b)(1)')['satisfied'])

    def test_api_lists_limits(self):
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            r = client.post('/api/hole-crack', json={**BASE, 'kind': 'sc2', 'depth': 0.3}).json()
            self.assertEqual(r['calculator_version'], '1.2.0'); self.assertEqual(r['figure']['figure_figure'], '9B.10')
            self.assertTrue(any(l['clause'] == '9B.4.4.2(b)(4)' for l in r['limits']))
            self.assertEqual(client.get('/api/development').json()['versions']['hole_crack_calculator'], '1.2.0')


if __name__ == '__main__':
    unittest.main()
