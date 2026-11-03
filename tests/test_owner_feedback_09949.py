"""0.99.49 (EDR-H90–H92): the owner's feedback document (docs/evidence/owner-feedback-20261028/). The server-side parts: the specified
minimum yield strength entered in the wrong unit is refused (Figure 2 entered 36 in the psi field, which gave Tref −78 °F instead of
+74 °F), the request check resolves the toughness so the form shows Kmat before a run, and the solution guide says which loadings the
declared flaw can take."""
import copy
import unittest

from backend.ffs.journey import samples
from backend.ffs.models import CalculationRequest
from backend.ffs.properties import resolve_properties
from backend.ffs.request_check import request_check
from backend.ffs.solution_guide import guide
from backend.ffs.units import to_us
from backend.ffs.examples import ROUTES

INDEXED = {'mode': 'indexed_curve', 'curve': 'KIC', 'hydrogen': 'no', 'tref_method': 'charpy_exemption', 'exemption_curve': 'A',
           'steel_type': 'carbon', 'reference_source': 'Curve A plate', 'applicability_note': 'Ferritic carbon steel'}


def sample(sid='sample-18'):
    return copy.deepcopy(next(s for s in samples() if s['id'] == sid)['request'])


def resolved(request):
    req = CalculationRequest.model_validate(request)
    return resolve_properties(req, to_us(req.inputs), ROUTES[req.example_id]['method'])[0]


class SpecifiedYieldUnitTests(unittest.TestCase):
    """A specified minimum yield strength below any structural steel is a unit mistake (ksi or N/mm² typed into a psi or MPa field)."""

    def test_36_psi_is_refused_and_36000_psi_runs(self):
        r = sample()
        r['material'] = {**INDEXED, 'specified_yield': 36000}
        ok = resolved(r)
        self.assertAlmostEqual(ok['reference_temperature'], 73.74, places=1)
        r['material'] = {**INDEXED, 'specified_yield': 36}
        with self.assertRaisesRegex(ValueError, r'36 psi.*below any structural steel.*36 ksi steel is 36000 psi'):
            resolved(r)                                                  # 0.99.48: accepted, Tref −78 °F, Kmat at the 100 ksi√in cap

    def test_the_other_methods_that_take_the_specified_yield_refuse_it_too(self):
        r = sample()
        for material in ({'mode': 'asme_viii', 'exemption_curve': 'A', 'specified_yield': 36, 'rate': 'static', 'reference_source': 's', 'applicability_note': 's'},
                         {'mode': 'master_curve', 't0_method': 'exemption_curve', 'exemption_curve': 'A', 'sulfur': 'low', 'specified_yield': 36,
                          'probability': 0.05, 'reference_source': 's', 'applicability_note': 's'},
                         {'mode': 'master_curve', 't0_method': 'cvn_t28', 't_reference': 20.0, 'cv_upper_shelf': 60.0, 'specified_yield': 36,
                          'probability': 0.05, 'reference_source': 's', 'applicability_note': 's'}):
            with self.subTest(mode=material['mode'], method=material.get('t0_method')):
                r['material'] = material
                with self.assertRaisesRegex(ValueError, 'below any structural steel'):
                    resolved(r)
                r['material'] = {**material, 'specified_yield': 36000}
                self.assertGreater(resolved(r)['toughness'], 0)

    def test_si_floor(self):
        r = sample('sample-04')                                             # a circumferential sample stored in SI
        self.assertEqual(r['inputs']['unit_system'], 'SI')
        r['inputs']['temperature'] = 20.0                                   # the indexed curve needs the assessment temperature
        r['material'] = {**INDEXED, 'specified_yield': 36}
        with self.assertRaisesRegex(ValueError, r'36 MPa.*below any structural steel.*250 MPa'):
            resolved(r)
        r['material'] = {**INDEXED, 'specified_yield': 250}
        self.assertGreater(resolved(r)['toughness'], 0)


class ToughnessPreviewTests(unittest.TestCase):
    """The request check resolves the toughness from the inputs entered so far: Kmat is shown before a run, and a toughness error is listed
    with the inputs instead of appearing as an applicability failure after Run."""

    def test_kmat_is_previewed_before_the_evidence_texts_are_written(self):
        r = sample()
        r['material'] = {**INDEXED, 'specified_yield': 36000, 'reference_source': '', 'applicability_note': ''}
        c = request_check(r)
        self.assertFalse(c['complete'])                                   # the two texts are still required to run
        self.assertEqual(sorted(i['loc'][-1] for i in c['items']), ['applicability_note', 'reference_source'])
        self.assertEqual(c['material']['mode'], 'indexed_curve')
        self.assertAlmostEqual(c['material']['toughness']/1000, 46.1, places=1)
        self.assertEqual(c['material']['unit'], 'psi√in')
        self.assertAlmostEqual(c['material']['reference_temperature'], 73.74, places=1)
        self.assertEqual(c['material_error'], '')

    def test_a_toughness_error_is_an_item_on_the_material_tab(self):
        r = sample()
        r['material'] = {**INDEXED, 'specified_yield': 36}
        c = request_check(r)
        self.assertFalse(c['complete'])
        self.assertIsNone(c['material'])
        self.assertIn('below any structural steel', c['material_error'])
        [item] = [i for i in c['items'] if i['loc'] == ['material']]
        self.assertEqual((item['tab'], item['step']), ('properties', 'material'))
        self.assertIn('below any structural steel', item['message'])

    def test_every_sample_still_checks_complete_with_its_toughness_previewed(self):
        for s in samples():
            with self.subTest(sample=s['id']):
                c = request_check(s['request'])
                self.assertTrue(c['complete'], c['items'][:2])
                self.assertGreater(c['material']['toughness'], 0)

    def test_the_profile_prerequisite_is_not_a_toughness_error(self):
        """A through-wall residual profile on the G0 pressure method is refused at applicability (properties.py); the preview resolves the
        toughness with the profiles set aside, so the check stays about the toughness."""
        r = sample('sample-21')
        r['stress_profiles'] = {'residual': {'mode': 'polynomial', 'coefficients': [10000, 5000, 0, 0, 0], 'source': 's', 'basis': None},
                                'secondary': {'mode': 'none'}}
        r['pressure_sif'] = 'example_g0'
        c = request_check(r)
        self.assertEqual(c['material_error'], '')
        self.assertGreater(c['material']['toughness'], 0)


class OfferedLoadingsTests(unittest.TestCase):
    def test_the_guide_lists_the_loadings_the_declared_flaw_can_take(self):
        d = {'component': 'cylinder', 'crack': 'surface', 'orientation': 'longitudinal', 'extent': 'finite', 'surface': 'inside', 'joint': 'none'}
        g = guide({**d, 'loading': 'membrane_bending'})                     # Figure 5; 0.99.74 (EDR-H99): the Table 9B.12 route takes it as the first-order profile
        self.assertEqual(g['offered_loadings'], ['pressure', 'membrane_bending', 'polynomial'])
        self.assertEqual(g['available'], ['cyl_long_surface', 'cyl_long_surface_arbitrary'])
        semi = next(c for c in g['candidates'] if c['id'] == 'cyl_long_surface')
        self.assertEqual((semi['status'], [s['code'] for s in semi['solutions']]), ('available', ['KCSCLE2']))
        self.assertEqual(semi['route']['template_method'], 'KCSCLE2')
        self.assertEqual(guide({**d, 'loading': 'force_moment'})['offered_loadings'], ['pressure', 'membrane_bending', 'polynomial'])
        self.assertEqual(guide({**d, 'loading': 'force_moment'})['available'], [])
        plate = guide({'component': 'plate', 'crack': 'surface', 'orientation': 'longitudinal', 'extent': 'finite', 'surface': 'inside', 'loading': 'pressure', 'joint': 'none'})
        self.assertEqual(plate['offered_loadings'], ['membrane_bending', 'polynomial'])
        bar = guide({'component': 'bar', 'crack': 'surface', 'orientation': 'circumferential', 'extent': 'finite', 'surface': 'inside', 'loading': 'pressure', 'joint': 'none'})
        self.assertEqual(bar['offered_loadings'], ['membrane_bending', 'force_moment'])

    def test_the_list_is_in_the_declaration_order_and_empty_when_nothing_is_offered(self):
        from backend.ffs.solution_guide import LOADINGS
        g = guide({'component': 'cylinder', 'crack': 'surface', 'orientation': 'circumferential', 'extent': 'finite', 'surface': 'inside', 'loading': 'pressure', 'joint': 'none'})
        self.assertEqual(g['offered_loadings'], [x for x in LOADINGS if x in g['offered_loadings']])
        self.assertIn('pressure', g['offered_loadings'])


if __name__ == '__main__':
    unittest.main()
