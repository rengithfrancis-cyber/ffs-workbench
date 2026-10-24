"""The owner's three workbooks (0.92.0): every option maps to a product route, the solution guide offers every assessment
solution the map claims, and the new Annex 9F routes reproduce the workbook's own numbers."""
import itertools
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.engine import calculate
from backend.ffs.models import CalculationRequest, SphereOptions, ThroughWallRequest
from backend.ffs.solution_guide import guide
from backend.ffs.toughness_9f import asme_viii_toughness, charpy_tref, cv_lower, cv_upper, subsize_charpy
from test_manual_fad import payload, to_si

ROOT = Path(__file__).resolve().parents[1]
MAP = json.loads((ROOT/'docs'/'workbook_option_map.json').read_text())
BASE = dict(reference_source='Owner workbook check', applicability_note='Carbon steel plate')


def kmat(material, temperature=-10, si=False):
    d = to_si(payload()) if si else payload()
    d['inputs']['temperature'] = temperature
    d['material'] = material
    return calculate(CalculationRequest.model_validate(d))['material']


class MapTests(unittest.TestCase):
    def test_every_option_is_mapped_and_none_is_missing(self):
        nine_b = [o for o in MAP['options'] if o['workbook'] == '9B']
        self.assertEqual(len(nine_b), 95)
        self.assertFalse([o for o in MAP['options'] if o['status'].startswith('not available')])
        self.assertEqual([o['identifier'] for o in nine_b if o['status'] == 'guide only'], ['KI-Elb-1'])   # 9B.7 itself gives no elbow solution
        self.assertEqual(len([o for o in MAP['options'] if o['workbook'] == '9F']), 13)
        self.assertEqual(len([o for o in MAP['options'] if o['workbook'] == 'Hydro']), 10)

    def test_the_guide_offers_every_assessment_solution_the_map_claims(self):
        claimed = {o['solution'] for o in MAP['options'] if o['workbook'] == '9B' and 'saved assessment' in o['route']}
        offered = set()
        comps = ['cylinder', 'sphere', 'plate', 'nozzle', 'ring_stiffened_cylinder', 'fillet_tee_joint']
        for comp, crack, orient, extent, loading in itertools.product(comps, ['surface', 'through_wall', 'embedded', 'corner'], ['longitudinal', 'circumferential'],
                                                                      ['finite', 'full'], ['pressure', 'membrane_bending', 'polynomial']):
            for extra in ({}, {'nozzle_position': 'B'}, {'attachment': 'sphere'}):
                g = guide({'component': comp, 'crack': crack, 'orientation': orient, 'extent': extent, 'loading': loading, **extra})
                offered |= {s['code'] for c in g['candidates'] if c['status'] == 'available' for s in c['solutions']}
        self.assertEqual(claimed - offered, set())

    def test_tool_routes_exist(self):
        with tempfile.TemporaryDirectory() as d:
            client = TestClient(create_app(Path(d)/'m.sqlite'))
            paths = {r.path for r in client.app.routes}
            for tool in ('/api/hole-crack', '/api/through-wall', '/api/weight-function', '/api/plate-crack', '/api/sphere-crack', '/api/nozzle-crack',
                         '/api/ring-crack', '/api/fillet-crack', '/api/infinite-crack', '/api/circumferential-crack', '/api/embedded-crack', '/api/charpy-subsize'):
                self.assertIn(tool, paths)
            client.close()

    def test_nozzle_positions_follow_9b83(self):
        # 0.99.38 (UI-011/013): crack A is a circumferential neck crack; KCTCC1/KCTCC2 are one route (the loading picks the equation)
        a = guide({'component': 'nozzle', 'crack': 'through_wall', 'nozzle_position': 'A', 'orientation': 'circumferential', 'loading': 'pressure'})
        self.assertEqual([[s['code'] for s in c['solutions']] for c in a['candidates']], [['KCTCC1', 'KCTCC2']])
        d = guide({'component': 'nozzle', 'crack': 'surface', 'nozzle_position': 'D_F', 'loading': 'polynomial'})
        self.assertEqual([(c['solutions'][0]['code'], c['status'], c['geometry']) for c in d['candidates']], [('KPSCE3', 'available', 'arbitrary')])
        e = guide({'component': 'elbow', 'crack': 'surface'})
        self.assertIn('9B.7', e['candidates'][0]['note'])


class ToughnessTests(unittest.TestCase):
    """Values from the workbook's ASME XI, ASME VIII-1 & 2, Master Curve option D and Upper Shelf sheets (σys 36 ksi, TDMT −10 °F, curve A)."""

    def test_charpy_transition_and_tref(self):
        self.assertAlmostEqual(cv_upper(36, False), 54.837702556512234, places=9)
        self.assertAlmostEqual(cv_lower(False), 3.24, places=12)
        self.assertAlmostEqual(charpy_tref('A', 36, 'carbon', 15, False)[0], 73.73637587964583, places=9)
        self.assertEqual(charpy_tref('A', 36, 'carbon', None, False)[1]['cv'], 15.0)            # 9F.2.4.3 default for carbon steel
        self.assertEqual(charpy_tref('A', 36, 'low_alloy', None, False)[1]['cv'], 20.0)
        si = charpy_tref('A', 36*6.894757, 'carbon', 15*1.355818, True)[0]
        self.assertAlmostEqual(si*1.8 + 32, 73.74, delta=0.2)
        with self.assertRaisesRegex(ValueError, 'C_V-LS < C_V < C_V-US'):
            charpy_tref('A', 36, 'carbon', 80, False)

    def test_asme_xi_route_with_the_hydrogen_rule(self):
        m = dict(mode='indexed_curve', tref_method='charpy_exemption', exemption_curve='A', specified_yield=36000, charpy_energy=15, **BASE)
        self.assertAlmostEqual(kmat({**m, 'curve': 'KIC'})['toughness'], 37084.6483467562, delta=0.5)
        r = kmat({**m, 'curve': 'KIR', 'hydrogen': 'unknown'})
        self.assertAlmostEqual(r['toughness'], 30467.47364178372, delta=0.5); self.assertIn('KIR', r['hydrogen_rule'])
        with self.assertRaisesRegex(ValueError, 'use the crack-arrest curve KIR'):
            CalculationRequest.model_validate({**payload(), 'material': {**m, 'curve': 'KIC', 'hydrogen': 'yes'}})
        self.assertEqual(r['tref_derivation']['equations'][-1], '9F.29')
        plain = {'mode': 'indexed_curve', 'curve': 'KIC', 'reference_temperature': 20, **BASE}
        self.assertEqual(set(CalculationRequest.model_validate({**payload(), 'material': plain}).model_dump()['material']),
                         {'mode', 'curve', 'reference_temperature', 'reference_source', 'applicability_note', 'upper_shelf_toughness'})   # record shape kept

    def test_asme_viii_test_data_and_upper_shelf_b(self):
        self.assertAlmostEqual(asme_viii_toughness(-10, 'A', 36, 'dynamic', False)[0], 28.612694031876142, places=9)
        self.assertAlmostEqual(asme_viii_toughness(-10, 'A', 36, 'static', False)[0], 40.05943584033965, places=9)
        self.assertAlmostEqual(kmat({'mode': 'asme_viii', 'exemption_curve': 'A', 'specified_yield': 36000, 'rate': 'static', **BASE})['toughness'], 40059.4358, delta=0.5)
        si = kmat({'mode': 'asme_viii', 'exemption_curve': 'A', 'specified_yield': 36*6.894757, 'rate': 'static', **BASE}, temperature=(-10-32)/1.8, si=True)
        self.assertAlmostEqual(si['toughness']/1.098843, 40.059, delta=0.05)
        self.assertAlmostEqual(kmat({'mode': 'test_data', 'test_input': 'j', 'test_j': 20, 'modulus': 29e6, **BASE})['toughness'], 25246.042, delta=0.01)
        self.assertAlmostEqual(kmat({'mode': 'test_data', 'test_input': 'ctod', 'test_ctod': 0.001, 'test_m': 1.4, 'test_yield': 36000, 'test_tensile': 58000,
                                     'modulus': 29e6, **BASE})['toughness'], 45792.17, delta=0.05)
        self.assertEqual(kmat({'mode': 'upper_shelf_charpy', 'option': 'B', 'chemistry': 'unknown', **BASE})['toughness'], 100000.0)
        self.assertEqual(kmat({'mode': 'upper_shelf_charpy', 'option': 'B', 'chemistry': 'qualified', **BASE})['toughness'], 200000.0)
        with self.assertRaisesRegex(ValueError, 'Option A needs'):
            CalculationRequest.model_validate({**payload(), 'material': {'mode': 'upper_shelf_charpy', **BASE}})

    def test_subsize_with_the_errata_sign(self):
        r = subsize_charpy(30, 60, 0.125, False)
        self.assertAlmostEqual(r['cv_std'], 30*(10/25.4)/0.125, places=9)                   # 9F.1: C_V-std = C_V-ss·(t_std/t_ss)
        self.assertAlmostEqual(r['t_shift'], 63.89073039147623, places=9)                   # 9F.4 with the errata 23-879 item 16 sign (as the workbook)
        self.assertIn('EDR-D14', r['caution'])
        si = subsize_charpy(30, 15.56, 3.175, True)
        self.assertAlmostEqual(si['t_shift']*1.8, r['t_shift'], delta=0.1)


class ReportTests(unittest.TestCase):
    def test_every_new_toughness_route_prints_in_the_engineering_report(self):
        routes = {
            'ASME XI Tref from the exemption curve': {'mode': 'indexed_curve', 'curve': 'KIR', 'hydrogen': 'yes', 'tref_method': 'charpy_exemption',
                                                      'exemption_curve': 'A', 'specified_yield': 36000, **BASE},
            'ASME B&PV Code, Section VIII': {'mode': 'asme_viii', 'exemption_curve': 'B', 'specified_yield': 38000, 'rate': 'dynamic', **BASE},
            'Test Result': {'mode': 'test_data', 'test_input': 'j', 'test_j': 400, 'modulus': 29e6, **BASE},
            'Option B': {'mode': 'upper_shelf_charpy', 'option': 'B', 'chemistry': 'unknown', **BASE}}
        with tempfile.TemporaryDirectory() as d:
            client = TestClient(create_app(Path(d)/'r.sqlite'))
            for needle, material in routes.items():
                rec = client.post('/api/assessments', json={**payload(), 'name': needle, 'material': material})
                self.assertEqual(rec.status_code, 201, rec.text)
                html = client.get(f"/api/assessments/{rec.json()['id']}/engineering-report")
                self.assertEqual(html.status_code, 200, needle)
                self.assertIn(needle.split(' Tref')[0] if 'Tref' not in needle else 'exemption curve A Charpy transition', html.text)
            client.close()


class LinearLoadingTests(unittest.TestCase):
    def test_first_order_polynomial_through_wall(self):
        tw = ThroughWallRequest.model_validate({'unit_system': 'US', 'loading': 'membrane_bending', 'inside_radius': 30, 'thickness': 1, 'half_length': 2,
                                                'yield_strength': 40000, 'toughness': 80000, 'linear_stress': [20000, -8000]})
        self.assertEqual((tw.membrane_stress, tw.bending_stress), (16000.0, 4000.0))
        with self.assertRaisesRegex(ValueError, 'membrane-and-bending'):
            SphereOptions.model_validate({'shape': 'through_wall', 'loading': 'pressure', 'linear_stress': [1, 2]})
        with tempfile.TemporaryDirectory() as d:
            client = TestClient(create_app(Path(d)/'l.sqlite'))
            same = client.post('/api/through-wall', json={**tw.model_dump(), 'linear_stress': None}).json()
            lin = client.post('/api/through-wall', json=tw.model_dump()).json()
            self.assertEqual(same['kr'] if 'kr' in same else same.get('fad_status'), lin['kr'] if 'kr' in lin else lin.get('fad_status'))
            self.assertEqual(client.post('/api/charpy-subsize', json={'unit_system': 'US', 'cv_ss': 30, 'tt_ss': 60, 't_ss': 1.0}).status_code, 422)
            client.close()


if __name__ == '__main__':
    unittest.main()
