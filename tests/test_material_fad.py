"""Level 3 Method B material-specific FAD (Eqs. 9.19/9.20) as an explicit per-calculation option."""
import math
import unittest

from test_manual_fad import payload, run
from test_pressure_solution import full_pressure

from backend.ffs.fad import fad_ordinate
from backend.ffs.material_fad import MATERIAL_FAD_VERSION, kr_material, material_fad_curve, strain_at
from backend.ffs.models import CalculationRequest, MaterialFadCurve

E, YS, UTS = 29e6, 40000.0, 70000.0
RATIOS = [0.7, 0.8, 0.9, 0.98, 1.0, 1.02, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.75]


def engineering_points(n=5, e=E, ys=YS):
    """Ramberg–Osgood-consistent engineering data at the 9.4.4.1(b) STEP 1 sampling ratios:
    strain = s/E + 0.002·(s/ys)^n, so the 0.2% offset yield is exactly ys."""
    return [[r*ys/e + 0.002*r**n, r*ys] for r in RATIOS]


def curve(**overrides):
    base = dict(metal='base', modulus=E, yield_strength=YS, tensile_strength=UTS,
                data_type='engineering', points=engineering_points(),
                source='Synthetic Ramberg–Osgood n = 5 data at the assessment temperature (test benchmark).')
    return MaterialFadCurve.model_validate({**base, **overrides})


class CurveMathTests(unittest.TestCase):
    def test_true_conversion_matches_2e37_2e38_by_hand(self):
        block = material_fad_curve(curve())
        for (ee, se), (et, st) in zip(engineering_points(), block['true_curve']):
            self.assertAlmostEqual(et, math.log(1 + ee), places=15)
            self.assertAlmostEqual(st, se*(1 + ee), places=9)
        self.assertIn('2E.37/2E.38', block['conversion'])

    def test_kr_reproduces_equation_9_19_assembled_independently(self):
        block = material_fad_curve(curve())
        # Independent evaluation: own interpolation over the hand-converted true curve.
        true = [(0.0, 0.0)] + [(math.log(1 + ee), se*(1 + ee)) for ee, se in engineering_points()]
        def eps(stress):
            for (e0, s0), (e1, s1) in zip(true, true[1:]):
                if stress <= s1:
                    return e0 + (e1 - e0)*(stress - s0)/(s1 - s0)
            raise AssertionError('beyond coverage')
        for lr in (0.2, 0.5, 0.8, 1.0, block['lr_max_material']):
            eref = eps(lr*YS)
            expected = (E*eref/(lr*YS) + lr**3*YS/(2*E*eref))**-0.5            # Eq. 9.19
            self.assertAlmostEqual(kr_material(block, lr), expected, places=12)

    def test_endpoints_cutoff_and_coverage(self):
        block = material_fad_curve(curve())
        self.assertEqual(kr_material(block, 0.0), 1.0)                         # Eq. 9.20 exactly
        flow_ratio = (YS + UTS)/2/YS                                           # Eq. 2E.9 / Fig 9.19 Note 2(e)
        coverage = block['true_curve'][-1][1]/YS
        self.assertAlmostEqual(block['lr_max_material'], min(flow_ratio, coverage), places=12)
        self.assertLess(flow_ratio, coverage)   # true coverage reaches past the flow ratio here, which governs
        with self.assertRaisesRegex(ValueError, 'outside'):
            kr_material(block, block['lr_max_material'] + 0.01)
        with self.assertRaisesRegex(ValueError, 'beyond the entered curve'):
            strain_at(block, block['true_curve'][-1][1]*1.01)
        # A realistic low-hardening steel (n = 20) is elastic at the first point: Kr is continuous near 0.
        realistic = material_fad_curve(curve(points=engineering_points(n=20)))
        self.assertAlmostEqual(kr_material(realistic, 0.01), 1.0, delta=0.01)
        # For the strongly hardening n = 5 curve the origin chord includes plastic strain, which can only
        # lower Kr (conservative) relative to the continuous elastic limit.
        self.assertLess(kr_material(block, 0.01), 1.0)
        # Ordinates archive the plotted curve: exact endpoints, deterministic fingerprint.
        self.assertEqual(block['ordinates'][0], [0.0, 1.0])
        self.assertAlmostEqual(block['ordinates'][-1][0], block['lr_max_material'], places=12)
        again = material_fad_curve(curve())
        self.assertEqual(block['fingerprint'], again['fingerprint'])
        changed = material_fad_curve(curve(points=engineering_points(n=6)))
        self.assertNotEqual(block['fingerprint'], changed['fingerprint'])
        self.assertEqual(block['provider_version'], MATERIAL_FAD_VERSION)

    def test_us_si_parity(self):
        sf = 0.006894757293168361
        us = material_fad_curve(curve())
        si = material_fad_curve(curve(modulus=E*sf, yield_strength=YS*sf, tensile_strength=UTS*sf,
                                      points=[[e, s*sf] for e, s in engineering_points()]))
        for lr in (0.3, 0.7, 1.0):
            self.assertAlmostEqual(kr_material(us, lr), kr_material(si, lr), places=12)

    def test_true_data_import_is_labelled_and_validated(self):
        true_points = [[math.log(1 + ee), se*(1 + ee)] for ee, se in engineering_points()]
        block = material_fad_curve(curve(data_type='true', points=true_points))
        self.assertIn('total true strain', block['conversion'])
        self.assertEqual(block['true_curve'], [list(p) for p in true_points])
        with self.assertRaisesRegex(ValueError, 'total true strain'):
            material_fad_curve(curve(data_type='true', strain_basis='plastic', points=true_points))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, 'HAZ'):
            material_fad_curve(curve(metal='haz'))
        with self.assertRaisesRegex(ValueError, 'at least seven'):
            material_fad_curve(curve(points=engineering_points()[:4]))
        bad = engineering_points(); bad[5][1] = bad[4][1]                      # flat stress segment
        with self.assertRaisesRegex(ValueError, 'noninvertible'):
            material_fad_curve(curve(points=bad))
        with self.assertRaisesRegex(ValueError, 'extend to the tensile strength'):
            material_fad_curve(curve(points=engineering_points()[:-2]))
        over = engineering_points() + [[0.3, UTS*1.05]]                        # post-necking entry
        with self.assertRaisesRegex(ValueError, 'post-necking'):
            material_fad_curve(curve(points=over))
        late = [p for p in engineering_points() if p[1] > 0.75*YS]             # first point above 0.7 ys
        with self.assertRaisesRegex(ValueError, '0.7 times the yield'):
            material_fad_curve(curve(points=late))
        with self.assertRaisesRegex(ValueError, 'exceed the 0.2% offset'):
            material_fad_curve(curve(tensile_strength=YS))
        with self.assertRaisesRegex(ValueError, 'implausibly low'):
            material_fad_curve(curve(modulus=UTS*2))
        with self.assertRaisesRegex(ValueError, 'equal the assessment yield'):
            material_fad_curve(curve(), assessment_yield=YS*1.01)
        sub = engineering_points(); sub[0][0] = sub[0][1]/E*0.5                # below elastic strain
        with self.assertRaisesRegex(ValueError, 'below the elastic strain'):
            material_fad_curve(curve(points=sub))


class EngineIntegrationTests(unittest.TestCase):
    def material_payload(self):
        data = full_pressure()
        ys = data['inputs']['yield_strength']
        scale = ys/YS
        data['fad_curve'] = {'metal': 'base', 'modulus': E*scale, 'yield_strength': ys,
                             'tensile_strength': UTS*scale,
                             'points': [[e, s*scale] for e, s in engineering_points()],
                             'source': 'Synthetic benchmark data scaled to the example yield strength.'}
        return data

    def test_material_curve_drives_the_envelope_and_is_archived(self):
        general = run(full_pressure())
        material = run(self.material_payload())
        self.assertAlmostEqual(general['fad']['kr_limit'], fad_ordinate(general['fad']['lr']), places=12)
        self.assertNotIn('material_curve', general['fad'])
        block = material['fad']['material_curve']
        self.assertEqual(block['mode'], 'material_9_19')
        self.assertAlmostEqual(material['fad']['kr_limit'], kr_material(block, material['fad']['lr']), places=12)
        self.assertNotEqual(material['fad']['kr_limit'], general['fad']['kr_limit'])
        # The envelope cut-off is the smaller of the assessment and material limits.
        self.assertAlmostEqual(material['fad']['lr_max'],
                               min(1.0, block['lr_max_material']), places=12)
        # Everything needed to replot the curve without recalculation is archived with the result.
        self.assertGreater(len(block['ordinates']), 50)
        self.assertRegex(block['fingerprint'], r'^[0-9a-f]{64}$')
        self.assertIn('9.19', material['fad']['curve_reference'])
        self.assertIn('no Level 3 acceptance is claimed', material['fad']['scope'])
        # The interaction factor keeps the Level 2 route: xi and Phi are identical in both runs.
        for a, b in zip(general['fad']['points'], material['fad']['points']):
            self.assertEqual(a['xi'], b['xi'])
            self.assertEqual(a['kr'], b['kr'])

    def test_record_shape_and_refusals_through_the_request_model(self):
        from backend.ffs.engine import request_record
        plain = CalculationRequest.model_validate(full_pressure())
        self.assertNotIn('fad_curve', request_record(plain))                   # earlier payload shape kept
        selected = CalculationRequest.model_validate(self.material_payload())
        self.assertIn('fad_curve', request_record(selected))
        haz = self.material_payload(); haz['fad_curve']['metal'] = 'haz'
        with self.assertRaisesRegex(ValueError, 'HAZ'):
            run(haz)
        mismatch = self.material_payload(); mismatch['fad_curve']['yield_strength'] *= 1.02
        mismatch['fad_curve']['points'] = [[e, s] for e, s in mismatch['fad_curve']['points']]
        with self.assertRaisesRegex(ValueError, 'equal the assessment yield'):
            run(mismatch)


if __name__ == '__main__':
    unittest.main()
