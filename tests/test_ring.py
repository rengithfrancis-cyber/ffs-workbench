"""Ring-stiffened cylinders: KRCSCCL1/RRCSCCL1 and KRCSCCL2/RRCSCCL2 (9B.9, 9C.9) with Table 9B.21."""
import hashlib
import json
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs import ring as rg
from backend.ffs.circumferential import table_9b_11, u_360
from backend.ffs.models import RingRequest

DATA = Path(__file__).resolve().parents[1]/'backend/ffs/data'
BASE = dict(unit_system='US', inside_radius=50.0, thickness=1.0, depth=0.4, ring_area=4.0, pressure=100.0, stress_id=3000.0, stress_od=1500.0,
            yield_strength=40000.0, toughness=80000.0)


def run(**kw):
    return rg.ring(RingRequest(**{**BASE, **kw}))


class RingTableTest(unittest.TestCase):
    def test_transcription(self):
        self.assertEqual(hashlib.sha256((DATA/'table_9b_21_2021.json').read_bytes()).hexdigest(), rg.DATASET[1])
        t = json.loads((DATA/'table_9b_21_2021.json').read_text())
        self.assertEqual(len(t['nodes']), 7*6*5)
        node = {(n['ri_over_t'], n['ar_over_t'], n['a_over_t']): n for n in t['nodes']}
        self.assertEqual((node[(10, 1, 0.1)]['mp_1c'], node[(10, 1, 0.1)]['mp_2c']), (11.106, 10.707))       # PDF 741, first row
        self.assertEqual((node[(10, 4, 0.4)]['mp_1c'], node[(10, 4, 0.4)]['mp_2c']), (13.474, 11.326))       # PDF 741
        self.assertEqual((node[(300, 32, 0.8)]['mp_1c'], node[(300, 32, 0.8)]['mp_2c']), (1140.055, 804.194))   # PDF 747, last row
        # Physical checks over the whole table: two cracks never exceed one, and Mp·t/Ri is of the order of the hoop-stress ratio.
        for n in t['nodes']:
            self.assertLessEqual(n['mp_2c'], n['mp_1c'])
            self.assertTrue(0.5 < n['mp_1c']/n['ri_over_t'] < 4.0, n)

    def test_interpolation(self):
        self.assertAlmostEqual(rg.table_9b_21(10, 4, 0.4)['mp_1c'], 13.474, places=12)                      # a grid node reproduces exactly
        mid = rg.table_9b_21(15, 3, 0.5)
        node = {(n['ri_over_t'], n['ar_over_t'], n['a_over_t']): n for n in json.loads((DATA/'table_9b_21_2021.json').read_text())['nodes']}
        hand = sum(node[(r, ar, at)]['mp_1c'] for r in (10, 20) for ar in (2, 4) for at in (0.4, 0.6))/8          # midpoint of each bracket
        self.assertAlmostEqual(mid['mp_1c'], hand, places=10)
        self.assertEqual(rg.table_9b_21(5, 4, 0.4)['mp_1c'], rg.table_9b_21(10, 4, 0.4)['mp_1c'])            # Ri/t < 10 uses 10
        self.assertEqual(rg.table_9b_21(400, 4, 0.4)['ri_over_t_used'], 300)                                 # Ri/t > 300 uses 300
        for args, message in (((50, 4, 0.1), '0.2'), ((50, 0.5, 0.4), '1 ≤ Ar/t'), ((50, 40, 0.4), '1 ≤ Ar/t')):
            with self.subTest(args=args), self.assertRaisesRegex(ValueError, message):
                rg.table_9b_21(*args)


class RingSolutionTest(unittest.TestCase):
    def test_k_and_reference_by_hand(self):
        for cracks, key in (('one', 'mp_1c'), ('both', 'mp_2c')):
            r = run(cracks=cracks, residual_stress=5000)
            mp = rg.table_9b_21(50, 4, 0.4)[key]
            self.assertAlmostEqual(r['points'][0]['kp'], 100*mp*math.sqrt(math.pi*0.4), places=8)          # 9B.226 / 9B.227
            g0 = table_9b_11('inside', 1/50, 0.4)[0][0]
            self.assertAlmostEqual(r['points'][0]['k_residual'], g0*5000*math.sqrt(math.pi*0.4), places=8)
        ref = run()['reference_stress']
        pm, pb = (3000 + 1500)/2, abs(3000 - 1500)/2                                                        # 9C.114 / 9C.115
        smc, alpha, tau = 100*50/1, 0.4, 1/51
        z = 1/(1 - alpha*((2 - 2*tau + alpha*tau)/(2 - tau)))
        sm = math.sqrt(((smc - z*pm)**2 + smc**2 + (z*pm)**2)/2)
        u = u_360(alpha, 50)
        self.assertAlmostEqual(ref['sigma_ref'], (pb + math.sqrt(pb**2 + 9*(u*sm*(1 - alpha)**2)**2))/(3*(1 - alpha)**2), places=8)   # 9C.77
        self.assertEqual(run(stress_id=1500, stress_od=3000)['reference_stress']['pb'], pb)               # |σID − σOD|

    def test_refusals_and_notes(self):
        self.assertTrue(any('entered at Ri/t = 10' in n for n in run(inside_radius=6)['notes']))
        for kw, message in ((dict(depth=1.0), 'less than'), (dict(depth=0.1), '0.2'), (dict(ring_area=0.5), 'Ar/t'),
                            (dict(stress_id=-3000, stress_od=-1500), 'Compressive')):
            with self.subTest(kw=kw), self.assertRaisesRegex(ValueError, message):
                run(**kw)
        self.assertIn('STEP 9', run(residual_stress=-100)['points'][0].get('step_8_9', ''))     # 0.99.23 (EDR-H62)

    def test_us_si_equivalence(self):
        sf, kf = 0.006894757293168361, 0.006894757293168361*0.0254**0.5
        for cracks in ('one', 'both'):
            us = run(cracks=cracks, residual_stress=4000.0)
            si = rg.ring(RingRequest(unit_system='SI', cracks=cracks, inside_radius=50*25.4, thickness=25.4, depth=0.4*25.4, ring_area=4*645.16,
                                     pressure=100*sf, stress_id=3000*sf, stress_od=1500*sf, residual_stress=4000*sf, yield_strength=40000*sf, toughness=80000*kf))
            self.assertAlmostEqual(us['lr'], si['lr'], places=9)
            self.assertAlmostEqual(us['points'][0]['fad']['kr'], si['points'][0]['fad']['kr'], places=9)

    def test_external_ring_vacuum(self):
        # 9B.9.1.2(f): the same solution applies to an external ring under partial or full vacuum with p = |dp|;
        # Mp is unchanged, the crack is at the outside surface (residual G0 from the outside column) and the
        # conservatism statement is carried in the notes (EDR-C77).
        internal = run(cracks='one', pressure=14.7)
        external = run(cracks='one', pressure=14.7, configuration='external_vacuum')
        self.assertEqual(external['configuration'], 'external_vacuum')
        self.assertEqual(internal['table_lookup']['mp_1c'], external['table_lookup']['mp_1c'])
        self.assertAlmostEqual(internal['points'][0]['kp'], external['points'][0]['kp'], places=9)
        self.assertNotEqual(internal['points'][0]['g0_residual'],
                            run(cracks='one', pressure=14.7, configuration='external_vacuum',
                                residual_stress=1000.0)['points'][0]['g0_residual'])
        self.assertTrue(any('9B.9.1.2(f)' in n and 'conservative' in n for n in external['notes']))
        # The reference stress takes the "otherwise" branch of Eq. 9C.83: sigma_mc = 0 under vacuum (the pRi/t
        # hoop term of Eq. 9C.82 applies only with internal pressure); |dp| enters the stress intensity only.
        self.assertEqual(external['reference_stress']['sigma_mc'], 0.0)
        self.assertIn('9C.83', external['reference_stress']['equations'])
        self.assertNotIn('9C.82', external['reference_stress']['equations'])
        self.assertIn('9C.82', internal['reference_stress']['equations'])
        with self.assertRaises(ValueError):  # the model already refuses a negative pressure
            run(cracks='one', pressure=-5.0, configuration='external_vacuum')

    def test_vacuum_reference_zero_hoop_with_nonzero_mean_axial_stress(self):
        # Codex review F2 reproduction: with Pm nonzero the 9C.78 cross term (sigma_mc - Z*Pm)^2 makes the
        # hoop-term choice visible; assemble the printed chain independently with sigma_mc = 0 (Eq. 9C.83).
        external = run(cracks='one', pressure=14.7, configuration='external_vacuum')
        ri, t, a = 50.0, 1.0, 0.4
        pm, pb = (3000.0 + 1500.0)/2, abs(3000.0 - 1500.0)/2                                   # 9C.114 / 9C.115
        alpha, tau = a/t, t/(ri + t)
        z = 1/(1 - alpha*((2 - 2*tau + alpha*tau)/(2 - tau)))                                  # 9C.79
        sig_m = math.sqrt(((0.0 - z*pm)**2 + 0.0**2 + (z*pm)**2)/2)                            # 9C.78 with sigma_mc = 0
        u = 1.3807 - 0.2978*alpha + (0.003*alpha - 0.0154)*20.0                                # 9C.84 at Ri/t = 20 (Ri/t > 20)
        ref = (pb + math.sqrt(pb**2 + 9*(u*sig_m*(1 - alpha)**2)**2))/(3*(1 - alpha)**2)       # 9C.77
        self.assertAlmostEqual(external['reference_stress']['sigma_ref'], ref, places=9)
        self.assertAlmostEqual(external['lr'], ref/40000.0, places=12)
        # The old substitution sigma_mc = |dp|*Ri/t = 735 psi understated the reference stress here.
        sig_m_wrong = math.sqrt(((735.0 - z*pm)**2 + 735.0**2 + (z*pm)**2)/2)
        ref_wrong = (pb + math.sqrt(pb**2 + 9*(u*sig_m_wrong*(1 - alpha)**2)**2))/(3*(1 - alpha)**2)
        self.assertGreater(ref, ref_wrong)
        # The internal-pressure configuration is unchanged: sigma_mc = pRi/t per Eq. 9C.82.
        internal = run(cracks='one', pressure=14.7)
        self.assertAlmostEqual(internal['reference_stress']['sigma_mc'], 14.7*50.0, places=9)

    def test_api(self):
        with tempfile.TemporaryDirectory() as d, TestClient(create_app(Path(d)/'t.sqlite')) as client:
            for cracks in ('one', 'both'):
                r = client.post('/api/ring-crack', json={**BASE, 'cracks': cracks})
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json()['figure']['figure_figure'], '9B.28(a)')
                self.assertIn('Ring-stiffened cylinder crack FAD', r.json()['fad_svg'])
                self.assertEqual(r.json()['disposition'], 'not_evaluated')
            vac = client.post('/api/ring-crack', json={**BASE, 'cracks': 'one', 'pressure': 14.7, 'configuration': 'external_vacuum'})
            self.assertEqual(vac.status_code, 200, vac.text)
            self.assertEqual(vac.json()['figure']['figure_figure'], '9B.28(b)')
            self.assertIn('External Ring', vac.json()['figure']['caption'])
            self.assertEqual(client.post('/api/ring-crack', json={**BASE, 'depth': 0.1}).status_code, 422)


if __name__ == '__main__':
    unittest.main()
