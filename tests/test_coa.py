"""Annex 9E crack opening area, through-wall longitudinal cylinder crack (supplied 2021 PDF 859–866)."""
import math
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.coa import _dataset, crack_opening_area, fit, parameters, plasticity_factor
from backend.ffs.models import CrackOpeningAreaRequest

MPA = 0.006894757293168361


def request(**values):
    return CrackOpeningAreaRequest.model_validate({'unit_system': 'US', 'inside_radius': 60, 'thickness': 1, 'half_length': 1.6,
                                                   'modulus': 29e6, 'pressure': 275, **values})


class TableTests(unittest.TestCase):
    def test_c_to_zero_limits_match_the_printed_limit_equations(self):
        data = _dataset()
        for row in data['ri_over_t']:
            ri, t = row, 1; ro = ri+t
            inside, outside = data['coefficients']['inside'], data['coefficients']['outside']
            self.assertAlmostEqual(inside['Hp'][str(row)][0]/(2*ro**2/(ro**2-ri**2)*t/ro), 1, delta=0.02)        # Eq. 9E.3
            self.assertAlmostEqual(outside['Hp'][str(row)][0]/((ro**2+ri**2)/(ro**2-ri**2)*t/ro), 1, delta=0.025)  # Eq. 9E.2
            self.assertAlmostEqual(inside['H0'][str(row)][0], 1, delta=0.015)                                        # Eq. 9E.6
            self.assertAlmostEqual(outside['H0'][str(row)][0], 1, delta=0.015)                                       # Eq. 9E.7
            self.assertAlmostEqual(outside['H1'][str(row)][0], 1, delta=0.005)                                       # Eq. 9E.8
            self.assertEqual(inside['H1'][str(row)][0], 0.0)                                                        # Eq. 9E.9
        # Spot values read from the rendered tables.
        self.assertEqual(data['coefficients']['inside']['Hp']['1'], [1.3285, -0.0205, 0.29616, 0.00713, 0.60958, -0.0459, 0.0050461, 0.0])
        self.assertEqual(data['coefficients']['outside']['H1']['100'][-2:], [0.017392, 0.0])

    def test_fit_interpolation_and_ri_over_t_bounds(self):
        data = _dataset()
        a = data['coefficients']['inside']['H0']['20']
        self.assertEqual(fit(a, 0), a[0])
        lam = 0.7
        h20 = fit(data['coefficients']['inside']['Hp']['20'], lam); h60 = fit(data['coefficients']['inside']['Hp']['60'], lam)
        mid, info = parameters('inside', 40, lam)
        self.assertAlmostEqual(mid['Hp'], (h20+h60)/2, places=14); self.assertEqual(info['rows'], [20, 60])
        exact, info = parameters('inside', 60, lam)
        self.assertEqual(exact['Hp'], h60); self.assertEqual(info['rows'], [60])
        capped, info = parameters('outside', 250, lam)
        self.assertEqual(info['ri_over_t_used'], 100)
        self.assertEqual(capped['Hp'], fit(data['coefficients']['outside']['Hp']['100'], lam))
        with self.assertRaisesRegex(ValueError, 'below the Annex 9E tables'):
            parameters('inside', 0.9, lam)

    def test_plasticity_factor(self):
        self.assertEqual(plasticity_factor(0), 1.008)
        self.assertAlmostEqual(plasticity_factor(1.2), 1.008-0.33015*1.44+5.53696*1.2**4-3.96974*1.2**6+2.00844*1.2**8, places=12)
        with self.assertRaises(ValueError):
            plasticity_factor(1.21)


class CoaTests(unittest.TestCase):
    def test_pressure_coa_eq_9e_1_by_hand(self):
        result = crack_opening_area(request(), 'US')
        lam = 1.818*1.6/math.sqrt(60)
        self.assertAlmostEqual(result['lambda'], lam, places=14)
        hp = fit(_dataset()['coefficients']['inside']['Hp']['60'], lam)
        self.assertAlmostEqual(result['surfaces']['inside']['coa_pressure'], hp*(275*61/1)*(2*math.pi*1.6**2/29e6), places=15)
        self.assertIsNone(result['surfaces']['inside']['coa'])

    def test_membrane_bending_eq_9e_5_superposition_and_closure(self):
        loads = crack_opening_area(request(pressure=0, membrane=10000, bending=4000), 'US')
        for name in ('inside', 'outside'):
            s = loads['surfaces'][name]
            self.assertAlmostEqual(s['coa_elastic'], (10000*s['H0']+4000*(s['H0']-2*s['H1']))*2*math.pi*1.6**2/29e6, places=15)
        both = crack_opening_area(request(membrane=10000, bending=4000), 'US')
        pressure = crack_opening_area(request(), 'US')
        for name in ('inside', 'outside'):
            self.assertAlmostEqual(both['surfaces'][name]['coa_elastic'],
                                   pressure['surfaces'][name]['coa_elastic']+loads['surfaces'][name]['coa_elastic'], places=15)
        # Strong through-wall bending closes the outside surface (H0 - 2H1 < 0 there).
        closed = crack_opening_area(request(pressure=0, membrane=1000, bending=20000), 'US')
        self.assertTrue(closed['surfaces']['outside']['closed'])
        self.assertTrue(any('9E.1.2.3' in note for note in closed['notes']))

    def test_scaling_linearity_and_units(self):
        base = crack_opening_area(request(membrane=5000, load_ratio=0.5), 'US')
        k = 2.5
        scaled = crack_opening_area(request(inside_radius=60*k, thickness=k, half_length=1.6*k, membrane=5000, load_ratio=0.5), 'US')
        for name in ('inside', 'outside'):
            self.assertAlmostEqual(scaled['surfaces'][name]['coa']/base['surfaces'][name]['coa'], k**2, places=12)
        stiffer = crack_opening_area(request(modulus=58e6, membrane=5000, load_ratio=0.5), 'US')
        self.assertAlmostEqual(stiffer['surfaces']['inside']['coa']/base['surfaces']['inside']['coa'], 0.5, places=12)
        si = crack_opening_area(request(unit_system='SI', inside_radius=60*25.4, thickness=25.4, half_length=1.6*25.4,
                                        modulus=29e6*MPA, pressure=275*MPA, membrane=5000*MPA, load_ratio=0.5), 'SI')
        for name in ('inside', 'outside'):
            self.assertAlmostEqual(si['surfaces'][name]['coa']/(base['surfaces'][name]['coa']*25.4**2), 1, places=12)
        self.assertEqual(si['area_unit'], 'mm²')
        self.assertAlmostEqual(base['surfaces']['inside']['coa']/base['surfaces']['inside']['coa_elastic'], plasticity_factor(0.5), places=14)

    def test_api(self):
        with tempfile.TemporaryDirectory() as directory:
            with TestClient(create_app(Path(directory)/'test.sqlite')) as client:
                ok = client.post('/api/crack-opening-area', json=request(load_ratio=0.45).model_dump())
                self.assertEqual(ok.status_code, 200); self.assertEqual(ok.json()['disposition'], 'not_evaluated')
                self.assertEqual(ok.json()['coa_version'], '1.2.0')
                bad = request().model_dump(); bad['load_ratio'] = 1.3
                self.assertEqual(client.post('/api/crack-opening-area', json=bad).status_code, 422)
                thin = request(inside_radius=0.5, thickness=1).model_dump()
                response = client.post('/api/crack-opening-area', json=thin)
                self.assertEqual(response.status_code, 422); self.assertIn('Ri/t = 0.5', response.json()['detail'])



class CircumferentialTests(unittest.TestCase):
    def test_row_groups_are_h0_h1_h5_by_their_limits(self):
        data = _dataset('circumferential')
        for row in data['ri_over_t']:
            ratio = row/(row+1)
            inside, outside = data['coefficients']['inside'], data['coefficients']['outside']
            self.assertAlmostEqual(inside['H0'][str(row)][0]/ratio**2, 1, delta=0.035)         # Eq. 9E.12/9E.16
            self.assertLess(abs(inside['H1'][str(row)][0]), 0.08)                             # Eq. 9E.18 (fit scatter)
            self.assertAlmostEqual(inside['H5'][str(row)][0]/ratio**3, 1, delta=0.025)         # Eq. 9E.21
            for name in ('H0', 'H1', 'H5'):
                self.assertAlmostEqual(outside[name][str(row)][0], 1, delta=0.03)              # Eqs. 9E.11/15/17/20
        self.assertEqual(data['coefficients']['outside']['H0']['3'][4], -0.041762)           # sign confirmed on the render
        self.assertEqual(len(data['coefficients']['inside']['H5']['1']), 6)

    def test_equations_by_hand(self):
        req = lambda **v: request(orientation='circumferential', inside_radius=10, thickness=1, half_length=2, modulus=29e6, **v)
        lam = 1.818*2/math.sqrt(10)
        result = crack_opening_area(req(pressure=500, membrane=2000, bending=1000, moment=1e6), 'US')
        data = _dataset('circumferential')['coefficients']
        for surface in ('inside', 'outside'):
            h0 = fit(data[surface]['H0']['10'], lam); h1 = fit(data[surface]['H1']['10'], lam); h5 = fit(data[surface]['H5']['10'], lam)
            s = result['surfaces'][surface]; shape = 2*math.pi*4/29e6
            self.assertAlmostEqual(s['coa_pressure'], h0*500*121/(121-100)*shape, places=15)                    # Eq. 9E.10
            self.assertAlmostEqual(s['coa_membrane_bending'], (2000*h0+1000*(h0-2*h1))*shape, places=15)        # Eq. 9E.14
            self.assertAlmostEqual(s['coa_global_bending'], h5*1e6*11/((math.pi/4)*(11**4-10**4))*shape, places=15)  # Eq. 9E.19
            self.assertAlmostEqual(s['coa_elastic'], s['coa_pressure']+s['coa_membrane_bending']+s['coa_global_bending'], places=15)
        self.assertEqual(result['equations'], ['9E.10', '9E.14', '9E.19']); self.assertEqual(result['clause'], '9E.2.2')
        with self.assertRaisesRegex(Exception, 'circumferential'):
            request(moment=1000)

    def test_si_scaling(self):
        us = crack_opening_area(request(orientation='circumferential', inside_radius=10, thickness=1, half_length=2, modulus=29e6,
                                        pressure=500, moment=1e6), 'US')
        si = crack_opening_area(request(unit_system='SI', orientation='circumferential', inside_radius=254, thickness=25.4, half_length=50.8,
                                        modulus=29e6*MPA, pressure=500*MPA, moment=1e6*4.4482216152605*25.4), 'SI')
        for surface in ('inside', 'outside'):
            self.assertAlmostEqual(si['surfaces'][surface]['coa_elastic']/(us['surfaces'][surface]['coa_elastic']*25.4**2), 1, places=9)



class SphereTests(unittest.TestCase):
    def test_limits_and_confirmed_cells(self):
        data = _dataset('sphere_meridional')
        self.assertEqual(data['ri_over_t'], [3, 5, 10, 20, 60, 100])
        for row in data['ri_over_t']:
            ri, ro = row, row+1
            inside, outside = data['coefficients']['inside'], data['coefficients']['outside']
            self.assertAlmostEqual(inside['Hp'][str(row)][0]/(1.5*ri**2*(ro**2-ri**2)/(ro*(ro**3-ri**3))), 1, delta=0.015)  # Eq. 9E.24
            self.assertAlmostEqual(outside['Hp'][str(row)][0]/((ro**3+0.5*ri**3)/(ro**3-ri**3)*(ro**2-ri**2)/ro**2), 1, delta=0.01)  # 9E.23
            self.assertAlmostEqual(inside['H0'][str(row)][0]/(ri/ro)**2, 1, delta=0.015)                              # Eq. 9E.28
            self.assertLess(abs(inside['H1'][str(row)][0]), 0.025)                                                    # Eq. 9E.30
            self.assertAlmostEqual(outside['H0'][str(row)][0], 1, delta=0.015); self.assertAlmostEqual(outside['H1'][str(row)][0], 1, delta=0.015)
        # Cells OCR missed, confirmed on the rendered pages.
        self.assertEqual(data['coefficients']['inside']['H0']['3'][2:4], [-2.1874, 2.8054])
        self.assertEqual(data['coefficients']['outside']['Hp']['3'][5:7], [0.73545, -0.11832])

    def test_polynomial_equations_and_project_lambda_limit(self):
        req = lambda c, **v: request(orientation='sphere_meridional', inside_radius=60, thickness=1, half_length=c, modulus=29e6, **v)
        result = crack_opening_area(req(3, pressure=100, membrane=1000, bending=500), 'US')
        lam = 1.818*3/math.sqrt(60)
        data = _dataset('sphere_meridional')['coefficients']
        for surface in ('inside', 'outside'):
            poly = lambda name: sum(a*lam**i for i, a in enumerate(data[surface][name]['60']))
            s = result['surfaces'][surface]; shape = 2*math.pi*9/29e6
            self.assertAlmostEqual(s['Hp'], poly('Hp'), places=12)
            self.assertAlmostEqual(s['coa_pressure'], poly('Hp')*100*61**2/(61**2-60**2)*shape, places=15)     # Eq. 9E.22
            self.assertAlmostEqual(s['coa_membrane_bending'], (1000*poly('H0')+500*(poly('H0')-2*poly('H1')))*shape, places=15)  # 9E.26
        self.assertEqual((result['clause'], result['equations']), ('9E.2.3', ['9E.22', '9E.26']))
        limit_c = 8*math.sqrt(60)/1.818
        crack_opening_area(req(limit_c*0.999, pressure=100), 'US')
        with self.assertRaisesRegex(ValueError, 'project limit'):
            crack_opening_area(req(limit_c*1.001, pressure=100), 'US')
        with self.assertRaisesRegex(ValueError, 'Ri/t ≥ 3'):
            crack_opening_area(request(orientation='sphere_meridional', inside_radius=2, thickness=1, half_length=0.5, modulus=29e6, pressure=1), 'US')
        with self.assertRaisesRegex(Exception, 'circumferential'):
            req(3, moment=10)


if __name__ == '__main__':
    unittest.main()
