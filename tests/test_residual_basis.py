"""Annex 9D residual stress at every crack geometry and the STEP 2 / STEP 4 basis rows (application 0.77.0).

Sources: supplied 2021 PDF 822–833 (Annex 9D.5–9D.11), 9.3.4.3(c) and 9.4.3.2 STEP 4 (PDF 461, 464).
"""
import copy
import json
import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.engineering_report import derive
from backend.ffs.engine import calculate
from backend.ffs.models import Annex9DResidual, CalculationRequest
from backend.ffs.residual_9d import (annex_9d_profile, butt_weld_clause, fit_full_thickness, membrane_bending, tee_main_plate_stress,
                                     tee_main_plate_values, tee_stay_plate_beta)
import test_circumferential_engine as circ
import test_embedded_engine as emb
import test_fillet_engine as fw
import test_nozzle_engine as noz
import test_plate_engine as plt
import test_ring_engine as rng
import test_sphere_engine as sph

MPA = 0.006894757293168361


def option(**values):
    return Annex9DResidual.model_validate({'yield_strength': 38000, 'source': 'WPS', 'applicability_note': 'as-welded', **values})


def profile(**values):
    return {'residual': option(**values).model_dump(), 'secondary': {'mode': 'none'}}


def evaluate(coefficients, u):
    return sum(c*u**i for i, c in enumerate(coefficients))


class TeeJointTests(unittest.TestCase):
    """9D.11: main plate Eqs. 9D.49–9D.59, stay plate Eqs. 9D.60–9D.63 (PDF 831–832)."""

    def test_main_plate_values_by_thickness(self):
        s = 48000
        for t_in, expect, eqs in ((0.2, (s, s, s), ['9D.52', '9D.55']),
                                  (0.5, (s, s*(1.340 - 0.0536*12.7), s*(1.170 - 0.0268*12.7)), ['9D.53', '9D.56']),
                                  (1.0, (s, 0.0, 0.5*s), ['9D.54', '9D.57'])):
            with self.subTest(t=t_in):
                si, sm, so, equations, t_star = tee_main_plate_values(s, t_in)
                self.assertAlmostEqual(si, expect[0]); self.assertAlmostEqual(sm, expect[1], places=6); self.assertAlmostEqual(so, expect[2], places=6)
                self.assertTrue(set(eqs) <= set(equations)); self.assertAlmostEqual(t_star, t_in*25.4)
        # The printed bands meet: 1.340 − 0.0536·6.35 ≈ 1 and 1.340 − 0.0536·25 = 0 (and 1.170 − 0.0268·25 = 0.5).
        self.assertAlmostEqual(tee_main_plate_values(1.0, 6.35/25.4)[1], 1.0, places=3)
        self.assertAlmostEqual(tee_main_plate_values(1.0, 25/25.4)[1], 0.0, places=9)
        self.assertAlmostEqual(tee_main_plate_values(1.0, 25/25.4)[2], 0.5, places=9)

    def test_two_piece_distribution_is_continuous_and_hits_the_printed_values(self):
        si, sm, so = 48000, 0.0, 24000
        f = lambda u: tee_main_plate_stress(u, si, sm, so)
        self.assertEqual(f(0.0), si)
        self.assertAlmostEqual(f(0.275), sm, delta=0.001*si)          # 3.636·0.275 ≈ 1
        self.assertAlmostEqual(f(0.275 + 1e-9), f(0.275 - 1e-9), delta=0.002*si)
        self.assertAlmostEqual(f(1.0), so, places=6)

    def test_full_thickness_fit_preserves_membrane_and_bending(self):
        f = lambda u: tee_main_plate_stress(u, 48000, 0.0, 24000)
        b, rec = fit_full_thickness(f, 'test')
        # Areas of the two linear pieces with the printed constants (3.636·0.275 and 1.379·0.275 − 0.379 are not exactly 1 and 0).
        exact_m = 0.275*(f(0) + f(0.275))/2 + 0.725*(0 + 24000*(1.379*0.275 - 0.379) + f(1.0))/2
        self.assertAlmostEqual(rec['equivalent_membrane_psi'], exact_m, places=1)
        self.assertAlmostEqual(rec['equivalent_membrane_psi'], 15300, delta=5)
        pm, pb = membrane_bending(b)
        self.assertAlmostEqual(pm, rec['equivalent_membrane_psi'], places=3)
        self.assertAlmostEqual(pb, rec['equivalent_bending_psi'], places=3)
        self.assertEqual(rec['fit_range_x_over_t'], 1.0)
        self.assertGreater(rec['fit_max_error'], 0.05)                                       # the kink cannot be matched exactly
        self.assertLess(rec['fit_max_error'], 0.2)

    def test_profile_record_and_clause_labels(self):
        vector, record = annex_9d_profile(option(weld='tee_joint'), 1.0, False)
        self.assertEqual(record['clause'], '9D.11.1.1'); self.assertEqual(record['tee_member'], 'main_plate')
        self.assertEqual(record['sigma_i_psi'], 48000); self.assertEqual(record['sigma_m_psi'], 0.0); self.assertEqual(record['sigma_o_psi'], 24000)
        self.assertTrue({'9D.49', '9D.50', '9D.51', '9D.54', '9D.57'} <= set(record['equations']))
        self.assertAlmostEqual(evaluate(vector, 0) , 48000, delta=0.15*48000)
        self.assertEqual(annex_9d_profile(option(weld='tee_joint', direction='parallel'), 1.0, False)[1]['clause'], '9D.11.1.2')
        stay, srec = annex_9d_profile(option(weld='tee_joint', tee_member='stay_plate'), 1.0, False)
        self.assertEqual(srec['clause'], '9D.11.2.1'); self.assertEqual(srec['beta'], 1.0)
        self.assertEqual(stay, [48000, 0, -16*48000, 32*48000, -16*48000])                   # Eq. 9D.60 with β = 1
        self.assertAlmostEqual(evaluate(stay, 0.5), 0.0, places=6)                           # 1 − (4 − 4 + 1) = 0 at mid-thickness
        self.assertEqual(tee_stay_plate_beta(0.2)[0], 0.0)
        self.assertAlmostEqual(tee_stay_plate_beta(0.5)[0], 0.0536*12.7 - 0.340)

    def test_crack_face_fit_attenuation_and_reflection(self):
        face, rec = annex_9d_profile(option(weld='tee_joint', profile_fit='crack_face'), 1.0, False, depth_in=0.1)
        self.assertEqual(rec['profile_fit'], 'crack_face'); self.assertEqual(rec['fit_range_x_over_t'], 0.1)
        self.assertLess(rec['fit_max_error'], 1e-6)                                          # a straight line over 0 ≤ x/t ≤ 0.1
        self.assertAlmostEqual(evaluate(face, 0.05), tee_main_plate_stress(0.05, 48000, 0, 24000), delta=1.0)
        full, _ = annex_9d_profile(option(weld='tee_joint'), 1.0, False)
        for y, scale, eq in ((1.0, 1.0, '9D.58'), (1.75, 0.5, '9D.59'), (2.5, 0.0, '9D.59')):
            with self.subTest(y=y):
                v, r = annex_9d_profile(option(weld='tee_joint', distance=y), 1.0, False)
                self.assertAlmostEqual(r['attenuation'], scale); self.assertIn(eq, r['equations'])
                self.assertAlmostEqual(v[0], scale*full[0], places=6)
        flipped, _ = annex_9d_profile(option(weld='tee_joint', reference_surface='outside'), 1.0, False)
        self.assertAlmostEqual(evaluate(flipped, 1.0), evaluate(full, 0.0), places=3)
        pwht, prec = annex_9d_profile(option(weld='tee_joint', condition='pwht_uniform'), 1.0, False)
        self.assertEqual(pwht, [0.2*48000, 0, 0, 0, 0]); self.assertEqual(prec['clause'], '9D.4.1')

    def test_model_refusals(self):
        for values, message in (({'weld': 'tee_joint', 'weld_width': 1.0}, 'no weld width'),
                                ({'weld': 'tee_joint', 'heat_input': 'low'}, 'do not apply'),
                                ({'weld': 'tee_joint', 'tee_member': 'stay_plate', 'profile_fit': 'crack_face'}, 'main-plate'),
                                ({'weld': 'longitudinal_seam', 'tee_member': 'main_plate'}, 'tee-joint'),
                                ({'weld': 'repair', 'repair_depth': 0.2, 'direction': 'parallel'}, 'butt welds only')):
            with self.subTest(values=values), self.assertRaisesRegex(ValueError, message):
                option(**values)


class ButtWeldTests(unittest.TestCase):
    """9D.5.1 (by heat input), 9D.6.2, the sphere (9D.7/9D.8) and tank (9D.9) readings, and the longitudinal-flaw defaults."""

    def test_defaults_keep_the_longitudinal_flaw_reading(self):
        seam, srec = annex_9d_profile(option(weld='longitudinal_seam'), 1.0, False)
        self.assertEqual((srec['clause'], srec['direction'], srec['flaw_orientation']), ('9D.6.1', 'perpendicular', 'longitudinal'))
        self.assertEqual(seam, [48000*v for v in (1.230, -9.269, 17.641, -8.660, 0.0)])
        girth, grec = annex_9d_profile(option(weld='circumferential_girth'), 1.0, False)
        self.assertEqual((grec['clause'], grec['direction'], grec['flaw_orientation']), ('9D.5.2', 'parallel', 'longitudinal'))

    def test_girth_perpendicular_by_heat_input(self):
        for heat, coefficients, eq in (('high', (1.00, -0.22, -3.06, 1.88, 0.0), '9D.7'), ('medium', (1.00, -4.43, 13.53, -16.93, 7.03), '9D.8'),
                                       ('low', (1.00, -6.80, 24.30, -28.68, 11.18), '9D.9')):
            with self.subTest(heat=heat):
                v, r = annex_9d_profile(option(weld='circumferential_girth', direction='perpendicular', heat_input=heat), 1.0, False)
                self.assertEqual(v, [48000*c for c in coefficients]); self.assertEqual(r['equations'][0], eq)
                self.assertEqual((r['clause'], r['flaw_orientation']), ('9D.5.1', 'circumferential'))
        with self.assertRaisesRegex(ValueError, 'heat input'):
            option(weld='circumferential_girth', direction='perpendicular')
        with self.assertRaisesRegex(ValueError, 'mean radius'):
            option(weld='circumferential_girth', direction='perpendicular', heat_input='low', weld_width=1.0, distance=1.5)

    def test_girth_perpendicular_attenuation_thick_and_thin(self):
        base = dict(weld='circumferential_girth', direction='perpendicular', heat_input='low', weld_width=1.0, mean_radius=50.0)
        end = 2*math.sqrt(50*1.0)                                                               # 2√(rt) = 14.142
        for y, scale, eq in ((0.5, 1.0, '9D.10'), ((1 + end)/2, 0.5, '9D.11'), (20, 0.0, '9D.11')):
            with self.subTest(y=y):
                _, r = annex_9d_profile(option(**base, distance=y), 1.0, False)
                self.assertAlmostEqual(r['attenuation'], scale, places=9); self.assertIn(eq, r['equations'])
        thin_t = 0.3                                                                          # 7.62 mm ≤ 9.525 mm: reversal branch
        end_thin = 2*math.sqrt(50*thin_t)
        for y, scale, eq in ((1.5, 0.25, '9D.12'), (2.0, -0.5, '9D.12'), ((2 + end_thin)/2, -0.25, '9D.13'), (end_thin, 0.0, '9D.13')):
            with self.subTest(thin_y=y):
                _, r = annex_9d_profile(option(**base, distance=y), thin_t, False)
                self.assertAlmostEqual(r['attenuation'], scale, places=9); self.assertIn(eq, r['equations'])

    def test_seam_parallel_uniform_with_short_attenuation(self):
        v, r = annex_9d_profile(option(weld='longitudinal_seam', direction='parallel'), 1.0, False)
        self.assertEqual(v, [48000, 0, 0, 0, 0]); self.assertEqual((r['clause'], r['equations'], r['flaw_orientation']), ('9D.6.2', ['9D.25'], 'circumferential'))
        _, r = annex_9d_profile(option(weld='longitudinal_seam', direction='parallel', weld_width=1.0, distance=1.25), 1.0, False)
        self.assertAlmostEqual(r['attenuation'], 0.5); self.assertIn('9D.27', r['attenuation_note'])
        _, r = annex_9d_profile(option(weld='longitudinal_seam', direction='parallel', condition='pwht_uniform'), 1.0, False)
        self.assertIn('9D.4', r['equations'][0])

    def test_sphere_and_tank_clause_readings(self):
        self.assertEqual(butt_weld_clause('sphere', 'circumferential_girth', 'perpendicular'), ('9D.7.1 (→ 9D.5.1)', 'circumferential'))
        self.assertEqual(butt_weld_clause('sphere', 'circumferential_girth', 'parallel'), ('9D.7.2 (→ 9D.5.2)', 'meridional'))
        self.assertEqual(butt_weld_clause('sphere', 'longitudinal_seam', 'perpendicular'), ('9D.8.1 (→ 9D.6.1)', 'meridional'))
        self.assertEqual(butt_weld_clause('sphere', 'longitudinal_seam', 'parallel'), ('9D.8.2 (→ 9D.6.2)', 'circumferential'))
        self.assertEqual(butt_weld_clause('storage_tank', 'circumferential_girth', 'perpendicular'), ('9D.9 (→ 9D.6.1)', 'circumferential'))
        # A tank course weld of either kind uses the seam equations (9D.9).
        v, r = annex_9d_profile(option(weld='circumferential_girth', shell='storage_tank', direction='perpendicular'), 1.0, False)
        self.assertEqual(v[1], 48000*-9.269); self.assertEqual(r['equations'], ['9D.22'])
        v, r = annex_9d_profile(option(weld='circumferential_girth', shell='sphere', direction='perpendicular', heat_input='high'), 1.0, False)
        self.assertEqual(r['clause'], '9D.7.1 (→ 9D.5.1)'); self.assertIn(827, r['source_pdf_pages'])


class GeometryApplicationTests(unittest.TestCase):
    """Each crack geometry takes the Annex 9D clause for its joint and refuses the others (EDR-C87 to C90)."""

    def test_fillet_toe_crack_takes_the_tee_joint_through_membrane_and_bending(self):
        opt, inputs = fw.BRANCHES['shallow pin']
        r = fw.run(opt, inputs, stress_profiles=profile(weld='tee_joint', yield_strength=40000))
        rec = r['stress_profiles']['residual']
        self.assertEqual(rec['annex_9d']['clause'], '9D.11.1.1'); self.assertEqual(rec['annex_9d']['residual_yield_strength'], 50000)
        self.assertIn('weld-toe', rec['coordinate'])
        sol = r['fillet_solution']
        pm, pb = membrane_bending(rec['coefficients'])
        self.assertAlmostEqual(sol['residual'], pm, places=6); self.assertAlmostEqual(sol['residual_bending'], pb, places=6)
        self.assertAlmostEqual(sol['residual'], rec['annex_9d']['equivalent_membrane'], places=3)
        for pt in sol['points']:
            root = math.sqrt(math.pi*inputs['depth']/sol['q'])
            self.assertAlmostEqual(pt['k_residual'], (pt['mkm']['mk']*pt['mm']*pm + pt['mkb']['mk']*pt['mb']*pb)*root, places=6)
        base = fw.run(opt, inputs)['fad']['points'][0]['kr']
        self.assertGreater(r['fad']['points'][0]['kr'], base)
        self.assertIsNotNone(derive(json.loads(json.dumps(r['request'])) if 'request' in r else fw.body(opt, inputs), r), 'worked equations reproduce')
        for values, message in (({'weld': 'longitudinal_seam'}, 'tee joint'), ({'weld': 'tee_joint', 'profile_fit': 'crack_face'}, 'full-thickness')):
            with self.subTest(values=values), self.assertRaisesRegex(ValueError, message):
                fw.run(opt, inputs, stress_profiles=profile(**values))

    def test_ring_toe_crack_takes_the_tee_joint_through_g0_to_g4(self):
        opt = rng.BRANCHES['KRCSCCL1']
        r = rng.run(opt, stress_profiles=profile(weld='tee_joint', yield_strength=40000))
        rec = r['stress_profiles']['residual']['annex_9d']; pt = r['ring_solution']['points'][0]
        self.assertEqual(rec['clause'], '9D.11.1.1')
        at, g, prof = r['ring_solution']['a_over_t'], pt['g_residual'], r['ring_solution']['residual_profile']
        self.assertAlmostEqual(pt['k_residual'], sum(g[i]*prof[i]*at**i for i in range(5))*math.sqrt(math.pi*rng.US['depth']), places=6)
        self.assertGreater(pt['k_residual'], 0)
        with self.assertRaisesRegex(ValueError, 'tee joint'):
            rng.run(opt, stress_profiles=profile(weld='circumferential_girth'))

    def test_plate_sphere_circumferential_and_embedded_cracks(self):
        plate = plt.run(plt.BRANCHES['semi membrane pin'], stress_profiles=profile(weld='tee_joint', yield_strength=40000))
        self.assertEqual(plate['stress_profiles']['residual']['annex_9d']['clause'], '9D.11.1.1')
        self.assertGreater(plate['points'][0]['k_residual'], 0)
        tank = plt.run(plt.BRANCHES['semi membrane pin'], stress_profiles=profile(weld='longitudinal_seam', shell='storage_tank', yield_strength=40000))
        self.assertEqual(tank['stress_profiles']['residual']['annex_9d']['clause'], '9D.9 (→ 9D.6.1)')
        sphere = sph.run(next(iter(sph.BRANCHES.values())), stress_profiles=profile(weld='circumferential_girth', shell='sphere', direction='perpendicular',
                                                                                     heat_input='low', yield_strength=40000))
        self.assertEqual(sphere['stress_profiles']['residual']['annex_9d']['clause'], '9D.7.1 (→ 9D.5.1)')
        with self.assertRaisesRegex(ValueError, 'shell = sphere'):
            sph.run(next(iter(sph.BRANCHES.values())), stress_profiles=profile(weld='circumferential_girth', yield_strength=40000))
        circ_profile = {'residual': option(weld='circumferential_girth', direction='perpendicular', heat_input='low', yield_strength=300).model_dump(),
                        'secondary': {'mode': 'none'}}
        c = circ.run({**circ.EX_9_7, 'stress_profiles': circ_profile})
        self.assertEqual(c['stress_profiles']['residual']['annex_9d']['clause'], '9D.5.1')
        self.assertGreater(c['points'][0]['k_residual'], 0)
        seam_parallel = {'residual': option(weld='longitudinal_seam', direction='parallel', yield_strength=300).model_dump(), 'secondary': {'mode': 'none'}}
        self.assertEqual(circ.run({**circ.EX_9_7, 'stress_profiles': seam_parallel})['stress_profiles']['residual']['annex_9d']['clause'], '9D.6.2')
        with self.assertRaisesRegex(ValueError, 'longitudinal flaw'):
            circ.run({**circ.EX_9_7, 'stress_profiles': {'residual': option(weld='longitudinal_seam', yield_strength=300).model_dump(), 'secondary': {'mode': 'none'}}})
        e = emb.run(emb.BRANCHES['plate KPECE1'], stress_profiles=profile(weld='tee_joint', yield_strength=40000))
        self.assertEqual(e['stress_profiles']['residual']['annex_9d']['clause'], '9D.11.1.1')
        with self.assertRaisesRegex(ValueError, 'whole thickness'):
            emb.run(emb.BRANCHES['plate KPECE1'], stress_profiles=profile(weld='tee_joint', profile_fit='crack_face', yield_strength=40000))
        cyl = emb.run(emb.BRANCHES['cylinder KCECLE'], stress_profiles=profile(weld='circumferential_girth', yield_strength=40000))
        self.assertEqual(cyl['stress_profiles']['residual']['annex_9d']['flaw_orientation'], 'longitudinal')
        with self.assertRaisesRegex(ValueError, 'circumferential flaw'):
            emb.run(emb.BRANCHES['cylinder KCECLE'], stress_profiles=profile(weld='longitudinal_seam', direction='parallel', yield_strength=40000))

    def test_cylinder_templates_refuse_circumferential_flaw_and_tee_profiles(self):
        from test_pressure_solution import full_pressure
        base = full_pressure()
        for values, message in (({'weld': 'longitudinal_seam', 'direction': 'parallel'}, 'circumferential flaw'),
                                ({'weld': 'tee_joint'}, 'tee-joint'),
                                ({'weld': 'longitudinal_seam', 'shell': 'sphere'}, 'sphere crack option')):
            with self.subTest(values=values), self.assertRaisesRegex(ValueError, message):
                calculate(CalculationRequest(**{**base, 'stress_profiles': profile(**values)}))
        ok = calculate(CalculationRequest(**{**base, 'stress_profiles': profile(weld='circumferential_girth', direction='parallel')}))
        self.assertEqual(ok['stress_profiles']['residual']['annex_9d']['clause'], '9D.5.2')

    def test_nozzle_corner_crack_maps_the_9d10_profile_onto_the_bisector(self):
        membrane = next(k for k, v in noz.BRANCHES.items() if v.get('loading', 'membrane') == 'membrane')
        r = noz.run(noz.BRANCHES[membrane], stress_profiles=profile(weld='corner_joint', corner_direction='perpendicular', corner_member='shell',
                                                                   corner_joint='set_in', yield_strength=40000))
        sol = r['nozzle_solution']
        self.assertEqual(sol['residual_mapping']['form'], 'uniform_upper_bound')
        self.assertAlmostEqual(sol['residual'], 50000, places=6)                             # Eq. 9D.28 peaks at the surface, σys,r = 40 + 10 ksi
        self.assertEqual(r['stress_profiles']['residual']['annex_9d']['clause'], '9D.10.1.1')
        cubic = next((k for k, v in noz.BRANCHES.items() if v.get('loading') == 'cubic'), None)
        if cubic:
            r2 = noz.run(noz.BRANCHES[cubic], stress_profiles=profile(weld='corner_joint', corner_direction='perpendicular', corner_member='shell',
                                                                     corner_joint='set_in', yield_strength=40000))
            mp = r2['nozzle_solution']['residual_mapping']
            self.assertEqual(mp['form'], 'cubic_fit'); self.assertLess(mp['fit_max_error'], 0.05)
            self.assertAlmostEqual(r2['nozzle_solution']['residual'][0], 50000, delta=2500)
        with self.assertRaisesRegex(ValueError, '9D.10'):
            noz.run(noz.BRANCHES[membrane], stress_profiles=profile(weld='tee_joint', yield_strength=40000))


class ReportBasisTests(unittest.TestCase):
    """STEP 2 states the residual basis for every mode; STEP 4 prints the recorded toughness evidence or a review flag."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = TestClient(create_app(Path(self.tmp.name)/'basis.sqlite'))

    def tearDown(self):
        self.client.close(); self.tmp.cleanup()

    def save(self, body, name, basis=None):
        if basis is None:
            response = self.client.post('/api/assessments', json={**body, 'name': name})
        else:
            project = self.client.post('/api/projects', json={'name': 'Basis'}).json()
            draft = self.client.post('/api/drafts', json={'project_id': project['id'], 'title': name, 'basis': basis, 'calculation': body})
            self.assertEqual(draft.status_code, 201, draft.text)
            response = self.client.post(f"/api/drafts/{draft.json()['id']}/runs", json={'expected_revision': draft.json()['revision']})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def report(self, record):
        response = self.client.get(f"/api/assessments/{record['id']}/engineering-report")
        self.assertEqual(response.status_code, 200)
        return response.text

    def test_fillet_report_states_the_tee_joint_basis_and_the_toughness_evidence(self):
        opt, inputs = fw.BRANCHES['shallow pin']
        body = fw.body(opt, inputs, stress_profiles=profile(weld='tee_joint', yield_strength=40000))
        basis = {'equipment_tag': 'T-1', 'component': 'Tee', 'material': 'SA-516-70', 'author': 'Test', 'purpose': 'basis test',
                 'load_source': 'test', 'material_source': 'CTOD tests on the plate heat, report MT-7 (three specimens at 70 °F).', 'inspection_source': 'test'}
        html = self.report(self.save(body, 'FW-basis', basis))
        for needle in ('Annex 9D through-thickness distribution (9.3.4.3(c))', 'Clause 9D.11.1.1', '9D.49, 9D.50', 'Residual yield strength',
                       '50,000 psi', 'Eq. 9D.2', 'x = 0 at the weld-toe (cracked) surface', 'Polynomial fit', 'Equivalent membrane, bending',
                       'equivalent membrane', 'the Eq. 9B.250 operators applied to the residual stress', 'Supplied 2021 Annex 9D, PDF 822',
                       'fracture toughness data for the component (9.4.3.2 STEP 4', 'CTOD tests on the plate heat, report MT-7', 'worked equations reproduced from the record'):
            self.assertIn(needle, html)
        self.assertNotIn('supplied by the user', html)
        self.assertNotIn('No toughness evidence recorded', html)

    def test_missing_evidence_and_supplied_residual_are_flagged(self):
        opt, inputs = fw.BRANCHES['shallow pin']
        html = self.report(self.save(fw.body(opt, inputs), 'FW-plain'))
        self.assertIn('No toughness evidence recorded', html)
        self.assertIn('9F.4.2 lower bound', html)
        self.assertIn('Supplied value. 9.3.4.3(c) determines residual stress at a weld by Annex 9D', html)
        zero = self.report(self.save(fw.body(opt, dict(inputs, residual_stress=0)), 'FW-zero'))
        self.assertIn('Zero residual stress supplied', zero)
        self.assertIn('engineering review', zero)

    def test_cylinder_annex_9d_report_rows_and_bar_without_weld(self):
        from test_pressure_solution import full_pressure
        body = {**full_pressure(), 'stress_profiles': profile(weld='longitudinal_seam', weld_width=1.0, distance=1.5)}
        html = self.report(self.save(body, 'CYL-9D'))
        for needle in ('Clause 9D.6.1', 'longitudinal seam · residual stress perpendicular to the weld', '9D.22', 'y = 1.5 in, w = 1 in',
                       'linear decrease to zero at 2w (9D.24)', 'Reference side: inside', 'x = 0 at the cracked surface'):
            self.assertIn(needle, html)
        self.assertNotIn('Input type | Annex 9d', html)
        import test_bar_engine as bar
        bar_option = bar.BRANCHES[next(iter(bar.BRANCHES))]
        bar_option = bar_option[0] if isinstance(bar_option, tuple) else bar_option
        bar_html = self.report(self.save(bar.body(bar_option, dict(bar.US, residual_stress=3000)), 'BAR'))
        self.assertIn('no weld joint, so Annex 9D does not apply', bar_html)


if __name__ == '__main__':
    unittest.main()
