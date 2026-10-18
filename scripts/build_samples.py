"""Build backend/ffs/data/samples.json: every saved run of the demo workspace as a sample a first-time user recreates from a blank
start (0.94.0, EDR-H31). For each: the flaw description and solution route to choose in the start dialog, the values to enter at each
journey step (labelled, in the form's units), and the result the run must give.

    FFS_DB_PATH=$(mktemp -d)/x.sqlite python3 scripts/build_samples.py
"""
import copy
import itertools
import json
import runpy
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from backend.app import create_app  # noqa: E402
from backend.ffs.engine import calculate  # noqa: E402
from backend.ffs.examples import ROUTES  # noqa: E402
from backend.ffs.journey import STEP_IDS, step_of  # noqa: E402
from backend.ffs.models import CalculationRequest  # noqa: E402
from backend.ffs.relevance import input_relevance  # noqa: E402
from backend.ffs.request_check import GROUPS, NAMES, TABS  # noqa: E402
from backend.ffs.solution_guide import guide, route_of  # noqa: E402

OUT = ROOT/'backend'/'ffs'/'data'/'samples.json'
ROUTE_BLOCKS = ('circumferential', 'sphere', 'plate', 'embedded', 'nozzle', 'bar', 'ring', 'fillet')
DECLARATION = {'component': ['cylinder', 'sphere', 'plate', 'nozzle', 'bar', 'bolt', 'ring_stiffened_cylinder', 'fillet_tee_joint'],
               'crack': ['surface', 'through_wall', 'embedded', 'corner'], 'orientation': ['longitudinal', 'circumferential'],
               'extent': ['finite', 'full'], 'surface': ['inside', 'outside'],
               'loading': ['pressure', 'membrane_bending', 'polynomial', 'force_moment'],
               'joint': ['none', 'longitudinal_seam', 'circumferential_girth', 'tee_fillet', 'nozzle_corner']}
LENGTH = {'inside_radius', 'thickness', 'depth', 'half_length', 'weld_toe_radius', 'attachment_length', 'nozzle_thickness', 'nozzle_diameter',
          'd1', 'half_width', 'detectable_area', 'distance', 'weld_width', 'thickness_nominal', 'loss', 'fca', 'governing_thickness'}
STRESS = {'pressure', 'residual_stress', 'yield_strength', 'membrane_stress', 'bending_stress', 'crack_face_pressure', 'nominal_stress',
          'stress_id', 'stress_od', 'reference_membrane_stress', 'allowable_stress', 'specified_yield', 'tensile_strength', 'modulus'}
TEMPERATURE = {'temperature', 'reference_temperature', 'cet', 'impact_test_temperature'}
TAB_OF = {'inputs': 'assessment', 'material': 'properties', 'stress_profiles': 'properties', 'component': 'properties', 'fad': 'method',
          'lbb': 'method', 'remaining_life': 'remaining', 'load_cases': 'assessment', 'pressure_reference': 'method', 'pressure_sif': 'method'}


def startable(c):
    return c['status'] == 'available' and not (c['geometry'] == 'cylinder' and c['route'].get('orientation') == 'longitudinal'
                                                and c['route'].get('surface') == 'outside')


def family(c, d):
    m = c['route'].get('template_method')
    if m:
        return 'new-stress' if m == 'KCSCLE2' else 'new-pressure'
    return ('new-stress' if c['geometry'] == 'cylinder' and c['route'].get('orientation') != 'circumferential'
            and d['loading'] in ('polynomial', 'membrane_bending') else 'new-pressure')


def declaration_for(request, fam):
    """The simplest flaw description whose offered routes include the one the record follows (recommended first when possible)."""
    actual = route_of(CalculationRequest.model_validate(request))
    best = None
    for combo in itertools.product(*DECLARATION.values()):
        d = dict(zip(DECLARATION, combo))
        d.update(attachment='flat_plate' if d['component'] == 'fillet_tee_joint' else None, shell=None)
        if d['component'] == 'nozzle':
            if d['crack'] != 'corner':
                continue
            d.update(shell=(request.get('nozzle') or {}).get('shell', 'cylinder'), nozzle_position='G')
        offered = [c for c in guide(d)['candidates'] if startable(c)]
        for rank, c in enumerate(offered):
            if (c['geometry'] == actual['geometry'] and all(actual.get(k) == v for k, v in c['route'].items()) and family(c, d) == fam):
                score = (rank, d['joint'] != 'none', sum(v in ('none', None) for v in d.values()))
                if best is None or score < best[0]:
                    best = (score, d, c)
    return best


def from_scratch(request):
    """The request a user builds from a blank start: a method family instead of a template, Table 9B coefficients, Table 9.3 ξ, the
    Example 9.5 pressure-bending simplification chosen explicitly, and blank inputs where the route does not use them."""
    new = copy.deepcopy(request)
    ex = ROUTES[request['example_id']]
    new['example_id'] = 'new-stress' if ex['method'] == 'KCSCLE2' else 'new-pressure'
    if request['coefficients']['mode'] == 'example':
        new['coefficients'] = {'mode': 'table_9b'}
    if (new.get('fad') or {}).get('interaction_mode') == 'published_example':
        new['fad']['interaction_mode'] = 'table_9_3'
    new.pop('solution_selection', None)
    cylinder = not any(request.get(g) for g in ROUTE_BLOCKS)
    if (ex['method'] == 'KCSCLE1' and not ex.get('generic') and cylinder and request.get('pressure_reference', 'automatic') == 'automatic'
            and request.get('pressure_sif', 'example_g0') == 'example_g0'
            and all(abs(request['inputs'][k] - ex['inputs'][k]) < 1e-9 for k in ('inside_radius', 'thickness', 'depth', 'half_length'))):
        new['pressure_reference'] = 'neglect_small_bending'
    for f in input_relevance(new)['unused']:
        new['inputs'][f] = None
    if new['example_id'] == 'new-pressure' and cylinder:
        new['inputs']['primary_stress'] = [0, 0, 0, 0, 0]    # derived from pressure; the form does not show it
    return new


LABELS = {'base_constraint': 'Deepest-point crack-tip condition', 'edge_constraint': 'Surface-point crack-tip condition', 'lr_max': 'Entered Lr cut-off',
          'lr_max_basis': 'Lr cut-off basis', 'interaction_mode': 'Table 9.3 interaction factor ξ', 'curve': 'Curve', 'weld': 'Weld',
          'weld_angle_degrees': 'Weld angle, α (°)', 'restraint': 'Bending restraint', 'crack_face_pressure': 'Crack-face pressure',
          'yield_basis': 'Yield basis', 'reference_surface': 'Surface carrying the weld toe', 'tee_member': 'Member containing the flaw',
          'applicability_note': 'Applicability evidence', 'pressure_reference': 'Pressure reference stress', 'pressure_sif': 'Pressure stress intensity'}
VALUES = {'plane_strain': 'Plane strain', 'plane_stress': 'Plane stress', 'table_9_3': 'Automatic Table 9.3', 'unknown': 'Strain hardening unknown · 1.00',
          'entered': 'Entered value', 'indexed_curve': 'Indexed ferritic-material curve', 'master_curve': 'Master Curve', 'supplied': 'Supplied value',
          'annex_9d': 'Annex 9D weld residual distribution', 'polynomial': 'Imported fourth-order polynomial', 'uniform': 'Supplied uniform stress',
          'none': 'None', 'tee_joint': 'Tee joint', 'as_welded': 'As-welded', 'specified_minimum': 'Specified minimum + 10 ksi (69 MPa)',
          'perpendicular': 'Perpendicular to the weld', 'parallel': 'Parallel to the weld', 'main_plate': 'Main plate', 'stay_plate': 'Stay plate',
          'pin_jointed': 'Negligible, pin-jointed', 'inside': 'Inside', 'outside': 'Outside', 'neglect_small_bending': 'Neglect pressure bending (Pb/Pm < 1 %)',
          'include_bending': 'Include pressure bending', 'equation_9b_187': 'Full Eq. 9B.187'}
MODE_LABELS = {'material': 'Toughness method', 'residual': 'Residual stress method', 'secondary': 'Secondary stress method'}


def unit_of(key, si):
    if key in LENGTH:
        return 'mm' if si else 'in'
    if key in STRESS or (key.startswith('stress') and key != 'stress_source') or key == 'primary_stress':
        return 'MPa' if si else 'psi'
    if key in TEMPERATURE:
        return '°C' if si else '°F'
    if key == 'toughness':
        return 'MPa√m' if si else 'ksi√in'
    return ''


def entries(request, si):
    """Every value the user enters, as {step, tab, path, label, value, unit}, in form order."""
    out = []

    def walk(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, path + [k])
            return
        if node is None or node == '' or (isinstance(node, list) and not any(isinstance(x, (int, float)) and x for x in node)):
            return
        head, leaf = path[0], path[-1]
        if path == ['inputs', 'unit_system']:
            return
        group = {'residual': 'Residual stress', 'secondary': 'Secondary stress'}.get(path[1]) if head == 'stress_profiles' else (
            GROUPS.get(head) if head not in ('inputs', 'material', 'fad') else None)
        if leaf == 'mode' and len(path) > 1:
            label, group = MODE_LABELS.get(path[-2], 'Method'), None
        else:
            label = LABELS.get(leaf) or NAMES.get(leaf) or leaf.replace('_', ' ').capitalize()
        value = VALUES.get(node, node) if isinstance(node, str) and leaf not in ('source', 'stress_source', 'applicability_note', 'reference_source', 'curve') else node
        if leaf == 'toughness' and not si:
            value = node/1000
        out.append({'step': step_of(path), 'tab': TAB_OF.get(head, 'method'), 'path': path,
                    'label': f'{group}: {label}' if group and len(path) > 1 else label, 'value': value, 'unit': unit_of(leaf, si)})
    for key in ('inputs', *ROUTE_BLOCKS, 'pressure_reference', 'pressure_sif', 'fad', 'lbb', 'material', 'stress_profiles', 'component',
                'load_cases', 'remaining_life'):
        if request.get(key) is not None:
            if key in ('pressure_reference', 'pressure_sif'):
                if request[key] not in ('automatic', 'example_g0'):
                    out.append({'step': 'solution', 'tab': 'method', 'path': [key], 'label': LABELS[key],
                                'value': VALUES.get(request[key], request[key]), 'unit': ''})
                continue
            walk(request[key], [key])
    order = {s: i for i, s in enumerate(STEP_IDS)}
    return sorted(out, key=lambda e: order[e['step']])


def main():
    tmp = Path(tempfile.mkdtemp())/'demo.sqlite'
    runpy.run_path(str(ROOT/'scripts/seed_demo_workspace.py'))['seed'](tmp)
    client = TestClient(create_app(tmp))
    projects = {p['id']: p for p in client.get('/api/projects?include_archived=true').json()}
    samples, seen = [], set()
    for row in reversed(client.get('/api/assessments').json()):           # oldest first: the order the demo was built
        record = client.get(f"/api/assessments/{row['id']}").json()
        key = json.dumps(record['request'], sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        new = from_scratch(record['request'])
        found = declaration_for(record['request'], new['example_id'])
        if found is None:
            raise SystemExit(f"No start-dialog route reaches {record['name']}")
        (rank, _, _), decl, candidate = found
        result = calculate(CalculationRequest.model_validate(new))
        project = projects.get((record.get('context') or {}).get('project_id')) or {'name': 'Samples', 'description': ''}
        si = new['inputs']['unit_system'] == 'SI'
        samples.append({'id': f"sample-{len(samples) + 1:02d}", 'name': record['name'], 'project': project['name'],
                        'project_description': project.get('description', ''), 'units': new['inputs']['unit_system'],
                        'declaration': decl, 'route': candidate['id'], 'route_title': candidate['title'], 'route_rank': rank,
                        'basis': (record.get('context') or {}).get('basis') or {}, 'request': new, 'values': entries(new, si),
                        'expected': {'lr': result['lr'], 'kr': [p['kr'] for p in result['fad']['points']], 'status': result['fad']['status']},
                        'source_record': {'lr': record['result']['lr'], 'kr': [p['kr'] for p in record['result']['fad']['points']]}})
    names = [s['name'] for s in samples]
    for s in samples:                       # the same record name at several crack sizes: name the size
        if names.count(s['name']) > 1:
            i = s['request']['inputs']
            s['name'] += f" · a = {i['depth']:g} {'mm' if s['units'] == 'SI' else 'in'}"
    OUT.write_text(json.dumps({'version': '1.0.0', 'note': 'Generated by scripts/build_samples.py from the demo workspace seed.',
                               'samples': samples}, indent=1, ensure_ascii=False) + '\n')
    print(f'{OUT.relative_to(ROOT)}: {len(samples)} samples')


if __name__ == '__main__':
    main()
