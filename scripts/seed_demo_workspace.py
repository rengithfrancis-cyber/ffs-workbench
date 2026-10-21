"""Create a reproducible demo workspace through the public API (records are genuine engine results).

Usage: python3 scripts/seed_demo_workspace.py --database data/demo-workspace.sqlite [--force]

The normal workspace (data/workbench.sqlite) is never used. --force replaces an existing demo file.
"""
import argparse
import copy
import json
from pathlib import Path
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from backend.app import create_app  # noqa: E402
from backend.ffs.examples import EXAMPLES  # noqa: E402
from backend.policy import DEMO_POLICY  # noqa: E402

FAD = {'base_constraint': 'plane_strain', 'edge_constraint': 'plane_strain', 'lr_max': 1, 'interaction_mode': 'table_9_3', 'lr_max_basis': 'unknown'}
PROTECTED = (ROOT/'data'/'workbench.sqlite').resolve()


# 0.99.10 (coverage integration plan, EDR-H49): one illustrative starter case per assessment route that had no guided sample. The values are
# stated as illustrative (no stress analysis, test data or inspection record); the cases are for PE review of the routes and their results.
CYL = {'unit_system': 'US', 'inside_radius': 60.0, 'thickness': 1.0, 'depth': 0.2, 'half_length': 1.6, 'pressure': 275.0,
       'primary_stress': [0, 0, 0, 0, 0], 'residual_stress': 5000, 'yield_strength': 38000, 'toughness': 53523.1, 'temperature': 70}
PLT = {**CYL, 'inside_radius': 100.0, 'depth': 0.25, 'half_length': 1.0, 'pressure': 0.0}
SPH = {**CYL, 'inside_radius': 120.0, 'thickness': 1.5, 'depth': 0.3, 'half_length': 1.2, 'pressure': 150.0}
EMB = {**CYL, 'inside_radius': 20.0, 'depth': 0.1, 'half_length': 0.4, 'pressure': 0.0}
HOLE = {**PLT, 'depth': 0.3, 'half_length': 0.5}
BAR = {**PLT, 'inside_radius': 30.0, 'thickness': 2.0, 'depth': 0.4, 'half_length': 0.4, 'yield_strength': 105000, 'toughness': 90000}
SRC = 'Illustrative stress for the starter case (stated as such; no stress analysis).'
ARB = [[0, 14000], [0.2, 11000], [0.5, 8000], [1, 5000]]
# (code, record title, plain-language name, summary, example_id, inputs, extra request keys)
STARTER_CASES = [
    ('SC-01', 'SC-01 infinite-length longitudinal crack, pressure', 'Infinite-length longitudinal surface crack in a cylinder (pressure)',
     'Inside crack a = 0.2 in running the full length; Ri = 60 in, t = 1 in, P = 275 psi (KCSCLL1, Table 9B.10).', 'sample-9-5', CYL, {'crack_length': 'infinite'}),
    ('SC-02', 'SC-02 infinite-length longitudinal crack, stress polynomial', 'Infinite-length longitudinal surface crack in a cylinder (stress polynomial)',
     'The demethanizer shell polynomial on an infinite-length inside crack (KCSCLL2).', 'demethanizer-cd1-1', None, {'crack_length': 'infinite', 'coefficients': {'mode': 'table_9b'}}),
    ('SC-03', 'SC-03 circumferential semi-elliptical crack, pressure', 'Circumferential surface crack in a cylinder (pressure)',
     'Inside semi-elliptical circumferential crack a = 0.2 in, 2c = 3.2 in; Ri = 60 in, P = 275 psi plus an axial force (KCSCCE1, Table 9B.14).', 'sample-9-5', CYL,
     {'circumferential': {'shape': 'semi_elliptical', 'surface': 'inside', 'loading': 'pressure', 'axial_force': 200000}}),
    ('SC-04', 'SC-04 360° circumferential crack, axial stress polynomial', '360° circumferential surface crack under an axial stress distribution',
     'Inside 360° crack a = 0.2 in under an axial stress polynomial (KCSCCL2, Table 9B.11).', 'sample-9-5', CYL,
     {'circumferential': {'shape': '360', 'surface': 'inside', 'loading': 'polynomial', 'axial_stress': [9000, -2000, 0, 0, 0], 'stress_source': SRC}}),
    ('SC-05', 'SC-05 circumferential through-wall crack, pressure', 'Circumferential through-wall crack in a cylinder (pressure)',
     'Through-wall circumferential crack 2c = 8 in; Ri = 60 in, P = 275 psi and an axial force (KCTCC1, Tables 9B.8/9B.9).', 'sample-9-5', {**CYL, 'half_length': 4.0},
     {'circumferential': {'shape': 'through_wall', 'axial_force': 200000}}),
    ('SC-06', 'SC-06 circumferential through-wall crack with bending moment', 'Circumferential through-wall crack under pressure and bending',
     'The same crack with a net-section bending moment (KCTCC2, Eq. 9C.61).', 'sample-9-5', {**CYL, 'half_length': 4.0},
     {'circumferential': {'shape': 'through_wall', 'axial_force': 100000, 'moment': 5000000}}),
    ('SC-07', 'SC-07 single crack at a hole, through-wall', 'Through-wall crack at the edge of a hole in a plate',
     'One through-wall crack c = 0.5 in from a 1 in radius hole, biaxial stress B = 0.5 (KPHTC1).', 'sample-9-5', HOLE,
     {'hole': {'shape': 'tc1', 'cracks': 'one', 'hole_radius': 1.0, 'biaxiality': 0.5, 'membrane_stress': 15000, 'bending_stress': 2000, 'stress_source': SRC}}),
    ('SC-08', 'SC-08 two cracks at a hole, through-wall', 'Two through-wall cracks at a hole in a plate',
     'Two symmetric through-wall cracks c = 0.5 in at a 1 in radius hole (KPHTC2).', 'sample-9-5', HOLE,
     {'hole': {'shape': 'tc2', 'hole_radius': 1.0, 'membrane_stress': 15000, 'stress_source': SRC}}),
    ('SC-09', 'SC-09 surface crack in a hole bore', 'Surface crack in the bore of a hole',
     'Surface crack a = 0.3 in, c = 0.5 in in the bore of a 1 in radius hole, plate half-width 10 in (KPHSC1).', 'sample-9-5', HOLE,
     {'hole': {'shape': 'sc1', 'hole_radius': 1.0, 'half_width': 10.0, 'membrane_stress': 15000, 'stress_source': SRC}}),
    ('SC-10', 'SC-10 corner crack at a hole', 'Corner crack at a hole in a plate',
     'Quarter-elliptical corner crack a = 0.3 in, c = 0.5 in at a 1 in radius hole under membrane and bending stress (KPHSC2).', 'sample-9-5', HOLE,
     {'hole': {'shape': 'sc2', 'hole_radius': 1.0, 'half_width': 10.0, 'membrane_stress': 15000, 'bending_stress': 3000, 'stress_source': SRC}}),
    ('SC-11', 'SC-11 plate surface crack, stress polynomial', 'Semi-elliptical surface crack in a plate (stress distribution)',
     'Plate t = 1 in, a = 0.25 in, 2c = 2 in under a through-wall stress polynomial (KPSCE2).', 'sample-9-5', PLT,
     {'plate': {'shape': 'semi_elliptical', 'loading': 'polynomial', 'stress': [12000, -3000, 0, 0, 0], 'stress_source': SRC}}),
    ('SC-12', 'SC-12 infinite-length plate surface crack', 'Infinite-length surface crack in a plate',
     'Plate t = 1 in, a = 0.25 in running the full width under a stress polynomial (KPSCL1).', 'sample-9-5', PLT,
     {'plate': {'shape': 'infinite', 'loading': 'polynomial', 'stress': [12000, -3000, 0, 0, 0], 'stress_source': SRC}}),
    ('SC-13', 'SC-13 embedded crack in a plate, stress polynomial', 'Embedded elliptical flaw in a plate (stress distribution)',
     'Subsurface flaw 2a = 0.2 in, 2c = 0.8 in, centre 0.35 in below the surface of a 1 in plate (KPECE2).', 'sample-9-5', EMB,
     {'embedded': {'component': 'plate', 'loading': 'polynomial', 'd1': 0.35, 'stress': [12000, -2000, 0, 0, 0], 'stress_source': SRC}}),
    ('SC-14', 'SC-14 infinite-length embedded crack in a plate', 'Infinite-length embedded flaw in a plate',
     'Subsurface flaw 2a = 0.2 in running the full width of a 1 in plate (KPECL).', 'sample-9-5', EMB,
     {'embedded': {'component': 'plate', 'shape': 'infinite', 'loading': 'polynomial', 'd1': 0.35, 'stress': [12000, -2000, 0, 0, 0], 'stress_source': SRC}}),
    ('SC-15', 'SC-15 embedded longitudinal crack in a cylinder', 'Embedded elliptical longitudinal flaw in a cylinder',
     'Subsurface longitudinal flaw 2a = 0.2 in, 2c = 0.8 in in a 20 in radius shell (KCECLE).', 'sample-9-5', EMB,
     {'embedded': {'component': 'cylinder', 'orientation': 'longitudinal', 'loading': 'polynomial', 'd1': 0.4, 'stress': [12000, 0, 0, 0, 0], 'stress_source': SRC}}),
    ('SC-16', 'SC-16 infinite-length embedded longitudinal crack in a cylinder', 'Infinite-length embedded longitudinal flaw in a cylinder',
     'Subsurface longitudinal flaw 2a = 0.2 in running the length of the shell (KCECLL).', 'sample-9-5', EMB,
     {'embedded': {'component': 'cylinder', 'orientation': 'longitudinal', 'shape': 'infinite', 'loading': 'polynomial', 'd1': 0.4, 'stress': [12000, 0, 0, 0, 0], 'stress_source': SRC}}),
    ('SC-17', 'SC-17 embedded circumferential crack in a cylinder', 'Embedded elliptical circumferential flaw in a cylinder',
     'Subsurface circumferential flaw 2a = 0.2 in, 2c = 0.8 in in a 20 in radius shell (KCECCE).', 'sample-9-5', EMB,
     {'embedded': {'component': 'cylinder', 'orientation': 'circumferential', 'loading': 'polynomial', 'd1': 0.4, 'stress': [12000, 0, 0, 0, 0], 'stress_source': SRC}}),
    ('SC-18', 'SC-18 embedded crack in a sphere', 'Embedded elliptical flaw in a spherical shell',
     'Subsurface flaw 2a = 0.2 in, 2c = 0.8 in in a 120 in radius sphere (KSECCE).', 'sample-9-5', {**EMB, 'inside_radius': 120.0},
     {'embedded': {'component': 'sphere', 'loading': 'polynomial', 'd1': 0.4, 'stress': [12000, 0, 0, 0, 0], 'stress_source': SRC}}),
    ('SC-19', 'SC-19 360° embedded crack in a sphere', '360° embedded flaw in a spherical shell',
     'Subsurface flaw 2a = 0.2 in running round a 120 in radius sphere (KSECCL).', 'sample-9-5', {**EMB, 'inside_radius': 120.0},
     {'embedded': {'component': 'sphere', 'shape': 'infinite', 'loading': 'polynomial', 'd1': 0.4, 'stress': [12000, 0, 0, 0, 0], 'stress_source': SRC}}),
    ('SC-20', 'SC-20 sphere surface crack, stress polynomial', 'Surface crack in a spherical shell (stress distribution)',
     'Inside semi-elliptical crack a = 0.3 in, 2c = 2.4 in in a sphere under a stress polynomial (KSSCCE2).', 'sample-9-5', SPH,
     {'sphere': {'shape': 'semi_elliptical', 'surface': 'inside', 'loading': 'polynomial', 'stress': [9000, -1500, 0, 0, 0], 'stress_source': SRC}}),
    ('SC-21', 'SC-21 360° sphere crack, pressure', '360° circumferential crack in a spherical shell (pressure)',
     'Inside 360° crack a = 0.3 in; Ri = 120 in, t = 1.5 in, P = 150 psi (KSSCCL1, Table 9B.18).', 'sample-9-5', SPH,
     {'sphere': {'shape': '360', 'surface': 'inside', 'loading': 'pressure'}}),
    ('SC-22', 'SC-22 360° sphere crack, stress polynomial', '360° circumferential crack in a spherical shell (stress distribution)',
     'The same 360° crack under a stress polynomial (KSSCCL2).', 'sample-9-5', SPH,
     {'sphere': {'shape': '360', 'surface': 'inside', 'loading': 'polynomial', 'stress': [9000, -1500, 0, 0, 0], 'stress_source': SRC}}),
    ('SC-23', 'SC-23 semi-circular crack in a round bar', 'Semi-circular surface crack in a round bar',
     'Bar D = 2 in, a = 0.4 in semi-circular crack under tension and bending (KBSCC).', 'sample-9-5', BAR,
     {'bar': {'shape': 'semi_circular', 'membrane_stress': 30000, 'bending_stress': 10000, 'stress_source': SRC}}),
    ('SC-24', 'SC-24 360° crack in a round bar', '360° circumferential crack in a round bar',
     'Bar D = 2 in with a 360° crack a = 0.2 in under tension and bending (KBSCL).', 'sample-9-5', {**BAR, 'depth': 0.2},
     {'bar': {'shape': '360', 'membrane_stress': 30000, 'bending_stress': 10000, 'stress_source': SRC}}),
] + [
    (f'SC-{25 + n:02d}', f'SC-{25 + n:02d} {label}, arbitrary stress σ(x)', f'{label.capitalize()} under an arbitrary stress distribution',
     f'{summary} σ(x) from four points across the wall, integrated by the 9B.14 weight function ({code}).', 'sample-9-5', inputs,
     {'arbitrary': {'family': fam, 'stress_points': ARB, 'stress_source': SRC, **({'surface': 'inside'} if not fam.startswith('plate') else {})}})
    for n, (fam, code, label, summary, inputs) in enumerate([
        ('plate_semi', 'KPSCE3', 'semi-elliptical surface crack in a plate', 'Plate t = 1 in, a = 0.25 in, 2c = 2 in.', PLT),
        ('plate_infinite', 'KPSCL2', 'infinite-length surface crack in a plate', 'Plate t = 1 in, a = 0.25 in.', PLT),
        ('cyl_long_semi', 'KCSCLE3', 'longitudinal surface crack in a cylinder', 'Ri = 60 in, t = 1 in, a = 0.2 in, 2c = 3.2 in.', CYL),
        ('cyl_long_infinite', 'KCSCLL3', 'infinite-length longitudinal crack in a cylinder', 'Ri = 60 in, t = 1 in, a = 0.2 in.', CYL),
        ('cyl_circ_semi', 'KCSCCE3', 'circumferential surface crack in a cylinder', 'Ri = 60 in, t = 1 in, a = 0.2 in, 2c = 3.2 in; pressure for σmc.', CYL),
        ('cyl_circ_360', 'KCSCCL3', '360° circumferential crack in a cylinder', 'Ri = 60 in, t = 1 in, a = 0.2 in; pressure for σmc.', CYL),
        ('sphere_semi', 'KSSCCE3', 'surface crack in a spherical shell', 'Ri = 120 in, t = 1.5 in, a = 0.3 in, 2c = 2.4 in.', SPH),
        ('sphere_360', 'KSSCCL3', '360° crack in a spherical shell', 'Ri = 120 in, t = 1.5 in, a = 0.3 in.', SPH)])]


def calculation(example, **extra):
    return {'example_id': example, 'inputs': copy.deepcopy(EXAMPLES[example]['inputs']), 'fad': dict(FAD), **extra}


# Demethanizer report basis: KIR lower bound indexed to Tref from Table 9.2 (printed pp. 17 and 63),
# plane-stress effective dimensions (Eq. 9.14) and automatic Table 9B.12 / Table 9.3 lookups.
REPORT_FAD = {**FAD, 'base_constraint': 'plane_stress', 'edge_constraint': 'plane_stress'}


def kir(tref, note):
    return {'mode': 'indexed_curve', 'curve': 'KIR', 'reference_temperature': tref,
            'reference_source': f'Demethanizer report: Tref = {tref} °F from Table 9.2 ({note})',
            'applicability_note': 'Lower-bound KIR (9F.4.2) as used by the source report; demo reproduction.'}


# Component data from the source report pages for Cylinder #1 (printed pp. 1–3) and Nozzle N9 barrel (pp. 59–61):
# VIII-2 2023 Class 2, impact tested at −200 °F, FCA 0.0625 in. Annex 2C exponential forms (the VIII-2 4.3 alternative).
COMPONENTS = {
    'demethanizer-cd1-1': {'name': 'Cylinder #1', 'allowable_stress': 26700, 'thickness_nominal': 2.68, 'fca': 0.0625},
    'demethanizer-ab1-1': {'name': 'Nozzle N9 barrel', 'allowable_stress': 25000, 'thickness_nominal': 2.2813, 'fca': 0.0625},
}


def component(example):
    data = COMPONENTS[example]
    return {**data, 'formula': 'exponential', 'brittle_fracture': {
        'construction_code': 'div2_2007_or_later', 'start': 'impact_test', 'impact_test_temperature': -200,
        'allowable_room': data['allowable_stress'], 'pwht': True,
        'source': 'Demethanizer report: impact tested at −200 °F; design 500 psi at −150 °F, MDMT −150 °F (demo reproduction).'}}


REPORT_RESIDUAL = {'residual': {'mode': 'uniform', 'source': 'Residual stress value printed in the Demethanizer source report (demo reproduction).'},
                   'secondary': {'mode': 'none'}}


def report_calculation(example, tref, note, **extra):
    return calculation(example, coefficients={'mode': 'table_9b'}, material=kir(tref, note), fad=dict(REPORT_FAD), stress_profiles=copy.deepcopy(REPORT_RESIDUAL),
                       component=component(example), **extra)


def depth_study(client, project, example, name, tref, note, low, high, points=10):
    cases = []
    for n in range(points):
        depth = round(low + (high-low)*n/(points-1), 4)
        calc = report_calculation(example, tref, note)
        calc['inputs']['depth'] = depth
        cases.append({'id': f'pt-{n+1}', 'label': f'a = {depth} in', 'calculation': calc})
    preview = check(client.post('/api/studies/preview', json={'name': name, 'cases': cases}))
    return check(client.post('/api/studies', json={'study': preview['request'], 'expected_study_hash': preview['study_hash'],
                                                   'project_id': project['id'], 'source_study_id': None, 'idempotency_key': str(uuid4())}))


def check(response, expected=(200, 201)):
    if response.status_code not in expected:
        raise SystemExit(f'Demo seed failed: {response.request.method} {response.request.url} → {response.status_code}: {response.text[:400]}')
    return response.json()


def draft_with_runs(client, project, title, basis, calc, edits=()):
    """Create a draft, run it, then apply each edit (inputs changes) as a new revision and run again."""
    draft = check(client.post('/api/drafts', json={'project_id': project['id'], 'title': title, 'basis': basis, 'calculation': calc}))
    runs = [check(client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']}))]
    for edit in edits:
        calc = copy.deepcopy(calc)
        calc['inputs'].update(edit)
        draft = check(client.put(f"/api/drafts/{draft['id']}", json={'title': title, 'basis': basis, 'calculation': calc,
                                                                       'expected_revision': draft['revision']}))
        runs.append(check(client.post(f"/api/drafts/{draft['id']}/runs", json={'expected_revision': draft['revision']})))
    return draft, runs


DEMO_ACCOUNTS = (  # local demo accounts (0.84.0); passwords are documented in docs/DEMO_SCRIPT.md and are for the demo file only
    {'username': 'demo.approver', 'display_name': 'Demo approver', 'role': 'approver', 'password': 'demo-approver-2026'},
    {'username': 'demo.reviewer', 'display_name': 'Demo reviewer', 'role': 'reviewer', 'password': 'demo-reviewer-2026'},
    {'username': 'demo.engineer', 'display_name': 'Demo engineer', 'role': 'author', 'password': 'demo-engineer-2026'},
)


def sign_in_demo_accounts(client):
    """Create the demo accounts (the approver first, then the others as the approver) and leave the client signed in as the author."""
    approver, *others = DEMO_ACCOUNTS
    check(client.post('/api/users', json=approver))
    check(client.post('/api/auth/login', json={'username': approver['username'], 'password': approver['password']}))
    for account in others:
        check(client.post('/api/users', json=account))
    check(client.put('/api/policy', json=DEMO_POLICY))   # 0.85.0: the recommended policy is the demo workspace's policy
    # 0.86.0: a demo library material and weld procedure (values illustrative; provenance says so)
    check(client.post('/api/library/materials', json={
        'name': 'SA-516 Grade 70 (worked-example values)', 'specification': 'SA-516-70', 'product_form': 'plate', 'material_group': 'medium_carbon_steel', 'material_class': 'c_mn',
        'unit_system': 'US', 'yield_rt': 38000, 'tensile_rt': 70000, 'modulus': 29.0e6, 'modulus_note': 'Carbon steel at room temperature (illustrative)',
        'provenance': {'source': 'ASME BPVC Section II Part D', 'edition': '2023', 'reference': 'Table Y-1 / Table U minimums (demo transcription, unverified)',
                       'note': 'Demo library entry: confirm against the material test report before use.'},
        'notes': 'Temperature dependence from Table 2E.7 medium carbon steel group.'}))
    check(client.post('/api/library/weld-procedures', json={
        'name': 'WPS-12 SMAW (demo)', 'process': 'SMAW', 'heat_input_bound': 'average', 'arc_current': 150, 'arc_voltage': 24, 'travel_speed': 6, 'unit_system': 'US',
        'pwht': False, 'weld_yield_strength': 60000, 'weld_yield_basis': 'E7018 specified minimum (illustrative)',
        'provenance': {'source': 'Shop WPS-12 rev C (demo)', 'reference': 'PQR-12'}, 'notes': 'Demo library entry.'}))
    check(client.post('/api/auth/logout'))
    check(client.post('/api/auth/login', json={'username': others[-1]['username'], 'password': others[-1]['password']}))


def seed(database):
    client = TestClient(create_app(database))
    sign_in_demo_accounts(client)
    demeth = check(client.post('/api/projects', json={
        'name': 'Demethanizer revalidation 2026',
        'description': 'Crack-like flaw indications found at the 2026 turnaround: Cylinder #1 longitudinal seam and nozzle N9 barrel. '
                       'Level 2 numerical FAD checks with source-backed coefficients; engineering acceptance pending.'}))
    cd_basis = {'equipment_tag': 'V-1201', 'component': 'Demethanizer cylinder #1 longitudinal seam', 'material': 'SA-203 Grade E',
                'author': 'Demo engineer', 'purpose': 'Assess the CD1-1 inside-surface indication for continued operation to the next turnaround.',
                'load_source': 'Design pressure with FEA-derived through-wall primary stress polynomial (source report).',
                'material_source': 'Supplied toughness from the source report; indexed KIR alternative to be confirmed.',
                'inspection_source': 'PAUT sizing, 2026 turnaround inspection record (demo).'}
    draft_with_runs(client, demeth, 'CD1-1', cd_basis, report_calculation('demethanizer-cd1-1', -13.3, 'MYS 40 ksi'),
                    edits=[{'depth': EXAMPLES['demethanizer-cd1-1']['inputs']['depth']*1.5}, {'depth': EXAMPLES['demethanizer-cd1-1']['inputs']['depth']}])
    tw = calculation('demethanizer-cd1-1', crack_type='through_wall',
                     load_cases={'basis': 'Demo: design pressure (base case) and a 10 % pressure upset per the process data sheet (illustrative).',
                                 'cases': [{'label': 'Upset +10 % pressure', 'pressure': round(EXAMPLES['demethanizer-cd1-1']['inputs']['pressure']*1.1, 6), 'note': 'Illustrative upset case.'}]}, component=component('demethanizer-cd1-1'), stress_profiles=copy.deepcopy(REPORT_RESIDUAL),
                     material=kir(-13.3, 'MYS 40 ksi'),
                     applicability={'declarations': {'crack_surface': 'through_wall', 'crack_shape': 'through_wall'}})
    draft_with_runs(client, demeth, 'CD1-1 recategorized as through-wall', {**cd_basis, 'purpose': 'Bounding through-wall case (9.3.6.6 recategorization).'}, tw)
    draft_with_runs(client, demeth, 'AB1-1',
                    {'equipment_tag': 'V-1201 N9', 'component': 'Nozzle N9 barrel', 'material': 'SA-105', 'author': 'Demo engineer',
                     'purpose': 'Assess the AB1-1 inside-surface indication.',
                     'load_source': 'Design pressure with the FEA-derived through-wall primary stress polynomial (source report, nozzle barrel).',
                     'material_source': 'KIR indexed to Tref from Table 9.2 (source report); supplied toughness alternative recorded.',
                     'inspection_source': 'PAUT sizing, 2026 turnaround inspection record (demo).'},
                    report_calculation('demethanizer-ab1-1', -12.825, 'Table 9.2 Curve D, SMYS 37.5 ksi interpolated'))
    depth_study(client, demeth, 'demethanizer-cd1-1', 'Crack-Like Flaw #CD1-1', -13.3, 'MYS 40 ksi', 0.0268, 0.1)
    depth_study(client, demeth, 'demethanizer-ab1-1', 'Crack-Like Flaw #AB1-1', -12.825, 'Table 9.2 Curve D, SMYS 37.5 ksi interpolated', 0.0228, 0.1)

    training = check(client.post('/api/projects', json={
        'name': 'Example 9.5 benchmark',
        'description': 'API 579-2 / PTB-14 Example 9.5 reproduced with the workbench: surface flaw, leak-before-break steps and a depth study.'}))
    EX95_RESIDUAL = {'residual': {'mode': 'uniform', 'source': 'PTB-14:2023 Example 9.5 printed residual stress (benchmark reproduction).'}, 'secondary': {'mode': 'none'}}
    ex95_basis = {'equipment_tag': 'Example 9.5', 'component': 'Cylindrical shell', 'material': 'SA-516 Grade 70', 'author': 'Demo engineer',
                  'purpose': 'Benchmark reproduction with the 9.5.2 numerical steps.',
                  'load_source': 'PTB-14:2023 Example 9.5 printed pressure and stress inputs.',
                  'material_source': 'PTB-14:2023 Example 9.5 printed fracture toughness (benchmark value).',
                  'inspection_source': 'PTB-14:2023 Example 9.5 printed flaw dimensions.'}
    lbb = calculation('sample-9-5', stress_profiles=copy.deepcopy(EX95_RESIDUAL), lbb={'modulus': 29e6, 'use_plasticity': True, 'detectable_area': 0.0005,
                                         'detectable_area_source': 'Demo leak-detection basis (illustrative).'})
    draft_with_runs(client, training, 'Example 9.5 with leak-before-break', ex95_basis, lbb)
    draft_with_runs(client, training, 'Example 9.5 · published benchmark', {**ex95_basis, 'purpose': 'Published benchmark reproduction.'},
                    calculation('sample-9-5', stress_profiles=copy.deepcopy(EX95_RESIDUAL)))
    remaining = calculation('sample-9-5', coefficients={'mode': 'table_9b'}, stress_profiles=copy.deepcopy(EX95_RESIDUAL), remaining_life={
        'mechanism': 'fatigue', 'growth': {'preset': 'welded_upper', 'target_cycles': 1e7, 'required_cycles': 2000, 'life_margin': 2,
                                            'blocks': [{'cycles': 1, 'min_factor': 0, 'max_factor': 1}, {'cycles': 50, 'min_factor': 0.6, 'max_factor': 0.9}],
                                            'block_source': 'Demo operating history: one start-up/shutdown and 50 process swings per block (illustrative).'},
        'data_basis': 'Table 9F.5 welded joints, upper bound (99.5 % survival), steels in air', 'environment': 'Air-equivalent service, 50 °F (demo)',
        'future_conditions': 'Normal operation, start-up and shutdown; no upset cycles assumed (demo).',
        'monitoring': 'UT sizing at each turnaround; compare the measured depth with the predicted growth (demo).'})
    draft_with_runs(client, training, 'Example 9.5 · remaining life (fatigue, 9.5.1)',
                    {**ex95_basis, 'purpose': 'Numerical 9.5.1.2 remaining-life steps for the benchmark flaw under a repeated load block.'}, remaining)
    study = json.loads((ROOT/'docs/fixtures/study-preview-request.json').read_text())
    study['name'] = 'Example 9.5 · pressure and depth study'
    preview = check(client.post('/api/studies/preview', json=study))
    check(client.post('/api/studies', json={'study': preview['request'], 'expected_study_hash': preview['study_hash'],
                                            'project_id': training['id'], 'source_study_id': None, 'idempotency_key': str(uuid4())}))
    circ = check(client.post('/api/projects', json={
        'name': 'Circumferential cracks · PTB-14 Examples 9.6 and 9.7',
        'description': 'Circumferential surface cracks in a pipe (Ri 244.47 mm, t 9.53 mm) reproduced as saved assessments: a 360° crack '
                       'under pressure and bending (KCSCCL1) and a semi-elliptical crack with an axial stress polynomial and a net-section '
                       'moment (KCSCCE2).'}))
    circ_basis = {'equipment_tag': 'PTB-14 Ex. 9.6/9.7', 'component': 'Pipe girth weld region', 'material': 'Carbon steel (PTB-14 example)',
                  'author': 'Demo engineer', 'purpose': 'Reproduce the PTB-14:2023 circumferential crack examples with the saved-assessment workflow.',
                  'load_source': 'PTB-14:2023 Examples 9.6 and 9.7: pressure 4.4 MPa, net-section moment 36.8 kN·m, residual polynomial.',
                  'material_source': 'PTB-14:2023 Examples 9.6/9.7 printed fracture toughness (benchmark value).',
                  'inspection_source': 'PTB-14:2023 Examples 9.6/9.7 printed flaw dimensions.'}
    circ_inputs = {'unit_system': 'SI', 'inside_radius': 244.47, 'thickness': 9.53, 'depth': 4.0, 'half_length': 7.5, 'pressure': 4.4,
                   'primary_stress': [0, 0, 0, 0, 0], 'residual_stress': 0, 'yield_strength': 240, 'toughness': 68.9801, 'temperature': 20}
    circ_common = {'example_id': 'sample-9-5', 'fad': {**FAD, 'edge_constraint': 'plane_stress'},
                   'stress_profiles': {'residual': {'mode': 'polynomial', 'coefficients': [61.80, 12.36, 1520.28, -3457.71, 2172.27],
                                                    'source': 'PTB-14:2023 Examples 9.6/9.7 weld residual stress polynomial'}},
                   'applicability': {'declarations': {'orientation': 'circumferential', 'crack_surface': 'outside', 'component': 'cylinder',
                                                      'assessment_level': 'level_2'}}}
    ex97 = {**copy.deepcopy(circ_common), 'inputs': dict(circ_inputs),
            'circumferential': {'shape': 'semi_elliptical', 'surface': 'outside', 'loading': 'polynomial', 'moment_x': 36.8e6,
                                'axial_stress': [55.3569, 0, 0, 0, 0], 'stress_source': 'PTB-14:2023 Example 9.7 axial membrane stress'}}
    ex97['applicability']['declarations']['crack_shape'] = 'semi_elliptical'
    ex96 = {**copy.deepcopy(circ_common), 'inputs': dict(circ_inputs, depth=3.0),
            'circumferential': {'shape': '360', 'surface': 'outside', 'loading': 'pressure', 'moment': 36.8e6}}
    ex96['applicability']['declarations']['crack_shape'] = 'full_circumference'
    draft_with_runs(client, circ, 'CC-1 semi-elliptical (Example 9.7)', circ_basis, ex97)
    draft_with_runs(client, circ, 'CC-2 360° crack (Example 9.6)', circ_basis, ex96)
    cases = []
    for n, depth in enumerate((2.0, 3.0, 4.0, 5.0, 6.0)):
        case = copy.deepcopy(ex97)
        case['inputs']['depth'] = depth
        cases.append({'id': f'depth-{n+1}', 'label': f'a = {depth:g} mm', 'calculation': case})
    preview = check(client.post('/api/studies/preview', json={'name': 'Crack-Like Flaw #CC-1 semi-elliptical (Example 9.7)', 'cases': cases}))
    check(client.post('/api/studies', json={'study': preview['request'], 'expected_study_hash': preview['study_hash'],
                                            'project_id': circ['id'], 'source_study_id': None, 'idempotency_key': str(uuid4())}))
    sphere_project = check(client.post('/api/projects', json={
        'name': 'Spherical vessel · illustrative sphere cracks',
        'description': 'Illustrative inputs (no published worked example exists): a semi-elliptical inside-surface crack and a through-wall crack '
                       'in a spherical shell under internal pressure, assessed with Tables 9B.16–9B.20 and the 9C.6 reference stresses.'}))
    sphere_basis = {'equipment_tag': 'TK-501 (illustrative)', 'component': 'Spherical storage vessel shell', 'material': 'SA-516 Grade 70',
                    'author': 'Demo engineer', 'purpose': 'Show the sphere crack solutions in the saved-assessment workflow (illustrative inputs).',
                    'load_source': 'Internal pressure only; pressure stresses from Eqs. 9C.109/9C.110.',
                    'material_source': 'Illustrative supplied toughness (53.5 ksi√in) stated as such; no test data (demo).',
                    'inspection_source': 'Illustrative flaw dimensions stated as such; no inspection record (demo).'}
    sphere_profiles = {'residual': {'mode': 'annex_9d', 'weld': 'circumferential_girth', 'shell': 'sphere', 'direction': 'perpendicular', 'heat_input': 'low',
                                    'condition': 'as_welded', 'yield_basis': 'specified_minimum', 'yield_strength': 38000, 'reference_surface': 'inside',
                                    'source': 'Annex 9D.7.1 (→ 9D.5.1, low heat input bound) for the circumferential weld of the sphere (illustrative).',
                                    'applicability_note': 'As-welded circumferential weld, no PWHT; flaw at the weld (illustrative).'}, 'secondary': {'mode': 'none'}}
    sphere_inputs = {'unit_system': 'US', 'inside_radius': 120.0, 'thickness': 1.5, 'depth': 0.3, 'half_length': 1.2, 'pressure': 150.0,
                     'primary_stress': [0, 0, 0, 0, 0], 'residual_stress': 0, 'yield_strength': 38000, 'toughness': 53523.1, 'temperature': 50}
    for title, option, change, shape_decl in (('SP-1 semi-elliptical inside crack', {'shape': 'semi_elliptical', 'surface': 'inside'}, {}, 'semi_elliptical'),
                                              ('SP-2 through-wall crack', {'shape': 'through_wall'}, {'half_length': 2.5}, 'through_wall')):
        decl = {'component': 'sphere', 'assessment_level': 'level_2', 'crack_shape': shape_decl,
                'crack_surface': 'through_wall' if shape_decl == 'through_wall' else 'inside', **({'orientation': 'circumferential'} if shape_decl != 'through_wall' else {})}
        draft_with_runs(client, sphere_project, title, sphere_basis,
                        {'example_id': 'sample-9-5', 'inputs': {**sphere_inputs, **change}, 'fad': {**FAD, 'edge_constraint': 'plane_stress'},
                         'sphere': option, 'stress_profiles': copy.deepcopy(sphere_profiles), 'applicability': {'declarations': decl}})
    plate_project = check(client.post('/api/projects', json={
        'name': 'Flat plate · illustrative plate cracks',
        'description': 'Illustrative inputs (no published worked example exists): a semi-elliptical surface crack (Newman–Raju) and a through-wall '
                       'crack in a 1 in plate of finite width, assessed with the Annex 9B.3 / 9C.3 plate solutions.'}))
    plate_basis = {'equipment_tag': 'Support plate (illustrative)', 'component': 'Flat plate, 16 in wide', 'material': 'SA-516 Grade 70',
                   'author': 'Demo engineer', 'purpose': 'Show the plate crack solutions in the saved-assessment workflow (illustrative inputs).',
                   'load_source': 'Membrane and bending stress from a hand calculation (illustrative).',
                   'material_source': 'Illustrative supplied toughness (53.5 ksi√in) stated as such; no test data (demo).',
                   'inspection_source': 'Illustrative flaw dimensions stated as such; no inspection record (demo).'}
    plate_profiles = {'residual': {'mode': 'annex_9d', 'weld': 'tee_joint', 'tee_member': 'main_plate', 'direction': 'perpendicular', 'condition': 'as_welded',
                                   'yield_basis': 'specified_minimum', 'yield_strength': 38000, 'reference_surface': 'inside',
                                   'source': 'Annex 9D.11.1 for the support-plate attachment weld (illustrative).',
                                   'applicability_note': 'As-welded attachment weld, no PWHT; flaw within 1.5t of the stay plate (illustrative).'}, 'secondary': {'mode': 'none'}}
    plate_inputs = {'unit_system': 'US', 'inside_radius': 100.0, 'thickness': 1.0, 'depth': 0.25, 'half_length': 1.0, 'pressure': 0.0,
                    'primary_stress': [0, 0, 0, 0, 0], 'residual_stress': 0, 'yield_strength': 38000, 'toughness': 53523.1, 'temperature': 50}
    for title, option, change, shape_decl in (
            ('PL-1 semi-elliptical surface crack', {'shape': 'semi_elliptical', 'membrane_stress': 12000, 'bending_stress': 4000, 'half_width': 8.0,
                                                   'stress_source': 'Illustrative membrane and bending stress'}, {}, 'semi_elliptical'),
            ('PL-2 through-wall crack', {'shape': 'through_wall', 'membrane_stress': 12000, 'half_width': 8.0,
                                        'stress_source': 'Illustrative membrane stress'}, {'half_length': 1.5}, 'through_wall')):
        decl = {'component': 'plate', 'assessment_level': 'level_2', 'crack_shape': shape_decl, **({'crack_surface': 'through_wall'} if shape_decl == 'through_wall' else {})}
        draft_with_runs(client, plate_project, title, plate_basis,
                        {'example_id': 'sample-9-5', 'inputs': {**plate_inputs, **change}, 'fad': {**FAD, 'edge_constraint': 'plane_stress'},
                         'plate': option, 'stress_profiles': copy.deepcopy(plate_profiles), 'applicability': {'declarations': decl}})
    emb_project = check(client.post('/api/projects', json={
        'name': 'Embedded cracks · illustrative subsurface flaws',
        'description': 'Illustrative inputs (no published worked example exists): an elliptical embedded crack in a 1 in plate and an infinite-length '
                       'embedded crack in a cylinder, assessed with the Annex 9B.3.7–9B.3.9 solutions and Eq. 9C.35.'}))
    emb_basis = {'equipment_tag': 'Plate and shell (illustrative)', 'component': '1 in plate; 20 in inside-radius shell', 'material': 'SA-516 Grade 70',
                 'author': 'Demo engineer', 'purpose': 'Show the embedded crack solutions in the saved-assessment workflow (illustrative inputs).',
                 'load_source': 'Membrane and bending stress from a hand calculation (illustrative).',
                 'material_source': 'Illustrative supplied toughness (53.5 ksi√in) stated as such; no test data (demo).',
                 'inspection_source': 'Illustrative flaw dimensions stated as such; no inspection record (demo).'}
    emb_profiles = {'plate': {'residual': {'mode': 'annex_9d', 'weld': 'tee_joint', 'tee_member': 'main_plate', 'direction': 'perpendicular', 'condition': 'as_welded',
                                           'yield_basis': 'specified_minimum', 'yield_strength': 38000, 'reference_surface': 'inside',
                                           'source': 'Annex 9D.11.1 full-thickness distribution for the plate attachment weld (illustrative).',
                                           'applicability_note': 'As-welded attachment weld, no PWHT (illustrative).'}, 'secondary': {'mode': 'none'}},
                    'cylinder': {'residual': {'mode': 'annex_9d', 'weld': 'circumferential_girth', 'shell': 'cylinder', 'direction': 'perpendicular', 'heat_input': 'low',
                                              'condition': 'as_welded', 'yield_basis': 'specified_minimum', 'yield_strength': 38000, 'reference_surface': 'inside',
                                              'source': 'Annex 9D.5.1 (low heat input bound) for the girth weld containing the circumferential embedded flaw (illustrative).',
                                              'applicability_note': 'As-welded girth weld, no PWHT (illustrative).'}, 'secondary': {'mode': 'none'}}}
    emb_inputs = {'unit_system': 'US', 'inside_radius': 20.0, 'thickness': 1.0, 'depth': 0.1, 'half_length': 0.4, 'pressure': 0.0,
                  'primary_stress': [0, 0, 0, 0, 0], 'residual_stress': 0, 'yield_strength': 38000, 'toughness': 53523.1, 'temperature': 50}
    for title, option in (
            ('EM-1 elliptical embedded crack in a plate', {'component': 'plate', 'd1': 0.35, 'membrane_stress': 12000, 'bending_stress': 3000,
                                                           'stress_source': 'Illustrative membrane and bending stress'}),
            ('EM-2 infinite-length embedded crack in a cylinder', {'component': 'cylinder', 'orientation': 'circumferential', 'shape': 'infinite',
                                                                   'loading': 'polynomial', 'd1': 0.6, 'stress': [12000, 0, 0, 0, 0],
                                                                   'stress_source': 'Illustrative axial membrane stress'})):
        decl = {'component': option['component'], 'assessment_level': 'level_2', 'crack_surface': 'embedded',
                'crack_shape': 'infinite_length' if option.get('shape') == 'infinite' else 'elliptical',
                **({'orientation': option['orientation']} if option['component'] == 'cylinder' else {})}
        draft_with_runs(client, emb_project, title, emb_basis,
                        {'example_id': 'sample-9-5', 'inputs': emb_inputs, 'fad': {**FAD, 'edge_constraint': 'plane_stress'},
                         'embedded': option, 'stress_profiles': copy.deepcopy(emb_profiles[option['component']]), 'applicability': {'declarations': decl}})
    noz_project = check(client.post('/api/projects', json={
        'name': 'Nozzle corner cracks · illustrative crack G',
        'description': 'Illustrative inputs (no published worked example exists): quarter-circular corner cracks at a 12 in nozzle in a 1 in shell, '
                       'assessed with KNCC1 (membrane stress with ktn) and KNCC2 (cubic stress along the bisector), Annex 9B.8 / 9C.8.'}))
    noz_basis = {'equipment_tag': 'N1 nozzle (illustrative)', 'component': 'Shell 60 in ID with a 12 in nozzle', 'material': 'SA-516 Grade 70',
                 'author': 'Demo engineer', 'purpose': 'Show the nozzle corner-crack solutions in the saved-assessment workflow (illustrative inputs).',
                 'load_source': 'Corner stress from an illustrative stress analysis of the uncracked nozzle.',
                 'material_source': 'Illustrative supplied toughness (53.5 ksi√in) stated as such; no test data (demo).',
                 'inspection_source': 'Illustrative flaw dimensions stated as such; no inspection record (demo).'}
    noz_profiles = {'residual': {'mode': 'annex_9d', 'weld': 'corner_joint', 'corner_direction': 'perpendicular', 'corner_member': 'shell', 'corner_joint': 'set_in',
                                 'condition': 'as_welded', 'yield_basis': 'specified_minimum', 'yield_strength': 38000, 'reference_surface': 'inside',
                                 'source': 'Annex 9D.10.1 set-in nozzle corner joint, Eq. 9D.28, mapped onto the bisector (illustrative).',
                                 'applicability_note': 'As-welded set-in nozzle, no PWHT; flaw in the shell at the corner (illustrative).'}, 'secondary': {'mode': 'none'}}
    noz_inputs = {'unit_system': 'US', 'inside_radius': 30.0, 'thickness': 1.0, 'depth': 0.2, 'half_length': 0.4, 'pressure': 0.0,
                  'primary_stress': [0, 0, 0, 0, 0], 'residual_stress': 0, 'yield_strength': 38000, 'toughness': 53523.1, 'temperature': 50}
    for title, option in (
            ('NZ-1 corner crack, membrane stress with ktn', {'nozzle_thickness': 0.8, 'nozzle_diameter': 12.0, 'nominal_stress': 12000, 'scf': 2.5,
                                                            'stress_source': 'Illustrative nominal hoop stress and concentration factor'}),
            ('NZ-2 corner crack, cubic stress', {'loading': 'cubic', 'nozzle_thickness': 0.8, 'nozzle_diameter': 12.0, 'stress': [26000, -30000, 12000, 0],
                                                 'stress_source': 'Illustrative fit of the corner stress along the bisector'})):
        draft_with_runs(client, noz_project, title, noz_basis,
                        {'example_id': 'sample-9-5', 'inputs': noz_inputs, 'fad': {**FAD, 'edge_constraint': 'plane_stress'}, 'nozzle': option,
                         'stress_profiles': copy.deepcopy(noz_profiles), 'applicability': {'declarations': {'component': 'nozzle', 'assessment_level': 'level_2', 'crack_surface': 'corner', 'crack_shape': 'quarter_circular'}}})
    bar_project = check(client.post('/api/projects', json={
        'name': 'Round bars and bolts · illustrative cracks',
        'description': 'Illustrative inputs (no published worked example exists): a straight-front crack in a 2 in round bar under tension and bending, '
                       'and a crack at the thread root of a bolt from an axial force and moment, assessed with Annex 9B.11 / 9C.11.'}))
    bar_basis = {'equipment_tag': 'Tie rod and stud (illustrative)', 'component': '2 in round bar; 1.5 in stud (thread root)', 'material': 'SA-193 Grade B7',
                 'author': 'Demo engineer', 'purpose': 'Show the round bar and bolt solutions in the saved-assessment workflow (illustrative inputs).',
                 'load_source': 'Axial force and bending moment from a hand calculation (illustrative).',
                 'material_source': 'Illustrative supplied toughness (90 ksi√in) stated as such; no test data (demo).',
                 'inspection_source': 'Illustrative flaw dimensions stated as such; no inspection record (demo).'}
    bar_profiles = {'residual': {'mode': 'uniform', 'source': 'Machined bar and rolled thread without welds: no welding residual stress; zero applies (illustrative).'}, 'secondary': {'mode': 'none'}}
    bar_inputs = {'unit_system': 'US', 'inside_radius': 30.0, 'thickness': 2.0, 'depth': 0.4, 'half_length': 0.4, 'pressure': 0.0,
                  'primary_stress': [0, 0, 0, 0, 0], 'residual_stress': 0, 'yield_strength': 105000, 'toughness': 90000, 'temperature': 50}
    for title, option, change, decl in (
            ('BR-1 straight-front crack in a round bar', {'shape': 'straight', 'membrane_stress': 30000, 'bending_stress': 10000,
                                                          'stress_source': 'Illustrative tension and bending'}, {}, {'component': 'bar', 'crack_shape': 'straight_front'}),
            ('BR-2 crack at a bolt thread root', {'shape': 'bolt', 'loading': 'force_moment', 'axial_force': 60000, 'bending_moment': 4000,
                                                  'stress_source': 'Illustrative bolt preload and bending'}, {'thickness': 1.5, 'depth': 0.15, 'half_length': 0.3}, {'component': 'bolt'})):
        draft_with_runs(client, bar_project, title, bar_basis,
                        {'example_id': 'sample-9-5', 'inputs': {**bar_inputs, **change}, 'fad': {**FAD, 'edge_constraint': 'plane_stress'}, 'bar': option,
                         'stress_profiles': copy.deepcopy(bar_profiles), 'applicability': {'declarations': {'assessment_level': 'level_2', 'crack_surface': 'outside', **decl}}})
    ring_project = check(client.post('/api/projects', json={
        'name': 'Ring-stiffened cylinder · illustrative ring-toe cracks',
        'description': 'Illustrative inputs (no published worked example exists): 360° circumferential cracks at the fillet-weld toes of an internal '
                       'tray-support ring in a 100 in ID column under internal pressure, assessed with Table 9B.21 (Annex 9B.9 / 9C.9).'}))
    ring_basis = {'equipment_tag': 'C-101 column tray ring (illustrative)', 'component': 'Column 100 in ID, 1 in wall, internal tray-support ring',
                  'material': 'SA-516 Grade 70', 'author': 'Demo engineer',
                  'purpose': 'Show the ring-stiffened cylinder solutions in the saved-assessment workflow (illustrative inputs).',
                  'load_source': 'Ring surface stresses from an illustrative stress analysis of the uncracked shell.',
                  'material_source': 'Illustrative supplied toughness (53.5 ksi√in) stated as such; no test data (demo).',
                  'inspection_source': 'Illustrative flaw dimensions stated as such; no inspection record (demo).'}
    ring_profiles = {'residual': {'mode': 'annex_9d', 'weld': 'tee_joint', 'tee_member': 'main_plate', 'direction': 'perpendicular', 'condition': 'as_welded',
                                  'yield_basis': 'specified_minimum', 'yield_strength': 38000, 'reference_surface': 'inside',
                                  'source': 'Annex 9D.11.1 with the shell as the main plate of the ring fillet weld (EDR-C88; illustrative).',
                                  'applicability_note': 'As-welded ring fillet welds, no PWHT (illustrative).'}, 'secondary': {'mode': 'none'}}
    ring_inputs = {'unit_system': 'US', 'inside_radius': 50.0, 'thickness': 1.0, 'depth': 0.4, 'half_length': 0.4, 'pressure': 100.0,
                   'primary_stress': [0, 0, 0, 0, 0], 'residual_stress': 0, 'yield_strength': 38000, 'toughness': 53523.1, 'temperature': 50}
    for title, option in (
            ('RG-1 crack at one fillet-weld toe', {'cracks': 'one', 'ring_area': 4.0, 'stress_id': 3000, 'stress_od': 1500,
                                                   'stress_source': 'Illustrative axial surface stresses at the ring'}),
            ('RG-2 cracks at both fillet-weld toes', {'cracks': 'both', 'ring_area': 8.0, 'stress_id': 2000, 'stress_od': 3500,
                                                      'stress_source': 'Illustrative axial surface stresses at the ring'})):
        draft_with_runs(client, ring_project, title, ring_basis,
                        {'example_id': 'sample-9-5', 'inputs': ring_inputs, 'fad': {**FAD, 'edge_constraint': 'plane_stress'}, 'ring': option,
                         'stress_profiles': copy.deepcopy(ring_profiles), 'applicability': {'declarations': {'assessment_level': 'level_2', 'component': 'ring_stiffened', 'crack_surface': 'inside',
                                                            'orientation': 'circumferential', 'crack_shape': 'full_circumference'}}})
    fwj_project = check(client.post('/api/projects', json={
        'name': 'Fillet-weld tee joint · illustrative toe cracks',
        'description': 'Illustrative inputs (no published worked example exists): shallow and deep semi-elliptical cracks at the weld toe of a '
                       'fillet-welded tee attachment on a 1 in plate, assessed with KFWSCE1 (Table 9B.22 weld-toe factors, Annex 9B.12 / 9C.12).'}))
    fwj_basis = {'equipment_tag': 'Support clip weld (illustrative)', 'component': '1 in plate with a fillet-welded tee attachment', 'material': 'SA-516 Grade 70',
                 'author': 'Demo engineer', 'purpose': 'Show the fillet-weld toe crack solution in the saved-assessment workflow (illustrative inputs).',
                 'load_source': 'Membrane and bending stress at the joint from a hand calculation (illustrative).',
                 'material_source': 'No test data: Kmat from the Annex 9F.4.2 lower-bound KIC curve (Eq. 9F.45) with Tref = 20 °F taken as an '
                                    'illustrative Table 9.2 value for SA-516-70 (to be confirmed for the actual heat); upper shelf capped at 100 ksi√in.',
                 'inspection_source': 'Illustrative flaw dimensions stated as such; no inspection record (demo).',
                 'applicability_notes': 'As-welded fillet-welded tee attachment, no PWHT: residual stress per Annex 9D.11.1 (main plate, stress '
                                        'perpendicular to the weld) with σys,r = SMYS + 10 ksi (9D.2).'}
    fwj_inputs = {'unit_system': 'US', 'inside_radius': 60.0, 'thickness': 1.0, 'depth': 0.05, 'half_length': 0.3, 'pressure': 0.0,
                  'primary_stress': [0, 0, 0, 0, 0], 'residual_stress': 0, 'yield_strength': 38000, 'toughness': 53523.1, 'temperature': 50}
    fwj_material = {'mode': 'indexed_curve', 'curve': 'KIC', 'reference_temperature': 20.0,
                    'reference_source': 'Illustrative Tref for SA-516-70 (Table 9.2 curve B class); confirm for the actual heat.',
                    'applicability_note': 'Ferritic carbon steel plate, as-welded; lower-bound static initiation curve 9F.4.2.'}
    fwj_profiles = {'residual': {'mode': 'annex_9d', 'weld': 'tee_joint', 'tee_member': 'main_plate', 'direction': 'perpendicular',
                                 'condition': 'as_welded', 'yield_basis': 'specified_minimum', 'yield_strength': 38000, 'reference_surface': 'inside',
                                 'source': 'Annex 9D.11.1, Eqs. 9D.49–9D.57 for t = 1 in (t* = 25.4 mm > 25 mm: σm,r = 0, σo,r = 0.5σys,r).',
                                 'applicability_note': 'As-welded attachment weld, no PWHT, flaw at the toe within 1.5t of the stay plate; no attenuation claimed.'},
                    'secondary': {'mode': 'none'}}
    for title, option, change in (
            ('FW-1 shallow toe crack (notch-amplified, 9D.11.1 residual)', {'weld_toe_radius': 0.03, 'weld_angle_degrees': 45, 'attachment_length': 1.0,
                                                          'membrane_stress': 12000, 'bending_stress': 4000,
                                                          'stress_source': 'Illustrative joint membrane and bending stress'}, {}),
            ('FW-2 deep toe crack (plate-solution floor, 9D.11.1 residual)', {'weld_toe_radius': 0.03, 'weld_angle_degrees': 45, 'attachment_length': 1.0,
                                                           'membrane_stress': 12000, 'bending_stress': 4000,
                                                           'stress_source': 'Illustrative joint membrane and bending stress'}, {'depth': 0.3, 'half_length': 0.6})):
        draft_with_runs(client, fwj_project, title, fwj_basis,
                        {'example_id': 'sample-9-5', 'inputs': {**fwj_inputs, **change}, 'fad': {**FAD, 'edge_constraint': 'plane_stress'}, 'fillet': option,
                         'material': fwj_material, 'stress_profiles': fwj_profiles,
                         'applicability': {'declarations': {'assessment_level': 'level_2', 'component': 'fillet_tee', 'crack_shape': 'semi_elliptical'}},
                         'solution_selection': {'declaration': {'component': 'fillet_tee_joint', 'crack': 'surface', 'loading': 'membrane_bending',
                                                                'joint': 'tee_fillet', 'attachment': 'flat_plate'},
                                                'chosen': 'fillet_kfwsce1',
                                                'reason': 'Membrane and bending stress at the joint are known from a hand calculation and the toe geometry is within '
                                                          'Table 9B.22; the 9B.12.2 route would need σ(x) of the uncracked junction from an analysis (demo).'}})
    starter_project = check(client.post('/api/projects', json={
        'name': 'Starter cases · coverage integration (illustrative, for PE review)',
        'description': 'One illustrative case per assessment route that had no guided sample at 0.99.9: infinite-length and circumferential cylinder cracks, '
                       'circumferential through-wall cracks, cracks at holes, plate and sphere polynomial forms, embedded flaws, bars and the eight '
                       '9B.14 arbitrary-stress solutions. Inputs are illustrative and stated as such; the expected results are for PE review.'}))
    starter_basis = {'equipment_tag': 'Starter case (illustrative)', 'component': 'Illustrative component for the route', 'material': 'SA-516 Grade 70 (illustrative)',
                     'author': 'Demo engineer', 'purpose': 'Starter case showing one assessment route end to end (illustrative inputs; for PE review).',
                     'load_source': 'Illustrative pressure or stresses stated as such; no stress analysis (demo).',
                     'material_source': 'Illustrative supplied toughness stated as such; no test data (demo).',
                     'inspection_source': 'Illustrative flaw dimensions stated as such; no inspection record (demo).'}
    starter_profiles = {'residual': {'mode': 'uniform', 'source': 'Illustrative uniform residual stress (5 ksi) stated as such (demo).'}, 'secondary': {'mode': 'none'}}
    for code, title, name, summary, example, inputs, extra in STARTER_CASES:
        calc = {'example_id': example, 'inputs': copy.deepcopy(inputs or EXAMPLES[example]['inputs']), 'fad': {**FAD, 'edge_constraint': 'plane_stress'},
                'stress_profiles': copy.deepcopy(starter_profiles), **copy.deepcopy(extra)}
        draft_with_runs(client, starter_project, title, starter_basis, calc)
    check(client.post('/api/projects', json={'name': 'Scratch project', 'description': 'Empty project you can rename, archive or delete.'}))
    client.close()
    return check(TestClient(create_app(database)).get('/api/projects'))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--database', default=str(ROOT/'data'/'demo-workspace.sqlite'))
    parser.add_argument('--force', action='store_true', help='replace an existing demo database file')
    args = parser.parse_args()
    path = Path(args.database).resolve()
    if path == PROTECTED:
        raise SystemExit('Refusing to seed the normal workspace (data/workbench.sqlite). Choose a separate demo database.')
    if path.exists():
        if not args.force:
            raise SystemExit(f'{path} exists. Use --force to replace the demo database.')
        path.unlink()
    projects = seed(path)
    print(f'Demo workspace created at {path}: ' + ', '.join(f"{p['name']} ({p['draft_count']} drafts, {p['run_count']} runs, {p['study_count']} studies)" for p in projects))


if __name__ == '__main__':
    main()
