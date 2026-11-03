"""Guided solution selection (0.88.0, EDR-C99): from a declaration of the component, joint, crack, orientation, extent, surface
and loading to the Annex 9B stress intensity solutions (with their Annex 9C reference stress pairs) and the Annex 9D residual
stress clause. The guide lists every candidate with its status; the user chooses and the record states the alternatives.
Solution titles and clauses come from the coverage inventory, not from this module."""
from .coverage import _inventory
from .examples import ROUTES

GUIDE_VERSION = '1.5.0'   # 1.5.0: a full-extent tee, hole surface/corner or nozzle corner declaration has no finite-crack route (0.99.42, R-61); 1.4.0: UI review U3 (0.99.38, EDR-H78): ring, hole, nozzle/tee and circumferential force/moment corrected; 1.3.0: the 9B.7–9B.13 / 9C.7–9C.13 general-solution clauses (0.98.11); 1.2.0: 9B.1/9C.1 general guidance (0.98.4)
LOADINGS = ('pressure', 'membrane_bending', 'polynomial', 'force_moment')


def _solutions():
    return {e['source_id']: e for e in _inventory()['entries'] if e['kind'] == 'solution'}


def solution_info(code):
    e = _solutions().get(code)
    if not e:
        return {'code': code, 'title': code, 'clause': None, 'reference_stress': None, 'pdf_pages': []}
    pair = _solutions().get(e.get('paired_solution') or '')
    return {'code': code, 'title': e['title'], 'clause': e['parent_clause'], 'pdf_pages': e['pdf_pages'],
            'reference_stress': {'code': pair['source_id'], 'clause': pair['parent_clause']} if pair else None}


# 0.92.0: where each listed solution lives in this product, for the 9B.8.3 nozzle positions and the 9B.12.2 tee junctions. 0.99.38 (UI-011,
# EDR-H78): every listed method is an assessment route now (the 9B.14 families through the arbitrary-stress route, KCTCC1/2 through the
# circumferential through-wall route); TOOL_ONLY is kept only for the record of what 0.92.0 listed.
TOOL_ONLY = {
    'KPSCE3': 'weight-function tool (9B.14, plate semi-elliptical)', 'KPSCL2': 'weight-function tool (9B.14, plate infinite)',
    'KCSCLL3': 'weight-function tool (9B.14)', 'KCSCLE3': 'weight-function tool (9B.14)', 'KCSCCL3': 'weight-function tool (9B.14)',
    'KCSCCE3': 'weight-function tool (9B.14)', 'KSSCCL3': 'weight-function tool (9B.14)', 'KSSCCE3': 'weight-function tool (9B.14)',
    'KCTCC1': 'through-wall crack tool (circumferential)', 'KCTCC2': 'through-wall crack tool (circumferential, net-section force and moment)',
    'KPHTC1': 'plate-with-hole tool', 'KPHTC2': 'plate-with-hole tool', 'KPHSC1': 'plate-with-hole tool', 'KPHSC2': 'plate-with-hole tool'}
ASSESSMENT_ROUTES = {
    'KPTC': ('plate', {'shape': 'through_wall'}, {'membrane_bending': {'loading': 'membrane_bending'}}),
    'KPECL': ('embedded', {'component': 'plate', 'shape': 'infinite'}, {'polynomial': {'loading': 'polynomial'}}),
    'KPECE2': ('embedded', {'component': 'plate', 'shape': 'elliptical'}, {'polynomial': {'loading': 'polynomial'}}),
    'KCTCL': ('cylinder', {'orientation': 'longitudinal', 'crack_type': 'through_wall'}, {'pressure': {}, 'membrane_bending': {}}),
    'KCECLL': ('embedded', {'component': 'cylinder', 'orientation': 'longitudinal', 'shape': 'infinite'}, {'polynomial': {'loading': 'polynomial'}}),
    'KCECLE': ('embedded', {'component': 'cylinder', 'orientation': 'longitudinal', 'shape': 'elliptical'}, {'polynomial': {'loading': 'polynomial'}}),
    'KCECCL': ('embedded', {'component': 'cylinder', 'orientation': 'circumferential', 'shape': 'infinite'}, {'polynomial': {'loading': 'polynomial'}}),
    'KCECCE': ('embedded', {'component': 'cylinder', 'orientation': 'circumferential', 'shape': 'elliptical'}, {'polynomial': {'loading': 'polynomial'}}),
    'KSTC': ('sphere', {'shape': 'through_wall'}, {'pressure': {'loading': 'pressure'}, 'membrane_bending': {'loading': 'membrane_bending'}}),
    'KSECCL': ('embedded', {'component': 'sphere', 'shape': 'infinite'}, {'polynomial': {'loading': 'polynomial'}}),
    'KSECCE': ('embedded', {'component': 'sphere', 'shape': 'elliptical'}, {'polynomial': {'loading': 'polynomial'}}),
    'KNCC1': ('nozzle', {}, {'pressure': {'loading': 'membrane'}, 'membrane_bending': {'loading': 'membrane'}}),
    'KNCC2': ('nozzle', {}, {'polynomial': {'loading': 'cubic'}})}
LISTED_ARBITRARY = {'KPSCE3': 'plate_semi', 'KPSCL2': 'plate_infinite', 'KCSCLL3': 'cyl_long_infinite', 'KCSCLE3': 'cyl_long_semi',
                    'KCSCCL3': 'cyl_circ_360', 'KCSCCE3': 'cyl_circ_semi', 'KSSCCL3': 'sphere_360', 'KSSCCE3': 'sphere_semi'}
# The fixed facts of each listed code: the extent its shape implies and, for cylinder codes, the orientation (UI-013).
EXTENT_OF = {'KPECL': 'full', 'KCECLL': 'full', 'KCECCL': 'full', 'KSECCL': 'full', 'KPSCL2': 'full', 'KCSCLL3': 'full', 'KCSCCL3': 'full', 'KSSCCL3': 'full',
             'KPECE2': 'finite', 'KCECLE': 'finite', 'KCECCE': 'finite', 'KSECCE': 'finite', 'KPSCE3': 'finite', 'KCSCLE3': 'finite', 'KCSCCE3': 'finite',
             'KSSCCE3': 'finite'}
ORIENTATION_OF = {'KCTCL': 'longitudinal', 'KCECLL': 'longitudinal', 'KCECLE': 'longitudinal', 'KCSCLL3': 'longitudinal', 'KCSCLE3': 'longitudinal',
                  'KCTCC1': 'circumferential', 'KCTCC2': 'circumferential', 'KCECCL': 'circumferential', 'KCECCE': 'circumferential',
                  'KCSCCL3': 'circumferential', 'KCSCCE3': 'circumferential'}
CIRC_THROUGH_ROUTE = {'orientation': 'circumferential', 'crack_type': 'through_wall', 'shape': 'through_wall'}
CIRC_THROUGH_LOADS = {'pressure': (['KCTCC1', 'KCTCC2'], {'loading': 'pressure'}), 'force_moment': (['KCTCC1', 'KCTCC2'], {'loading': 'pressure'}),
                      'membrane_bending': (['KCTCC1'], {'loading': 'polynomial'}), 'polynomial': (['KCTCC1'], {'loading': 'polynomial'})}
CRACK_OF = {'KPTC': 'through_wall', 'KCTCL': 'through_wall', 'KCTCC1': 'through_wall', 'KCTCC2': 'through_wall', 'KSTC': 'through_wall',
            'KPECL': 'embedded', 'KPECE2': 'embedded', 'KCECLL': 'embedded', 'KCECLE': 'embedded', 'KCECCL': 'embedded', 'KCECCE': 'embedded',
            'KSECCL': 'embedded', 'KSECCE': 'embedded', 'KNCC1': 'corner', 'KNCC2': 'corner'}
NOZZLE_POSITIONS = {   # 9B.8.3 (PDF 559), Figure 9B.26
    'A': ('Crack A in the nozzle neck or branch, circumferential', ['KCTCC1', 'KCTCC2', 'KCSCCL3', 'KCSCCE3', 'KCECCL', 'KCECCE']),
    'B': ('Crack B in the nozzle neck or branch, longitudinal', ['KCTCL', 'KCSCLL3', 'KCSCLE3', 'KCECLL', 'KCECLE']),
    'D_F': ('Cracks D and F in the shell or run pipe', ['KPTC', 'KPSCE3', 'KPECL', 'KPECE2']),
    'C_E': ('Cracks E and C in the shell or run pipe', ['KPTC', 'KPSCE3', 'KPECL', 'KPECE2']),
    'G': ('Crack G at the nozzle corner', ['KNCC1', 'KNCC2'])}


def listed_candidates(prefix, title, codes, d, *, tee=None):
    """Candidates for a source list of solutions (9B.8.3 nozzle positions, 9B.12.2 tee junctions), each an assessment route. A code whose
    fixed extent or orientation contradicts the declaration is not offered (0.99.38, UI-013): the flaw's own geometry decides the method."""
    out = []
    want = d['crack']
    note = 'Listed for this location by the source; σ(x) normal to the crack plane for the uncracked component (9B.8.3/9B.12.2).'
    for code in codes:
        crack = CRACK_OF.get(code, 'surface')
        if want != crack and not (want == 'corner' and crack == 'corner'):
            continue
        if EXTENT_OF.get(code, d.get('extent') or 'finite') != (d.get('extent') or 'finite'):
            continue
        if ORIENTATION_OF.get(code, d.get('orientation') or 'longitudinal') != (d.get('orientation') or 'longitudinal'):
            continue
        if code in LISTED_ARBITRARY:
            c = _arbitrary(f'{prefix}_{code.lower()}', f'{title} · {code}', LISTED_ARBITRARY[code], d.get('surface') or 'inside'
                           if not LISTED_ARBITRARY[code].startswith('plate') else None)
            c['route']['tee_junction'] = tee
            c['note'] = note + ' ' + c['note']
            out.append(c)
            continue
        if code in ('KCTCC1', 'KCTCC2'):
            if not any(o['id'] == f'{prefix}_kctcc' for o in out):
                out.append(_c(f'{prefix}_kctcc', f'{title} · KCTCC1/KCTCC2', 'cylinder', {**CIRC_THROUGH_ROUTE, 'tee_junction': tee}, CIRC_THROUGH_LOADS, note=note))
            continue
        if code in ASSESSMENT_ROUTES:
            geom, route, loads = ASSESSMENT_ROUTES[code]
            route = {**route, 'tee_junction': tee}
            if geom == 'nozzle' and d.get('shell'):
                route['shell'] = d['shell']
            out.append(_c(f'{prefix}_{code.lower()}', f'{title} · {code}', geom, route, {k: ([code], v) for k, v in loads.items()},
                          note='Listed for this location by the source; σ(x) normal to the crack plane for the uncracked component (9B.8.3/9B.12.2).'))
        else:
            out.append(_c(f'{prefix}_{code.lower()}', f'{title} · {code}', 'tool', {}, {}, status='tool_only', listed=[code],
                          note=f'Listed for this location by the source; available in the {TOOL_ONLY.get(code, "calculator tools")}, not as an assessment route.'))
    if not out:
        same_crack = [c for c in codes if CRACK_OF.get(c, 'surface') == want]
        if same_crack:
            orients = sorted({ORIENTATION_OF[c] for c in same_crack if c in ORIENTATION_OF})
            extents = sorted({'360° / infinite' if EXTENT_OF[c] == 'full' else 'finite' for c in same_crack if c in EXTENT_OF})
            need = ((' or '.join(orients) + ' orientation') if orients else '') + ((' with ' if orients else '') + ' or '.join(extents) + ' extent' if extents else '')
            out.append(_c(f'{prefix}_none', title, 'tool', {}, {}, status='not_implemented', listed=same_crack,
                          note=f'The methods listed here for this crack form need {need}; declare the flaw\'s actual orientation and extent.'))
    return out

def _c(cid, title, geometry, route, by_loading, *, note='', status='available', listed=None):
    """A candidate: `route` is what the request must carry; `by_loading` maps each supported declared loading to the solution
    code(s) and the route additions for that loading."""
    return {'id': cid, 'title': title, 'geometry': geometry, 'route': route, 'by_loading': by_loading, 'note': note, 'status': status,
            'listed': listed or []}


ARBITRARY_CODES = {'plate_infinite': 'KPSCL2', 'plate_semi': 'KPSCE3', 'cyl_long_infinite': 'KCSCLL3', 'cyl_long_semi': 'KCSCLE3',
                   'cyl_circ_360': 'KCSCCL3', 'cyl_circ_semi': 'KCSCCE3', 'sphere_360': 'KSSCCL3', 'sphere_semi': 'KSSCCE3'}


def _arbitrary(cid, title, family, surface):
    """0.99.9 (EDR-H48): the 9B.14 arbitrary-stress solution as an assessment route through the arbitrary block (stress points σ(x))."""
    code = ARBITRARY_CODES[family]
    route = {'family': family, 'tee_junction': None, **({'surface': surface} if surface else {})}
    return _c(cid, title, 'arbitrary', route, {'polynomial': ([code], {}), 'membrane_bending': ([code], {})},
              note='The stress normal to the crack plane, σ(x), from a stress analysis of the uncracked component, entered as points (x/t, σ) and integrated '
                   'through the 9B.14 weight function; Pm and Pb for the reference stress are its Eqs. 9C.1/9C.2 integrals.')


def candidates_for(d):
    """Candidate routes for a declaration dict (see SolutionDeclaration)."""
    comp, crack, orient, extent, surface = d['component'], d['crack'], d.get('orientation') or 'longitudinal', d.get('extent') or 'finite', d.get('surface') or 'inside'
    out = []
    if comp == 'cylinder':
        if crack == 'surface' and orient == 'longitudinal':
            length = 'infinite' if extent == 'full' else 'finite'
            p, q = ('KCSCLL1', 'KCSCLL2') if length == 'infinite' else ('KCSCLE1', 'KCSCLE2')
            out.append(_c('cyl_long_surface', f'Cylinder, longitudinal surface crack, {"infinite length" if length == "infinite" else "semi-elliptical"}', 'cylinder',
                          {'orientation': 'longitudinal', 'crack_type': 'surface', 'crack_length': length, 'surface': surface, 'tee_junction': None},
                          {'pressure': ([p], {'template_method': 'KCSCLE1'}), 'membrane_bending': ([q], {'template_method': 'KCSCLE2'}), 'polynomial': ([q], {'template_method': 'KCSCLE2'})},
                          note='The stress input decides the solution: internal pressure (KCSCLE1/KCSCLL1) or a through-wall hoop-stress polynomial (KCSCLE2/KCSCLL2) '
                               f'for the {surface} surface; membrane and bending stresses enter the polynomial solution as the first-order profile '
                               'σ0 = σm + σb, σ1 = −2σb, x from the cracked surface (Build primary profile; owner decision, EDR-H99).'))
            out.append(_arbitrary('cyl_long_surface_arbitrary', 'Cylinder, longitudinal surface crack, arbitrary stress (weight function)',
                                  'cyl_long_infinite' if extent == 'full' else 'cyl_long_semi', surface))
        elif crack == 'surface' and orient == 'circumferential':
            shape = '360' if extent == 'full' else 'semi_elliptical'
            p, q = ('KCSCCL1', 'KCSCCL2') if shape == '360' else ('KCSCCE1', 'KCSCCE2')
            out.append(_c('cyl_circ_surface', f'Cylinder, circumferential surface crack, {"360°" if shape == "360" else "semi-elliptical"}', 'cylinder',
                          {'orientation': 'circumferential', 'crack_type': 'surface', 'shape': shape, 'surface': surface, 'tee_junction': None},
                          {'pressure': ([p], {'loading': 'pressure'}), 'polynomial': ([q], {'loading': 'polynomial'})}))
            out.append(_arbitrary('cyl_circ_surface_arbitrary', 'Cylinder, circumferential surface crack, arbitrary stress (weight function)',
                                  'cyl_circ_360' if shape == '360' else 'cyl_circ_semi', surface))
        elif crack == 'through_wall' and orient == 'longitudinal':
            out.append(_c('cyl_long_through', 'Cylinder, longitudinal through-wall crack', 'cylinder',
                          {'orientation': 'longitudinal', 'crack_type': 'through_wall', 'tee_junction': None},
                          {'pressure': (['KCTCL'], {}), 'membrane_bending': (['KCTCL'], {})}))
        elif crack == 'through_wall':
            # 0.99.7 (EDR-H46): an assessment route; the circumferential options carry the through-wall shape (crack_type stays 'surface' at the request level).
            out.append(_c('cyl_circ_through', 'Cylinder, circumferential through-wall crack', 'cylinder',
                          {'orientation': 'circumferential', 'crack_type': 'through_wall', 'shape': 'through_wall', 'tee_junction': None},
                          CIRC_THROUGH_LOADS,
                          note='Pressure with the end-cap axial stress, a net-section axial force and, with a net-section moment, KCTCC2 (Eqs. 9B.164/9B.170); '
                               'force and moment alone are entered the same way with zero pressure (9B.5.3, Eqs. 9B.169–9B.175); '
                               'a membrane/bending or polynomial axial stress enters as σm, σb with crack-face pressure (Eq. 9B.162, KCTCC1).'))
        elif crack == 'embedded':
            shape = 'infinite' if extent == 'full' else 'elliptical'
            code = {('longitudinal', 'elliptical'): 'KCECLE', ('longitudinal', 'infinite'): 'KCECLL', ('circumferential', 'elliptical'): 'KCECCE',
                    ('circumferential', 'infinite'): 'KCECCL'}[(orient, shape)]
            out.append(_c('cyl_embedded', f'Cylinder, embedded {orient} crack, {"infinite length / 360°" if shape == "infinite" else "elliptical"}', 'embedded',
                          {'component': 'cylinder', 'orientation': orient, 'shape': shape, 'tee_junction': None}, {'polynomial': ([code], {'loading': 'polynomial'})}))
    elif comp == 'sphere':
        if crack == 'surface':
            shape = '360' if extent == 'full' else 'semi_elliptical'
            p, q = ('KSSCCL1', 'KSSCCL2') if shape == '360' else ('KSSCCE1', 'KSSCCE2')
            out.append(_c('sph_surface', f'Sphere, surface crack, {"360°" if shape == "360" else "semi-elliptical"}', 'sphere',
                          {'shape': shape, 'surface': surface, 'tee_junction': None}, {'pressure': ([p], {'loading': 'pressure'}), 'polynomial': ([q], {'loading': 'polynomial'})}))
            out.append(_arbitrary('sph_surface_arbitrary', 'Sphere, surface crack, arbitrary stress (weight function)', 'sphere_360' if shape == '360' else 'sphere_semi', surface))
        elif crack == 'through_wall':
            out.append(_c('sph_through', 'Sphere, through-wall crack', 'sphere', {'shape': 'through_wall', 'tee_junction': None},
                          {'pressure': (['KSTC'], {'loading': 'pressure'}), 'membrane_bending': (['KSTC'], {'loading': 'membrane_bending'})}))
        elif crack == 'embedded':
            shape = 'infinite' if extent == 'full' else 'elliptical'
            out.append(_c('sph_embedded', f'Sphere, embedded crack, {"360°" if shape == "infinite" else "elliptical"}', 'embedded',
                          {'component': 'sphere', 'shape': shape, 'tee_junction': None}, {'polynomial': (['KSECCL' if shape == 'infinite' else 'KSECCE'], {'loading': 'polynomial'})}))
    elif comp == 'plate':
        if crack == 'surface' and extent == 'full':
            out.append(_c('plt_surface_infinite', 'Flat plate, surface crack, infinite length', 'plate', {'shape': 'infinite', 'tee_junction': None},
                          {'polynomial': (['KPSCL1'], {'loading': 'polynomial'})}))
            out.append(_arbitrary('plt_surface_infinite_arbitrary', 'Flat plate, infinite-length surface crack, arbitrary stress (weight function)', 'plate_infinite', None))
        elif crack == 'surface':
            out.append(_c('plt_surface', 'Flat plate, semi-elliptical surface crack', 'plate', {'shape': 'semi_elliptical', 'tee_junction': None},
                          {'membrane_bending': (['KPSCE1'], {'loading': 'membrane_bending'}), 'polynomial': (['KPSCE2'], {'loading': 'polynomial'})}))
            out.append(_arbitrary('plt_surface_arbitrary', 'Flat plate, surface crack, arbitrary stress (weight function)', 'plate_semi', None))
        elif crack == 'through_wall':
            out.append(_c('plt_through', 'Flat plate, through-wall crack', 'plate', {'shape': 'through_wall', 'tee_junction': None},
                          {'membrane_bending': (['KPTC'], {'loading': 'membrane_bending'})}))
        elif crack == 'embedded':
            if extent == 'full':
                out.append(_c('plt_embedded', 'Flat plate, embedded crack, infinite length', 'embedded', {'component': 'plate', 'shape': 'infinite', 'tee_junction': None},
                              {'polynomial': (['KPECL'], {'loading': 'polynomial'})}))
            else:
                out.append(_c('plt_embedded', 'Flat plate, embedded elliptical crack', 'embedded', {'component': 'plate', 'shape': 'elliptical', 'tee_junction': None},
                              {'membrane_bending': (['KPECE1'], {'loading': 'membrane_bending'}), 'polynomial': (['KPECE2'], {'loading': 'polynomial'})}))
    elif comp == 'elbow':
        out.append(_c('elbow_general', 'Elbow or pipe bend · 9B.7 general solution', 'cylinder', {}, {}, status='not_implemented', listed=[],
                      note='9B.7: use the cylinder solutions with the stress at the crack location from the bend geometry and loads (net-section '
                           'forces, moments and pressure); declare the component as a cylinder with that stress. No elbow-specific solution is built in.'))
    elif comp == 'plate_with_hole':
        # 0.99.8 (EDR-H47): assessment routes through the hole block; the declared crack picks the through-wall or surface/corner solutions.
        # 0.99.38 (UI-010, EDR-H78): 9B.4.3 surface crack in the bore (KPHSC1) and 9B.4.4 corner crack at the hole (KPHSC2) are distinct
        # crack forms (PDF 542): a corner declaration opens KPHSC2, a surface declaration KPHSC1 only.
        # 0.99.42 (R-61): the bore surface and corner cracks are finite; a full-extent declaration has no 9B.4 route
        kinds = ((('KPHTC1', 'tc1', 'one', 'single edge through-wall crack'), ('KPHTC2', 'tc2', 'two', 'double edge through-wall cracks')) if crack == 'through_wall' else
                 (('KPHSC1', 'sc1', None, 'surface crack in the bore (membrane stress)'),) if crack == 'surface' and extent != 'full' else
                 (('KPHSC2', 'sc2', None, 'corner crack at the hole (membrane and bending)'),) if crack == 'corner' and extent != 'full' else ())
        for code, shape, cracks, t in kinds:
            route = {'shape': shape, 'tee_junction': None, **({'cracks': cracks} if cracks else {})}
            out.append(_c(f'hole_{code.lower()}', f'Plate with a hole · {t}', 'hole', route, {'membrane_bending': ([code], {})},
                          note='9B.4: the stresses σm and σb are strength-of-materials values for the uncracked plate at the hole; the hole radius, half-width and '
                               '(through-wall) biaxiality ratio are entered with the hole options.'))
        if not kinds:
            out.append(_c('hole_other', 'Plate with a hole', 'hole', {}, {}, status='not_implemented', listed=['KPHTC1', 'KPHTC2', 'KPHSC1', 'KPHSC2'],
                          note='9B.4 covers through-wall edge cracks, a finite surface crack in the bore and a finite corner crack at the hole; declare the crack as '
                               'through-wall, surface (in the bore) or corner (at the hole), with a finite extent for a surface or corner crack.'))
    elif comp == 'nozzle' and d.get('nozzle_position', 'G') != 'G':
        title, codes = NOZZLE_POSITIONS[d['nozzle_position']]
        out += listed_candidates('nozzle_' + d['nozzle_position'].lower(), title, codes, d)
    elif comp == 'nozzle' and crack == 'corner' and extent == 'full':
        out.append(_c('nozzle_corner', f"Nozzle corner crack in a {d.get('shell') or 'cylinder'}", 'nozzle', {}, {}, status='not_implemented', listed=['KNCC1', 'KNCC2'],
                      note='9B.8.1/9B.8.2 are for a finite corner crack at the nozzle; declare the extent as finite (0.99.42, R-61).'))
    elif comp == 'nozzle' and crack == 'corner':
        shell = d.get('shell') or 'cylinder'
        out.append(_c('nozzle_corner', f'Nozzle corner crack in a {shell}', 'nozzle', {'shell': shell, 'tee_junction': None},
                      {'pressure': (['KNCC1'], {'loading': 'membrane'}), 'membrane_bending': (['KNCC1'], {'loading': 'membrane'}),
                       'polynomial': (['KNCC2'], {'loading': 'cubic'})}))
    elif comp in ('bar', 'bolt') and crack == 'surface':
        if comp == 'bolt':
            out.append(_c('bolt', 'Bolt, thread-root surface crack', 'bar', {'shape': 'bolt', 'tee_junction': None},
                          {'membrane_bending': (['KBSC'], {'loading': 'stress'}), 'force_moment': (['KBSC'], {'loading': 'force_moment'})}))
        elif extent == 'full':
            out.append(_c('bar_360', 'Round bar, 360° surface crack', 'bar', {'shape': '360', 'tee_junction': None},
                          {'membrane_bending': (['KBSCL'], {'loading': 'stress'}), 'force_moment': (['KBSCL'], {'loading': 'force_moment'})}))
        else:
            for shape, code, t in (('straight', 'KBSCS', 'straight-front'), ('semi_circular', 'KBSCC', 'semi-circular')):
                out.append(_c(f'bar_{shape}', f'Round bar, {t} surface crack', 'bar', {'shape': shape, 'tee_junction': None},
                              {'membrane_bending': ([code], {'loading': 'stress'}), 'force_moment': ([code], {'loading': 'force_moment'})}))
    elif comp == 'ring_stiffened_cylinder' and crack == 'surface':
        # 0.99.38 (UI-005/006, EDR-H78): 9B.9.1/9B.9.2 (PDF 559–560) are 360° circumferential toe cracks under pressure; the saved route takes the
        # internal ring and internal pressure (9B.9.1.2(e)). Any other orientation, extent or surface, and any other loading, has no ring method here.
        fits = orient == 'circumferential' and extent == 'full' and surface == 'inside'
        for cracks, code, t in (('one', 'KRCSCCL1', 'at the toe of one fillet weld'), ('both', 'KRCSCCL2', 'at the toes of both fillet welds')):
            if fits:
                out.append(_c(f'ring_{cracks}', f'Ring-stiffened cylinder, 360° surface crack {t}', 'ring', {'cracks': cracks, 'tee_junction': None},
                              {'pressure': ([code], {})},
                              note='Internal ring, internal pressure (9B.9.1.2(e)): K = p·Mp·√(πa). The entered ring surface stresses enter the reference '
                                   'stress only; they cannot replace the pressure as the crack driving load.'))
            else:
                out.append(_c(f'ring_{cracks}', f'Ring-stiffened cylinder, surface crack {t} (needs the 360° circumferential inside toe crack)', 'ring', {}, {}, status='not_implemented', listed=[code],
                              note='9B.9.1/9B.9.2 are 360° circumferential toe cracks under pressure, here with an internal ring and the crack on the inside '
                                   'surface: declare orientation circumferential, extent 360° and surface inside. The external-ring vacuum case is in the '
                                   'ring calculator only.'))
    elif comp == 'fillet_tee_joint' and crack in ('through_wall', 'embedded'):
        from .engine import TEE_JUNCTION_SOLUTIONS
        att = d.get('attachment') or 'flat_plate'
        clause, codes = TEE_JUNCTION_SOLUTIONS[att]
        out += listed_candidates('tee', f'Tee junction ({att.replace("_", " ")}), {clause} general solution', codes, d, tee=att)
    elif comp == 'fillet_tee_joint' and crack == 'surface' and extent == 'full':
        # 0.99.42 (R-61, EDR-H83): KFWSCE1 and the 9B.12.2 surface solutions (KPSCE2, KCSCLE2, KCSCCE2, KSSCCE2) are semi-elliptical,
        # finite cracks (e.g. 9B.3.5, PDF 532); none is a 360° or infinite-length crack, so a full-extent declaration has no route here.
        att = d.get('attachment') or 'flat_plate'
        for cid, title, listed in (('fillet_kfwsce1', 'Fillet-weld tee joint, toe crack, Table 9B.22 Mk factors (9B.12.1)', ['KFWSCE1']),
                                   ('fillet_general', f'Fillet-weld tee joint, 9B.12.2 general solution ({att.replace("_", " ")})',
                                    [{'flat_plate': 'KPSCE2', 'longitudinal_cylinder': 'KCSCLE2', 'circumferential_cylinder': 'KCSCCE2', 'sphere': 'KSSCCE2'}[att]])):
            out.append(_c(cid, title, 'tool', {}, {}, status='not_implemented', listed=listed,
                          note='These solutions are for a finite semi-elliptical surface crack; a 360° or infinite-length crack at a tee joint has no '
                               'listed route. Declare the extent as finite if the crack is finite; no approximation of a full-extent crack is made.'))
    elif comp == 'fillet_tee_joint' and crack == 'surface':
        out.append(_c('fillet_kfwsce1', 'Fillet-weld tee joint, toe crack, Table 9B.22 Mk factors (9B.12.1)', 'fillet', {'tee_junction': None},
                      {'membrane_bending': (['KFWSCE1'], {}), 'pressure': (['KFWSCE1'], {})},
                      note='Membrane and bending stress in the main plate with the weld-toe magnification Mk; restraint per Table 9B.22.'))
        att = d.get('attachment') or 'flat_plate'
        component_route = {'flat_plate': ('plate', {'shape': 'semi_elliptical'}, 'KPSCE2'),
                           'longitudinal_cylinder': ('cylinder', {'orientation': 'longitudinal', 'crack_type': 'surface', 'crack_length': 'finite', 'template_method': 'KCSCLE2'}, 'KCSCLE2'),
                           'circumferential_cylinder': ('cylinder', {'orientation': 'circumferential', 'crack_type': 'surface', 'shape': 'semi_elliptical'}, 'KCSCCE2'),
                           'sphere': ('sphere', {'shape': 'semi_elliptical'}, 'KSSCCE2')}[att]
        geom, route, code = component_route
        fixed = {'longitudinal_cylinder': 'longitudinal', 'circumferential_cylinder': 'circumferential'}.get(att)
        if fixed and fixed != orient:      # 0.99.38 (UI-013, EDR-H78): the attachment fixes the flaw orientation
            out.append(_c('fillet_general', f'Fillet-weld tee joint, 9B.12.2 general solution ({att.replace("_", " ")}, {fixed} crack only)', 'tool', {}, {},
                          status='not_implemented', listed=[code],
                          note=f'A crack at a {att.replace("_", " ")} junction is {fixed}; declare the orientation {fixed}.'))
            return out
        out.append(_c('fillet_general', f'Fillet-weld tee joint, 9B.12.2 general solution ({att.replace("_", " ")})', geom, {**route, 'tee_junction': att},
                      {ld: ([code], {'loading': 'polynomial'} if geom != 'cylinder' or route.get('orientation') == 'circumferential' else {})
                       for ld in ('pressure', 'membrane_bending', 'polynomial')},   # σ(x) of the junction is always entered as a polynomial
                      note='σ(x) normal to the crack plane for the uncracked junction including the fillet geometry (Figure 9B.33(b)), fitted as a '
                           'fourth-order polynomial; conservative while the crack does not reduce the junction stiffness significantly.'))
    return out


def residual_clause(d):
    """The Annex 9D clause for the declared joint, or the no-weld statement (9.3.4.3)."""
    joint, comp, orient, crack = d.get('joint') or 'none', d['component'], d.get('orientation') or 'longitudinal', d['crack']
    if joint == 'none':
        return {'clause': None, 'settings': None, 'text': 'No weld at the flaw: residual stress is zero or a sourced uniform value with its basis (9.3.4.3); '
                                                          'a zero value at a weld carries a review flag.'}
    if comp in ('bar', 'bolt'):
        return {'clause': None, 'settings': None, 'refused': True, 'text': 'Annex 9D gives no residual stress distribution for bars and bolts; enter a sourced uniform value.'}
    if joint == 'tee_fillet':
        return {'clause': '9D.11', 'settings': {'weld': 'tee_joint'}, 'text': '9D.11 tee joint: main plate 9D.11.1 (Eqs. 9D.49–9D.59) or stay plate 9D.11.2 (Eqs. 9D.60–9D.63).'}
    if joint in ('nozzle_corner', 'branch_connection'):
        weld = 'corner_joint' if joint == 'nozzle_corner' else 'branch_connection'
        return {'clause': '9D.10', 'settings': {'weld': weld}, 'text': f'9D.10 {"corner joint" if weld == "corner_joint" else "piping branch connection"}; '
                                                                       'mapped onto the corner-crack bisector (EDR-C89).'}
    if joint == 'repair':
        if crack == 'embedded':
            return {'clause': None, 'settings': None, 'refused': True, 'text': 'The 9D.12 repair profile is a surface-crack representation; an embedded crack needs a full-thickness butt-weld profile.'}
        return {'clause': '9D.12', 'settings': {'weld': 'repair'}, 'text': '9D.12 repair weld.'}
    shell = 'sphere' if comp == 'sphere' else 'cylinder'
    if comp == 'sphere':
        clause = '9D.7' if joint == 'circumferential_girth' else '9D.8'
        return {'clause': clause, 'settings': {'weld': joint, 'shell': 'sphere'}, 'text': f'{clause} sphere {"circumferential" if clause == "9D.7" else "meridional"} weld.'}
    if comp == 'plate':
        return {'clause': '9D.9 → 9D.6', 'settings': {'weld': joint, 'shell': 'storage_tank'},
                'text': 'Butt weld in a plate or tank course: 9D.9 refers to the seam distributions of 9D.6 (select shell = storage tank).'}
    seam = joint == 'longitudinal_seam'
    perpendicular = (seam and orient == 'longitudinal') or (not seam and orient == 'circumferential')
    clause = {(True, True): '9D.6.1', (True, False): '9D.6.2', (False, True): '9D.5.1', (False, False): '9D.5.2'}[(seam, perpendicular)]
    extra = ' (heat input class or I·V·u needed, Eqs. 9D.5–9D.9)' if clause == '9D.5.1' else ''
    return {'clause': clause, 'settings': {'weld': joint, 'shell': shell, 'direction': 'perpendicular' if perpendicular else 'parallel'},
            'text': f'{clause}: {"seam" if seam else "girth"} weld, stress {"perpendicular" if perpendicular else "parallel"} to the weld{extra}.'}


LONGITUDINAL_SHELLS = ('cylinder', 'ring_stiffened_cylinder', 'elbow')


# 0.99.38 (UI-025, EDR-H78): the objectives each route supports. The remaining-life / fatigue-growth workflow grows surface cracks in
# cylinders, plates, spheres, at holes (bore and corner) and in the arbitrary-stress families; the bar, bolt, ring, nozzle-corner, fillet-toe and
# embedded engines refuse it, as does every through-wall crack (tests/test_capability_09938.py runs every worked sample to confirm).
NO_GROWTH_GEOMETRY = ('bar', 'ring', 'nozzle', 'fillet', 'embedded', 'tool')


def objectives(row):
    route = row.get('route') or {}
    through = route.get('crack_type') == 'through_wall' or route.get('shape') == 'through_wall' or str(route.get('shape', '')).startswith('tc')
    growth = row['status'] == 'available' and row['geometry'] not in NO_GROWTH_GEOMETRY and not through
    return ['assessment'] + (['remaining_life', 'fatigue_growth'] if growth else [])


def guide(d):
    """Candidates with status, solutions (inventory titles and clauses) and the full route for the declared loading."""
    loading = d.get('loading') or 'pressure'
    rows = []
    cands = candidates_for(d)
    # 0.99.49 (owner feedback, EDR-H90): the loadings some offered route takes for this flaw, in the declaration's order, so the form can
    # mark the ones no route takes and say which route takes the declared one
    offered = [x for x in LOADINGS if any(c['status'] == 'available' and x in c['by_loading'] for c in cands)]
    for c in cands:
        row = {'id': c['id'], 'title': c['title'], 'geometry': c['geometry'], 'note': c['note'], 'status': c['status'], 'route': c['route']}
        if c['status'] == 'available':
            if loading in c['by_loading']:
                codes, extra = c['by_loading'][loading]
                row['route'] = {**c['route'], **extra}
                row['solutions'] = [solution_info(x) for x in codes]
            else:
                row['status'] = 'loading_not_supported'
                row['supported_loadings'] = sorted(c['by_loading'])
                row['solutions'] = [solution_info(x) for x in sorted({x for codes, _ in c['by_loading'].values() for x in codes})]
                row['note'] = (row['note'] + ' ' if row['note'] else '') + f'Declared loading {loading.replace("_", " ")} is not offered; supported: ' + \
                    ', '.join(x.replace('_', ' ') for x in sorted(c['by_loading'])) + '.'
        else:
            row['solutions'] = [solution_info(x) for x in c['listed']]
        row['objectives'] = objectives(row)
        rows.append(row)
    available = [r for r in rows if r['status'] == 'available']
    # 0.99.31 (PE comment C-5): why a longitudinal crack has no solution under net-section force and moment, instead of a bare refusal.
    loading_reason = None
    if rows and not available and loading == 'force_moment' and d.get('orientation') == 'longitudinal' and d['component'] in LONGITUDINAL_SHELLS:
        loading_reason = ('A net-section axial force and bending moment stress the shell axially, parallel to a longitudinal crack, so Annex 9B '
                          'gives no longitudinal-crack solution for them; the hoop stress opens the crack. Declare pressure, or the hoop stress '
                          'through the wall as membrane and bending or as a stress polynomial.')
    side_by_side = d['component'] == 'fillet_tee_joint'
    from .stress_analysis import GUIDANCE   # 0.98.4: the 9B.1 / 9C.1 general clauses, stated with the candidates
    general = [{'clause': k, 'statement': GUIDANCE[k]} for k in ('9B.1.2', '9B.1.3', '9B.1.4', '9B.1.5', '9C.1.3', '9C.1.4', '9C.1.5', '9C.1.6')]
    from .general_solutions import general_clauses   # 0.98.11: elbows, nozzle/sleeve/tee-junction general solutions and clad components
    return {'declaration': d, 'candidates': rows, 'available': [r['id'] for r in available], 'offered_loadings': offered, 'residual': residual_clause(d), 'general': general, 'general_solutions': general_clauses(),
            'side_by_side': side_by_side, 'guide_version': GUIDE_VERSION,
            'comparison': ('Two routes apply to a fillet-weld toe crack: KFWSCE1 with the Table 9B.22 weld-toe magnification (membrane and bending stress '
                           'in the main plate) and the 9B.12.2 general solution with σ(x) of the uncracked junction. The user chooses; the record lists both.')
            if side_by_side else None,
            'loading_reason': loading_reason,
            'empty_reason': None if rows else 'No Annex 9B solution in this product matches the declaration; check the component and crack type.'}


def route_of(request):
    """The route a request actually takes, in the guide's terms."""
    r = {'tee_junction': request.tee_junction.junction if request.tee_junction else None}
    for geom in ('fillet', 'ring', 'bar', 'nozzle', 'embedded', 'plate', 'sphere', 'hole', 'arbitrary'):
        block = getattr(request, geom)
        if block is not None:
            r['geometry'] = geom
            r.update({k: getattr(block, k) for k in ('shape', 'loading', 'component', 'orientation', 'shell', 'surface', 'cracks', 'family') if hasattr(block, k)})
            return r
    r['geometry'] = 'cylinder'
    if request.circumferential is not None:
        c = request.circumferential
        r.update(orientation='circumferential', crack_type='through_wall' if c.shape == 'through_wall' else 'surface', shape=c.shape, surface=c.surface, loading=c.loading)
    else:
        ex = ROUTES[request.example_id]
        r.update(orientation='longitudinal', crack_type=request.crack_type, crack_length=request.crack_length, surface=ex['surface'], template_method=ex['method'])
    return r


ROUTE_FIELDS = ('shape', 'loading', 'component', 'orientation', 'shell', 'surface', 'cracks', 'family')
ROUTE_BLOCKS = ('fillet', 'ring', 'bar', 'nozzle', 'embedded', 'plate', 'sphere', 'hole', 'arbitrary', 'circumferential')


def entered_route_of(calc):
    """0.99.42 (R-60, EDR-H83): route_of for a calculation as entered — a dict that may lack numbers (a template keeps only some inputs). Only
    the structural route facts are read: which block is present and its discriminating fields, with the model defaults where omitted. A
    declaration/route contradiction is therefore found whether or not the numbers are complete."""
    import typing
    from .models import CalculationRequest

    def block_model(geom):
        return next(a for a in typing.get_args(CalculationRequest.model_fields[geom].annotation) if isinstance(a, type) and a is not type(None))

    def field(model, block, k):
        if k in block:
            return block[k]
        info = model.model_fields[k]
        return None if info.is_required() else info.get_default(call_default_factory=True)

    # 0.99.44 (EDR-H85): a malformed calculation is refused as such (ValueError → 422), never left to fail on a missing key or a wrong type,
    # and a calculation carrying more than one route block describes no single route (an empty placeholder block would otherwise decide it).
    # 0.99.45 (Codex R-67/R-68, EDR-H86): the whole structure is checked (partial.structure_error), and the route is read from the calculation
    # with its non-numeric defaults filled (partial.with_defaults), the same calculation the template stores and the editor applies.
    from .partial import structure_error, with_defaults
    error = structure_error(calc)
    if error:
        raise ValueError(error)
    if calc['example_id'] not in ROUTES:
        raise ValueError('The calculation names no method family or template.')
    present = [g for g in ROUTE_BLOCKS if calc.get(g) is not None]
    if len(present) > 1:
        raise ValueError(f'The calculation carries more than one route block ({", ".join(present)}); a calculation follows one route.')
    calc = with_defaults(calc)
    r = {'tee_junction': (calc.get('tee_junction') or {}).get('junction')}
    for geom in ('fillet', 'ring', 'bar', 'nozzle', 'embedded', 'plate', 'sphere', 'hole', 'arbitrary'):
        block = calc.get(geom)
        if block is not None:                  # 0.99.43 (Codex T42-1): an empty dict is a supplied block with its model defaults
            model = block_model(geom)
            r['geometry'] = geom
            r.update({k: field(model, block, k) for k in ROUTE_FIELDS if k in model.model_fields})
            return r
    r['geometry'] = 'cylinder'
    circ = calc.get('circumferential')
    if circ is not None:
        model = block_model('circumferential')
        shape = field(model, circ, 'shape')
        r.update(orientation='circumferential', crack_type='through_wall' if shape == 'through_wall' else 'surface', shape=shape,
                 surface=field(model, circ, 'surface'), loading=field(model, circ, 'loading'))
    else:
        ex = ROUTES[calc['example_id']]
        r.update(orientation='longitudinal', crack_type=calc.get('crack_type') or 'surface', crack_length=calc.get('crack_length') or 'finite',
                 surface=ex['surface'], template_method=ex['method'])
    return r


def selection_record(request, result):
    """Check the chosen candidate against the request and record it with every alternative (refuses a mismatch)."""
    sel = request.solution_selection
    g = guide(sel.declaration.model_dump())
    chosen = next((c for c in g['candidates'] if c['id'] == sel.chosen), None)
    if chosen is None:
        raise ValueError(f'The chosen solution route "{sel.chosen}" is not a candidate for the recorded declaration; candidates: '
                         + ', '.join(c['id'] for c in g['candidates']) + '.')
    if chosen['status'] != 'available':
        raise ValueError(f'The chosen route "{sel.chosen}" is {chosen["status"].replace("_", " ")}: {chosen["note"]}')
    actual = route_of(request)
    mismatch = {k: (v, actual.get(k)) for k, v in chosen['route'].items() if actual.get(k) != v}
    if chosen['geometry'] != actual['geometry']:
        mismatch['geometry'] = (chosen['geometry'], actual['geometry'])
    if mismatch:
        raise ValueError(f'The calculation does not follow the chosen route "{chosen["title"]}": '
                         + '; '.join(f'{k} {want!r} expected, {got!r} entered' for k, (want, got) in mismatch.items()) + '. Apply the route again.')
    used = result.get('method')
    expected = [s['code'] for s in chosen['solutions']]
    residual = g['residual']
    profile = request.stress_profiles.residual if request.stress_profiles else None
    residual_match = None
    if residual.get('settings') and profile is not None and getattr(profile, 'mode', None) == 'annex_9d':
        residual_match = all(getattr(profile, k, None) == v for k, v in residual['settings'].items())
    return {'declaration': sel.declaration.model_dump(), 'chosen': {'id': chosen['id'], 'title': chosen['title'], 'solutions': chosen['solutions']},
            'solution_used': used, 'solution_consistent': used in expected, 'reason': sel.reason,
            'alternatives': [{'id': c['id'], 'title': c['title'], 'status': c['status'], 'solutions': [s['code'] for s in c['solutions']], 'note': c['note']}
                             for c in g['candidates'] if c['id'] != chosen['id']],
            'residual': residual, 'residual_matches': residual_match, 'comparison': g['comparison'], 'guide_version': GUIDE_VERSION}
