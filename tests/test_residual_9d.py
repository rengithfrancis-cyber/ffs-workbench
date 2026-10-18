"""Annex 9D residual profiles for a longitudinal cylinder flaw (supplied 2021 PDF 822–826)."""
import copy
import math
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.ffs.models import Annex9DResidual
from backend.ffs.residual_9d import annex_9d_profile, from_outside
from test_manual_fad import payload, run, to_si
from test_pressure_solution import full_pressure

MPA = 0.006894757293168361


def option(**values):
    return Annex9DResidual.model_validate({'weld': 'longitudinal_seam', 'yield_strength': 38000, 'source': 'WPS-12',
                                          'applicability_note': 'As-welded seam; last pass outside', **values})


def evaluate(coefficients, u):
    return sum(c*u**i for i, c in enumerate(coefficients))


def with_profile(data, **values):
    data = copy.deepcopy(data)
    data['stress_profiles'] = {'residual': option(**values).model_dump()}
    return data


class ProfileTests(unittest.TestCase):
    def test_longitudinal_seam_eq_9d_22_with_effective_yield(self):
        vector, record = annex_9d_profile(option(), 1.0, False)
        self.assertEqual(vector, [48000*v for v in (1.230, -9.269, 17.641, -8.660, 0.0)])  # Eq. 9D.2: 38 + 10 ksi
        self.assertEqual(record['clause'], '9D.6.1'); self.assertEqual(record['equations'], ['9D.22'])
        actual, _ = annex_9d_profile(option(yield_basis='actual'), 1.0, False)
        self.assertEqual(actual[0], 1.230*38000)
        si, record = annex_9d_profile(option(yield_strength=262), 1.0, True)
        self.assertAlmostEqual(si[0], 1.230*(262+69)/MPA, places=6)             # Eq. 9D.1: + 69 MPa
        self.assertIn('9D.1', record['yield_equation'])

    def test_girth_weld_inside_value_by_thickness(self):
        cases = [(10/25.4, 1.0, '9D.16'), (15/25.4, 1.0, '9D.16'), (30/25.4, 1-0.0143*15, '9D.17'),
                 (85/25.4, 1-0.0143*70, '9D.17'), (90/25.4, 0.0, '9D.18')]
        for thickness, factor, equation in cases:
            with self.subTest(thickness=thickness):
                vector, record = annex_9d_profile(option(weld='circumferential_girth'), thickness, False)
                self.assertAlmostEqual(vector[0], 48000*factor, places=8)
                self.assertAlmostEqual(vector[0]+vector[1], 48000, places=8)      # σo = σys_r at x = t (Eq. 9D.15)
                self.assertIn(equation, record['equations'])
        # At exactly 85 mm the printed Eq. 9D.17 gives −0.001σys_r; Eq. 9D.18 applies only above 85 mm.
        self.assertLess(annex_9d_profile(option(weld='circumferential_girth'), 85/25.4, False)[0][0], 0)

    def test_pwht_uniform_values(self):
        self.assertEqual(annex_9d_profile(option(condition='pwht_uniform'), 1, False)[0], [0.2*48000, 0, 0, 0, 0])
        self.assertEqual(annex_9d_profile(option(condition='pwht_uniform', weld='circumferential_girth'), 1, False)[0],
                         [0.3*48000, 0, 0, 0, 0])
        vector, record = annex_9d_profile(option(condition='pwht_uniform', weld_width=1, distance=5), 1, False)
        self.assertEqual(vector[0], 9600); self.assertEqual(record['attenuation'], 1.0)

    def test_attenuation_with_distance_from_the_weld(self):
        base = annex_9d_profile(option(), 1, False)[0]
        for distance, factor in [(0.5, 1), (1, 1), (1.5, 0.5), (2, 0), (3, 0)]:
            vector = annex_9d_profile(option(weld_width=1, distance=distance), 1, False)[0]
            self.assertEqual(vector, [factor*v for v in base])                     # 9D.24: zero at 2w
        girth = annex_9d_profile(option(weld='circumferential_girth'), 1, False)[0]
        for distance, factor in [(1, 1), (1.25, 0.5), (1.5, 0)]:
            vector = annex_9d_profile(option(weld='circumferential_girth', weld_width=2, distance=2*distance), 1, False)[0]
            for a, b in zip(vector, girth):
                self.assertAlmostEqual(a, factor*b, places=9)                      # 9D.21: zero at 1.5w
        with self.assertRaisesRegex(Exception, 'both the weld width'):
            option(weld_width=1)

    def test_outside_reference_surface_mirrors_the_profile(self):
        base = annex_9d_profile(option(), 1, False)[0]
        mirrored = annex_9d_profile(option(reference_surface='outside'), 1, False)[0]
        for u in (0, 0.13, 0.5, 0.77, 1):
            self.assertAlmostEqual(evaluate(mirrored, u), evaluate(base, 1-u), places=6)
        self.assertEqual(from_outside([1, 2, 3, 4, 5]), [15, -40, 45, -24, 5])


class CornerJointTests(unittest.TestCase):
    """9D.10 corner joints and 9D.10.4 branch connections (PDF 827-830)."""

    def corner(self, **values):
        base = dict(weld='corner_joint', corner_direction='perpendicular', corner_joint='set_in', corner_member='shell')
        base.update(values)
        return option(**base)

    def test_eq_9d_28_shape(self):
        # Symmetric quartic: yield at both surfaces, zero at mid-wall, 0.4375 sigma at quarter points.
        vector, record = annex_9d_profile(self.corner(), 1.0, False)
        sigma = 48000.0
        self.assertEqual(vector, [sigma*v for v in (1.00, 0.0, -16.0, 32.0, -16.0)])
        for u, expected in ((0, 1.0), (0.25, 0.4375), (0.5, 0.0), (0.75, 0.4375), (1, 1.0)):
            self.assertAlmostEqual(evaluate(vector, u), sigma*expected, places=6)
        self.assertEqual(record['equations'], ['9D.28']); self.assertEqual(record['clause'], '9D.10.1.1')
        # Parallel: uniform at the effective yield (Eq. 9D.36).
        parallel, record = annex_9d_profile(self.corner(corner_direction='parallel'), 1.0, False)
        self.assertEqual(parallel, [sigma, 0.0, 0.0, 0.0, 0.0])
        self.assertEqual(record['equations'], ['9D.36'])

    def test_branch_connection_frames(self):
        # Eq. 9D.45 is printed from the outside surface: re-expressed inside, f(1) is the printed x' = 0 value 0.97
        # and f(0) the printed x' = t value 0.57.
        vector, record = annex_9d_profile(option(weld='branch_connection', corner_direction='perpendicular',
                                                 corner_member='shell', branch_material='ferritic'), 1.0, False)
        sigma = 48000.0
        self.assertAlmostEqual(evaluate(vector, 1)/sigma, 0.97, places=9)
        self.assertAlmostEqual(evaluate(vector, 0)/sigma, 0.97 + 2.327 - 24.125 + 42.485 - 21.087, places=9)
        self.assertEqual(record['equations'][0], '9D.45')
        parallel, record = annex_9d_profile(option(weld='branch_connection', corner_direction='parallel',
                                                   corner_member='shell', branch_material='ferritic'), 1.0, False)
        self.assertAlmostEqual(evaluate(parallel, 1)/sigma, 1.025, places=9)
        self.assertEqual(record['equations'][0], '9D.47')
        austenitic, record = annex_9d_profile(option(weld='branch_connection', corner_direction='perpendicular',
                                                     corner_member='shell', branch_material='austenitic'), 1.0, False)
        self.assertEqual(austenitic, [sigma, 0.0, 0.0, 0.0, 0.0])
        self.assertEqual(record['equations'][0], '9D.46')

    def test_attenuations(self):
        # Shell, perpendicular: full to 1.0 ts, linear to zero at Ls (Eqs. 9D.29-9D.33).
        ls = 6.237 - 0.0474*50
        full, _ = annex_9d_profile(self.corner(corner_shell_radius=50.0, distance=0.9), 1.0, False)
        self.assertAlmostEqual(full[0], 48000.0, places=6)
        mid, record = annex_9d_profile(self.corner(corner_shell_radius=50.0, distance=2.0), 1.0, False)
        self.assertAlmostEqual(record['attenuation'], (ls - 2)/(ls - 1), places=9)
        zero, _ = annex_9d_profile(self.corner(corner_shell_radius=50.0, distance=ls + 0.1), 1.0, False)
        self.assertEqual(zero, [0.0]*5)
        # rs/ts <= 5 -> Ls = 6.0 ts (9D.31); rs/ts > 100 -> 1.5 ts (9D.33).
        r31, rec31 = annex_9d_profile(self.corner(corner_shell_radius=4.0, distance=3.0), 1.0, False)
        self.assertAlmostEqual(rec31['attenuation'], (6.0 - 3)/(6.0 - 1), places=9)
        r33, rec33 = annex_9d_profile(self.corner(corner_shell_radius=200.0, distance=1.2), 1.0, False)
        self.assertAlmostEqual(rec33['attenuation'], (1.5 - 1.2)/0.5, places=9)
        # Set-in nozzle neck: 1.0 ts -> 1.5 ts (9D.34/9D.35) in the SHELL thickness.
        nozzle, record = annex_9d_profile(self.corner(corner_member='nozzle_neck', corner_shell_thickness=2.0,
                                                      distance=2.5), 1.0, False)
        self.assertAlmostEqual(record['attenuation'], (3.0 - 2.5)/1.0, places=9)
        # Set-on nozzle neck: 1.0 tn -> 6.0 tn (9D.41/9D.42) in the member thickness.
        seton, record = annex_9d_profile(self.corner(corner_joint='set_on', corner_member='nozzle_neck',
                                                     distance=3.5), 1.0, False)
        self.assertAlmostEqual(record['attenuation'], (6.0 - 3.5)/5.0, places=9)
        # Pad fillet: 1.0 w -> 2.0 w (9D.43/9D.44) and the sum note.
        pad, record = annex_9d_profile(self.corner(corner_joint='pad_fillet', weld_width=2.0, distance=3.0), 1.0, False)
        self.assertAlmostEqual(record['attenuation'], 0.5, places=9)
        self.assertIn('sum', record['pad_note'])
        # Parallel: 1.0 ts -> 1.5 ts for shell and nozzle (9D.37-9D.40).
        par, record = annex_9d_profile(self.corner(corner_direction='parallel', distance=1.25), 1.0, False)
        self.assertAlmostEqual(record['attenuation'], 0.5, places=9)

    def test_refusals_and_pwht(self):
        with self.assertRaisesRegex(ValueError, 'direction'):
            option(weld='corner_joint', corner_joint='set_in')
        with self.assertRaisesRegex(ValueError, 'configuration'):
            option(weld='corner_joint', corner_direction='perpendicular', corner_member='shell')
        with self.assertRaisesRegex(ValueError, 'material family'):
            option(weld='branch_connection', corner_direction='parallel', corner_member='shell')
        with self.assertRaisesRegex(ValueError, 'weld width'):
            self.corner(corner_joint='pad_fillet', distance=1.0)
        with self.assertRaisesRegex(ValueError, 'mean radius'):
            self.corner(distance=1.0)
        with self.assertRaisesRegex(ValueError, 'corner-joint fields'):
            option(corner_direction='parallel')
        pwht, record = annex_9d_profile(self.corner(condition='pwht_uniform'), 1.0, False)
        self.assertEqual(pwht, [0.2*48000, 0.0, 0.0, 0.0, 0.0])
        parallel, _ = annex_9d_profile(self.corner(condition='pwht_uniform', corner_direction='parallel'), 1.0, False)
        self.assertEqual(parallel[0], 0.3*48000)

    def test_engine_and_report(self):
        data = with_profile(full_pressure(), weld='corner_joint', corner_direction='perpendicular',
                            corner_joint='set_in', corner_member='shell')
        result = run(data)
        residual = result['stress_profiles']['residual']
        self.assertEqual(residual['annex_9d']['clause'], '9D.10.1.1')
        self.assertIn('9D.28', residual['equation'])
        self.assertIn('827', residual['equation'])
        # Equivalent polynomial gives identical K residual.
        polynomial = copy.deepcopy(full_pressure())
        polynomial['stress_profiles'] = {'residual': {'mode': 'polynomial', 'coefficients': residual['coefficients'],
                                                      'source': 'Same profile'}}
        reference = run(polynomial)
        for a, b in zip(result['points'], reference['points']):
            self.assertAlmostEqual(a['k_residual'], b['k_residual'], places=12)
        with tempfile.TemporaryDirectory() as directory:
            with TestClient(create_app(Path(directory)/'test.sqlite')) as client:
                saved = client.post('/api/assessments', json=dict(data, name='9D.10')).json()
                html = client.get('/api/assessments/'+saved['id']+'/report').text
                for text in ('9D.10.1.1', '9D.28', 'WPS-12'):
                    self.assertIn(text, html)
                self.assertNotIn("{'", html)


class EngineTests(unittest.TestCase):
    def test_sif_equals_the_equivalent_polynomial_profile(self):
        data = with_profile(full_pressure())
        result = run(data)
        coefficients = result['stress_profiles']['residual']['coefficients']
        polynomial = copy.deepcopy(full_pressure())
        polynomial['stress_profiles'] = {'residual': {'mode': 'polynomial', 'coefficients': coefficients, 'source': 'Same profile'}}
        reference = run(polynomial)
        for a, b in zip(result['points'], reference['points']):
            self.assertAlmostEqual(a['k_residual'], b['k_residual'], places=12)
        self.assertEqual(result['stress_profiles']['residual']['annex_9d']['clause'], '9D.6.1')
        row = next(r for r in result['applicability']['checks'] if r['id'] == 'residual_profile_basis')
        self.assertEqual(row['status'], 'requires_review'); self.assertTrue(result['applicability']['calculation_allowed'])

    def test_g0_mode_accepts_uniform_pwht_but_refuses_nonuniform_profiles(self):
        self.assertIsNotNone(run(with_profile(payload(), condition='pwht_uniform'))['points'])
        with self.assertRaisesRegex(ValueError, 'Nonuniform secondary/residual profiles'):
            run(with_profile(payload()))
        with self.assertRaisesRegex(ValueError, 'Outside-surface report reproduction supports uniform residual'):
            run(with_profile(payload('demethanizer-cd1-2'), condition='pwht_uniform'))

    def test_us_si_equivalence_with_actual_yield(self):
        us = run(with_profile(full_pressure(), yield_basis='actual', weld_width=1, distance=1.25))
        si_data = to_si(full_pressure())
        si = run(with_profile(si_data, yield_basis='actual', yield_strength=38000*MPA, weld_width=25.4, distance=1.25*25.4))
        from backend.ffs.units import MPA_ROOT_M_PER_PSI_ROOT_IN
        for a, b in zip(us['points'], si['points']):
            self.assertAlmostEqual(a['k_residual']*1000*MPA_ROOT_M_PER_PSI_ROOT_IN/b['k_residual'], 1, places=12)
        self.assertAlmostEqual(us['fad']['points'][0]['kr'], si['fad']['points'][0]['kr'], places=9)

    def test_report_lists_the_annex_9d_record(self):
        with tempfile.TemporaryDirectory() as directory:
            with TestClient(create_app(Path(directory)/'test.sqlite')) as client:
                saved = client.post('/api/assessments', json=dict(with_profile(full_pressure()), name='9D')).json()
                html = client.get('/api/assessments/'+saved['id']+'/report').text
                for text in ('Annex 9d · clause', '9D.6.1', 'Annex 9d · yield equation', 'Eq. 9D.2', 'WPS-12'):
                    self.assertIn(text, html)
                self.assertNotIn("{'", html)


if __name__ == '__main__':
    unittest.main()
