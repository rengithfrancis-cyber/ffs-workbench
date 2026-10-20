"""Annex 9D.7–9D.13 (0.98.14): spheres and heads, storage tanks, corner joints and branch connections (Eqs. 9D.28–9D.48), tee joints
(9D.49–9D.63), repair welds (9D.64/9D.65), the 9D.13 simulation conditions stated with a simulation-based profile, and the figure
readings (EDR-C125; PDF 826–836, 843–859)."""
import math
import sys
import unittest

from backend.ffs import residual_9d as r9d
from backend.ffs.models import Annex9DResidual

sys.path.insert(0, 'tests')
from test_manual_fad import run as engine_run                      # noqa: E402
from test_pressure_solution import full_pressure                   # noqa: E402

SIG = 48000.0


def option(**values):
    return Annex9DResidual.model_validate({'yield_strength': 38000, 'source': 'WPS-12', 'applicability_note': 'as recorded', **values})


class SphereTankTests(unittest.TestCase):
    def test_sphere_and_tank_readings_use_the_cylinder_equations(self):
        sphere = option(weld='circumferential_girth', shell='sphere', direction='perpendicular', heat_input='low', weld_width=1.0, distance=1.5, mean_radius=30.0)
        vec, rec = r9d.annex_9d_profile(sphere, 0.5, False)
        self.assertEqual(rec['clause'], '9D.7.1 (→ 9D.5.1)'); self.assertIn('9D.9', rec['equations']); self.assertIn('9D.11', rec['equations'])
        end = 2*math.sqrt(30.0*0.5)                                                  # 9D.7.1(b): 2√(rc t) with the chord radius in place of r
        self.assertAlmostEqual(rec['attenuation'], (end - 1.5)/(end - 1.0), places=12)
        self.assertEqual(r9d.annex_9d_profile(option(weld='circumferential_girth', shell='sphere', direction='parallel'), 1.0, False)[1]['clause'], '9D.7.2 (→ 9D.5.2)')
        self.assertEqual(r9d.annex_9d_profile(option(weld='longitudinal_seam', shell='sphere'), 1.0, False)[1]['clause'], '9D.8.1 (→ 9D.6.1)')
        self.assertEqual(r9d.annex_9d_profile(option(weld='longitudinal_seam', shell='sphere', direction='parallel'), 1.0, False)[1]['clause'], '9D.8.2 (→ 9D.6.2)')
        for weld, direction, clause in (('circumferential_girth', 'perpendicular', '9D.9 (→ 9D.6.1)'), ('circumferential_girth', 'parallel', '9D.9 (→ 9D.6.2)'),
                                        ('longitudinal_seam', 'perpendicular', '9D.9 (→ 9D.6.1)')):
            vec, rec = r9d.annex_9d_profile(option(weld=weld, shell='storage_tank', direction=direction), 1.0, False)
            self.assertEqual(rec['clause'], clause)                                     # 9D.9: the seam equations for every course weld
            self.assertEqual(vec[0], SIG*1.230 if direction == 'perpendicular' else SIG)


class CornerJointTests(unittest.TestCase):
    def test_eqs_9d_28_to_9d_44_by_hand(self):
        self.assertEqual(r9d.CORNER_PERPENDICULAR, (1.00, 0.0, -16.0, 32.0, -16.0))                                       # 9D.28
        for ratio, ls, eq in ((5, 6.0, '9D.31'), (50, 6.237 - 0.0474*50, '9D.32'), (100, 6.237 - 4.74, '9D.32'), (150, 1.5, '9D.33')):
            self.assertEqual(r9d.corner_ls_factor(ratio), (ls, eq))
        ts = 1.0
        shell = option(weld='corner_joint', corner_direction='perpendicular', corner_joint='set_in', corner_member='shell', corner_shell_thickness=ts, corner_shell_radius=50.0, distance=3.0)
        scale, _, eqs = r9d.corner_attenuation(shell, ts)
        ls = 6.237 - 0.0474*50
        self.assertAlmostEqual(scale, (ls*ts - 3.0)/(ls*ts - ts), places=12); self.assertEqual(eqs, ['9D.29', '9D.30', '9D.32'])
        neck = option(weld='corner_joint', corner_direction='perpendicular', corner_joint='set_in', corner_member='nozzle_neck', corner_shell_thickness=ts, distance=1.25)
        self.assertAlmostEqual(r9d.corner_attenuation(neck, 0.5)[0], 0.5, places=12); self.assertEqual(r9d.corner_attenuation(neck, 0.5)[2], ['9D.34', '9D.35'])
        set_on = option(weld='corner_joint', corner_direction='perpendicular', corner_joint='set_on', corner_member='nozzle_neck', corner_shell_thickness=ts, distance=1.75)
        self.assertAlmostEqual(r9d.corner_attenuation(set_on, 0.5)[0], (3.0 - 1.75)/(3.0 - 0.5), places=12)              # 9D.41/9D.42: 1.0tn → 6.0tn (tn = 0.5)
        self.assertEqual(r9d.corner_attenuation(set_on, 0.5)[2], ['9D.41', '9D.42'])
        pad = option(weld='corner_joint', corner_direction='perpendicular', corner_joint='pad_fillet', corner_member='shell', weld_width=0.4, distance=0.6)
        self.assertAlmostEqual(r9d.corner_attenuation(pad, ts)[0], 0.5, places=12); self.assertEqual(r9d.corner_attenuation(pad, ts)[2], ['9D.43', '9D.44'])
        par = option(weld='corner_joint', corner_direction='parallel', corner_joint='set_in', corner_member='nozzle_neck', corner_shell_thickness=ts, distance=1.25)
        self.assertAlmostEqual(r9d.corner_attenuation(par, 0.5)[0], 0.5, places=12); self.assertEqual(r9d.corner_attenuation(par, 0.5)[2], ['9D.39', '9D.40'])
        vec, rec = r9d.corner_profile(option(weld='corner_joint', corner_direction='parallel', corner_joint='set_on', corner_member='shell'), SIG, ts)
        self.assertEqual((vec, rec['equations'][0], rec['clause']), ([SIG, 0, 0, 0, 0], '9D.36', '9D.10.2.2'))
        vec, rec = r9d.corner_profile(option(weld='corner_joint', corner_direction='perpendicular', corner_joint='pad_fillet', corner_member='shell'), SIG, ts)
        self.assertIn('sum of the attenuated', rec['pad_note']); self.assertEqual(rec['clause'], '9D.10.3.1')

    def test_branch_connection_eqs_9d_45_to_9d_48(self):
        self.assertEqual(r9d.BRANCH_PERPENDICULAR, (0.97, 2.327, -24.125, 42.485, -21.087))                                 # 9D.45 (ferritic)
        self.assertEqual(r9d.BRANCH_PARALLEL, (1.025, 3.478, -27.861, 45.788, -21.799))                                    # 9D.47 (ferritic)
        for direction, eq, printed in (('perpendicular', '9D.45', r9d.BRANCH_PERPENDICULAR), ('parallel', '9D.47', r9d.BRANCH_PARALLEL)):
            vec, rec = r9d.corner_profile(option(weld='branch_connection', corner_direction=direction, corner_member='shell', branch_material='ferritic'), SIG, 1.0)
            self.assertEqual(rec['equations'][0], eq)
            # printed from the outside surface: the value at the fillet toe (x' = 0) is the first printed coefficient
            self.assertAlmostEqual(sum(vec), SIG*printed[0], places=6)
            self.assertAlmostEqual(vec[0], SIG*sum(printed), places=6)
            aust, rec = r9d.corner_profile(option(weld='branch_connection', corner_direction=direction, corner_member='shell', branch_material='austenitic'), SIG, 1.0)
            self.assertEqual((aust, rec['equations'][0]), ([SIG, 0, 0, 0, 0], '9D.46' if direction == 'perpendicular' else '9D.48'))


class TeeAndRepairTests(unittest.TestCase):
    def test_tee_values_beta_and_attenuation_by_hand(self):
        for t_mm, values, eqs in ((5, (SIG, SIG, SIG), ['9D.51', '9D.52', '9D.55']),
                                  (12.7, (SIG, SIG*(1.340 - 0.0536*12.7), SIG*(1.170 - 0.0268*12.7)), ['9D.51', '9D.53', '9D.56', '9D.19']),
                                  (50, (SIG, 0.0, 0.5*SIG), ['9D.51', '9D.54', '9D.57'])):
            si, sm, so, got_eqs, t_star = r9d.tee_main_plate_values(SIG, t_mm/25.4)
            for a, b in zip((si, sm, so), values):
                self.assertAlmostEqual(a, b, places=6)
            self.assertEqual(got_eqs, eqs); self.assertAlmostEqual(t_star, t_mm, places=9)
        si, sm, so = SIG, 0.5*SIG, 0.25*SIG
        self.assertAlmostEqual(r9d.tee_main_plate_stress(0.0, si, sm, so), si, places=9)                                   # 9D.49 at x = 0
        self.assertAlmostEqual(r9d.tee_main_plate_stress(r9d.TEE_BREAK, si, sm, so), sm, delta=SIG*2e-4)                 # 3.636·0.275 = 0.9999: continuous to the printed rounding
        self.assertAlmostEqual(r9d.tee_main_plate_stress(1.0, si, sm, so), so, places=9)                                   # 9D.50 at x = t
        for t_mm, beta, eq in ((5, 0.0, '9D.61'), (12.7, 0.0536*12.7 - 0.340, '9D.62'), (50, 1.0, '9D.63')):
            got, got_eq, _ = r9d.tee_stay_plate_beta(t_mm/25.4)
            self.assertAlmostEqual(got, beta, places=9); self.assertEqual(got_eq, eq)
        self.assertAlmostEqual(r9d.tee_attenuation(1.75, 1.0)[0], 0.5, places=12)                                           # 9D.59: zero at 2.0t
        self.assertEqual(r9d.tee_attenuation(1.0, 1.0)[2], ['9D.58'])
        vec, rec = r9d.annex_9d_profile(option(weld='tee_joint', tee_member='stay_plate'), 50/25.4, False)
        self.assertEqual(vec, [SIG, 0.0, -16.0*SIG, 32.0*SIG, -16.0*SIG]); self.assertEqual(rec['clause'], '9D.11.2.1')   # β = 1 returns Eq. 9D.28's shape

    def test_repair_eqs_9d_64_9d_65(self):
        for tw in (0.3, 0.6):
            self.assertEqual(r9d.repair_stress(tw/2, tw), 1.0)                                                               # 9D.64 within the repair
            self.assertAlmostEqual(r9d.repair_stress((1 + tw)/2, tw), 0.5, places=12)                                        # 9D.65 linear to zero at x = t
            self.assertEqual(r9d.repair_stress(1.0, tw), 0.0)
        vec, rec = r9d.annex_9d_profile(option(weld='repair', repair_depth=0.3, original_weld='longitudinal_seam', weld_width=1.0, distance=1.5), 1.0, False, depth_in=0.2)
        self.assertEqual(rec['equations'], ['9D.64', '9D.65']); self.assertEqual(rec['clause'], '9D.12.1')
        self.assertAlmostEqual(rec['attenuation'], 0.5, places=12); self.assertIn('9D.12.1(b)', rec['attenuation_note'])      # attenuation of the original joint


class SimulationGuidanceTests(unittest.TestCase):
    def test_simulation_based_profile_carries_the_9d_13_conditions(self):
        self.assertEqual([g['clause'] for g in r9d.SIMULATION_GUIDANCE], ['9D.13.1', '9D.13.1', '9D.13.1', '9D.13.2(a)', '9D.13.2(b)', '9D.13.2(c)', '9D.13.2(d)', '9D.13.2(e)'])
        data = full_pressure()
        data['stress_profiles'] = {'residual': {'mode': 'polynomial', 'coefficients': [20000, -5000, 0, 0, 0], 'source': 'WS-7', 'basis': 'welding_simulation'}}
        rec = engine_run(data)['stress_profiles']['residual']
        self.assertEqual(len(rec['simulation_guidance']), 8); self.assertIn('0.8 Tm', rec['simulation_guidance'][6]['statement'])
        data['stress_profiles']['residual']['basis'] = 'measurement'
        self.assertNotIn('simulation_guidance', engine_run(data)['stress_profiles']['residual'])


if __name__ == '__main__':
    unittest.main()
