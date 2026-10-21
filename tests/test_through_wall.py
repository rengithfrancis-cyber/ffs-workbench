"""KCTCL / RCTCL longitudinal through-wall crack (supplied 2021 PDF 545–546, 591–592, 776, 785)."""
import json
import math
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import create_app
from backend.ffs.fad import fad_ordinate
from backend.ffs.interaction_table import lookup_xi
from backend.ffs.models import ThroughWallRequest
from backend.ffs.through_wall import _dataset, folias_mt, influence, lambda_limit, rational, through_wall, u_factor
from backend.ffs.lbb import lbb
from backend.ffs.coa import crack_opening_area
from backend.ffs.models import LbbRequest
from types import SimpleNamespace

MPA = 0.006894757293168361
SIF = MPA*math.sqrt(0.0254)


def request(**values):
    return ThroughWallRequest.model_validate({'unit_system': 'US', 'inside_radius': 100, 'thickness': 1, 'half_length': 2,
                                              'yield_strength': 40000, 'toughness': 100000, **values})


class TableTests(unittest.TestCase):
    def test_dataset_structure_and_printed_values(self):
        data = _dataset()
        for surface in ('inside', 'outside'):
            rows = data['rows'][surface]
            self.assertEqual([r['label'] for r in rows], ['1/100', '1/60', '1/20', '1/10', '1/5', '1/3', '1/1'])
            self.assertEqual(rows[1]['t_over_ri'], 1/60); self.assertEqual(rows[5]['t_over_ri'], 1/3)
            self.assertTrue(all(len(r[g]) == 7 for r in rows for g in ('G0', 'G1', 'Gp')))
        self.assertEqual(data['rows']['inside'][1]['G1'], [0.00155, 1.96534, 0.17648, 1.46729, 9.45266, 3.82985, 0.01886])   # render-checked
        self.assertEqual(data['rows']['outside'][5]['Gp'], [0.89315, -1.161606, 1.75851, 2.9495, -2.178423, 4.09781, 0.558077])

    def test_flat_plate_limits_and_bending_sign(self):
        for t in (0.01, 1/60, 0.05, 0.1, 0.2, 1/3, 1.0):
            inside, _ = influence('inside', t, 1e-9)
            outside, _ = influence('outside', t, 1e-9)
            self.assertAlmostEqual(inside['G0'] - 2*inside['G1'], 1.0, delta=0.03)        # bending K = +σb√(πc) at the inside (1/3 row: 0.977)
            self.assertAlmostEqual(outside['G0'] - 2*outside['G1'], -1.0, delta=0.03)     # and −σb√(πc) at the outside
            self.assertAlmostEqual(inside['G0'], 1.0, delta=0.01); self.assertAlmostEqual(outside['G0'], 1.0, delta=0.015)

    def test_interpolation_and_limits(self):
        data = _dataset()
        g, evidence = influence('inside', 0.15, 2.0)
        expected = 0.5*rational(data['rows']['inside'][3]['G0'], 2.0) + 0.5*rational(data['rows']['inside'][4]['G0'], 2.0)
        self.assertAlmostEqual(g['G0'], expected, places=14); self.assertEqual(len(evidence['corners']), 2)
        exact, evidence = influence('outside', 1/3, 2.0)
        self.assertEqual(len(evidence['corners']), 1)
        with self.assertRaisesRegex(ValueError, 'extrapolation'):
            influence('inside', 0.005, 1.0)
        with self.assertRaisesRegex(ValueError, 'project limit'):
            influence('inside', 0.1, 9.01)


class CalculatorTests(unittest.TestCase):
    def test_pressure_k_and_reference_stress_by_hand(self):
        result = through_wall(request(pressure=500))
        lam = 1.818*2/math.sqrt(100)
        for point in result['points']:
            g, _ = influence(point['surface'], 0.01, lam)
            self.assertAlmostEqual(point['kp'], 500*101/1*g['Gp']*math.sqrt(math.pi*2), places=8)     # Eq. 9B.159
        mt = math.sqrt((1.02+0.4411*lam**2+0.006124*lam**4)/(1+0.02642*lam**2+1.533e-6*lam**4))       # Eq. 9C.8
        pm, pb = 500*100, 250
        self.assertAlmostEqual(result['reference_stress']['sigma_ref'], (pb + math.sqrt(pb**2 + 9*(mt*pm)**2))/3, places=8)  # 9C.47
        self.assertAlmostEqual(result['lr'], result['reference_stress']['sigma_ref']/40000, places=14)
        kr = [p['kp']/100000 for p in result['points']]
        self.assertEqual([p['fad']['kr'] for p in result['points']], kr)
        self.assertEqual(result['fad_status'], 'within_envelope' if max(kr) <= fad_ordinate(result['lr']) else 'outside_envelope')

    def test_membrane_bending_eq_9b157_and_sign(self):
        result = through_wall(request(loading='membrane_bending', membrane_stress=20000, bending_stress=5000, crack_face_pressure=300))
        lam = result['lambda']
        for point in result['points']:
            g, _ = influence(point['surface'], 0.01, lam)
            self.assertAlmostEqual(point['kp'], ((20300)*g['G0'] + 5000*(g['G0'] - 2*g['G1']))*math.sqrt(math.pi*2), places=8)
        inside, outside = result['points']
        self.assertGreater(inside['kp'], outside['kp'])            # positive bending is tension at the inside surface
        self.assertEqual(result['reference_stress']['pb'], 5000)

    def test_thin_shell_membrane_k_tracks_folias_mt(self):
        # Independent check: for a thin shell the membrane K averaged over the two surfaces follows σm·Mt·√(πc), Mt from Eq. 9C.8.
        for c in (1, 2, 5, 10):
            result = through_wall(request(half_length=c, loading='membrane_bending', membrane_stress=10000))
            average = sum(p['kp'] for p in result['points'])/2
            self.assertAlmostEqual(average/(10000*folias_mt(result['lambda'])*math.sqrt(math.pi*c)), 1.0, delta=0.08)

    def test_residual_interaction_and_units(self):
        us = through_wall(request(pressure=300, residual_membrane=20000, residual_bending=4000))
        for p in us['points']:
            self.assertAlmostEqual(p['fad']['kr'], (p['kp'] + p['fad']['phi']*p['k_residual'])/100000, places=12)
            ceff = 2 + (p['k_residual']/40000)**2/(6*math.pi)
            self.assertAlmostEqual(p['fad']['phi0'], math.sqrt(ceff/2), places=12)
            self.assertAlmostEqual(p['fad']['xi'], lookup_xi(us['lr'], p['fad']['x'])['xi'], places=12)
        si = through_wall(request(unit_system='SI', inside_radius=2540, thickness=25.4, half_length=50.8, pressure=300*MPA,
                                  residual_membrane=20000*MPA, residual_bending=4000*MPA, yield_strength=40000*MPA, toughness=100000*SIF))
        self.assertAlmostEqual(si['lr']/us['lr'], 1, places=12)
        for a, b in zip(si['points'], us['points']):
            self.assertAlmostEqual(a['fad']['kr']/b['fad']['kr'], 1, places=9)
            self.assertAlmostEqual(a['kp']/(b['kp']*SIF), 1, places=9)

    def test_refusals_and_api(self):
        with self.assertRaisesRegex(ValueError, 'membrane/bending mode only'):
            through_wall(request(pressure=100, membrane_stress=1000))
        with self.assertRaisesRegex(ValueError, 'leave internal pressure at 0'):
            through_wall(request(loading='membrane_bending', pressure=100, membrane_stress=1000))
        neg = through_wall(request(loading='membrane_bending', membrane_stress=1000, bending_stress=-20000))   # 0.99.23 (EDR-H62): STEP 8
        self.assertTrue(any('STEP 8' in p.get('step_8_9', '') for p in neg['points']))
        with self.assertRaisesRegex(ValueError, 'compressive or zero primary membrane'):
            through_wall(request(loading='membrane_bending', membrane_stress=0, residual_membrane=1000))
        with self.assertRaisesRegex(ValueError, 'project limit'):
            through_wall(request(pressure=100, half_length=60))
        with self.assertRaises(ValidationError):
            request(lr_max=1.2)
        with tempfile.TemporaryDirectory() as directory:
            with TestClient(create_app(Path(directory)/'test.sqlite')) as client:
                ok = client.post('/api/through-wall', json=request(pressure=300).model_dump())
                self.assertEqual(ok.status_code, 200); self.assertEqual(ok.json()['disposition'], 'not_evaluated')
                self.assertEqual(client.post('/api/through-wall', json=request(pressure=300, half_length=80).model_dump()).status_code, 422)



def circ(**values):
    return ThroughWallRequest.model_validate({'unit_system': 'US', 'orientation': 'circumferential', 'inside_radius': 60, 'thickness': 1,
                                              'half_length': 10, 'pressure': 275, 'yield_strength': 38000, 'toughness': 53523.1, **values})


class CircumferentialTests(unittest.TestCase):
    def test_dataset_rows_limits_and_notes(self):
        data = _dataset('circumferential')
        self.assertEqual(data['rows']['inside'][1]['G1'], [0.03182, 0.12329, 0.0, 0.0, -0.06494, 0.00123, 0.0])        # render-checked
        self.assertEqual(data['rows']['outside'][4]['G5'], [0.99776, -0.27776, 0.03097, 0.0, -0.36635, 0.05633, -0.00242])
        self.assertEqual(data['rows']['outside'][6]['lambda_max'], 6.0); self.assertEqual(data['rows']['inside'][5]['lambda_max'], 9.5)
        self.assertTrue(any('duplication' in n for n in data['source_notes']))
        self.assertEqual(lambda_limit(1.0, 'circumferential'), 6.0)
        self.assertEqual(lambda_limit(0.15, 'circumferential'), 11.5)

    def test_u_factor_and_z_limit(self):
        self.assertAlmostEqual(u_factor(1.0), 1.601 - 0.550, places=12)                      # Eq. 9C.100, a/t = 1
        self.assertAlmostEqual(u_factor(10.0), 1.3068 - 0.495 + 0.029*10, places=12)        # Eq. 9C.99, a/t = 1
        self.assertAlmostEqual(u_factor(60.0), u_factor(20.0), places=12)                   # Ri/t > 20 uses 20
        self.assertAlmostEqual(u_factor(1.5), (u_factor(1.0) + u_factor(2.0))/2, places=12)
        tiny = through_wall(circ(half_length=1e-4))
        self.assertAlmostEqual(tiny['reference_stress']['z'], 1.0, delta=1e-5)                # Eq. 9C.52 → 1 as θ → 0

    def test_pressure_axial_force_and_moment_k_by_hand(self):
        ri, ro, c = 60.0, 61.0, 10.0
        lam = 1.818*c/math.sqrt(ri)
        root = math.sqrt(math.pi*c)
        base = through_wall(circ())
        force = through_wall(circ(axial_force=200000))
        bend = through_wall(circ(moment=5e6))
        sigma_gb = 5e6*ro/(0.25*math.pi*(ro**4 - ri**4))                                    # Eq. 9B.175
        for i, surface in enumerate(('inside', 'outside')):
            g, _ = influence(surface, 1/60, lam, 'circumferential')
            self.assertAlmostEqual(base['points'][i]['kp'], 275*ro**2/(ro**2 - ri**2)*g['G0']*root, places=7)      # Eq. 9B.164
            self.assertAlmostEqual(force['points'][i]['kp'] - base['points'][i]['kp'],
                                   200000/(math.pi*(ro**2 - ri**2))*g['G0']*root, places=7)                       # Eq. 9B.167
            self.assertAlmostEqual(bend['points'][i]['kp'] - base['points'][i]['kp'], sigma_gb*g['G5']*root, places=7)  # 9B.170
        self.assertEqual(base['solution'], 'KCTCC1 / RCTCC1'); self.assertEqual(bend['solution'], 'KCTCC2 / RCTCC2')

    def test_reference_stress_9c51_and_9c61_by_hand(self):
        ri, t, c, p, sy = 60.0, 1.0, 10.0, 275.0, 38000.0
        ro, rm = ri + t, ri + t/2
        theta, alpha, tau = c/rm, c/(math.pi*rm), t/ro
        psi = math.acos(math.sin(theta)/2)
        z = math.pi*(ro**2 - ri**2)/((2 - tau)*ro*t*(2*psi - theta))
        sml, smc = p*ri**2/(ro**2 - ri**2), p*ri/t
        pm = u_factor(ri/t)*math.sqrt(((smc - sml)**2 + smc**2 + sml**2)/2)
        ref = math.sqrt(9*(z*pm*(1 - alpha)**2)**2)/(3*(1 - alpha)**2)                       # Eq. 9C.51 with Pb = 0
        self.assertAlmostEqual(through_wall(circ())['reference_stress']['sigma_ref'], ref, places=7)
        m = 5e6
        beta = (sy*rm*t*theta)/(2*sy*rm*t - p*rm**2)                                         # Eq. 9C.62, F = 0
        extra = m/(2*sy*rm**2*t*(2*math.cos(beta) - math.sin(theta)) - 2*p*rm**3*math.cos(beta))*sy   # Eq. 9C.61
        self.assertAlmostEqual(through_wall(circ(moment=m))['reference_stress']['sigma_ref'], ref + extra, places=7)
        membrane = through_wall(circ(loading='membrane_bending', pressure=0, membrane_stress=12000, bending_stress=3000, crack_face_pressure=275))
        for i, surface in enumerate(('inside', 'outside')):
            g, _ = influence(surface, 1/60, membrane['lambda'], 'circumferential')
            self.assertAlmostEqual(membrane['points'][i]['kp'], ((12275)*g['G0'] + 3000*(g['G0'] - 2*g['G1']))*math.sqrt(math.pi*c), places=7)
        self.assertAlmostEqual(membrane['reference_stress']['sigma_ref'],
                               (3000 + math.sqrt(3000**2 + 9*(z*12000*(1 - alpha)**2)**2))/(3*(1 - alpha)**2), places=7)

    def test_thin_shell_g0_tracks_circumferential_mt(self):
        # Independent check against Eq. 9C.14 (and Eq. 9C.12, Mt = G0): close agreement for λ ≤ 2.
        mt = lambda l: math.sqrt((1.0078 + 0.10368*l**2 + 3.7894e-4*l**4)/(1 + 0.021979*l**2 + 1.5742e-6*l**4))
        for t_over_ri in (0.01, 1/60, 0.1):
            for lam in (0.5, 1.0, 2.0):
                average = (influence('inside', t_over_ri, lam, 'circumferential')[0]['G0'] + influence('outside', t_over_ri, lam, 'circumferential')[0]['G0'])/2
                self.assertAlmostEqual(average/mt(lam), 1.0, delta=0.10)

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, 'circumferential through-wall cracks only'):
            through_wall(request(pressure=100, moment=1000))
        with self.assertRaisesRegex(ValueError, 'include them in σm'):
            through_wall(circ(loading='membrane_bending', pressure=0, membrane_stress=1000, axial_force=10))
        with self.assertRaisesRegex(ValueError, 'half the mean circumference'):
            through_wall(circ(half_length=200))
        with self.assertRaisesRegex(ValueError, 'project limit'):
            through_wall(circ(inside_radius=10, thickness=10, half_length=40))                # t/Ri = 1 row limit λ ≤ 6
        small, large = through_wall(circ(moment=1e6)), through_wall(circ(moment=1e8))
        self.assertAlmostEqual(large['reference_stress']['sigma_ref_moment']/small['reference_stress']['sigma_ref_moment'], 100, places=9)
        self.assertEqual(large['fad_status'], 'outside_envelope')                       # Eq. 9C.61 term is linear in M

    def test_circumferential_lbb(self):
        spec = LbbRequest.model_validate({'unit_system': 'US', 'orientation': 'circumferential', 'inside_radius': 60, 'thickness': 1,
                                          'pressure': 275, 'moment': 2e6, 'axial_force': 50000, 'yield_strength': 38000,
                                          'toughness': 53523.1, 'flaw_half_length': 5, 'modulus': 29e6})
        result = lbb(spec)
        c = result['steps']['step_2']['critical_half_length']
        at = through_wall(circ(half_length=c, moment=2e6, axial_force=50000))
        self.assertAlmostEqual(max(p['fad']['kr'] for p in at['points'])/fad_ordinate(at['lr']), 1, delta=1e-6)
        coa = crack_opening_area(SimpleNamespace(unit_system='US', orientation='circumferential', inside_radius=60, thickness=1, half_length=c,
                                                 modulus=29e6, moment=2e6, pressure=275, membrane=50000/(math.pi*(61**2 - 60**2)), bending=0.0,
                                                 load_ratio=at['lr'], load_ratio_source=''), 'US')
        self.assertAlmostEqual(result['leak_area_critical']['leak_area'], min(s['coa'] for s in coa['surfaces'].values()), places=14)
        self.assertEqual(result['orientation'], 'circumferential')


if __name__ == '__main__':
    unittest.main()
