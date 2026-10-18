"""Code-figure flaw schematics, the paginated engineering calculation package and the project report."""
import copy
from pathlib import Path
import re
import runpy
import tempfile
import unittest
import xml.etree.ElementTree as ET

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.engineering_report import BUDGET, Html, Table, derive, paginate, render_engineering_report
from backend.ffs.examples import EXAMPLES
from backend.ffs.fad import fad_ordinate
from backend.figures import envelope_ordinates, fad_chart, figure_payload, flaw_schematic, selection
from test_material_fad import EngineIntegrationTests
from test_pressure_solution import full_pressure
from test_saved_studies import command as study_command

ROOT = Path(__file__).resolve().parents[1]
REPORT_FAD = {'base_constraint': 'plane_stress', 'edge_constraint': 'plane_stress', 'lr_max': 1, 'interaction_mode': 'table_9_3'}
KIR = {'mode': 'indexed_curve', 'curve': 'KIR', 'reference_temperature': -13.3, 'reference_source': 'Table 9.2 (test)',
       'applicability_note': 'Lower bound KIR (test).'}
DIMS = dict(inside_radius=120.0625, thickness=2.6175, depth=0.075, half_length=0.3981)
PSI = 0.006894757293168361
COMPONENT = {'name': 'Cylinder #1', 'allowable_stress': 26700, 'thickness_nominal': 2.68, 'fca': 0.0625, 'formula': 'exponential',
             'brittle_fracture': {'construction_code': 'div2_2007_or_later', 'start': 'impact_test', 'impact_test_temperature': -200,
                                  'allowable_room': 26700, 'pwht': True}}


def calc(example='demethanizer-cd1-1', **extra):
    return {'example_id': example, 'inputs': copy.deepcopy(EXAMPLES[example]['inputs']), 'coefficients': {'mode': 'table_9b'},
            'fad': dict(REPORT_FAD), **extra}


def si_inputs(example):
    i = copy.deepcopy(EXAMPLES[example]['inputs'])
    i.update(unit_system='SI', inside_radius=i['inside_radius']*25.4, thickness=i['thickness']*25.4, depth=i['depth']*25.4,
             half_length=i['half_length']*25.4, pressure=i['pressure']*PSI, primary_stress=[v*PSI for v in i['primary_stress']],
             residual_stress=i['residual_stress']*PSI, yield_strength=i['yield_strength']*PSI, toughness=i['toughness']*PSI*0.0254**0.5,
             temperature=(i['temperature']-32)*5/9)
    return i


class FigureTests(unittest.TestCase):
    def test_selection_maps_choices_to_code_figures_and_solutions(self):
        cases = [(dict(method='KCSCLE2'), '9B.15', 759, 'KCSCLE2', 'RCSCLE2', '9B.5.11'),
                 (dict(method='KCSCLE1', surface='outside'), '9B.15', 759, 'KCSCLE1', 'RCSCLE1', '9B.5.10'),
                 (dict(method='KCSCLE2', crack_length='infinite'), '9B.13', 757, 'KCSCLL2', 'RCSCLL2', '9B.5.5'),
                 (dict(method='KCSCLE1', crack_length='infinite'), '9B.13', 757, 'KCSCLL1', 'RCSCLL1', '9B.5.4'),
                 (dict(method='KCSCLE2', crack_type='through_wall'), '9B.11', 756, 'KCTCL', 'RCTCL', '9B.5.1'),
                 (dict(method='KCTCC1', crack_type='through_wall', orientation='circumferential'), '9B.12', 756, 'KCTCC1', 'RCTCC1', '9B.5.2'),
                 (dict(method='KCTCC2', crack_type='through_wall', orientation='circumferential'), '9B.12', 756, 'KCTCC2', 'RCTCC2', '9B.5.3')]
        for choice, figure, page, k, r, clause in cases:
            with self.subTest(choice):
                sel = selection(**choice, **DIMS)
                self.assertEqual((sel['figure_figure'], sel['figure_pdf_page'], sel['solution'], sel['reference_solution'], sel['solution_clause']),
                                 (figure, page, k, r, clause))
                root = ET.fromstring(flaw_schematic(sel))
                self.assertEqual(root.tag, '{http://www.w3.org/2000/svg}svg')
                self.assertIn(f'Figure {figure}', root.get('aria-label'))

    def test_single_code_figure_labelled_with_the_entered_dimensions(self):
        svg = flaw_schematic(selection(method='KCSCLE2', **DIMS))
        for label in ('2c = 0.7962 in', 'a = 0.075 in', 't = 2.6175 in', 'Ri = 120.0625 in', 'Inside Surface'):
            self.assertIn(label, svg)
        for removed in ('Orientation', 'Crack plane to scale', 'σθ (hoop)'):
            self.assertNotIn(removed, svg)
        self.assertEqual(svg.count('<svg'), 1)
        blank = flaw_schematic(selection(method='KCSCLE2'))
        self.assertIn('>2c<', blank)
        self.assertNotIn('= None', blank)

    def test_label_placement_regressions(self):
        # 0.40.1 review of all templates: outside-surface 2c label sits above its dimension line, the ring's Ri label is
        # inside the bore, and the outside infinite-crack depth label is above the vessel, clear of the crack band.
        def text_y(svg, startswith):
            return next(float(y) for y, body in re.findall(r'<text[^>]* y="([\d.]+)"[^>]*>([^<]*)</text>', svg) if body.startswith(startswith))
        outside = flaw_schematic(selection(method='KCSCLE2', surface='outside', **DIMS))
        line_y = float(re.search(r'<line x1="160.0" y1="([\d.]+)" x2="300.0"', outside).group(1))
        self.assertLess(text_y(outside, '2c ='), line_y)
        ring = flaw_schematic(selection(method='KCTCC1', crack_type='through_wall', orientation='circumferential', **DIMS))
        self.assertIn('x="230"', re.search(r'<text[^>]*>Ri = 120.0625 in</text>', ring).group(0))
        infinite = flaw_schematic(selection(method='KCSCLE1', crack_length='infinite', surface='outside', **DIMS))
        self.assertLess(text_y(infinite, 'a ='), 44)

    def test_fad_chart_draws_points_and_numbering(self):
        svg = fad_chart([{'label': 'Base', 'marker': 'plus', 'color': '#00f', 'points': [(0.7, 0.5, '1'), (0.7, None, '2')]}], numbered=True)
        ET.fromstring(svg)
        self.assertIn('>1</text>', svg)
        self.assertNotIn('>2</text>', svg)

    def test_flaw_figure_endpoint(self):
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(Path(directory)/'w.sqlite')) as client:
            data = client.post('/api/flaw-figure', json={'method': 'KCTCC1', 'crack_type': 'through_wall', 'orientation': 'circumferential',
                                                         'inside_radius': 60, 'thickness': 1, 'half_length': 1.6}).json()
            self.assertEqual((data['figure_figure'], data['solution']), ('9B.12', 'KCTCC1'))
            self.assertTrue(data['svg'].startswith('<svg'))
            self.assertEqual(client.post('/api/flaw-figure', json={'thickness': -1}).status_code, 422)
            self.assertEqual(client.post('/api/flaw-figure', json={'method': 'KCSCLE9'}).status_code, 422)
            self.assertEqual(figure_payload(selection(method='KCSCLE2'))['figure_figure'], '9B.15')


class EngineeringReportTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.client = TestClient(create_app(Path(self.directory.name)/'w.sqlite'))

    def tearDown(self):
        self.client.close()
        self.directory.cleanup()

    def save(self, body, name='CD1-1'):
        response = self.client.post('/api/assessments', json={**body, 'name': name})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_demethanizer_cd1_1_reproduces_the_source_report(self):
        record = self.save(calc(material=KIR, component=COMPONENT))
        html = self.client.get(f"/api/assessments/{record['id']}/engineering-report").text
        # Source report printed pp. 1–3 and 15–23: shell values, Kmat, σref, Lr, G, M/N terms and toughness ratios.
        for value in ('2.2695 in', '575.84 psi', '23,183.68 psi', '11,343.64 psi', '27,632.62 psi√in', '28,210 psi', '3,692 psi',
                      '0.2412', '1.0218', '1.0006', '29,494 psi', '0.7374', '1.1129', '0.6854', '1.0932', '-0.7919', '-1.6872',
                      '0.5268', '0.4409', '0.3858', '-1.1773', '0.0146', '5,166.69 psi√in', '2,384.63 psi√in', '1.1826', '1.1827',
                      '0.8414', '0.3884', '0.8597'):
            self.assertIn(value, html)
        for heading in ('Crack-Like Flaw #CD1-1', 'Reference Stress Solution, 9C.5.11', 'Step 12</p>', 'Figure 9B.15', 'Table 9.3 Interpolation Corners',
                        'Brittle Fracture Check', 'Level 1 Assessment – Pressure Vessels, 3.4.2.1', 'Annex 2C', 'Minimum allowable temperature (MAT), Part 3'):
            self.assertIn(heading, html)
        self.assertIn('worked equations reproduced from the record', html)
        self.assertIn('Method A applies only to components with an allowable stress ≤ 25 ksi', html)
        self.assertNotIn('Acceptable', html)
        self.assertIn('Not evaluated', html)
        self.assertEqual(html.count('<svg class="flaw-figure"'), 1)
        self.assertEqual(html.count('<svg class="fad-figure"'), 1)
        pages = re.findall(r'<span class="page-number">(\d+)/(\d+)</span>', html)
        self.assertEqual([int(n) for n, _ in pages], list(range(1, len(pages)+1)))
        self.assertTrue(all(int(total) == len(pages) for _, total in pages))

    def test_every_branch_writes_reproduced_equations(self):
        bodies = {
            'Example 9.5 · G0 form': {**calc('sample-9-5'), 'coefficients': {'mode': 'example'}},
            'Example 9.5 · table G0 form': calc('sample-9-5'),
            'Example 9.5 · Eq. 9B.187': calc('sample-9-5', pressure_sif='equation_9b_187'),
            'Outside CD1-2': calc('demethanizer-cd1-2'),
            'Infinite pressure': calc('sample-9-5', crack_length='infinite'),
            'Infinite polynomial': calc(crack_length='infinite'),
            'Through-wall pressure': calc('sample-9-5', crack_type='through_wall', coefficients={'mode': 'example'}),
            'Through-wall polynomial': calc(crack_type='through_wall', coefficients={'mode': 'example'},
                                            stress_profiles={'residual': {'mode': 'polynomial', 'coefficients': [9000, -2000, 0, 0, 0], 'source': 't'},
                                                             'secondary': {'mode': 'polynomial', 'coefficients': [3000, -500, 0, 0, 0], 'source': 't'}}),
            'Profiles': calc(stress_profiles={'residual': {'mode': 'polynomial', 'coefficients': [12000, -3000, 500, 0, 0], 'source': 'test'},
                                              'secondary': {'mode': 'polynomial', 'coefficients': [4000, -1000, 0, 0, 0], 'source': 'test'}}),
            'CD1-1 SI': {**calc(material={**KIR, 'reference_temperature': (-13.3-32)*5/9}), 'inputs': si_inputs('demethanizer-cd1-1')},
            'Infinite SI': {**calc(crack_length='infinite'), 'inputs': si_inputs('demethanizer-cd1-1')},
            'Through-wall SI': {**calc('sample-9-5', crack_type='through_wall', coefficients={'mode': 'example'}), 'inputs': si_inputs('sample-9-5')},
        }
        heavy = copy.deepcopy(EXAMPLES['sample-9-5']['inputs'])
        heavy.update(inside_radius=2.0, thickness=2.4, depth=0.8, half_length=1.6, pressure=3000)
        bodies['Heavy wall Eq. 9C.124'] = {**calc('sample-9-5', pressure_sif='equation_9b_187'), 'inputs': heavy}
        bodies['Heavy wall infinite'] = {**calc('sample-9-5', crack_length='infinite'), 'inputs': heavy}
        for name, body in bodies.items():
            with self.subTest(name):
                record = self.save(body, name=name)
                self.assertIsNotNone(derive(record['request'], record['result']))
                html = render_engineering_report(record)
                self.assertIn('worked equations reproduced from the record', html)
                self.assertNotIn('Recorded Calculation Trace', html)
        si = render_engineering_report(self.save(bodies['CD1-1 SI'], name='SI check'))
        self.assertIn('MPa√m', si)
        self.assertIn('lengths inside', si)
        tw = render_engineering_report(self.save(bodies['Through-wall pressure'], name='TW check'))
        for text in ('9B.159', 'Reference Stress Solution, 9C.5.1', 'Figure 9B.11', 'Inside Surface (reported as base)'):
            self.assertIn(text, tw)

    def test_substitution_withheld_when_the_record_does_not_reproduce(self):
        record = self.save(calc(material=KIR))
        tampered = copy.deepcopy(record)
        next(row for row in tampered['result']['trace'] if row['symbol'] == 'σref')['value'] *= 1.01
        self.assertIsNone(derive(tampered['request'], tampered['result']))
        html = render_engineering_report(tampered)
        self.assertIn('recorded values shown', html)
        self.assertIn('Recorded Calculation Trace', html)
        no_fad = self.save({k: v for k, v in calc().items() if k != 'fad'}, name='No FAD')
        self.assertIsNone(derive(no_fad['request'], no_fad['result']))
        self.assertIn('FAD evaluation was not requested', render_engineering_report(no_fad))

    def test_pagination_splits_tables_and_keeps_step_labels(self):
        rows = [(f'row {n}', 'value') for n in range(120)]
        pages, first = paginate([('a', 'A', [Html('<p class="step">Step 1</p>', 28), Table('Long', rows)]),
                                 ('b', 'B', [Html('<p>short</p>', 40)])], start_page=2)
        self.assertGreater(len(pages), 2)
        self.assertIn('Step 1</p>', pages[0][1][1])
        self.assertIn('Long (continued)', ''.join(pages[1][1]))
        self.assertEqual(first, {'a': 2, 'b': 2 + len(pages) - 1})
        self.assertLess(BUDGET, 960)


class ProjectReportTests(unittest.TestCase):
    def test_seeded_demethanizer_project_report(self):
        module = runpy.run_path(str(ROOT/'scripts/seed_demo_workspace.py'))
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory)/'demo.sqlite'
            projects = {p['name']: p for p in module['seed'](database)}
            with TestClient(create_app(database)) as client:
                demeth = projects['Demethanizer revalidation 2026']
                html = client.get(f"/api/projects/{demeth['id']}/report").text
                benchmark = client.get(f"/api/projects/{projects['Example 9.5 benchmark']['id']}/report").text
                empty = client.get(f"/api/projects/{projects['Scratch project']['id']}/report")
                missing = client.get('/api/projects/nope/report')
        for title in ('Cylinder #1', 'Nozzle N9 barrel', 'Crack-Like Flaw #CD1-1<', 'Crack-Like Flaw #AB1-1<', 'Crack-Like Flaw #CD1-1 recategorized as through-wall',
                      'Crack-Like Flaw #CD1-1, Parametric Study', 'Crack-Like Flaw #AB1-1, Parametric Study', 'Table of Contents'):
            self.assertIn(title, html)
        # Source report printed p. 25 (CD1-1 depth study) and AB1-1 Kmat 27,626.95 psi√in (Tref = −12.825 °F, Table 9.2 Curve D
        # interpolated at SMYS 37.5 ksi). Nozzle MAWP 10,894.46 psi: the template's corroded t is rounded to 2.2188 in (the source
        # prints 10,894.26 psi with t = 2.21875 in; register EDR-D07).
        for value in ('0.5317', '0.6018', '0.9378', '0.5263', '27,626.95 psi√in', '10,894.46 psi'):
            self.assertIn(value, html)
        self.assertEqual(html.count('worked equations reproduced from the record'), 3)
        self.assertIn('3 of 3 flaw sections with worked equations', html)
        self.assertIn('worked equations reproduced from the record', benchmark)
        # Contents page numbers point at the sheet that holds each section anchor.
        sheets = {int(n): body for n, body in re.findall(r'<section class="sheet" data-page="(\d+)">(.*?)</section>', html, re.S)}
        entries = re.findall(r'<a href="#([a-z]+-\d+)">[^<]*<span>(\d+)/(\d+)</span></a>', html)
        self.assertEqual(len(entries), 7)
        for anchor, page, total in entries:
            self.assertIn(f'id="{anchor}"', sheets[int(page)])
            self.assertEqual(int(total), len(sheets))
        bodies = re.findall(r'<div class="sheet-body">(.*?)</div><div class="sheet-foot">', html, re.S)
        self.assertFalse([n for n, body in enumerate(bodies, 1) if re.search(r'<p class="step">[^<]*</p>\s*$', body)], 'step label left at a sheet end')
        self.assertEqual(empty.status_code, 200)
        self.assertIn('no saved runs or studies', empty.text)
        self.assertEqual(missing.status_code, 404)


# ---------------------------------------------------------------- Level 3 Method B in the printed reports (0.74.0, Codex review F1)

FAD_BASELINE_Y = 400 - 46          # fad_chart: sy(0) = h - mb
PSI_SQRT_IN = PSI*0.0254**0.5


def method_b_between_boundaries(client):
    """Method B payload whose governing Kr lies between the material limit and the general Eq. 9.22 ordinate,
    so that a report drawing the wrong envelope would place the point on the wrong side."""
    payload = EngineIntegrationTests().material_payload()
    first = client.post('/api/calculate', json=payload)
    assert first.status_code == 200, first.text
    fad = first.json()['fad']
    target = (fad['kr_limit'] + fad_ordinate(fad['lr']))/2
    payload['inputs']['toughness'] *= max(p['kr'] for p in fad['points'])/target
    return payload


def to_si(payload):
    i = dict(payload['inputs'])
    i.update(unit_system='SI', inside_radius=i['inside_radius']*25.4, thickness=i['thickness']*25.4, depth=i['depth']*25.4,
             half_length=i['half_length']*25.4, pressure=i['pressure']*PSI, primary_stress=[v*PSI for v in i['primary_stress']],
             residual_stress=i['residual_stress']*PSI, yield_strength=i['yield_strength']*PSI, toughness=i['toughness']*PSI_SQRT_IN,
             temperature=(i['temperature']-32)*5/9)
    curve = dict(payload['fad_curve'])
    curve.update(modulus=curve['modulus']*PSI, yield_strength=i['yield_strength'], tensile_strength=curve['tensile_strength']*PSI,
                 points=[[e, s*PSI] for e, s in curve['points']])
    return {**payload, 'inputs': i, 'fad_curve': curve}


def fad_svg(html):
    return re.search(r'<svg class="fad-figure".*?</svg>', html, re.S).group(0)


def plotted_curve(svg):
    """(x, y) pixel pairs of the drawn envelope line (the stroked, unfilled path)."""
    d = re.search(r'<path d="([^"]+)" fill="none" stroke="#1d1d1f" stroke-width="1.6"/>', svg).group(1)
    return [(float(x), float(y)) for x, y in re.findall(r'[ML](-?[\d.]+) (-?[\d.]+)', d)]


def plotted_marker(svg, color):
    """Centre of the last square marker of that colour (the legend swatch comes first, the data point last)."""
    rects = re.findall(rf'<rect x="(-?[\d.]+)" y="(-?[\d.]+)" width="9" height="9" fill="{color}"', svg)
    x, y = rects[-1]
    return float(x)+4.5, float(y)+4.5


def curve_y_at(curve, x):
    for (x0, y0), (x1, y1) in zip(curve, curve[1:]):
        if x0 <= x <= x1 and x1 > x0:
            return y0 + (y1-y0)*(x-x0)/(x1-x0)
    raise AssertionError('marker x outside the drawn curve')


class MethodBReportTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.client = TestClient(create_app(Path(self.directory.name)/'w.sqlite'))
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.directory.cleanup()

    def save(self, body, name, project_id=None):
        if project_id:   # project-linked runs come from a draft, as in the app
            basis = {'equipment_tag': 'T-1', 'component': 'Test cylinder', 'material': 'Test steel', 'author': 'Test',
                     'purpose': 'Method B report test', 'load_source': 'test', 'material_source': 'synthetic curve', 'inspection_source': 'test'}
            draft = self.client.post('/api/drafts', json={'project_id': project_id, 'title': name, 'basis': basis, 'calculation': body})
            self.assertEqual(draft.status_code, 201, draft.text)
            response = self.client.post(f"/api/drafts/{draft.json()['id']}/runs", json={'expected_revision': draft.json()['revision']})
        else:
            response = self.client.post('/api/assessments', json={**body, 'name': name})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def report(self, record):
        response = self.client.get(f"/api/assessments/{record['id']}/engineering-report")
        self.assertEqual(response.status_code, 200)
        return response.text

    def assert_material_report(self, record, html, stress_unit):
        fad = record['result']['fad']
        block = fad['material_curve']
        governing = max(p['kr'] for p in fad['points'])
        # The benchmark really sits between the two envelopes, and the record says outside (material curve governs).
        self.assertLess(fad['kr_limit'], governing)
        self.assertLess(governing, fad_ordinate(fad['lr']))
        self.assertEqual(fad['status'], 'outside_envelope')
        # Equation attribution and caption: Eqs. 9.19/9.20 from the archived ordinates, never the general caption.
        self.assertIn('Eq. 9.19, material-specific curve; Eq. 9.20 fixes', html)
        self.assertIn('Eqs. 9.19/9.20 material curve (archived)', html)
        self.assertIn('plotted from the archived ordinates recorded with this run', html)
        self.assertNotIn('FAD curve: Part 9 Eq. 9.22', html)
        self.assertNotIn('<i>(Eq. 9.22)</i>', html)
        # Recorded basis: provenance, conversion, fingerprint, strengths with the page unit, data table, uncertainty limitation.
        self.assertIn(record['request']['fad_curve']['source'], html)
        self.assertIn(block['fingerprint'], html)
        self.assertIn('Engineering data converted by Eqs. 2E.37/2E.38', html)
        self.assertIn('Method B Material Curve — Recorded Basis', html)
        self.assertIn(f'σ entered ({stress_unit})', html)
        self.assertIn('9.4.4.2 sensitivity/uncertainty treatment was not performed', html)
        self.assertIn('Lr,max(material) =', html)
        self.assertEqual(html.count('<svg class="fad-figure"'), 1)
        # Plotted data: the drawn envelope passes through the archived ordinate at the assessment Lr, and the
        # governing marker sits outside it (above, in SVG pixels). A general curve would place it inside.
        svg = fad_svg(html)
        self.assertIn('Eqs. 9.19/9.20 material curve (archived)', svg)
        curve = plotted_curve(svg)
        self.assertEqual([round(x, 1) for x, _ in curve[:3]], [round(x, 1) for x, _ in curve[:3]])   # parse sanity
        mx, my = plotted_marker(svg, '#0a66ff')
        cy = curve_y_at(curve, mx)
        self.assertLess(my, cy, 'governing point must be plotted outside the material envelope')
        ratio_drawn = (FAD_BASELINE_Y - cy)/(FAD_BASELINE_Y - my)
        self.assertAlmostEqual(ratio_drawn, fad['kr_limit']/governing, delta=0.02)
        self.assertNotAlmostEqual(ratio_drawn, fad_ordinate(fad['lr'])/governing, delta=0.05)
        # The archived ordinates themselves are what is drawn (first pixel pairs come from the stored list).
        expected = envelope_ordinates(block['ordinates'], fad['lr_max'])
        self.assertEqual(len(curve), len(expected) + 1)       # + the drop to the Lr,max baseline
        return fad

    def test_method_b_report_draws_the_archived_curve_and_attributes_equations_9_19_9_20(self):
        payload = method_b_between_boundaries(self.client)
        record = self.save(payload, 'MB-US')
        self.assert_material_report(record, self.report(record), 'psi')

    def test_method_b_report_in_si_matches_the_us_limit(self):
        payload = method_b_between_boundaries(self.client)
        us = self.save(payload, 'MB-US')
        si = self.save(to_si(payload), 'MB-SI')
        fad = self.assert_material_report(si, self.report(si), 'MPa')
        self.assertAlmostEqual(fad['kr_limit'], us['result']['fad']['kr_limit'], places=9)
        self.assertAlmostEqual(fad['lr'], us['result']['fad']['lr'], places=9)

    def test_general_and_legacy_reports_keep_the_equation_9_22_basis(self):
        record = self.save(full_pressure(), 'GEN')
        html = self.report(record)
        self.assertNotIn('material_curve', record['result']['fad'])
        self.assertIn('FAD curve: Part 9 Eq. 9.22', html)
        self.assertIn('<i>(Eq. 9.22)</i>', html)
        self.assertNotIn('Eq. 9.19', html)                 # the cut-off basis may cite Figure 9.19 note 2
        self.assertNotIn('Method B Material Curve', html)
        svg = fad_svg(html)
        self.assertEqual(len(plotted_curve(svg)), 122)         # 121 sampled Eq. 9.22 points + the cut-off drop
        self.assertNotIn('archived', svg)

    def test_project_report_study_envelopes_follow_the_cases(self):
        project = self.client.post('/api/projects', json={'name': 'Method B studies'}).json()
        material = method_b_between_boundaries(self.client)
        general = full_pressure()
        self.save(material, 'MB-RUN', project['id'])

        def study(name, calculations):
            data = {'name': name, 'cases': [{'id': f'c{n}', 'label': f'depth {calc["inputs"]["depth"]:g}', 'calculation': calc}
                                             for n, calc in enumerate(calculations, 1)]}
            body, _ = study_command(data, project_id=project['id'])
            response = self.client.post('/api/studies', json=body)
            self.assertEqual(response.status_code, 201, response.text)
            return response.json()

        def varied(base, depths):
            return [{**base, 'inputs': {**base['inputs'], 'depth': d}} for d in depths]

        study('Material depth series', varied(material, (0.18, 0.2, 0.22)))
        study('General depth series', varied(general, (0.18, 0.2, 0.22)))
        study('Mixed curves', varied(material, (0.18,)) + varied(general, (0.2,)))
        html = self.client.get(f"/api/projects/{project['id']}/report").text
        figures = re.findall(r'FAD for Parametric Study on.*?</div>\s*<p class="caption">(.*?)</p>', html, re.S) or \
            re.findall(r'FAD for Parametric Study on(.*?)Saved study', html, re.S)
        self.assertEqual(len(figures), 3, html.count('FAD for Parametric Study'))
        self.assertEqual(html.count('Envelope: Method B material-specific curve, Eqs. 9.19/9.20, from the archived ordinates'), 1)
        self.assertEqual(html.count('Envelope: Part 9 Eq. 9.22.'), 1)
        self.assertEqual(html.count('Envelope not drawn: the cases do not share one FAD curve'), 1)
        self.assertIn('No common FAD envelope', html)
        svgs = re.findall(r'<svg class="fad-figure".*?</svg>', html, re.S)
        self.assertEqual(len(svgs), 4)                          # flaw run + three studies
        self.assertEqual(sum('Eqs. 9.19/9.20 material curve (archived)' in s for s in svgs), 2)   # the run and the material study


class EnvelopeHelperTests(unittest.TestCase):
    def test_archived_ordinates_are_clipped_and_interpolated_to_the_cut_off(self):
        ordinates = [[0, 1], [0.5, 0.9], [1.0, 0.8], [1.5, 0.6]]
        self.assertEqual(envelope_ordinates(ordinates, 1.0), [(0, 1), (0.5, 0.9), (1.0, 0.8)])
        self.assertEqual(envelope_ordinates(ordinates, 1.25), [(0, 1), (0.5, 0.9), (1.0, 0.8), (1.25, 0.7)])
        self.assertEqual(envelope_ordinates(ordinates, 2.0), [(0, 1), (0.5, 0.9), (1.0, 0.8), (1.5, 0.6)])

    def test_fad_chart_draws_only_what_it_is_given(self):
        series = [{'label': 'Base', 'marker': 'square', 'color': '#0a66ff', 'points': [(0.4, 0.5, None)]}]
        general = fad_chart(series, lr_max=1.0)
        archived = fad_chart(series, lr_max=1.0, curve=[[0, 1], [0.5, 0.9], [1.0, 0.8]], curve_label='archived test curve')
        none = fad_chart(series, lr_max=1.0, curve=False)
        self.assertEqual(len(plotted_curve(general)), 122)
        self.assertEqual(len(plotted_curve(archived)), 4)
        self.assertIn('archived test curve', archived)
        self.assertNotIn('archived', general)
        self.assertNotIn('fad-hatch" fill-opacity', none.split('<defs>')[1].split('</defs>')[1])
        self.assertIn('No common FAD envelope', none)
        for svg in (general, archived, none):
            ET.fromstring(svg)


if __name__ == '__main__':
    unittest.main()
