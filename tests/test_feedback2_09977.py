"""0.99.77 (owner feedback round 2, F2-5b and F2-5c): the Annex 9D record names the figures its clause cites, transcribed from the
supplied 2021 PDF (captions on PDF 843-858), and the request check previews the residual through-thickness distribution the entered
profile gives before any run, independent of the material and of the pressure route (whose ability to carry the profile is checked and
said at the run)."""
import copy
import unittest

from backend.ffs.journey import samples
from backend.ffs.models import Annex9DResidual, CalculationRequest
from backend.ffs.properties import resolve_properties
from backend.ffs.request_check import request_check, residual_preview
from backend.ffs.residual_9d import FIGURES, annex_9d_profile, figure_references
from backend.ffs.units import to_us
from backend.ffs.examples import ROUTES


def option(**values):
    return Annex9DResidual.model_validate({'weld': 'longitudinal_seam', 'yield_strength': 38000, 'source': 'WPS-12',
                                          'applicability_note': 'As-welded seam; last pass outside', **values})


def figures(**values):
    kwargs = {k: values.pop(k) for k in ('depth_in', 'thickness_in') if k in values}
    _, record = annex_9d_profile(option(**values), kwargs.get('thickness_in', 1.0), False, depth_in=kwargs.get('depth_in'))
    return [f['id'] for f in record['figures']], record


SEAM = {'mode': 'annex_9d', 'weld': 'longitudinal_seam', 'direction': 'perpendicular', 'condition': 'as_welded',
        'yield_basis': 'specified_minimum', 'yield_strength': 38000, 'reference_surface': 'inside', 'source': '', 'applicability_note': ''}


def plain_cylinder_sample():
    for s in samples():
        req = copy.deepcopy(s['request'])
        if req['example_id'] != 'new-pressure':
            continue
        if any(req.get(k) for k in ('fillet', 'plate', 'sphere', 'nozzle', 'embedded', 'bar', 'ring', 'hole', 'arbitrary', 'circumferential')):
            continue
        return req
    raise AssertionError('no plain cylinder sample')


class FigureReferenceTests(unittest.TestCase):
    def test_every_figure_has_a_caption_and_a_page_in_order(self):
        self.assertEqual(list(FIGURES), [f'9D.{n}' for n in range(1, 17)])
        pages = [FIGURES[k][1] for k in FIGURES]
        self.assertEqual(pages, sorted(pages))
        self.assertEqual(pages[0], 843)
        self.assertEqual(pages[-1], 858)

    def test_cylinder_butt_welds(self):
        ids, record = figures()                                                   # 9D.6.1: Eq. 9D.22
        self.assertEqual(ids, ['9D.1', '9D.4', '9D.5'])
        self.assertEqual(record['figures'][1]['role'], 'through-wall distribution, Eq. 9D.22')
        self.assertEqual(record['figures'][1]['pdf_page'], 846)
        self.assertEqual(figures(direction='parallel')[0], ['9D.1'])              # 9D.6.2 cites no distribution figure
        self.assertEqual(figures(weld='circumferential_girth', direction='perpendicular', heat_input='low')[0], ['9D.1', '9D.2', '9D.3'])
        self.assertEqual(figures(weld='circumferential_girth')[0], ['9D.1', '9D.3'])   # 9D.5.2: attenuation figure only
        self.assertEqual(figures(shell='storage_tank')[0], ['9D.1', '9D.4', '9D.5'])  # 9D.9 takes the seam equations

    def test_spheres_cite_figure_9d_6_only(self):
        self.assertEqual(figures(shell='sphere')[0], ['9D.6'])
        self.assertEqual(figures(shell='sphere', weld='circumferential_girth', direction='perpendicular', heat_input='low')[0], ['9D.6'])

    def test_pwht_keeps_the_weld_location_figure_only(self):
        self.assertEqual(figures(condition='pwht_uniform')[0], ['9D.1'])
        self.assertEqual(figures(weld='corner_joint', corner_direction='perpendicular', corner_joint='set_in', corner_member='shell',
                                 condition='pwht_uniform')[0], ['9D.7', '9D.8'])

    def test_corner_branch_tee_and_repair(self):
        ids, record = figures(weld='corner_joint', corner_direction='perpendicular', corner_joint='set_in', corner_member='shell')
        self.assertEqual(ids, ['9D.7', '9D.8', '9D.9', '9D.10'])
        self.assertEqual(record['figures'][1]['role'], 'weld locations (Weld Joint A)')
        self.assertEqual(figures(weld='corner_joint', corner_direction='parallel', corner_joint='set_on', corner_member='shell')[0], ['9D.7', '9D.8', '9D.9'])
        self.assertEqual(figures(weld='corner_joint', corner_direction='perpendicular', corner_joint='pad_fillet', corner_member='shell',
                                 weld_width=2.0, distance=3.0)[1]['figures'][1]['role'], 'weld locations (Weld Joint C)')
        self.assertEqual(figures(weld='branch_connection', corner_direction='perpendicular', corner_member='shell', branch_material='ferritic')[0], ['9D.11'])
        self.assertEqual(figures(weld='tee_joint', tee_member='main_plate', direction='perpendicular', depth_in=0.2)[0], ['9D.12', '9D.13', '9D.15'])
        self.assertEqual(figures(weld='tee_joint', tee_member='stay_plate', direction='perpendicular', depth_in=0.2)[0], ['9D.12', '9D.14', '9D.15'])
        self.assertEqual(figures(weld='repair', repair_depth=0.3, repair_basis='repair_dominant', original_weld='longitudinal_seam', depth_in=0.2)[0], ['9D.16'])

    def test_figure_references_reads_the_record_alone(self):
        self.assertEqual([f['id'] for f in figure_references({'weld': 'longitudinal_seam', 'direction': 'perpendicular', 'clause': '9D.6.1'})], ['9D.1', '9D.4', '9D.5'])
        self.assertEqual(figure_references({'weld': 'unknown'}), [])


class ResidualPreviewTests(unittest.TestCase):
    def test_uniform_and_missing_blocks_give_nothing(self):
        self.assertEqual(residual_preview({}), (None, '', ''))
        req = plain_cylinder_sample()
        req['stress_profiles']['residual'] = {'mode': 'uniform'}
        self.assertEqual(residual_preview(req), (None, '', ''))
        check = request_check(req)
        self.assertIsNone(check['residual'])
        self.assertEqual(check['residual_error'], '')

    def test_seam_distribution_before_a_run_on_the_g0_route_with_an_incomplete_material(self):
        req = plain_cylinder_sample()
        req['stress_profiles']['residual'] = dict(SEAM)
        req['pressure_sif'] = 'example_g0'                                        # the run would be refused; the preview still shows the distribution
        req['material'] = {'mode': 'indexed_curve', 'curve': 'KIC'}             # incomplete toughness method: not read by the distribution
        check = request_check(req)
        record = check['residual']
        self.assertEqual(check['residual_error'], '')
        self.assertEqual(record['mode'], 'annex_9d')
        self.assertEqual(record['annex_9d']['clause'], '9D.6.1')
        self.assertEqual(record['annex_9d']['equations'], ['9D.22'])
        self.assertEqual([f['id'] for f in record['annex_9d']['figures']], ['9D.1', '9D.4', '9D.5'])
        self.assertAlmostEqual(record['coefficients'][0], 1.230*48000, places=6)
        self.assertEqual(record['unit'], 'psi')
        self.assertIsNone(check['material'])                                      # the toughness preview is withheld; the distribution is not

    def test_preview_equals_the_run_and_follows_the_units(self):
        req = plain_cylinder_sample()
        req['stress_profiles']['residual'] = dict(SEAM, source='WPS-12', applicability_note='As-welded seam')
        req['pressure_sif'] = 'equation_9b_187'
        req['coefficients'] = {'mode': 'table_9b'}
        preview = residual_preview(req)[0]
        request = CalculationRequest.model_validate(req)
        run = resolve_properties(request, to_us(request.inputs), ROUTES[request.example_id]['method'])[1]['residual']
        self.assertEqual(preview['coefficients'], run['coefficients'])
        self.assertEqual(preview['annex_9d']['figures'], run['annex_9d']['figures'])

    def test_notes_for_the_inputs_the_distribution_reads(self):
        req = plain_cylinder_sample()
        req['stress_profiles']['residual'] = dict(SEAM)
        req['inputs']['thickness'] = None
        self.assertEqual(residual_preview(req), (None, '', 'The distribution is shown once the wall thickness is entered.'))
        req = plain_cylinder_sample()
        req['stress_profiles']['residual'] = dict(SEAM, weld='repair', repair_depth=0.3, repair_basis='repair_dominant', original_weld='longitudinal_seam')
        req['inputs']['depth'] = None
        self.assertIn('flaw depth', residual_preview(req)[2])
        req = plain_cylinder_sample()
        req['stress_profiles']['residual'] = {k: v for k, v in SEAM.items() if k != 'yield_strength'}
        record, error, note = residual_preview(req)
        self.assertIsNone(record)
        self.assertEqual(error, '')
        self.assertIn('yield_strength', note)

    def test_a_route_that_does_not_take_the_weld_is_reported_as_the_error(self):
        req = copy.deepcopy(next(s for s in samples() if s['id'] == 'sample-18')['request'])   # fillet-weld toe crack
        req['stress_profiles']['residual'] = dict(SEAM)
        record, error, note = residual_preview(req)
        self.assertIsNone(record)
        self.assertIn('tee', error)


if __name__ == '__main__':
    unittest.main()
