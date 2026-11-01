"""Selected cylinder solution branch with replaceable coefficient providers."""
import hashlib
import json
import math

from . import EDITION, ENGINE_VERSION, STANDARD
from .examples import ROUTES
from .circumferential import q_factor
from .coefficients import UnsupportedGeometry, resolve_coefficients
from .fad import evaluate_fad, fad_ordinate, fad_ordinate_923
from .models import CalculationRequest
from .properties import resolve_properties
from .applicability import default_option_keys, enforce_declared_scope, evaluate_applicability
from .units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN, to_us
from .characterization import evaluate_request as characterization_record
from .heavy_wall import lookup_f_ref
from .pressure import FULL_PRESSURE, equation_9b_187, geometry, heavy_wall, source_evidence
from .longitudinal import equation_9b_188
from . import infinite_crack as infinite_solution
from .infinite_crack import infinite_spec, validate_infinite_selection
from . import through_wall as through_wall_solution
from .through_wall_engine import combined_profile, membrane_bending, through_wall_spec, validate_through_wall_selection
from . import lbb as lbb_solution
from . import circumferential as circumferential_solution
from .circumferential_engine import secondary_k, spec as circumferential_spec, validate_circumferential_selection
from .component_engine import component_block
from . import primary_profile as primary_profile_builder
from .remaining_life import remaining_life_block
from . import sphere as sphere_solution
from .sphere_engine import secondary_k as sphere_secondary_k, spec as sphere_spec, validate_sphere_selection
from . import plate as plate_solution
from .plate_engine import secondary_k as plate_secondary_k, spec as plate_spec, validate_plate_selection
from . import hole as hole_solution
from .hole_engine import spec as hole_spec, validate_hole_selection
from . import weight_function as wf_solution
from .arbitrary_engine import profile_points, spec as arbitrary_spec, validate_arbitrary_selection
from . import embedded as embedded_solution
from .embedded_engine import spec as embedded_spec, validate_embedded_selection
from . import nozzle as nozzle_solution
from .nozzle_engine import spec as nozzle_spec, validate_nozzle_selection
from . import bar as bar_solution
from .bar_engine import spec as bar_spec, validate_bar_selection
from . import ring as ring_solution
from .ring_engine import spec as ring_spec, validate_ring_selection
from . import fillet as fillet_solution
from .fillet_engine import spec as fillet_spec, validate_fillet_selection
from types import SimpleNamespace


def longitudinal_surface_route(request):
    """The longitudinal semi-elliptical surface crack in a cylinder (KCSCLE1/KCSCLE2 with RCSCLE1/RCSCLE2, inside or outside): the route
    calculate() falls through to after every dedicated family."""
    return (request.fillet is None and request.ring is None and request.bar is None and request.nozzle is None and request.embedded is None
            and request.arbitrary is None and request.hole is None and request.plate is None and request.sphere is None
            and request.circumferential is None and request.crack_type != 'through_wall' and request.crack_length != 'infinite')


ASPECT_LIMIT = {'longitudinal': 2.0, 'other': 1.0}


def aspect_limit(request):
    """0.99.60 (EDR-H97): the largest a/c a saved assessment takes on this route. The longitudinal semi-elliptical cylinder route takes the printed
    9B.5.10.2(d)(2) domain to 2.0 (Tables 9B.12/9B.13 and 9C.2 are tabulated to 2.0, Q by Eq. 9B.16 above 1); every other route keeps the
    a/c ≤ 1 it was validated with, the refusal the input schema applied to all routes before 0.99.60."""
    return ASPECT_LIMIT['longitudinal' if longitudinal_surface_route(request) else 'other']


def aspect_guard(request):
    i = request.inputs
    if i.depth is None or i.half_length is None:
        return
    limit = aspect_limit(request)
    if i.depth > limit*i.half_length*(1 + 1e-12):
        raise ValueError('This prototype supports a/c <= 1 only.' if limit == 1.0 else
                         f'Tables 9B.12/9B.13 and Table 9C.2 are tabulated to a/c = 2.0 (9B.5.10.2(d)(2)); a/c = {i.depth/i.half_length:.4g} is outside them.')


def influence_coefficients(a0, a1, q, base):
    g0 = sum(a0) if base else a0[0]
    if a1 is None:
        return [g0, 0, 0, 0, 0]
    g1 = sum(a1) if base else a1[0]
    if base:
        m1 = 2 * math.pi / math.sqrt(2*q) * (3*g1-g0) - 24/5
        m2 = 3
        m3 = 6 * math.pi / math.sqrt(2*q) * (g0-2*g1) + 8/5
        scale = math.sqrt(2*q) / math.pi
        rest = [scale*(16/15+m1/3+16*m2/105+m3/12),
                scale*(32/35+m1/4+32*m2/315+m3/20),
                scale*(256/315+m1/5+256*m2/3465+m3/30)]
    else:
        n1 = 3 * math.pi / math.sqrt(q) * (2*g0-5*g1) - 8
        n2 = 15 * math.pi / math.sqrt(q) * (3*g1-g0) + 15
        n3 = 3 * math.pi / math.sqrt(q) * (3*g0-10*g1) - 8
        scale = math.sqrt(q) / math.pi
        rest = [scale*(4/5+2*n1/3+4*n2/7+n3/2),
                scale*(4/7+n1/2+4*n2/9+2*n3/5),
                scale*(4/9+2*n1/5+4*n2/11+n3/3)]
    return [g0, g1, *rest]


TEE_JUNCTION_SOLUTIONS = {
    'flat_plate': ('9B.12.2(a)', ['KPTC', 'KPSCE3', 'KPECL', 'KPECE2']),
    'longitudinal_cylinder': ('9B.12.2(b)', ['KCTCL', 'KCSCLL3', 'KCSCLE3', 'KCECLL', 'KCECLE']),
    'circumferential_cylinder': ('9B.12.2(c)', ['KCTCC1', 'KCTCC2', 'KCSCCL3', 'KCSCCE3', 'KCECCL', 'KCECCE']),
    'sphere': ('9B.12.2(d)', ['KSTC', 'KSSCCL3', 'KSECCL', 'KSECCE'])}


def validate_tee_junction(request, example):
    """9B.12.2: the general-solution route pairs a tee-junction declaration with the listed component solution (EDR-C94)."""
    tee = request.tee_junction
    if tee is None:
        return
    if request.fillet is not None:
        raise ValueError('The 9B.12.2 general solution replaces KFWSCE1: clear the fillet-weld block (Table 9B.22 route) or the tee-junction declaration.')
    if request.nozzle is not None or request.bar is not None or request.ring is not None:
        raise ValueError('9B.12.2 lists plate, cylinder and sphere solutions for tee junctions; nozzle, bar and ring-stiffener solutions are not among them.')
    if tee.junction == 'flat_plate':
        if request.plate is None and not (request.embedded is not None and request.embedded.component == 'plate'):
            raise ValueError('A flat-plate tee junction (9B.12.2(a)) is assessed with the plate solutions (KPTC, KPSCE3, KPECL, KPECE2): select the flat plate or an embedded crack in a plate.')
    elif tee.junction == 'sphere':
        if request.sphere is None and not (request.embedded is not None and request.embedded.component == 'sphere'):
            raise ValueError('A sphere tee junction (9B.12.2(d)) is assessed with the sphere solutions (KSTC, KSSCCL3, KSECCL, KSECCE): select the sphere or an embedded crack in a sphere.')
    elif tee.junction == 'circumferential_cylinder':
        if request.circumferential is None and not (request.embedded is not None and request.embedded.component == 'cylinder' and request.embedded.orientation == 'circumferential'):
            raise ValueError('A circumferential tee junction in a cylinder (9B.12.2(c)) is assessed with the circumferential solutions (KCTCC1/2, KCSCCL3, KCSCCE3, KCECCL/KCECCE): select the circumferential crack or a circumferential embedded crack.')
    else:
        if request.plate is not None or request.sphere is not None or request.circumferential is not None \
                or (request.embedded is not None and (request.embedded.component != 'cylinder' or request.embedded.orientation != 'longitudinal')):
            raise ValueError('A longitudinal tee junction in a cylinder (9B.12.2(b)) is assessed with the longitudinal cylinder solutions (KCTCL, KCSCLL3, KCSCLE3, KCECLL/KCECLE).')
        if request.embedded is None and request.crack_type == 'surface' and request.crack_length == 'finite' \
                and example['method'] == 'KCSCLE1' and request.pressure_sif != FULL_PRESSURE and request.coefficients.mode == 'example':
            raise ValueError('The 9B.12.2 route needs the stress distribution of the uncracked junction: use the Table 9B.12 coefficients with the imported σ0–σ4 polynomial or the full Eq. 9B.187 form, not the example G0 pressure form.')


# 0.99.12 (Codex R-23, EDR-H51): the component blocks are mutually exclusive. The base family (cylinder template or method family) plus at
# most one component adapter; a second block was silently ignored by the dispatch order before this check.
COMPONENT_BLOCKS = ('circumferential', 'sphere', 'plate', 'hole', 'arbitrary', 'embedded', 'nozzle', 'bar', 'ring', 'fillet')
COMPONENT_NAMES = {'circumferential': 'circumferential crack', 'sphere': 'sphere crack', 'plate': 'flat plate crack', 'hole': 'crack at a hole',
                   'arbitrary': 'arbitrary-stress (weight-function) route', 'embedded': 'embedded crack', 'nozzle': 'nozzle corner crack',
                   'bar': 'bar or bolt crack', 'ring': 'ring-stiffened cylinder crack', 'fillet': 'fillet-weld crack'}


def active_components(request):
    return [k for k in COMPONENT_BLOCKS if getattr(request, k, None) is not None]


def validate_single_component(request):
    active = active_components(request)
    if len(active) > 1:
        names = ', '.join(COMPONENT_NAMES[k] for k in active)
        raise ValueError(f'Choose one component and crack geometry: this request carries {len(active)} component blocks ({names}). '
                         'Only one can be assessed; clear the others.')


def through_wall_selected(request):
    """0.99.12 (Codex R-22, EDR-H51): the selected crack is through the wall in any of its representations: the cylinder option, the
    circumferential, sphere and plate shapes, or the hole solutions KPHTC1/KPHTC2. Growth and remaining-life use this one test."""
    if request.crack_type == 'through_wall':
        return True
    if any(getattr(request, k, None) is not None and getattr(request, k).shape == 'through_wall' for k in ('circumferential', 'sphere', 'plate')):
        return True
    return request.hole is not None and request.hole.shape in ('tc1', 'tc2')


def general_solution_record(request, result):
    tee = request.tee_junction
    clause, listed = TEE_JUNCTION_SOLUTIONS[tee.junction]
    return {'clause': clause, 'junction': tee.junction, 'solutions_listed': listed, 'solution_used': result.get('method'),
            'weld_description': tee.weld_description, 'stress_basis': tee.stress_basis, 'stiffness_note': tee.stiffness_note,
            'source_pdf_pages': [565],
            'note': ('9B.12.2: the stress distribution normal to the crack plane is taken for the uncracked tee junction including the '
                     'fillet-weld geometry (Figure 9B.33(b)); the result is conservative while the crack does not significantly reduce the '
                     'junction stiffness, otherwise an analysis of the cracked geometry is required.')}


LEVEL_ACTIONS = {
    1: ('9.4.2.4', ['Refine the data (additional NDE to characterize the flaw, future operating conditions and temperature envelope) and repeat Level 1',
                    'Rerate (for example the temperature), repair, replace or retire the component',
                    'Conduct a Level 2 or Level 3 Assessment']),
    2: ('9.4.3.6', ['Refine the data (additional NDE, equipment documentation to justify other than lower-bound properties, future operating conditions and '
                    'stresses) and repeat Level 2',
                    'Rerate, repair, replace or retire the component',
                    'Perform a Level 3 Assessment']),
    3: ('9.4.4', ['Refine the Level 3 data or method', 'Rerate, repair, replace or retire the component']),
}


def level_outcome(request, result):
    """0.99.18 (EDR-H57): the numerical criterion of the assessment level (9.4.2.2 STEP 7 / 9.4.3.2 STEP 12.2, Figures 9.10/9.11) at every crack-front
    point evaluated, and the actions of 9.4.2.4 / 9.4.3.6 when it is not met. It is not an acceptance: the disposition stays not evaluated."""
    declared = request.applicability.declarations.assessment_level
    level = 3 if request.level3 is not None else 1 if declared == 'level_1' else 2
    fad = result.get('fad')
    if fad is None:
        return {'level': level, 'criterion': 'not_evaluated', 'points': [], 'text': 'The FAD was not evaluated for this run.'}
    method = request.level3.method if request.level3 is not None else None
    clause, actions = LEVEL_ACTIONS[level]
    # 0.99.24 (Codex R-30): a Level 3 method with its own criterion governs the level outcome; the analytic FAD is kept only as a comparison.
    if method == 'C' and result.get('method_c'):
        mc = result['method_c']; op = mc['operating']
        criterion = {'within_envelope': 'met', 'outside_envelope': 'not_met'}.get(mc['status'], 'incomplete')
        points = [{'position': 'operating point (Method C)', 'lr': op['lr'], 'kr': op['kr'], 'within': op['within_envelope']}]
        text = {'met': 'The operating point is on or inside the J-based FAD: the Level 3 Method C numerical criterion is met (Annex 9G.4.2 STEP 14).',
                'not_met': f'The operating point is outside the J-based FAD: the Level 3 Method C numerical criterion is not met; {clause} lists the actions.',
                'incomplete': 'The J-based FAD cannot evaluate the operating point; the criterion is not evaluated.'}[criterion]
        return {'level': level, 'method': 'C', 'criterion': criterion, 'points': points, 'text': text, 'basis': 'Level 3 Method C (J-based FAD)',
                'comparison': {'analytic_fad_status': fad['status'], 'note': 'The Part 9 FAD of the run is shown for comparison only.'},
                **({'actions_clause': clause, 'actions': actions} if criterion == 'not_met' else {}), 'disposition': 'not_evaluated'}
    if method == 'D' and result.get('ductile_tearing'):
        td = result['ductile_tearing']
        criterion = {'no_instability': 'met', 'stable_tearing': 'met', 'ductile_instability': 'not_met',
                     'instability_after_tearing': 'not_met'}.get(td['outcome'], 'incomplete')     # incomplete_series, blocked → incomplete (R-38)
        text = {'met': f'Ductile tearing analysis: {td["outcome"].replace("_", " ")} — no ductile instability is predicted (Figure 9.20(b)); the Level 3 Method D numerical criterion is met.',
                'not_met': f'Ductile tearing analysis: {td["outcome"].replace("_", " ")} — ductile instability is predicted; the Level 3 Method D numerical criterion is not met; {clause} lists the actions.',
                'incomplete': 'The ductile tearing series could not be evaluated; the criterion is not evaluated.'}[criterion]
        points = [{'position': f'Δa = {p["extension"]:.6g}', 'lr': p.get('lr'), 'kr': p.get('kr'), 'within': p.get('inside')} for p in td['points']]
        return {'level': level, 'method': 'D', 'criterion': criterion, 'points': points, 'text': text, 'basis': 'Level 3 Method D (ductile tearing)',
                'comparison': {'analytic_fad_status': fad['status'], 'note': 'The FAD at the initial size is shown for comparison only.'},
                **({'actions_clause': clause, 'actions': actions} if criterion == 'not_met' else {}), 'disposition': 'not_evaluated'}
    if method == 'E':
        return {'level': level, 'method': 'E', 'criterion': 'not_evaluated', 'points': [], 'basis': 'Level 3 Method E (documented procedure)',
                'text': 'Method E uses another recognized procedure recorded as documentation; the product does not evaluate its criterion.',
                'comparison': {'analytic_fad_status': fad['status'], 'note': 'The Part 9 FAD of the run is shown for comparison only.'}, 'disposition': 'not_evaluated'}
    points = [{'position': p['position'], 'lr': result['lr'], 'kr': p.get('kr'), 'within': p.get('within_envelope')} for p in fad['points']]
    governing_front = (fad.get('crack_front') or {}).get('governing')
    if governing_front and governing_front['location'] == 'interior':      # 0.99.36 (EDR-H75)
        points.append({'position': f"crack front φ = {governing_front['angle']:.4g}°", 'lr': result['lr'], 'kr': governing_front['kr'],
                       'within': fad['kr_limit'] is not None and governing_front['kr'] <= fad['kr_limit']})
    criterion = 'met' if fad['status'] == 'within_envelope' else 'not_met' if fad['status'] == 'outside_envelope' else 'incomplete'
    text = {'met': f'Every assessment point evaluated is on or inside the FAD: the Level {level} numerical criterion is met (STEP 12.2).',
            'not_met': f'An assessment point is outside the FAD: the Level {level} numerical criterion is not met; {clause} lists the actions.',
            'incomplete': 'The FAD is incomplete; the criterion cannot be evaluated.'}[criterion]
    out = {'level': level, 'criterion': criterion, 'points': points, 'text': text,
           'crack_front': ('K and Kr are evaluated along the whole crack front; the governing location is listed (9.4.3.2 STEP 12.2, EDR-H75).'
                           if fad.get('crack_front', {}).get('complete') else
                           'K is evaluated at the points listed; 9.4.3.2 STEP 12.2 asks for the critical location along the crack front.'),
           **({'actions_clause': clause, 'actions': actions} if criterion == 'not_met' else {}),
           'disposition': 'not_evaluated'}
    if level == 2:
        # 0.99.34 (EDR-H73): the literal 9.4.3.1 policy. Outside a 9.2.2(e)(1) limit Level 2 does not apply; the numerical result is kept
        # for information and the outcome names the Level 3 Assessment it needs.
        eligibility = ((result.get('applicability') or {}).get('level_2_eligibility') or {}).get('state')
        out['level_2_eligibility'] = eligibility
        if eligibility == 'not_eligible':
            out.update(required_level=3, actions_clause='9.4.4', actions=['Perform a Level 3 Assessment'],
                       text='Level 2 does not apply: a 9.2.2(e)(1) limit is not met (9.4.3.1, applied literally by owner policy EDR-H73), so a '
                            'Level 3 Assessment (9.4.4) is required. The Level 2 FAD result is shown for information only: ' + text)
        elif eligibility == 'indeterminate':
            out['text'] = text + ' Level 2 eligibility is not established: a 9.2.2(e)(1) limit is not yet recorded (9.4.3.1).'
    return out


def ray_utilisation(lr, kr, lr_cap, limit=fad_ordinate):
    """Scale factor 1/s of the assessment point along its ray from the origin to the FAD boundary (curve or Lr cut-off):
    < 1 inside, 1 on the boundary, > 1 outside. The boundary is the Part 9 curve unless a material curve is used."""
    if lr <= 0 and kr <= 0:
        return 0.0
    def outside(s):
        x, y = lr*s, kr*s
        return x > lr_cap or y > limit(x)
    lo, hi = 0.0, 1.0
    while not outside(hi) and hi < 1e6:
        lo, hi = hi, hi*2
    for _ in range(80):
        mid = (lo + hi)/2
        if outside(mid):
            hi = mid
        else:
            lo = mid
    return 1/hi if hi > 0 else float('inf')


# 0.99.37 (UI-003, EDR-H77): where a load-case primary stress goes. The routes that take σ(x) normal to the crack plane as a nested polynomial
# receive the case polynomial there; every other route reads the assessment's own primary_stress (or does not use it, which the
# perturbation check below detects and refuses).
NESTED_PRIMARY = {'plate': 'stress', 'sphere': 'stress', 'embedded': 'stress', 'circumferential': 'axial_stress'}
CASE_FIELDS = ('pressure', 'temperature', 'primary_stress', 'residual_stress', 'secondary_coefficients')


def case_destinations(request):
    """{field: where the override is applied} for this request's route."""
    out = {'pressure': 'inputs.pressure', 'temperature': 'inputs.temperature', 'residual_stress': 'inputs.residual_stress',
           'secondary_coefficients': 'stress_profiles.secondary', 'primary_stress': 'inputs.primary_stress'}
    for route, key in NESTED_PRIMARY.items():
        option = getattr(request, route, None)
        if option is not None and getattr(option, 'loading', None) == 'polynomial':
            out['primary_stress'] = f'{route}.{key}'
    return out


def _case_request(request, case):
    """The request with one load case applied (to the route's own loads, case_destinations); load cases and remaining life removed."""
    data = request.model_dump()
    inputs = data['inputs']
    destinations = case_destinations(request)
    for key in ('pressure', 'temperature', 'primary_stress', 'residual_stress'):
        value = getattr(case, key)
        if value is not None:
            target = destinations[key].split('.')
            (data[target[0]] if target[0] != 'inputs' else inputs)[target[1]] = value
    if case.secondary_coefficients is not None:
        data.setdefault('stress_profiles', {})['secondary'] = {'mode': 'polynomial', 'coefficients': case.secondary_coefficients,
                                                              'source': f'Load case "{case.label}": secondary stress polynomial supplied with the case.'}
    data['load_cases'] = None
    data['remaining_life'] = None
    return CalculationRequest.model_validate(data)


def _signature(res):
    fad = res.get('fad') or {}
    return (res.get('lr'), tuple((p.get('kp'), p.get('k_sr')) for p in res.get('points', [])),
            tuple(p.get('kr') for p in fad.get('points', [])), (res.get('crack_front') or {}).get('governing'))


def _perturbed(case, key, inputs):
    """The case with one override moved by a clearly non-zero amount (a tenth of the yield strength for stresses, 15° for temperature)."""
    step = 0.1*inputs.yield_strength
    value = getattr(case, key)
    moved = {'pressure': lambda v: v*1.25 + step*0.01 + 1.0, 'temperature': lambda v: v + 15.0, 'residual_stress': lambda v: abs(v)*1.5 + step,
             'primary_stress': lambda v: [v[0] + step, *v[1:]], 'secondary_coefficients': lambda v: [v[0] + step, *v[1:]]}[key](value)
    return case.model_copy(update={key: moved})


def case_field_dependency(request, key):
    """0.99.42 (R-62, EDR-H83): whether the route and its providers take this load-case field by their semantics — the temperature through a
    temperature-dependent toughness method (TEMPERATURE_MODES) or the component check, the pressure and the uniform residual stress where the
    Assessment input is used (input_relevance). A cap, a constant table segment or a symmetry point leaves such a field in use even where
    a small change does not move the result. None for the stress polynomials, which the perturbation decides."""
    from .relevance import TEMPERATURE_MODES, input_relevance
    if key == 'temperature':
        return request.material.mode in TEMPERATURE_MODES or request.component is not None
    if key in ('pressure', 'residual_stress'):
        return input_relevance(request.model_dump())['fields'][key]['used']
    return None


def case_field_consumed(request, case, key, calculate_fn):
    """Whether the route consumes this override. 0.99.42 (R-62): a field the route takes by its semantics (case_field_dependency) is consumed;
    otherwise the case with the field perturbed must change a reported quantity (Lr, a K, a Kr) — the perturbation is the check for the
    remaining fields and a diagnostic, not a veto on a supported one."""
    if case_field_dependency(request, key):
        return True
    try:
        base = _signature(calculate_fn(_case_request(request, case)))
        moved = _signature(calculate_fn(_case_request(request, _perturbed(case, key, request.inputs))))
    except (ValueError, OverflowError, ZeroDivisionError):
        return True                   # the solver reacted to the field (or refused the case on its own terms)
    return base != moved


def load_case_fields(request, calculate_fn):
    """0.99.37 (UI-003): which load-case fields the request's route consumes, by the same perturbation, for the form."""
    from .models import LoadCase
    i, dest = request.inputs, case_destinations(request)
    route, _, key = dest['primary_stress'].partition('.')
    current = {'pressure': i.pressure if i.pressure is not None else 0.0, 'temperature': i.temperature if i.temperature is not None else 70.0,
               'residual_stress': i.residual_stress or 0.0, 'secondary_coefficients': [0.0]*5,
               'primary_stress': list(getattr(getattr(request, route), key) if route != 'inputs' else i.primary_stress)}
    # each field on its own, at its present value: only the perturbation of that field differs between the two runs
    return {k: {'used': case_field_consumed(request, LoadCase(label='probe', **{k: current[k]}), k, calculate_fn), 'applied_to': dest[k]}
            for k in CASE_FIELDS}


def load_cases_block(request, result, calculate_fn):
    """0.87.0 (EDR-C98): every load case run with the same flaw, solution and material; the governing case is the one with the
    highest FAD utilisation along the ray from the origin. Case 1 is the entered inputs."""
    from pydantic import ValidationError
    spec = request.load_cases
    cap = result['fad'].get('lr_max_assessment') or result['fad'].get('lr_max') or 1.0
    material_curve = request.fad_curve is not None
    rows = []

    def summarise(label, res, overrides, note='', blocked=None):
        fad = res['fad'] if res else {}
        from .fad_points import governing_point
        point = governing_point(fad)                   # 0.99.41 (R-52): the whole crack front, not only the endpoints
        kr = point['kr'] if point else None
        lr = res.get('lr') if res else None
        util = None
        if res and kr is not None and lr is not None and fad.get('complete'):
            util = (max(kr/max(fad.get('kr_limit') or 1e-9, 1e-9), lr/cap) if material_curve else
                    ray_utilisation(lr, kr, cap, limit=fad_ordinate_923 if fad.get('curve') == 'eq_9_23' else fad_ordinate))
        lbb = (res.get('lbb') or {}) if res else {}
        return {'label': label, 'overrides': overrides, 'note': note, 'pressure': res['resolved_inputs_us']['pressure'] if res and 'pressure' in res.get('resolved_inputs_us', {}) else None,
                'lr': lr, 'kr': kr, 'kr_position': point['position'] if point else None, 'status': fad.get('status') if res else 'blocked', 'within_envelope': fad.get('status') == 'within_envelope' if res else None,
                'utilisation': util, 'utilisation_basis': ('max(Kr/Kr,limit, Lr/Lr,max) with the material FAD curve' if material_curve else
                                                           'scale of the assessment point along its ray from the origin to the Part 9 curve or the Lr cut-off'),
                'lbb_status': (lbb.get('steps') or {}).get('step_2', {}).get('status') if lbb else None,
                'input_hash': res.get('input_hash') if res else None, 'blocked': blocked}

    rows.append(summarise('Base case (entered inputs)', result, {}))
    destinations = case_destinations(request)
    for case in spec.cases:
        overrides = {k: getattr(case, k) for k in CASE_FIELDS if getattr(case, k) is not None}
        try:
            # 0.99.37 (UI-003, EDR-H77): an override the route does not consume is refused, never reported as an assessed case.
            unused = [k for k in overrides if not case_field_consumed(request, case, k, calculate_fn)]
            if unused:
                raise ValueError('The selected route does not use the load-case ' + ', '.join(k.replace('_', ' ') for k in unused)
                                 + ': changing it leaves every reported result unchanged. Enter the case on the route\'s own loads.')
            res = calculate_fn(_case_request(request, case))
            rows.append({**summarise(case.label, res, overrides, case.note), 'applied_to': {k: destinations[k] for k in overrides}})
        except (ValueError, ValidationError) as exc:
            rows.append(summarise(case.label, None, overrides, case.note, blocked=str(exc)[:400]))
    complete = [i for i, r in enumerate(rows) if r['utilisation'] is not None]
    governing = max(complete, key=lambda i: rows[i]['utilisation']) if complete else None
    return {'basis': spec.basis, 'rule': 'Governing case: highest FAD utilisation among the complete cases (ties keep the earlier case); each case is '
                                        'assessed on its own and acceptability is per case (9.4.3.2 STEP 12), not by the governing case alone.',
            'cases': rows, 'governing': {'index': governing, 'label': rows[governing]['label'], 'utilisation': rows[governing]['utilisation']} if governing is not None else None,
            'blocked': [r['label'] for r in rows if r['blocked']], 'lbb_note': 'With leak-before-break options, each case carries its own LBB evaluation (9.5.2: every applicable load case).' if request.lbb is not None else None,
            'note': 'Each load case re-runs the full solution with the same flaw, coefficients and material; temperature-indexed toughness follows the case temperature. '
                    'The STEP tables of this record print the base case; the governing case is named here and in the summary.'}


def material_reference_record(request, result):
    """0.86.0: the applied library material beside the values actually used; an edited value is recorded, never overwritten."""
    ref = request.material_reference
    used_uts = (result.get('fad') or {}).get('tensile_strength') or (request.fad.tensile_strength if request.fad else None)
    rel = lambda a, b: abs(a - b) <= 1e-6*max(abs(a), abs(b), 1.0)
    return {'library_id': ref.library_id, 'revision': ref.revision, 'name': ref.name, 'specification': ref.specification,
            'material_group': ref.material_group, 'material_class': ref.material_class, 'temperature': ref.temperature, 'unit_system': ref.unit_system,
            'library_yield_strength': ref.yield_strength, 'used_yield_strength': request.inputs.yield_strength,
            'yield_edited': not rel(ref.yield_strength, request.inputs.yield_strength),
            'library_tensile_strength': ref.tensile_strength, 'used_tensile_strength': used_uts,
            'tensile_edited': ref.tensile_strength is not None and used_uts is not None and not rel(ref.tensile_strength, used_uts),
            'modulus': ref.modulus, 'provenance': ref.provenance,
            'note': 'Library values are recorded as applied; the assessment uses the input values printed beside them (2E.2.1.4: specification minimums; '
                    'Table 2E.7 curve from WRC Bulletin 541, transcription unverified).'}


def calculate(request: CalculationRequest):
    # 0.94.0: blank inputs the route does not use get neutral stand-ins for the calculation only (the record keeps the blanks).
    from .relevance import ENTERED, complete_inputs
    token = ENTERED.set(request)
    try:
        request = complete_inputs(request)
        result = _calculate(request)
        if request.level3 is not None:
            from .tearing import level3_record
            result['level3'] = level3_record(request, result)
        if getattr(request, 'method_c', None) is not None:
            if request.fad is None:
                raise ValueError('Level 3 Method C completes the Level 2 procedure on its J-based FAD; enable the FAD evaluation.')
            from .method_c import method_c_block
            result['method_c'] = method_c_block(request, result)
        if request.ductile_tearing is not None:
            from .tearing import tearing_block
            result['ductile_tearing'] = tearing_block(request, result, calculate)
            result['limitations'].append(f'Level 3 Method D ductile tearing: {result["ductile_tearing"]["outcome"].replace("_", " ")} '
                                         f'({result["ductile_tearing"]["jr_curve"]["source"]}); the J-R curve basis requires engineering review.')
        if request.limiting_flaw is not None:
            from .limiting_flaw import limiting_flaw_block
            result['limiting_flaw'] = limiting_flaw_block(request, result, calculate)
        result['level_outcome'] = level_outcome(request, result)
        if request.solution_selection is not None:
            from .solution_guide import selection_record
            result['solution_selection'] = selection_record(request, result)
            if result['solution_selection']['residual_matches'] is False:
                result['limitations'].append(f'The Annex 9D profile does not match the clause the declaration points to '
                                             f'({result["solution_selection"]["residual"]["clause"]}); see the Solution Selection block.')
        if request.load_cases is not None:
            result['load_cases'] = load_cases_block(request, result, calculate)
            gov = result['load_cases']['governing']
            if gov and gov['index'] != 0:
                result['limitations'].append(f'Load case "{gov["label"]}" governs (FAD utilisation {gov["utilisation"]:.3f}); the STEP tables print the base case.')
            if result['load_cases']['blocked']:
                result['limitations'].append('Blocked load cases: ' + ', '.join(result['load_cases']['blocked']) + ' — see the Load Cases table.')
        if request.material_reference is not None:
            if request.material_reference.unit_system != request.inputs.unit_system:
                raise ValueError('The material reference was applied in a different unit system than the inputs; apply it again.')
            result['material_reference'] = material_reference_record(request, result)
            if result['material_reference']['yield_edited'] or result['material_reference']['tensile_edited']:
                result['limitations'].append('A strength value differs from the applied library material; the edited input governs and the library value is recorded (STEP 3).')
        if request.tee_junction is not None:
            result['general_solution'] = general_solution_record(request, result)
            result['limitations'].append(f"Tee-junction fillet weld assessed by the {result['general_solution']['clause']} general solution with the "
                                         f"{result['method']} component solution; σ(x) for the uncracked junction and the stiffness condition are user statements.")
        if request.primary_profile is not None:
            result['primary_profile'] = primary_profile_block(request, result)
        if request.remaining_life is not None:
            result['remaining_life'] = remaining_life_block(request, result, calculate)
            result['limitations'].append('Remaining life (9.5.1): numerical growth steps for the recorded mechanism and data; the Level 3 '
                                        'assessment, the STEP 6 conditions and the remaining-life disposition are not established.')
        if request.component is not None:
            # 0.99.37 (UI-004, EDR-H77): the Annex 2C check is a cylinder calculation; it needs a route whose geometry is a cylindrical shell
            # with its inside radius and pressure in use. A plate, bar or tee never lends it a neutral stand-in radius.
            # 0.99.42 (R-57, EDR-H83): the shell is decided by the route block (component_geometry), not by the inputs in use.
            from .component_engine import component_check_capability
            from .relevance import input_relevance
            capability = component_check_capability(request, input_relevance(ENTERED.get().model_dump())['fields'])
            if not capability['available']:
                raise ValueError(f"Annex 2C / Part 3 component check: {capability['reason']} Remove the component check.")
            # Inputs are covered by input_hash through the request record; the block is derived from them.
            result['component'] = component_block(request, to_us(request.inputs))
            result['limitations'].append('Annex 2C shell values and Part 3 brittle fracture steps are numerical checks for the entered '
                                        'component data; the equipment MAT and code acceptance are not established.')
        return result
    except (OverflowError, ZeroDivisionError) as exc:
        raise ValueError('Inputs exceed the supported numerical range.') from exc
    finally:
        ENTERED.reset(token)


def _calculate(request: CalculationRequest):
    enforce_declared_scope(request)
    example = ROUTES[request.example_id]
    validate_single_component(request)                                # 0.99.12 (R-23): before properties are resolved
    if getattr(request, 'annex_9i', None) is not None:                # 0.99.19 (EDR-H58): refused on routes it does not cover, never ignored
        from .annex_9i import eligible as annex_9i_eligible
        annex_9i_eligible(request, example)
        if request.fad is None:
            raise ValueError('Annex 9I modifies the K values of the FAD assessment (9.4.3.4); enable the FAD evaluation.')
    aspect_guard(request)                                              # 0.99.60 (EDR-H97): a/c > 1 only where the route is validated for it
    values = to_us(request.inputs)
    material, profiles, property_warnings = resolve_properties(request, values, example['method'])
    validate_through_wall_selection(request, example)
    validate_circumferential_selection(request, example)
    validate_sphere_selection(request, example)
    validate_plate_selection(request, example)
    validate_hole_selection(request, example)
    validate_arbitrary_selection(request, example)
    validate_embedded_selection(request, example)
    validate_nozzle_selection(request, example)
    validate_bar_selection(request, example)
    validate_ring_selection(request, example)
    validate_fillet_selection(request, example)
    validate_tee_junction(request, example)
    if request.fillet is not None:
        return _calculate_fillet(request, example, values, material, profiles, property_warnings)
    if request.ring is not None:
        return _calculate_ring(request, example, values, material, profiles, property_warnings)
    if request.bar is not None:
        return _calculate_bar(request, example, values, material, profiles, property_warnings)
    if request.nozzle is not None:
        return _calculate_nozzle(request, example, values, material, profiles, property_warnings)
    if request.embedded is not None:
        return _calculate_embedded(request, example, values, material, profiles, property_warnings)
    if request.arbitrary is not None:                                 # 0.99.9 (EDR-H48): the 9B.14 arbitrary-stress solutions
        return _calculate_arbitrary(request, example, values, material, profiles, property_warnings)
    if request.hole is not None:                                      # 0.99.8 (EDR-H47): a crack at a hole in a plate
        return _calculate_hole(request, example, values, material, profiles, property_warnings)
    if request.plate is not None:
        return _calculate_plate(request, example, values, material, profiles, property_warnings)
    if request.sphere is not None:
        return _calculate_sphere(request, example, values, material, profiles, property_warnings)
    if request.circumferential is not None:
        if request.circumferential.shape == 'through_wall':        # 0.99.7 (EDR-H46): KCTCC1/KCTCC2 through the through-wall calculator
            return _calculate_circ_through_wall(request, example, values, material, profiles, property_warnings)
        return _calculate_circumferential(request, example, values, material, profiles, property_warnings)
    if request.crack_type == 'through_wall':
        return _calculate_through_wall(request, example, values, material, profiles, property_warnings)
    if request.crack_length == 'infinite':
        if request.lbb is not None:
            raise ValueError('Leak-before-break is evaluated for a finite surface flaw (Eq. 9.21 uses its length 2c).')
        return _calculate_infinite(request, example, values, material, profiles, property_warnings)
    coefficients = resolve_coefficients(request, example, values)
    r, t, a, c, pressure = (values[k] for k in ("inside_radius", "thickness", "depth", "half_length", "pressure"))
    q = q_factor(a, c)                                                   # 0.99.60 (EDR-H97): Eq. 9B.15 for a ≤ c, Eq. 9B.16 for a > c
    root = math.sqrt(math.pi*a/q)
    stress = values["primary_stress"]
    outside = example['surface'] == 'outside'
    generic_outside = outside and bool(example.get('generic'))          # 0.99.5 (EDR-C132): the outside-surface families, general geometry
    full_pressure = request.pressure_sif == FULL_PRESSURE
    heavy = full_pressure and heavy_wall(values)
    crack_pressure = 0.0 if outside else pressure
    loading = {
        'surface': example['surface'], 'stress_coordinate': example['stress_coordinate'],
        'crack_face_pressure': crack_pressure*(MPA_PER_PSI if request.inputs.unit_system == 'SI' else 1),
        'pressure_unit': 'MPa' if request.inputs.unit_system == 'SI' else 'psi',
        'description': ('Outside surface x = 0; σ(x) = Σ σi (x/t)^i with x measured from the outside (cracked) surface (9B.2.2.3). '
                        'No crack-face pressure (9B.5.11.2). Residual and secondary profiles use the same coordinate.' if generic_outside else
                        'Outside-surface report reproduction: original primary polynomial substituted unchanged; '
                        'physical coordinate origin unverified. Crack-face pressure is zero. Assessment pressure '
                        'is context only; it does not rescale the imported stresses.' if outside else
                        'Inside surface x = 0; σ(x) = Σ σi (x/t)^i. Pressure acts on the primary crack face. '
                        'The pressure-only branch derives its primary load from pressure; its stored polynomial is unused.'),
    }
    reference_basis = 'Imported stress polynomial, integrated for membrane and bending components.'
    if example["method"] == "KCSCLE1":
        if generic_outside and not full_pressure:
            raise ValueError('The G0 approximation reproduces the Example 9.5 inside-surface simplification; the outside-surface family '
                             'uses the full printed Eq. 9B.188: select the full pressure stress-intensity method.')
        pm = pressure*r/t
        original_geometry = not example.get('generic') and all(math.isclose(values[key], example['inputs'][key], rel_tol=1e-9, abs_tol=1e-10)
                                                               for key in ('inside_radius', 'thickness', 'depth', 'half_length'))
        neglect = not full_pressure and (request.pressure_reference == 'neglect_small_bending' or (request.pressure_reference == 'automatic' and original_geometry))
        if neglect and t/(2*r) >= .01:
            raise ValueError('Pressure bending may be neglected in this example branch only when Pb/Pm < 1%. Include bending for this geometry.')
        pb = 0.0 if neglect else (-pressure/2 if outside else pressure/2)                      # 9C.49 inside, 9C.50 outside
        reference_basis = ('Pressure bending neglected: Pb/Pm < 1%, following the Example 9.5 simplification.' if neglect
                           else 'Pressure membrane P·Ri/t and bending P/2, reproduced in PTB-14:2023 p. 9-16, Eqs. 9C.48/49.')
        if full_pressure:
            pb_text = 'Pb = -p/2 (9C.50)' if outside else 'Pb = p/2 (9C.49)'
            reference_basis = (f'Supplied 2021 9C.5.10: Eq. 9C.85 using Pm = p·Ri/t (9C.48), {pb_text}, '
                               'Mt from 9C.8 at λa (9C.19), rectangular net-section Ms (9C.18), g (9C.32) and α (9C.86). '
                               'For 1 ≤ t/Ri ≤ 3 the heavy-wall Eq. 9C.124 branch is used instead. Complete engineering applicability is not established.')
            loading.update(sif_mode=FULL_PRESSURE, equation='9B.188' if outside else '9B.187',
                           description=(('Outside-surface pressure loading: full printed Eq. 9B.188 with G0–G4 from Table 9B.13. '
                                         'No crack-face pressure (the crack is on the outside surface); no separate pressure term is added. '
                                         'The stored primary polynomial is unused. ') if outside else
                                        ('Inside-surface pressure loading: full printed Eq. 9B.187 with G0–G4. '
                                         'Crack-face pressure is included once by the equation; no separate pressure term is added. '
                                         'The stored primary polynomial is unused. '))
                                       +('Heavy-wall reference stress uses Eq. 9C.124, F_ref·p.' if heavy else f'Reference stress includes {pb_text}.'))
    else:
        pm = sum(v/(i+1) for i, v in enumerate(stress))
        pb = -stress[1]/2-stress[2]/2-9*stress[3]/20-6*stress[4]/15
    # Selected tensile, positive-bending example branch only. The outside families follow the longitudinal crack calculator: Pb of either
    # sign enters Eq. 9C.85 (Pb = -p/2 is the printed 9C.50 convention); a compressive membrane stress is still refused (EDR-C132).
    if pm < 0 or (pb < 0 and not generic_outside):
        raise ValueError("Compressive membrane or negative bending is outside this example reproduction branch.")
    lam = 1.818*c/math.sqrt(r*a)
    mt = math.sqrt((1.02+0.4411*lam**2+0.006124*lam**4)/(1+0.02642*lam**2+1.533e-6*lam**4))
    ms = 1/(1-a/t+(a/t)/mt)
    alpha = (a/t)/(1+t/c)
    g = 1-20*(a/(2*c))**0.75*alpha**3
    ref = (g*pb+math.sqrt((g*pb)**2+9*(ms*pm*(1-alpha)**2)**2))/(3*(1-alpha)**2)
    if heavy:
        # Eq. 9C.124: heavy-wall 1 ≤ t/Ri ≤ 3; F_ref includes crack-face pressure for an inside crack, none for an outside crack (9C.14.1).
        f_ref, f_lookup = lookup_f_ref(geometry(values), example['surface'])
        ref = f_ref*pressure
        reference_basis = (f"Supplied 2021 9C.14: Eq. 9C.124 σref = F_ref·p with Table 9C.2 ({'external' if outside else 'internal'} crack, PDF 806–810), "
                           'trilinear interpolation pending approval. '
                           +('F_ref has no crack-face pressure for an outside crack; ' if outside else 'F_ref includes crack-face pressure; ')
                           +'Pm, Pb and Ms are not used.')
    lr = ref/values["yield_strength"]
    if not all(math.isfinite(value) for value in (pm, pb, ref, lr)):
        raise ValueError("Inputs exceed the supported numerical range.")
    factor = MPA_ROOT_M_PER_PSI_ROOT_IN if request.inputs.unit_system == "SI" else 0.001
    stress_factor = MPA_PER_PSI if request.inputs.unit_system == "SI" else 0.001
    points = []
    pressure_points = []
    for base in (True, False):
        gi = influence_coefficients(coefficients.a0, coefficients.a1, q, base)
        if not all(math.isfinite(g) for g in gi):
            raise ValueError("Coefficient calculation exceeds the supported numerical range.")
        if full_pressure:
            kp, evidence = (equation_9b_188 if outside else equation_9b_187)(pressure, r, t, a, q, gi)
            pressure_points.append({'position': 'base' if base else 'edge', **evidence})
        elif example["method"] == "KCSCLE1":
            kp = 2*pressure*(r+t)**2/((r+t)**2-r**2)*gi[0]*root
        else:
            kp = (gi[0]*(stress[0]+crack_pressure)+sum(gi[i]*stress[i]*(a/t)**i for i in range(1,5)))*root
        residual, secondary = (sum(gi[i]*values[kind+'_profile'][i]*(a/t)**i for i in range(5))*root
                               for kind in ('residual', 'secondary'))
        if not all(math.isfinite(value) for value in (kp, residual, secondary, residual+secondary)):
            raise ValueError("Inputs exceed the supported numerical range.")
        points.append({"position": "base" if base else "edge", "angle": 90 if base else 0,
                       "gi": gi, "kp": kp*factor, "k_residual": residual*factor,
                       "k_secondary": secondary*factor, "k_sr": (residual+secondary)*factor})
    trace = [
        {"name": "Thickness / inside radius", "symbol": "t/Ri", "value": t/r, "unit": "ratio", "reference": "Geometry"},
        {"name": "Crack aspect ratio", "symbol": "a/c", "value": a/c, "unit": "ratio", "reference": "Geometry"},
        {"name": "Relative crack depth", "symbol": "a/t", "value": a/t, "unit": "ratio", "reference": "Geometry"},
        {"name": "Shape parameter", "symbol": "Q", "value": q, "unit": "ratio", "reference": "Eq. 9B.16 (a > c)" if a > c else "9B.15, as reproduced in source"},
        {"name": "Primary crack-face pressure", "symbol": "pc", "value": loading['crack_face_pressure'],
         "unit": loading['pressure_unit'], "reference": example['source']},
        {"name": "Primary membrane stress", "symbol": "Pm", "value": pm*stress_factor, "unit": "MPa" if factor != .001 else "ksi", "reference": "9C.4 / example pressure branch"},
        {"name": "Primary bending stress", "symbol": "Pb", "value": pb*stress_factor, "unit": "MPa" if factor != .001 else "ksi",
         "reference": "9C.5 / 9C.50 (outside, Pb = -p/2); see reference-stress basis" if outside else "9C.5 / 9C.49; see reference-stress basis"},
        {"name": "Surface correction factor", "symbol": "Ms", "value": ms, "unit": "ratio", "reference": "9C.18, net section branch"},
        {"name": "Reference stress", "symbol": "σref", "value": ref*stress_factor, "unit": "MPa" if factor != .001 else "ksi", "reference": "9C.85, selected example branch"},
        {"name": "Load ratio", "symbol": "Lr", "value": lr, "unit": "ratio", "reference": "σref / σys"},
        {"name": "Resolved fracture toughness", "symbol": "Kmat", "value": values['toughness']*factor,
         "unit": "MPa√m" if request.inputs.unit_system == 'SI' else 'ksi√in',
         "reference": material.get('equation', material['source'])},
    ]
    payload = {"request": request_record(request), "engine_version": ENGINE_VERSION,
               "standard": STANDARD, "edition": EDITION, "coefficients": coefficients.provenance,
               "material": material, "stress_profiles": profiles, "primary_loading": loading}
    result = {
        "status": "partial", "disposition": "not_evaluated", "engine_version": ENGINE_VERSION,
        "standard": STANDARD, "edition": EDITION,
        "points": points, "trace": trace, "lr": lr,
        "sif_unit": "MPa√m" if request.inputs.unit_system == "SI" else "ksi√in",
        "source": example["source"], "coefficient_source": coefficients.provenance["source"],
        "coefficient_provenance": coefficients.provenance, "method": example["method"],
        "reference_stress_basis": reference_basis,
        "primary_loading": loading,
        "material": material, "stress_profiles": profiles,
        "resolved_inputs_us": {"toughness": values['toughness'], "residual_profile": values['residual_profile'],
                               "secondary_profile": values['secondary_profile']},
        "limitations": [
            {'manual': 'Manual coefficients are user-supplied and not independently verified.',
             'example': 'Published coefficients apply only to the original example geometry.',
             'table_9b': 'Automatic cylinder coefficients use the supplied tables with unverified publication status. '
                         'Trilinear interpolation, exact-fraction axes and source transcription require independent review; '
                         'general code applicability remains open.'}[request.coefficients.mode],
            f"Selected longitudinal {example['surface']}-surface cylinder branch only; code applicability and final FFS acceptance are not established.",
            "Reference stress uses the selected positive-bending, net-section branch; confirm this branch's applicability for the component.",
            loading['description'],
            "Secondary and residual profiles add no crack-face pressure. Negative secondary/residual SIF branches are not implemented.",
            "Yield strength remains supplied at assessment temperature. General weld families, material databases and reference-temperature derivation are not implemented.",
        ] + property_warnings,
    }
    if full_pressure:
        unit = 'MPa' if request.inputs.unit_system == 'SI' else 'ksi'
        result['source'] = (f"Pressure SIF: supplied API 579-1/ASME FFS-1:2021, Eq. {'9B.188' if outside else '9B.187'} (PDF 550); reference stress: "
                            +('9C.14 Eq. 9C.124 with Table 9C.2 (PDF 799–810)' if heavy else '9C.5.10 (PDF 790)')
                            +'. Starting input template: '+example['source'])
        if heavy:
            reference = {'f_ref': f_ref, 'pressure': pressure*stress_factor, 'stress_unit': unit,
                         'sigma_ref': ref*stress_factor, 'lookup': f_lookup}
        else:
            reference = {'pm': pm*stress_factor, 'pb': pb*stress_factor, 'stress_unit': unit,
                         'lambda_a': lam, 'mt': mt, 'ms': ms, 'alpha': alpha, 'g': g, 'sigma_ref': ref*stress_factor}
        result['pressure_solution'] = {**source_evidence(heavy, example['surface']), 'mode': FULL_PRESSURE,
                                       'reference_stress': reference, 'points': pressure_points}
        payload['pressure_solution'] = result['pressure_solution']
        result['limitations'].append((f"Full printed Eq. {'9B.188' if outside else '9B.187'} is enabled at base/edge with the paired 9C.85 shell branch (t/Ri < 1) "
                                      'or the Eq. 9C.124 / Table 9C.2 heavy-wall branch (1 ≤ t/Ri ≤ 3, a/t ≥ 0.2). ')
                                     + ('This does not enable other front positions or full Part 9 applicability.' if outside else
                                        'This does not enable other front positions or full Part 9 applicability; the outside-surface families take Eq. 9B.188.'))
        if heavy:
            trace[:] = [row for row in trace if row['symbol'] != 'Ms']
            trace.append({'name': 'Heavy-wall reference-stress geometry factor', 'symbol': 'F_ref', 'value': f_ref,
                          'unit': 'ratio', 'reference': f"Table 9C.2, {'external' if outside else 'internal'} crack; trilinear interpolation"})
        else:
            trace.extend({'name': name, 'symbol': symbol, 'value': value, 'unit': 'ratio', 'reference': reference}
                         for name, symbol, value, reference in [
                             ('Shell parameter for net-section correction', 'λa', lam, '9C.19'),
                             ('Through-wall correction at λa', 'Mt', mt, '9C.8'),
                             ('Reference-stress flaw parameter', 'α', alpha, '9C.86'),
                             ('Reference-stress bending parameter', 'g', g, '9C.32')])
        pb_eq = '9C.50' if outside else '9C.49'
        for row in trace:
            if row['symbol'] == 'pc': row['reference'] = 'none: outside-surface crack (Eq. 9B.188)' if outside else '9B.187 (already included in primary SIF)'
            elif row['symbol'] == 'Pm': row['reference'] = '9C.48 (context only; not used by Eq. 9C.124)' if heavy else '9C.48'
            elif row['symbol'] == 'Pb': row['reference'] = f'{pb_eq} (context only; not used by Eq. 9C.124)' if heavy else pb_eq
            elif row['symbol'] == 'σref': row['reference'] = ('9C.124, heavy-wall F_ref·p' if heavy else
                                                              '9C.85, paired inside-pressure net-section branch')
    elif example['method'] == 'KCSCLE1':
        result['limitations'].append('Pressure SIF retains the worked-example G0-only approximation. '
                                    'Full 2021 Eq. 9B.187 also includes G1–G4 terms; this is not a general pressure-solution implementation.')
    characterization = characterization_record(request)
    if characterization is not None:
        result['characterization'] = characterization
    # 0.99.60 (EDR-H97, plan P3): the printed a/c domain of 9B.5.10.2(d)(2) and note (e), paired with Eq. 9C.85 or Table 9C.2.
    if a > c:
        result['limitations'].append('a/c > 1 (a deep, short crack, to a/c = 2.0): Q by Eq. 9B.16 with Tables 9B.12/9B.13 and, in a heavy wall, Table 9C.2, '
                                    'all tabulated to a/c = 2.0; the reference stress Eq. 9C.85 takes c as entered. Validated against the longitudinal '
                                    'crack calculator (0.99.60, EDR-H97); independent review and engineering qualification remain.')
    if coefficients.provenance.get('long_crack'):
        result['limitations'].append('a/c < 0.03125 (a very long crack): G0 and G1 are the 9B.5.10.2(e) blend of the Table 9B.12/9B.13 rows with the Table 9B.10 '
                                    'long-flaw values (linear in a/c, EDR-C116), G2–G4 by 9B.14.3 from them; the reference stress is Eq. 9C.85 '
                                    '(Table 9C.2 has no node below 0.03125). Validated against the longitudinal crack calculator (0.99.60, EDR-H97).')
    if generic_outside:
        result['limitations'].append('Outside-surface family (0.99.5, EDR-C132): Table 9B.13 G0/G1 rows at the entered ratios; pressure by the full printed Eq. 9B.188 '
                                    '(no crack-face pressure) or the entered hoop-stress polynomial with x from the outside surface; Pb = -p/2 (Eq. 9C.50) or the polynomial\'s '
                                    'Pb of either sign in Eq. 9C.85; residual and secondary profiles in the same coordinate (Annex 9D profiles reflected by their reference surface). '
                                    'Checked against the longitudinal crack calculator\'s outside route; independent review remains.')
    elif outside:
        result['limitations'].append('Outside-surface reproduction retains the original report geometry and primary polynomial, including with manual coefficients. Only uniform residual stress and no secondary stress are supported pending coordinate/domain verification.')
    if request.fad is not None:
        result['fad'] = evaluate_fad(request, example, values, points, lr, factor)
        payload['resolved_interaction'] = [{'position': p['position'], 'xi': p['xi'], 'source': p['xi_source']}
                                          | ({'lookup': p['xi_lookup']} if 'xi_lookup' in p else {})
                                          for p in result['fad']['points']]
        if getattr(request, 'annex_9i', None) is not None:
            # 0.99.19 (EDR-H58): Annex 9I crack-front averaged K for Kr, evaluated beside the peak-value FAD (which stays the engine's FAD).
            from .annex_9i import annex_9i_record
            rec = annex_9i_record(request, example, values, coefficients, q, crack_pressure)
            kp9, ksr9 = max(rec['kp_psi'], 0.0), max(rec['ksr_psi'], 0.0)       # STEPs 8/9: a negative K is set to zero
            avg = [{'position': 'base', 'kp': kp9*factor, 'k_sr': ksr9*factor, 'k_residual': ksr9*factor, 'k_secondary': 0.0}]
            fad9 = evaluate_fad(request, example, values, avg, lr, factor)
            rec.update(kp=kp9*factor, ksr=ksr9*factor, sif_unit=result['sif_unit'], kr=fad9['points'][0]['kr'], status=fad9['status'],
                       phi=fad9['points'][0]['phi'], negative_set_to_zero=rec['kp_psi'] < 0 or rec['ksr_psi'] < 0,
                       peak_kr=max((p['kr'] for p in result['fad']['points'] if p.get('kr') is not None), default=None))
            result['annex_9i'] = rec
            payload['annex_9i'] = {k: rec[k] for k in ('g0_average', 'g1_average', 'kp', 'ksr', 'kr', 'status')}
            result['limitations'].append('Annex 9I crack-front averaged Kr recorded beside the peak-value FAD (9.4.3.4); the 9I.1.2 limits are the engineer\'s statements.')
        if request.fad.interaction_mode == 'table_9_3':
            result['limitations'].append('Automatic ξ uses Table 9.3 from the supplied copy with unverified publication status. '
                                        'Bilinear interpolation is an explicit implementation choice pending independent review. '
                                        'Manual ξ remains available; overall FFS acceptance is not evaluated.')
        if request.coefficients.mode in ('table_9b', 'manual'):
            # 0.99.36 (EDR-H75): the whole crack front. 0.99.41 (EDR-H82, review R-51/R36-02): entered A0/A1 rows are the same seven-term
            # β-polynomials as the Table 9B.12/9B.13 rows, so manual coefficients take the front too; only the published example's own
            # endpoint values (mode 'example') keep the two-point reproduction. The endpoints above keep 9B.14.3; the interior uses the adopted 9B.14.4 kernel with
            # G0/G1 from the same Table 9B.12/9B.13 rows at β = 2φ/π, and the governing complete FAD result decides the FAD status.
            front = longitudinal_front(request, example, values, coefficients, q, lr, factor, full_pressure, outside, crack_pressure, result['fad'])
            result['crack_front'] = front
            payload['crack_front'] = {'complete': front['complete'], 'governing': front['governing']}
            if 'annex_9i' in result:                 # 0.99.41 (R-52): the peak-value Kr beside Annex 9I is the whole front's
                from .fad_points import governing_kr
                result['annex_9i']['peak_kr'] = governing_kr(result['fad'])
            result['limitations'].append('Crack front: K, STEPs 8/9 and the FAD are evaluated along the whole front (endpoints by 9B.14.3, interior by '
                                        'the 9B.14.4 kernel as adopted by owner decision, EDR-H74); FAD length √(c²cos²φ + a²sin²φ) and the deepest-point '
                                        'constraint at interior points (EDR-H75).')
        if not result['fad']['complete']:
            result['limitations'].append('The FAD calculation is incomplete: see the missing interaction inputs for each point.')
    else:
        result['limitations'].append('Current-input FAD calculation was not requested.')
    if request.lbb is not None:
        result['lbb'] = lbb_block(request, example, values, result)
        payload['lbb'] = {k: v for k, v in result['lbb'].items() if k != 'through_wall_lbb_flaw'}
    result['applicability'] = evaluate_applicability(request, result)
    payload['applicability'] = result['applicability']
    result['input_hash'] = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return result


def longitudinal_front(request, example, values, coefficients, q, lr, factor, full_pressure, outside, crack_pressure, fad):
    """0.99.36 (EDR-H75): K and the FAD at interior crack-front angles of the longitudinal cylinder table routes (crack_front.py), folded into
    the FAD: an interior point outside the envelope makes the FAD outside; an interior point that cannot be evaluated makes it incomplete."""
    from .crack_front import evaluate_front, fad_length
    from .weight_function import crack_front_coefficients, g2_g4_at_phi
    r, t, a, c, pressure = (values[k] for k in ('inside_radius', 'thickness', 'depth', 'half_length', 'pressure'))
    stress, root = values['primary_stress'], math.sqrt(math.pi*a/q)
    beta_poly = lambda row, beta: sum(v*beta**i for i, v in enumerate(row))

    def k_at(phi):
        beta = 2*phi/math.pi
        g0 = beta_poly(coefficients.a0, beta)
        if coefficients.a1 is None:                  # a G0-only (KCSCLE1) row: the same [G0, 0, 0, 0, 0] as the endpoints (influence_coefficients)
            gi = [g0, 0.0, 0.0, 0.0, 0.0]
        else:
            g1 = beta_poly(coefficients.a1, beta)
            gi = [g0, g1, *g2_g4_at_phi(crack_front_coefficients(g0, g1, q, phi), q)]
        # the same primary forms as the endpoint points (engine loop above)
        if full_pressure:
            kp, _ = (equation_9b_188 if outside else equation_9b_187)(pressure, r, t, a, q, gi)
        elif example['method'] == 'KCSCLE1':
            kp = 2*pressure*(r + t)**2/((r + t)**2 - r**2)*gi[0]*root
        else:
            kp = (gi[0]*(stress[0] + crack_pressure) + sum(gi[i]*stress[i]*(a/t)**i for i in range(1, 5)))*root
        residual, secondary = (sum(gi[i]*values[kind+'_profile'][i]*(a/t)**i for i in range(5))*root for kind in ('residual', 'secondary'))
        if not all(math.isfinite(v) for v in (kp, residual, secondary, *gi)):
            raise ValueError('Crack-front calculation exceeds the supported numerical range.')
        return {'position': 'base', 'gi': gi, 'kp': kp*factor, 'k_residual': residual*factor, 'k_secondary': secondary*factor,
                'k_sr': (residual + secondary)*factor, 'fad_length': fad_length(a, c, phi)}

    # Interior points take the deepest-point constraint; an endpoint-bound manual or published ξ never serves them.
    mode = request.fad.interaction_mode if request.fad.interaction_mode == 'table_9_3' else 'manual'
    front_request = request.model_copy(update={'fad': request.fad.model_copy(update={'interaction_mode': mode, 'base': None})})

    def kr_at(point):
        return evaluate_fad(front_request, example, values, [point], lr, factor)['points'][0]

    front = evaluate_front(k_at, kr_at, fad['points'])
    if not front['complete']:
        fad['complete'] = False
        if fad['status'] == 'within_envelope':
            fad['status'] = 'incomplete'
        fad['governing_position'] = None
    else:
        governing = front['governing']
        within = fad['kr_limit'] is not None and lr <= fad['lr_max'] and governing['kr'] <= fad['kr_limit']
        if not within:
            fad['status'] = 'outside_envelope'
        if governing['location'] == 'interior':
            fad['governing_position'] = 'interior'
            fad['governing_angle'] = governing['angle']
    interior = front.get('interior_maximum')
    fad['crack_front'] = {'complete': front['complete'], 'governing': front['governing'], 'policy': 'EDR-H75',
                          'interior_maximum': {'angle': interior['angle'], 'kr': interior['kr']} if interior else None}
    return front


def primary_profile_block(request, result):
    """Re-derive the recorded σ0–σ4 basis (9B.2.2.3) and state whether it matches the coefficients used."""
    example = ROUTES[request.example_id]
    uses_polynomial = example['method'] == 'KCSCLE2' and (example['surface'] == 'inside' or example.get('generic'))
    if not uses_polynomial:
        raise ValueError('A primary-profile basis applies to the polynomial (KCSCLE2) families and inside-surface templates; this template does not use σ0–σ4.')
    basis = request.primary_profile
    record = primary_profile_builder.check(basis.model_dump(), request.inputs.model_dump())
    record['source'] = basis.source
    if record.get('matches_inputs') is False:
        result['limitations'].append('The recorded primary-profile basis does not reproduce the σ0–σ4 used: the coefficients were edited after '
                                    'building or p, Ri or t changed. The run used the entered coefficients.')
    else:
        result['limitations'].append('Primary stress σ0–σ4 built by a least-squares fourth-order fit (9B.2.2.3, project choice EDR-E12); '
                                    'the stress analysis behind the points or the elastic Lamé assumption remains the engineer\'s.')
    return record


def lbb_block(request, example, values, result):
    """9.5.2 numerical steps for the assessed surface flaw; STEP 1 is this assessment's own FAD result."""
    if example['surface'] != 'inside' and not example.get('generic'):
        raise ValueError('Leak-before-break is available for inside-surface templates only.')
    if request.fad is None:
        raise ValueError('Leak-before-break needs the current-input FAD (STEP 1 uses this assessment); enable it in Method & coefficients.')
    if request.fad.interaction_mode != 'table_9_3':
        raise ValueError('Leak-before-break re-evaluates through-wall cracks: use automatic Table 9.3 ξ.')
    si = request.inputs.unit_system == 'SI'
    us = through_wall_spec(example, values, values['half_length'], combined_profile(values), toughness=values['toughness'],
                           lr_max=request.fad.lr_max, constraint=request.fad.base_constraint)
    sf, lf = (MPA_PER_PSI, 25.4) if si else (1.0, 1.0)
    spec = SimpleNamespace(**{**vars(us), 'unit_system': request.inputs.unit_system,
                              'inside_radius': us.inside_radius*lf, 'thickness': us.thickness*lf, 'half_length': us.half_length*lf,
                              'pressure': us.pressure*sf, 'membrane_stress': us.membrane_stress*sf, 'bending_stress': us.bending_stress*sf,
                              'crack_face_pressure': us.crack_face_pressure*sf, 'residual_membrane': us.residual_membrane*sf,
                              'residual_bending': us.residual_bending*sf, 'yield_strength': us.yield_strength*sf,
                              'toughness': values['toughness']*(MPA_ROOT_M_PER_PSI_ROOT_IN if si else 1.0)},
                           flaw_half_length=request.inputs.half_length, flaw_depth=request.inputs.depth,
                           modulus=request.lbb.modulus, use_plasticity=request.lbb.use_plasticity,
                           detectable_area=request.lbb.detectable_area, detectable_area_source=request.lbb.detectable_area_source)
    block = lbb_solution.lbb(spec)
    fad = result.get('fad')
    block['steps']['step_1'] = {'status': fad['status'] if fad else 'not_evaluated',
                                'note': 'STEP 1 for the entered load case is this assessment\'s numerical FAD result for the existing surface flaw; '
                                        'all applicable load cases and the full Part 9 assessment remain the engineer\'s.'}
    block['loading_basis'] = ('Pressure template: KCTCL pressure form (Eq. 9B.159).' if example['method'] == 'KCSCLE1' else
                              'Polynomial template: membrane and bending equivalents of the primary polynomial (Eqs. 9B.4/9B.5) with '
                              'crack-face pressure p (Eq. 9B.157).') + ' Residual and secondary profiles are reduced to membrane and bending.'
    return lbb_extras(request, block)


LBB_LIMITATION_TEXT = {
    'detectable': '9.5.2.2(a): the leak is readily detectable (insulation, tight cracks and the contained fluid considered)',
    'no_stress_concentration': '9.5.2.2(b): the flaw is not near a stress concentration or high residual stress that could promote surface growth '
                               '(not for a non-PWHT circumferential weld unless the stress distribution is shown not to accelerate surface growth)',
    'growth_rate_not_high': '9.5.2.2(c): the crack growth rate is not potentially high, so a leak can be found and acted on (pneumatic pressure especially)',
    'consequences_acceptable': '9.5.2.2(d): the consequences of a leak are acceptable (hazardous, low-boiling or auto-ignition fluids; pneumatic or '
                               'autorefrigeration effects)',
}


def lbb_extras(request, block):
    """0.99.20 (EDR-H59): the 9.5.2.2 limitations as declarations, the STEP 4 leak rate against the detectable rate (9.5.2.6, user-supplied with its
    model), and the 9.5.2.7 critical-leak-length acceptance basis. Nothing here is an acceptance; the disposition stays not evaluated."""
    o = request.lbb
    lim = o.limitations
    rows = []
    for key, text in LBB_LIMITATION_TEXT.items():
        value = getattr(lim, key) if lim is not None else 'unknown'
        rows.append({'id': key, 'statement': text, 'status': {'unknown': 'not_declared', 'met': 'declared_met', 'not_met': 'declared_not_met'}[value]})
    if request.circumferential is not None:
        rows[1]['note'] = '9.5.2.2(b) names circumferential welds without PWHT: confirm the weld condition and the stress distribution.'
    block['limitations'] = rows
    block['limitations_met'] = all(r['status'] == 'declared_met' for r in rows)
    if any(r['status'] == 'declared_not_met' for r in rows):
        block.setdefault('notes', []).append('A 9.5.2.2 limitation is declared not met: the LBB approach should not be applied.')
    step4 = {'leak_rate': o.leak_rate, 'detectable_leak_rate': o.detectable_leak_rate, 'unit': o.leak_rate_unit or None, 'basis': o.leak_rate_basis or None}
    if o.leak_rate is not None and o.detectable_leak_rate is not None:
        step4['status'] = 'detectable' if o.leak_rate >= o.detectable_leak_rate else 'not_detectable'
        step4['note'] = ('The leak rate at the critical crack size (user-supplied by the stated model, 9.5.2.6) is compared with the detectable rate of the '
                         'leak detection system (9.5.2.3 STEP 4). The leak-rate calculation itself is not performed here.')
    else:
        step4['status'] = 'not_evaluated'
        step4['note'] = ('9.5.2.6 refers the leak-rate calculation to Annex 9A references [18] (gases) and [32] (steam/water); enter the rate with its model and '
                         'the detectable rate of the leak detection system to compare them.')
    block['steps']['step_4_leak_rate'] = step4
    block['critical_leak_length'] = {'clause': '9.5.2.7', 'detection_basis': o.detection_basis or None,
                                     'note': 'The acceptance of the critical leak length depends on the capability and reliability of the in-service monitoring '
                                             'and leak detection system' + (f': {o.detection_basis}.' if o.detection_basis else '; none recorded.')}
    return block


def circumferential_lbb_block(request, values, result):
    """0.99.20 (EDR-H59): 9.5.2 for a semi-elliptical circumferential surface flaw: Eq. 9.21 length, STEP 2 critical KCTCC length and STEP 3
    COA (Annex 9E.2.2) through the leak-before-break calculator, in the assessment's units; STEP 1 is this assessment's FAD."""
    from types import SimpleNamespace
    option, i, fad = request.circumferential, request.inputs, request.fad
    if option.shape != 'semi_elliptical':
        raise ValueError('Leak-before-break starts from a finite surface flaw; the 360° circumferential crack has no through-wall LBB flaw.')
    if option.moment_x or option.moment_y:
        raise ValueError('The circumferential through-wall solution takes one net-section moment (KCTCC2); the σ5/σ6 moments of the semi-elliptical '
                         'polynomial form are not carried into leak-before-break.')
    if fad is None or fad.interaction_mode != 'table_9_3':
        raise ValueError('Leak-before-break re-evaluates through-wall cracks: enable the FAD with automatic Table 9.3 ξ.')
    si = i.unit_system == 'SI'
    sf = MPA_PER_PSI if si else 1.0
    rm, rb = membrane_bending([v*sf for v in combined_profile(values)])
    if option.loading == 'polynomial':
        pm, pb = membrane_bending(list(option.axial_stress))
        loading_fields = dict(loading='membrane_bending', pressure=0.0, membrane_stress=pm, bending_stress=pb, crack_face_pressure=i.pressure, axial_force=0.0, moment=0.0)
    else:
        loading_fields = dict(loading='pressure', pressure=i.pressure, membrane_stress=0.0, bending_stress=0.0, crack_face_pressure=0.0,
                              axial_force=option.axial_force, moment=option.moment)
    spec = SimpleNamespace(unit_system=i.unit_system, orientation='circumferential', inside_radius=i.inside_radius, thickness=i.thickness,
                           half_length=i.half_length, residual_membrane=rm, residual_bending=rb, yield_strength=values['yield_strength']*sf,
                           toughness=values['toughness']*(MPA_ROOT_M_PER_PSI_ROOT_IN if si else 1.0),
                           constraint=fad.base_constraint, lr_max=fad.lr_max, **loading_fields,
                           flaw_half_length=i.half_length, flaw_depth=i.depth, modulus=request.lbb.modulus, use_plasticity=request.lbb.use_plasticity,
                           detectable_area=request.lbb.detectable_area, detectable_area_source=request.lbb.detectable_area_source)
    block = lbb_solution.lbb(spec)
    block['steps']['step_1'] = {'status': result['fad']['status'] if result.get('fad') else 'not_evaluated',
                                'note': 'STEP 1 for the entered load case is this assessment\'s numerical FAD result for the existing circumferential surface flaw.'}
    block['loading_basis'] = ('Circumferential pressure form: end-cap axial stress with the net-section force and moment (KCTCC1/KCTCC2).' if option.loading != 'polynomial' else
                              'Membrane and bending equivalents of the axial polynomial (Eqs. 9B.4/9B.5) with crack-face pressure.') + \
        ' Residual and secondary profiles are reduced to membrane and bending.'
    return lbb_extras(request, block)


def _calculate_through_wall(request, example, values, material, profiles, property_warnings):
    """KCTCL/RCTCL for a longitudinal template or family: K and FAD at the inside (base) and outside (edge) surfaces (the surface-crack
    families of either surface lead here; the outside report reproductions are refused by validate_through_wall_selection)."""
    si = request.inputs.unit_system == 'SI'
    r, t, c, pressure = (values[k] for k in ('inside_radius', 'thickness', 'half_length', 'pressure'))
    spec = through_wall_spec(example, values, c, [0.0]*5)
    solved = through_wall_solution.through_wall(spec)
    reference = solved['reference_stress']
    if reference['pb'] < 0:
        raise ValueError('Negative bending is outside this reference-stress branch.')
    root = math.sqrt(math.pi*c)
    factor = MPA_ROOT_M_PER_PSI_ROOT_IN if si else 0.001
    stress_factor = MPA_PER_PSI if si else 0.001
    stress_unit = 'MPa' if si else 'ksi'
    rm, rb = membrane_bending(values['residual_profile'])
    sm, sb = membrane_bending(values['secondary_profile'])
    points = []
    for point, position in zip(solved['points'], ('base', 'edge')):
        g = point['g']
        residual = (rm*g['G0'] + rb*(g['G0'] - 2*g['G1']))*root
        secondary = (sm*g['G0'] + sb*(g['G0'] - 2*g['G1']))*root
        points.append({'position': position, 'angle': None, 'location': point['surface']+'_surface', 'fad_length': c,
                       'gi': [g['G0'], g['G1'], g['Gp']], 'kp': point['kp']*factor, 'k_residual': residual*factor,
                       'k_secondary': secondary*factor, 'k_sr': (residual + secondary)*factor})
    lr = solved['lr']
    pressure_mode = spec.loading == 'pressure'
    loading = {'surface': 'through_wall', 'stress_coordinate': example['stress_coordinate'], 'crack_type': 'through_wall',
               'crack_face_pressure': pressure*(MPA_PER_PSI if si else 1), 'pressure_unit': 'MPa' if si else 'psi',
               'equation': solved['points'][0]['equation'],
               'description': ('Through-wall longitudinal crack under internal pressure: Eq. 9B.159 with Tables 9B.6/9B.7 Gp; crack-face '
                               'pressure is included. The stored primary polynomial and the entered depth are unused.' if pressure_mode else
                               'Through-wall longitudinal crack: Eq. 9B.157 with the membrane and bending equivalents of the primary polynomial '
                               '(Eqs. 9B.4/9B.5) and crack-face pressure p. The entered depth is unused.')}
    trace = [
        {'name': 'Thickness / inside radius', 'symbol': 't/Ri', 'value': t/r, 'unit': 'ratio', 'reference': 'Geometry; Tables 9B.6/9B.7 axis'},
        {'name': 'Shell parameter', 'symbol': 'λ', 'value': solved['lambda'], 'unit': 'ratio', 'reference': 'Eq. 9B.161, 1.818c/√(Ri·t)'},
        {'name': 'Primary crack-face pressure', 'symbol': 'pc', 'value': loading['crack_face_pressure'], 'unit': loading['pressure_unit'],
         'reference': '9B.159 (already included)' if pressure_mode else '9B.157'},
        {'name': 'Primary membrane stress', 'symbol': 'Pm', 'value': reference['pm']*stress_factor, 'unit': stress_unit,
         'reference': '9C.48' if pressure_mode else '9B.4 / 9C.4'},
        {'name': 'Primary bending stress', 'symbol': 'Pb', 'value': reference['pb']*stress_factor, 'unit': stress_unit,
         'reference': '9C.49' if pressure_mode else '9B.5 / 9C.5'},
        {'name': 'Bulging factor', 'symbol': 'Mt', 'value': reference['mt'], 'unit': 'ratio', 'reference': '9C.8'},
        {'name': 'Reference stress', 'symbol': 'σref', 'value': reference['sigma_ref']*stress_factor, 'unit': stress_unit, 'reference': '9C.47'},
        {'name': 'Load ratio', 'symbol': 'Lr', 'value': lr, 'unit': 'ratio', 'reference': 'σref / σys'},
        {'name': 'Resolved fracture toughness', 'symbol': 'Kmat', 'value': values['toughness']*factor,
         'unit': 'MPa√m' if si else 'ksi√in', 'reference': material.get('equation', material['source'])}]
    provenance = {'mode': 'table_9b_6_7', 'method': 'KCTCL', 'surface': 'through_wall', 'table': '9B.6/9B.7',
                  'source': 'Supplied API 579-1/ASME FFS-1:2021 Tables 9B.6/9B.7 (PDF 591–592), G0, G1, Gp at the inside and outside surfaces; '
                            'linear interpolation in t/Ri and λ ≤ 9 (project choices); publication status unverified.',
                  'verification': 'transcribed_pending_review', 'entered_by': 'Automatic table lookup',
                  'geometry': {'t_over_ri': t/r, 'lambda': solved['lambda']},
                  'through_wall_lookup': [p['lookup'] for p in solved['points']]}
    payload = {'request': request_record(request), 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
               'coefficients': {k: v for k, v in provenance.items() if k != 'through_wall_lookup'}, 'material': material,
               'stress_profiles': profiles, 'primary_loading': loading, 'through_wall_solution': reference}
    result = {
        'status': 'partial', 'disposition': 'not_evaluated', 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
        'points': points, 'trace': trace, 'lr': lr, 'sif_unit': 'MPa√m' if si else 'ksi√in',
        'source': ('Through-wall longitudinal crack KCTCL/RCTCL: supplied API 579-1/ASME FFS-1:2021 9B.5.1 and 9C.5.1 (PDF 545–546, 785), '
                   f"Tables 9B.6/9B.7 (PDF 591–592), Mt Eq. 9C.8 (PDF 776). Starting input template: {example['source']}"),
        'coefficient_source': provenance['source'], 'coefficient_provenance': provenance, 'method': 'KCTCL', 'crack_type': 'through_wall',
        'reference_stress_basis': ('Eq. 9C.47 with Pm = p·Ri/t, Pb = p/2 (9C.48/9C.49) and Mt from Eq. 9C.8.' if pressure_mode else
                                   'Eq. 9C.47 with Pm/Pb from the primary polynomial (Eqs. 9B.4/9B.5) and Mt from Eq. 9C.8.'),
        'primary_loading': loading, 'material': material, 'stress_profiles': profiles,
        'through_wall_solution': {'method': 'KCTCL', 'lambda': solved['lambda'], 'lambda_max': solved['lambda_max'],
                                  'reference_stress': {**reference, 'sigma_ref': reference['sigma_ref']*stress_factor, 'stress_unit': stress_unit,
                                                       'pm': reference['pm']*stress_factor, 'pb': reference['pb']*stress_factor},
                                  'points': [{'surface': p['surface'], 'equation': p['equation'], 'g': p['g']} for p in solved['points']],
                                  'calculator_version': through_wall_solution.CALCULATOR_VERSION},
        'resolved_inputs_us': {'toughness': values['toughness'], 'residual_profile': values['residual_profile'],
                               'secondary_profile': values['secondary_profile']},
        'limitations': [
            'Through-wall longitudinal inside-template crack: K and FAD at the inside surface (reported as the base position) and the outside '
            'surface (reported as the edge position). The entered depth a is not used.',
            'Gi from Tables 9B.6/9B.7 with linear interpolation in t/Ri and the λ ≤ 9 project limit; the pressure form at the outside surface '
            'can be up to 36 % below the equivalent membrane form for thin shells (register EDR-C15).',
            loading['description'],
            'Residual and secondary profiles are reduced to membrane and bending equivalents (Eqs. 9B.4/9B.5); negative SIF branches are not implemented.',
            'Code applicability and final FFS acceptance are not established.',
        ] + property_warnings,
    }
    characterization = characterization_record(request)
    if characterization is not None:
        result['characterization'] = characterization
    if request.fad is not None:
        result['fad'] = evaluate_fad(request, example, values, points, lr, factor)
        payload['resolved_interaction'] = [{'position': p['position'], 'xi': p['xi'], 'source': p['xi_source']}
                                          | ({'lookup': p['xi_lookup']} if 'xi_lookup' in p else {})
                                          for p in result['fad']['points']]
        if not result['fad']['complete']:
            result['limitations'].append('The FAD calculation is incomplete: see the missing interaction inputs for each point.')
    else:
        result['limitations'].append('Current-input FAD calculation was not requested.')
    result['applicability'] = evaluate_applicability(request, result)
    payload['applicability'] = result['applicability']
    result['input_hash'] = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return result


def request_record(request):
    # Requests that use none of the newer options keep their earlier payload shape (no crack_length/crack_type/lbb keys;
    # no cut-off basis keys while the entered cut-off is used).
    # 0.94.0: the hash binds the inputs as entered (blank inputs stay blank), never the calculation's stand-ins.
    from .relevance import ENTERED
    entered = ENTERED.get()
    if entered is not None and entered.inputs != request.inputs and request.example_id == entered.example_id:
        request = request.model_copy(update={'inputs': entered.inputs})
    return request.model_dump(exclude=default_option_keys(request) or None)


def _calculate_circ_through_wall(request, example, values, material, profiles, property_warnings):
    """KCTCC1/KCTCC2 with RCTCC1/RCTCC2 (9B.5.2/9B.5.3, 9C.5.2/9C.5.3): a circumferential through-wall crack of half-length c, K and FAD at
    the inside (base) and outside (edge) surfaces, through the through-wall calculator in the assessment's units (0.99.7, EDR-H46)."""
    from types import SimpleNamespace
    si = request.inputs.unit_system == 'SI'
    option, i, fad = request.circumferential, request.inputs, request.fad
    sf = MPA_PER_PSI if si else 1.0
    k_display = 1.0 if si else 0.001                 # calculator psi√in → engine ksi√in; MPa√m unchanged
    factor = MPA_ROOT_M_PER_PSI_ROOT_IN if si else 0.001
    polynomial = option.loading == 'polynomial'
    rm, rb = membrane_bending([v*sf for v in values['residual_profile']])
    sm, sb = membrane_bending([v*sf for v in values['secondary_profile']])
    if polynomial:
        pm, pb = membrane_bending(list(option.axial_stress))
        loading_fields = dict(loading='membrane_bending', pressure=0.0, membrane_stress=pm, bending_stress=pb, crack_face_pressure=i.pressure, axial_force=0.0, moment=0.0)
    else:
        loading_fields = dict(loading='pressure', pressure=i.pressure, membrane_stress=0.0, bending_stress=0.0, crack_face_pressure=0.0,
                              axial_force=option.axial_force, moment=option.moment)
    spec = SimpleNamespace(unit_system=i.unit_system, orientation='circumferential', inside_radius=i.inside_radius, thickness=i.thickness,
                           half_length=i.half_length, residual_membrane=rm, residual_bending=rb, yield_strength=values['yield_strength']*sf,
                           toughness=values['toughness']*(MPA_ROOT_M_PER_PSI_ROOT_IN if si else 1.0),
                           constraint=fad.base_constraint if fad else 'plane_strain', lr_max=fad.lr_max if fad else 1.0, **loading_fields)
    solved = through_wall_solution.through_wall(spec)
    reference = solved['reference_stress']
    root = math.sqrt(math.pi*i.half_length)
    stress_unit = 'MPa' if si else 'ksi'
    trace_scale = 1.0 if si else 0.001
    points = []
    for point, position in zip(solved['points'], ('base', 'edge')):
        g = point['g']
        secondary = (sm*g['G0'] + sb*(g['G0'] - 2*g['G1']))*root
        if not math.isfinite(secondary):
            raise ValueError('Inputs exceed the supported numerical range.')
        kp, kr = point['kp']/(1/math.sqrt(1000) if si else 1.0), point['k_residual']/(1/math.sqrt(1000) if si else 1.0)   # back to calculator stress·√length
        points.append({'position': position, 'angle': None, 'location': point['surface'] + '_surface', 'fad_length': i.half_length*(1/25.4 if si else 1.0),   # the FAD works in US inches
                       'gi': [g['G0'], g['G1'], g['G5']], 'kp': point['kp']*(1.0 if si else 0.001), 'k_residual': point['k_residual']*(1.0 if si else 0.001),
                       'k_secondary': secondary*(1/math.sqrt(1000) if si else 0.001), 'k_sr': point['k_residual']*(1.0 if si else 0.001) + secondary*(1/math.sqrt(1000) if si else 0.001)})
    lr = solved['lr']
    method, reference_method = solved['solution'].split(' / ')
    loading = {'surface': 'through_wall', 'crack_orientation': 'circumferential', 'stress_coordinate': 'crack_surface_x_over_t', 'crack_type': 'through_wall',
               'crack_face_pressure': loading_fields['crack_face_pressure'] if polynomial else i.pressure, 'pressure_unit': 'MPa' if si else 'psi',
               'equation': solved['points'][0]['equation'],
               'description': (('Circumferential through-wall crack under internal pressure: Eq. 9B.164 with the end-cap axial stress and the net-section axial force '
                                '(Eq. 9B.167), crack-face pressure included' + (', plus the net-section bending σgb·G5 (Eqs. 9B.170/9B.175).' if option.moment else '.')
                                + ' Tables 9B.8/9B.9 G0, G1' + (', G5' if option.moment else '') + '. The entered depth and the template hoop polynomial are unused.') if not polynomial else
                               ('Circumferential through-wall crack: Eq. 9B.162 with the membrane and bending equivalents of the axial stress polynomial (Eqs. 9B.4/9B.5) '
                                'and crack-face pressure p. The entered depth and the template hoop polynomial are unused.'))}
    trace = [{'name': 'Thickness / inside radius', 'symbol': 't/Ri', 'value': i.thickness/i.inside_radius, 'unit': 'ratio', 'reference': 'Geometry; Tables 9B.8/9B.9 axis'},
             {'name': 'Shell parameter', 'symbol': 'λ', 'value': solved['lambda'], 'unit': 'ratio', 'reference': 'Eqs. 9B.166/9B.172, 1.818c/√(Ri·t)'},
             {'name': 'Primary crack-face pressure', 'symbol': 'pc', 'value': loading['crack_face_pressure'], 'unit': loading['pressure_unit'],
              'reference': '9B.164 (already included)' if not polynomial else '9B.162'},
             {'name': 'Primary membrane stress', 'symbol': 'Pm', 'value': reference['pm']*trace_scale, 'unit': stress_unit, 'reference': '9C.60, U·Pm,eq' if not polynomial else '9B.4 / 9C.4'},
             {'name': 'Primary bending stress', 'symbol': 'Pb', 'value': reference['pb']*trace_scale, 'unit': stress_unit, 'reference': '9C.5.2.2(c), 0' if not polynomial else '9B.5 / 9C.5'},
             {'name': 'Crack half-angle', 'symbol': 'θ', 'value': reference['theta'], 'unit': 'rad', 'reference': '9C.55'},
             {'name': 'Reference-stress flaw parameter', 'symbol': 'α', 'value': reference['alpha'], 'unit': 'ratio', 'reference': '9C.56'},
             {'name': 'Net-section factor', 'symbol': 'Z', 'value': reference['z'], 'unit': 'ratio', 'reference': '9C.52'}]
    if not polynomial:
        trace.append({'name': 'Membrane factor', 'symbol': 'U', 'value': reference['u'], 'unit': 'ratio', 'reference': '9C.99/9C.100 at a/t = 1 (project reading, EDR-C30)'})
    if option.moment:
        trace.append({'name': 'Net-section bending stress', 'symbol': 'σgb', 'value': reference['sigma_gb']*trace_scale, 'unit': stress_unit, 'reference': '9B.175'})
    trace += [{'name': 'Reference stress', 'symbol': 'σref', 'value': reference['sigma_ref']*trace_scale, 'unit': stress_unit,
               'reference': '9C.51' + (' + 9C.61 (moment term)' if option.moment else '')},
              {'name': 'Load ratio', 'symbol': 'Lr', 'value': lr, 'unit': 'ratio', 'reference': 'σref / σys'},
              {'name': 'Resolved fracture toughness', 'symbol': 'Kmat', 'value': values['toughness']*factor, 'unit': 'MPa√m' if si else 'ksi√in',
               'reference': material.get('equation', material['source'])}]
    provenance = {'mode': 'table_9b_8_9', 'method': method, 'surface': 'through_wall', 'table': '9B.8/9B.9',
                  'source': 'Supplied API 579-1/ASME FFS-1:2021 Tables 9B.8/9B.9 (PDF 593–594), G0, G1, G5 at the inside and outside surfaces; '
                            'linear interpolation in t/Ri and per-row λ project limits; publication status unverified.',
                  'verification': 'transcribed_pending_review', 'entered_by': 'Automatic table lookup',
                  'geometry': {'t_over_ri': i.thickness/i.inside_radius, 'lambda': solved['lambda']},
                  'through_wall_lookup': [p['lookup'] for p in solved['points']]}
    scaled_reference = {**reference, 'stress_unit': stress_unit,
                        **{k: reference[k]*trace_scale for k in ('pm', 'pb', 'sigma_ref', 'sigma_gb', 'sigma_ml', 'sigma_mc', 'pm_eq', 'sigma_ref_9c52', 'sigma_ref_moment') if k in reference}}
    solution = {'method': method, 'reference_method': reference_method, 'orientation': 'circumferential', 'loading': option.loading,
                'axial_force': option.axial_force, 'moment': option.moment, 'lambda': solved['lambda'], 'lambda_max': solved['lambda_max'],
                'reference_stress': scaled_reference, 'lr': lr, 'stress_unit': stress_unit,
                'points': [{'surface': p['surface'], 'equation': p['equation'], 'g': p['g'], 'kp': p['kp'], 'k_residual': p['k_residual']} for p in solved['points']],
                'notes': solved['notes'], 'limits': solved['limits'], 'calculator_version': through_wall_solution.CALCULATOR_VERSION}
    payload = {'request': request_record(request), 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
               'coefficients': {k: v for k, v in provenance.items() if k != 'through_wall_lookup'}, 'material': material,
               'stress_profiles': profiles, 'primary_loading': loading, 'through_wall_solution': solution}
    result = {
        'status': 'partial', 'disposition': 'not_evaluated', 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
        'points': points, 'trace': trace, 'lr': lr, 'sif_unit': 'MPa√m' if si else 'ksi√in',
        'source': (f'Circumferential through-wall crack {method}/{reference_method}: supplied API 579-1/ASME FFS-1:2021 9B.5.2/9B.5.3 and 9C.5.2/9C.5.3 '
                   f"(PDF {', '.join(str(n) for n in solved['source_pdf_pages'])}), Tables 9B.8/9B.9 (PDF 593–594). Starting input template: {example['source']}"),
        'coefficient_source': provenance['source'], 'coefficient_provenance': provenance, 'method': method, 'crack_type': 'through_wall',
        'crack_orientation': 'circumferential',
        'reference_stress_basis': ('Eq. 9C.51 with Z (9C.52–9C.56) and Pm = U·Pm,eq from pressure and axial force (9C.57–9C.60), Pb = 0' if not polynomial else
                                   'Eq. 9C.51 with Z (9C.52–9C.56) and Pm/Pb from the axial polynomial (Eqs. 9B.4/9B.5)') + ('; the net-section moment adds the Eq. 9C.61 term (RCTCC2).' if option.moment else '.'),
        'primary_loading': loading, 'material': material, 'stress_profiles': profiles, 'through_wall_solution': solution,
        'resolved_inputs_us': {'toughness': values['toughness'], 'residual_profile': values['residual_profile'], 'secondary_profile': values['secondary_profile']},
        'limitations': [
            'Circumferential through-wall crack: K and FAD at the inside surface (reported as the base position) and the outside surface (reported as the edge position). '
            'The entered depth a and the cracked-surface choice are not used.',
            'Gi from Tables 9B.8/9B.9 with linear interpolation in t/Ri and the per-row λ project limits (no λ range is printed); transcription pending independent review.',
            loading['description'],
            'Residual and secondary profiles are reduced to membrane and bending equivalents (Eqs. 9B.4/9B.5) as the axial stress normal to the crack plane; negative SIF branches are not implemented.',
            'U is evaluated at a/t = 1 for the through-wall crack (project reading, EDR-C30). Code applicability and final FFS acceptance are not established.',
        ] + property_warnings,
    }
    characterization = characterization_record(request)
    if characterization is not None:
        result['characterization'] = characterization
    if request.fad is not None:
        result['fad'] = evaluate_fad(request, example, values, points, lr, factor)
        payload['resolved_interaction'] = [{'position': p['position'], 'xi': p['xi'], 'source': p['xi_source']}
                                          | ({'lookup': p['xi_lookup']} if 'xi_lookup' in p else {})
                                          for p in result['fad']['points']]
        if not result['fad']['complete']:
            result['limitations'].append('The FAD calculation is incomplete: see the missing interaction inputs for each point.')
    else:
        result['limitations'].append('Current-input FAD calculation was not requested.')
    result['applicability'] = evaluate_applicability(request, result)
    payload['applicability'] = result['applicability']
    result['input_hash'] = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return result


def _calculate_infinite(request, example, values, material, profiles, property_warnings):
    """KCSCLL1/RCSCLL1 (pressure template) or KCSCLL2/RCSCLL2 (polynomial templates) at the deepest point."""
    validate_infinite_selection(request, example)
    si = request.inputs.unit_system == 'SI'
    r, t, a, pressure = (values[k] for k in ('inside_radius', 'thickness', 'depth', 'pressure'))
    solved = infinite_solution.solve(infinite_spec(example, values))
    polynomial, g, reference = solved['polynomial'], solved['g'], solved['reference']
    method = 'KCSCLL2' if polynomial else 'KCSCLL1'
    root = math.sqrt(math.pi*a)
    secondary = sum(g[i]*values['secondary_profile'][i]*(a/t)**i for i in range(5))*root
    kp, residual = solved['kp'], solved['k_residual']
    if not math.isfinite(secondary):
        raise ValueError('Inputs exceed the supported numerical range.')
    outside = example['surface'] == 'outside'                           # 0.99.5: the outside families (Pb = -p/2 by 9C.50 is the printed convention)
    if 'pm' in reference and (reference['pm'] < 0 or (reference['pb'] < 0 and not outside)):
        raise ValueError('Compressive membrane or negative bending is outside this example reproduction branch.')
    ref = solved['sigma_ref']
    lr = ref/values['yield_strength']
    factor = MPA_ROOT_M_PER_PSI_ROOT_IN if si else 0.001
    stress_factor = MPA_PER_PSI if si else 0.001
    stress_unit = 'MPa' if si else 'ksi'
    points = [{'position': 'base', 'angle': 90, 'location': 'deepest_point', 'gi': g, 'kp': kp*factor,
               'k_residual': residual*factor, 'k_secondary': secondary*factor, 'k_sr': (residual+secondary)*factor}]
    heavy = reference['branch'] == 'heavy_wall_9c124'
    k_equation = solved['k_equation']
    loading = {'surface': example['surface'], 'stress_coordinate': example['stress_coordinate'], 'crack_length': 'infinite',
               'crack_face_pressure': (0.0 if outside else pressure)*(MPA_PER_PSI if si else 1), 'pressure_unit': 'MPa' if si else 'psi',
               'equation': k_equation,
               'description': (('Infinite-length outside crack under internal pressure: Eq. 9B.177 with Table 9B.10 G0–G4 (outside column); '
                                'no crack-face pressure. The stored primary polynomial is unused.' if outside else
                                'Infinite-length inside crack under internal pressure: Eq. 9B.176 with Table 9B.10 G0–G4; '
                                'crack-face pressure is included by the equation. The stored primary polynomial is unused.') if not polynomial else
                               ('Infinite-length outside crack: Eq. 9B.178 with the primary polynomial (x = 0 at the outside surface) and '
                                'no crack-face pressure.' if outside else
                                'Infinite-length inside crack: Eq. 9B.178 with the template primary polynomial (inside x = 0) and '
                                'crack-face pressure p added to σ0.'))}
    trace = [
        {'name': 'Thickness / inside radius', 'symbol': 't/Ri', 'value': t/r, 'unit': 'ratio', 'reference': 'Geometry; Table 9B.10 axis'},
        {'name': 'Relative crack depth', 'symbol': 'a/t', 'value': a/t, 'unit': 'ratio', 'reference': 'Geometry; Table 9B.10 axis'},
        {'name': 'Primary crack-face pressure', 'symbol': 'pc', 'value': loading['crack_face_pressure'], 'unit': loading['pressure_unit'],
         'reference': ('none: outside-surface crack' if outside else '9B.176 (already included in primary SIF)') if not polynomial else
                      ('none: outside-surface crack' if outside else '9B.178 (added to σ0)')},
    ]
    if heavy:
        trace += [{'name': 'Heavy-wall reference-stress geometry factor', 'symbol': 'F_ref', 'value': reference['f_ref'], 'unit': 'ratio',
                   'reference': 'Table 9C.1 (a/c column read as a/t); bilinear interpolation'}]
    else:
        trace += [
            {'name': 'Primary membrane stress', 'symbol': 'Pm', 'value': reference['pm']*stress_factor, 'unit': stress_unit,
             'reference': '9C.4' if polynomial else '9C.48'},
            {'name': 'Primary bending stress', 'symbol': 'Pb', 'value': reference['pb']*stress_factor, 'unit': stress_unit,
             'reference': '9C.5' if polynomial else ('9C.50 (outside, Pb = -p/2)' if outside else '9C.49')},
            {'name': 'Surface correction factor', 'symbol': 'Ms', 'value': reference['ms'], 'unit': 'ratio', 'reference': '9C.65, 1/(1 − a/t)'}]
    trace += [
        {'name': 'Reference stress', 'symbol': 'σref', 'value': ref*stress_factor, 'unit': stress_unit,
         'reference': '9C.124, heavy-wall F_ref·p (Table 9C.1)' if heavy else '9C.64, infinite-length longitudinal crack'},
        {'name': 'Load ratio', 'symbol': 'Lr', 'value': lr, 'unit': 'ratio', 'reference': 'σref / σys'},
        {'name': 'Resolved fracture toughness', 'symbol': 'Kmat', 'value': values['toughness']*factor,
         'unit': 'MPa√m' if si else 'ksi√in', 'reference': material.get('equation', material['source'])}]
    lookup = solved['g_lookup']
    provenance = {'mode': 'table_9b_10', 'method': method, 'surface': example['surface'], 'table': '9B.10',
                  'source': f"Supplied API 579-1/ASME FFS-1:2021 Table 9B.10 (PDF 595–596), {example['surface']}-surface G0–G4; bilinear interpolation "
                            'in t/Ri and a/t (project choice); publication status unverified.',
                  'verification': 'transcribed_pending_review', 'entered_by': 'Automatic table lookup',
                  'geometry': {'t_over_ri': t/r, 'a_over_t': a/t}, 'g': g, 'table_lookup': lookup}
    clauses = '9B.5.5 Eq. 9B.178 and 9C.5.5' if polynomial else '9B.5.4 Eq. 9B.176 and 9C.5.4'
    source = (f'Infinite-length longitudinal crack {method}/R{method[1:]}: supplied API 579-1/ASME FFS-1:2021 {clauses} '
              f"(PDF 547–548, 787{', 799, 805' if heavy else ''}); Table 9B.10 (PDF 595–596). Starting input template: {example['source']}")
    payload = {'request': request_record(request), 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
               'coefficients': {k: v for k, v in provenance.items() if k != 'table_lookup'}, 'material': material,
               'stress_profiles': profiles, 'primary_loading': loading, 'infinite_length_solution': reference}
    result = {
        'status': 'partial', 'disposition': 'not_evaluated', 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
        'points': points, 'trace': trace, 'lr': lr, 'sif_unit': 'MPa√m' if si else 'ksi√in', 'source': source,
        'coefficient_source': provenance['source'], 'coefficient_provenance': provenance, 'method': method,
        'crack_length': 'infinite', 'reference_stress_basis': reference.get('note') or
            ('Eq. 9C.64 with Pm/Pb from Eqs. 9C.4/9C.5 (9C.5.5).' if polynomial else
             f"Eq. 9C.64 with Pm = p·Ri/t (9C.48), Pb = {'-p/2 (9C.50)' if outside else 'p/2 (9C.49)'}, Ms = 1/(1 − a/t) for t/Ri < 1 (9C.5.4)."),
        'primary_loading': loading, 'material': material, 'stress_profiles': profiles,
        'infinite_length_solution': {'method': method, 'k_equation': k_equation, 'g': g, 'g_lookup': lookup,
                                     'reference_stress': {**reference, 'sigma_ref': ref*stress_factor, 'stress_unit': stress_unit,
                                                          **({'pm': reference['pm']*stress_factor, 'pb': reference['pb']*stress_factor} if 'pm' in reference else {})},
                                     'calculator_version': infinite_solution.CALCULATOR_VERSION},
        'resolved_inputs_us': {'toughness': values['toughness'], 'residual_profile': values['residual_profile'],
                               'secondary_profile': values['secondary_profile']},
        'limitations': [
            f"Infinite-length longitudinal {example['surface']}-surface crack: deepest point only (reported as the base position). The entered half-length c is not used.",
            'G0–G4 from Table 9B.10 with bilinear interpolation (project choice); the source has one flagged probable typo used as printed.',
            ('Reference stress: heavy-wall Eq. 9C.124 with Table 9C.1, whose "a/c" column is read as a/t; the change of method at t/Ri = 1 is discontinuous.' if heavy else
             'Reference stress: Eq. 9C.64 shell form' + (' at every t/Ri; the 9C.14 heavy-wall tables are pressure-only.' if polynomial else ' for t/Ri < 1; Eq. 9C.124 with Table 9C.1 applies for 1 ≤ t/Ri ≤ 3.')),
            loading['description'],
            'Secondary and residual profiles add no crack-face pressure. Negative secondary/residual SIF branches are not implemented.',
            'Code applicability and final FFS acceptance are not established; an infinite-length crack does not meet the Level 2 crack-length limit of 9.2.2(e)(1)(iv) under its literal reading.',
            'Yield strength remains supplied at assessment temperature. General weld families, material databases and reference-temperature derivation are not implemented.',
        ] + property_warnings,
    }
    characterization = characterization_record(request)
    if characterization is not None:
        result['characterization'] = characterization
    if request.fad is not None:
        result['fad'] = evaluate_fad(request, example, values, points, lr, factor)
        payload['resolved_interaction'] = [{'position': p['position'], 'xi': p['xi'], 'source': p['xi_source']}
                                          | ({'lookup': p['xi_lookup']} if 'xi_lookup' in p else {})
                                          for p in result['fad']['points']]
        if request.fad.interaction_mode == 'table_9_3':
            result['limitations'].append('Automatic ξ uses Table 9.3 from the supplied copy with unverified publication status. '
                                        'Bilinear interpolation is an explicit implementation choice pending independent review.')
        if not result['fad']['complete']:
            result['limitations'].append('The FAD calculation is incomplete: see the missing interaction inputs for each point.')
    else:
        result['limitations'].append('Current-input FAD calculation was not requested.')
    result['applicability'] = evaluate_applicability(request, result)
    payload['applicability'] = result['applicability']
    result['input_hash'] = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return result


def _calculate_circumferential(request, example, values, material, profiles, property_warnings):
    """KCSCCL1/2 (360°) or KCSCCE1/2 (semi-elliptical) with RCSCCL1/2 or RCSCCE1/2: deepest point (base) and the governing tip (edge)."""
    si = request.inputs.unit_system == 'SI'
    option = request.circumferential
    spec = circumferential_spec(request, values)
    solved = circumferential_solution.circumferential(spec)
    reference = solved['reference_stress']
    a, t = request.inputs.depth, request.inputs.thickness
    sf = MPA_PER_PSI if si else 1.0
    secondary = [v*sf for v in values['secondary_profile']]
    k_display = 1.0 if si else 0.001            # calculator psi√in → engine ksi√in; MPa√m unchanged
    factor = MPA_ROOT_M_PER_PSI_ROOT_IN if si else 0.001
    length_us = 1/25.4 if si else 1.0

    def engine_point(pt, position):
        ks = secondary_k(pt, secondary, a, t, solved['q'], si)
        if not math.isfinite(ks):
            raise ValueError('Inputs exceed the supported numerical range.')
        g = pt['g']
        return {'position': position, 'angle': 90 if pt['position'] == 'deepest' else (0 if pt['position'] == 'tip_0' else 180),
                'location': 'deepest_point' if pt['position'] == 'deepest' else 'surface_point', 'crack_front_point': pt['position'],
                'fad_length': pt['fad_length']*length_us, 'gi': [g[f'G{i}'] for i in range(5)],
                **({'g_bending': [g['G5'], g['G6']]} if 'G5' in g else {}),
                'kp': pt['kp']*k_display, 'k_residual': pt['k_residual']*k_display, 'k_secondary': ks*k_display,
                'k_sr': (pt['k_residual'] + ks)*k_display}

    by_name = {pt['position']: pt for pt in solved['points']}
    base = engine_point(by_name['deepest'], 'base')
    lr = solved['lr']
    if option.shape == '360':
        candidates = [[base]]
    else:
        candidates = [[base, engine_point(by_name[tip], 'edge')] for tip in ('tip_0', 'tip_pi')]
    fad = None
    points = candidates[0]
    if request.fad is not None:
        evaluated = [evaluate_fad(request, example, values, c, lr, factor) for c in candidates]
        pick = 0
        if len(candidates) == 2:
            krs = [next(p['kr'] for p in e['points'] if p['position'] == 'edge') for e in evaluated]
            if None not in krs:
                pick = 1 if krs[1] > krs[0] + 1e-12 else 0
            else:
                pick = 1 if candidates[1][1]['kp'] + candidates[1][1]['k_sr'] > candidates[0][1]['kp'] + candidates[0][1]['k_sr'] + 1e-15 else 0
        points, fad = candidates[pick], evaluated[pick]
    elif len(candidates) == 2 and candidates[1][1]['kp'] > candidates[0][1]['kp'] + 1e-15:
        points = candidates[1]
    edge_tip = points[1]['crack_front_point'] if len(points) > 1 else None
    stress_unit, k_unit, length_unit = solved['stress_unit'], ('MPa√m' if si else 'ksi√in'), solved['length_unit']
    trace_scale = 1.0 if si else 0.001
    method = solved['solution'].split(' / ')[0]
    reference_method = solved['solution'].split(' / ')[1]
    polynomial = option.loading == 'polynomial'
    loading = {'surface': option.surface, 'crack_orientation': 'circumferential', 'stress_coordinate': 'crack_surface_x_over_t',
               'crack_face_pressure': spec.crack_face_pressure if polynomial else (request.inputs.pressure if option.surface == 'inside' else 0.0),
               'pressure_unit': stress_unit, 'equation': solved['k_equation'],
               'description': ('Circumferential crack under pressure' + (', axial force and net-section moment' if option.shape == '360' else ' and axial force')
                               + f" (Eq. {solved['k_equation']}); crack-face pressure is included for an inside crack. The template's hoop polynomial is not used."
                               if not polynomial else
                               f"Circumferential crack: Eq. {solved['k_equation']} with the entered axial stress polynomial (x from the cracked surface)"
                               + (', net-section bending σ5/σ6 from Mx/My' if option.shape != '360' else '')
                               + ' and crack-face pressure p for an inside crack. The template\'s hoop polynomial is not used.')}
    trace = [
        {'name': 'Thickness / inside radius', 'symbol': 't/Ri', 'value': solved['t_over_ri'], 'unit': 'ratio',
         'reference': 'Geometry; Table 9B.11 axis' if option.shape == '360' else 'Geometry; Tables 9B.14/9B.15 axis'},
        {'name': 'Relative crack depth', 'symbol': 'a/t', 'value': solved['a_over_t'], 'unit': 'ratio', 'reference': 'Geometry'}]
    if option.shape != '360':
        trace += [{'name': 'Aspect ratio', 'symbol': 'a/c', 'value': solved['a_over_c'], 'unit': 'ratio', 'reference': 'Tables 9B.14/9B.15 axis'},
                  {'name': 'Shape factor', 'symbol': 'Q', 'value': solved['q'], 'unit': 'ratio', 'reference': 'Eq. 9B.15'}]
    for key, name, symbol, eq in (('sigma_ml', 'Axial membrane stress', 'σml', '9C.74 / 9C.88'), ('sigma_mc', 'Hoop membrane stress', 'σmc', '9C.75 / 9C.89'),
                                  ('pm', 'Primary membrane stress', 'Pm', '9C.4'), ('pb', 'Primary bending stress', 'Pb', '9C.5 / EDR-C24'),
                                  ('pm_eq', 'Equivalent membrane stress', 'Pm,eq', '9C.90'), ('z', 'Net-section factor', 'Z', '9C.91 / 9C.79'),
                                  ('u', 'Reference-stress factor', 'U', '9C.69 / 9C.99'), ('moment_term', 'Net-section moment term', 'σM', solved['reference_stress'].get('moment_equation', ''))):
        if key in reference:
            ratio = key in ('z', 'u')
            trace.append({'name': name, 'symbol': symbol, 'value': reference[key]*(1 if ratio else trace_scale), 'unit': 'ratio' if ratio else ('MPa' if si else 'ksi'),
                          'reference': eq})
    trace += [
        {'name': 'Reference stress', 'symbol': 'σref', 'value': reference['sigma_ref']*trace_scale, 'unit': 'MPa' if si else 'ksi',
         'reference': ', '.join(reference['equations'][:1]) + f' ({reference_method})'},
        {'name': 'Load ratio', 'symbol': 'Lr', 'value': lr, 'unit': 'ratio', 'reference': 'σref / σys'},
        {'name': 'Resolved fracture toughness', 'symbol': 'Kmat', 'value': values['toughness']*factor, 'unit': k_unit,
         'reference': material.get('equation', material['source'])}]
    lookup = solved['coefficients'].get('table_9b_11') or solved['coefficients'].get('table_9b_14_15')
    table = lookup['table']
    provenance = {'mode': 'table_9b_11' if option.shape == '360' else 'table_9b_14_15', 'method': method, 'surface': option.surface, 'table': table,
                  'source': (f'Supplied API 579-1/ASME FFS-1:2021 Table {table} ' + ('(PDF 597–598), G0/G1; bilinear interpolation in t/Ri and a/t'
                             if option.shape == '360' else '(PDF 633–716), A0–A6 for G0, G1, G5, G6; trilinear interpolation in t/Ri, a/c and a/t')
                             + ' (project choices); publication status unverified.'),
                  'verification': 'transcribed_pending_review', 'entered_by': 'Automatic table lookup',
                  'geometry': {'t_over_ri': solved['t_over_ri'], 'a_over_t': solved['a_over_t'], 'a_over_c': solved['a_over_c']},
                  'table_lookup': lookup}
    clauses = {'KCSCCL1': ('9B.5.7', '9C.5.7'), 'KCSCCL2': ('9B.5.8', '9C.5.8'), 'KCSCCE1': ('9B.5.13', '9C.5.13'), 'KCSCCE2': ('9B.5.14', '9C.5.14')}[method]
    solution = {'method': method, 'reference_method': reference_method, 'shape': option.shape, 'surface': option.surface, 'loading': option.loading,
                'k_equation': solved['k_equation'], 'q': solved['q'], 't_over_ri': solved['t_over_ri'], 'a_over_t': solved['a_over_t'],
                'a_over_c': solved['a_over_c'], 'stresses': solved['stresses'], 'reference_stress': reference, 'lr': lr,
                'stress_unit': stress_unit, 'length_unit': length_unit, 'k_unit': solved['k_unit'],
                'points': [{'position': pt['position'], 'beta': pt['beta'], 'g': pt['g'], 'kp': pt['kp'], 'k_residual': pt['k_residual'],
                            'k_secondary': secondary_k(pt, secondary, a, t, solved['q'], si)} for pt in solved['points']],
                'edge_tip': edge_tip, 'notes': solved['notes'], 'clauses': list(clauses),
                'calculator_version': circumferential_solution.CALCULATOR_VERSION}
    payload = {'request': request_record(request), 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
               'coefficients': {k: v for k, v in provenance.items() if k != 'table_lookup'}, 'material': material,
               'stress_profiles': profiles, 'primary_loading': loading, 'circumferential_solution': solution}
    result = {
        'status': 'partial', 'disposition': 'not_evaluated', 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
        'points': points, 'trace': trace, 'lr': lr, 'sif_unit': k_unit,
        'source': (f'Circumferential surface crack {method}/{reference_method}: supplied API 579-1/ASME FFS-1:2021 {clauses[0]} and {clauses[1]} '
                   f"(PDF {', '.join(str(p) for p in solved['source_pdf_pages'])}). Starting input template: {example['source']}"),
        'coefficient_source': provenance['source'], 'coefficient_provenance': provenance, 'method': method, 'crack_orientation': 'circumferential',
        'reference_stress_basis': f"{reference_method}: Eqs. {', '.join(reference['equations'])}.",
        'primary_loading': loading, 'material': material, 'stress_profiles': profiles,
        'circumferential_solution': solution,
        'resolved_inputs_us': {'toughness': values['toughness'], 'residual_profile': values['residual_profile'],
                               'secondary_profile': values['secondary_profile']},
        'limitations': [
            ('360° circumferential crack: deepest point only (reported as the base position). The entered half-length c is not used.'
             if option.shape == '360' else
             'Semi-elliptical circumferential crack: the deepest point (base) and the governing surface tip (edge) of φ = 0 and φ = π; '
             'both tips are recorded. G5/G6 at φ = π use net-section bending symmetry (register EDR-C28).'),
            f'Influence coefficients from Table {table} by interpolation (project choice); transcription pending independent review (EDR-B13).',
            loading['description'],
            'Residual and secondary profiles are applied as the axial stress normal to the crack plane, x from the cracked surface (EDR-C30); '
            'confirm that they represent that distribution. The weld residual-profile methods are for longitudinal flaws and are not available.',
            'The template\'s A0/A1 coefficients and hoop stress polynomial are not used (EDR-C29).',
            'Code applicability and final FFS acceptance are not established.',
        ] + solved['notes'][:1] + property_warnings,
    }
    characterization = characterization_record(request)
    if characterization is not None:
        result['characterization'] = characterization
    if fad is not None:
        result['fad'] = fad
        payload['resolved_interaction'] = [{'position': p['position'], 'xi': p['xi'], 'source': p['xi_source']}
                                          | ({'lookup': p['xi_lookup']} if 'xi_lookup' in p else {})
                                          for p in fad['points']]
        if request.fad.interaction_mode == 'table_9_3':
            result['limitations'].append('Automatic ξ uses Table 9.3 from the supplied copy with unverified publication status. '
                                        'Bilinear interpolation is an explicit implementation choice pending independent review.')
        if not fad['complete']:
            result['limitations'].append('The FAD calculation is incomplete: see the missing interaction inputs for each point.')
    else:
        result['limitations'].append('Current-input FAD calculation was not requested.')
    if request.lbb is not None:                                       # 0.99.20 (EDR-H59): circumferential leak-before-break
        result['lbb'] = circumferential_lbb_block(request, values, result)
        payload['lbb'] = {k: v for k, v in result['lbb'].items() if k != 'through_wall_lbb_flaw'}
    result['applicability'] = evaluate_applicability(request, result)
    payload['applicability'] = result['applicability']
    result['input_hash'] = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return result


SPHERE_POSITIONS = {'deepest': ('base', 90, 'deepest_point'), 'surface': ('edge', 0, 'surface_point'),
                    'inside_surface': ('base', None, 'inside_surface'), 'outside_surface': ('edge', None, 'outside_surface')}


def _calculate_sphere(request, example, values, material, profiles, property_warnings):
    """KSTC/RSTC, KSSCCL1/2 with RSSCCL1/2 or KSSCCE1/2 with RSSCCE1/2 in a spherical shell (Annex 9B.6 / 9C.6)."""
    si = request.inputs.unit_system == 'SI'
    option = request.sphere
    tw = option.shape == 'through_wall'
    spec = sphere_spec(request, values)
    solved = sphere_solution.sphere(spec)
    reference = solved['reference_stress']
    i = request.inputs
    sf = MPA_PER_PSI if si else 1.0
    secondary = [v*sf for v in values['secondary_profile']]
    k_display = 1.0 if si else 0.001
    factor = MPA_ROOT_M_PER_PSI_ROOT_IN if si else 0.001
    length_us = 1/25.4 if si else 1.0
    points = []
    for pt in solved['points']:
        ks = sphere_secondary_k(pt, secondary, i.depth, i.thickness, i.half_length, solved['q'], si, tw)
        if not math.isfinite(ks):
            raise ValueError('Inputs exceed the supported numerical range.')
        position, angle, location = SPHERE_POSITIONS[pt['position']]
        g = pt['g']
        points.append({'position': position, 'angle': angle, 'location': location, 'crack_front_point': pt['position'],
                       'fad_length': pt['fad_length']*length_us,
                       'gi': [g['G0'], g['G1'], g['Gp']] if tw else [g[f'G{k}'] for k in range(5)],
                       'kp': pt['kp']*k_display, 'k_residual': pt['k_residual']*k_display, 'k_secondary': ks*k_display,
                       'k_sr': (pt['k_residual'] + ks)*k_display})
    lr = solved['lr']
    method, reference_method = solved['solution'].split(' / ')
    stress_unit = solved['stress_unit']
    trace_scale = 1.0 if si else 0.001
    k_unit = 'MPa√m' if si else 'ksi√in'
    pressure_form = option.loading == 'pressure'
    cracked = 'through' if tw else option.surface
    loading = {'surface': 'through_wall' if tw else option.surface, 'component': 'sphere', 'stress_coordinate': 'crack_surface_x_over_t',
               'crack_face_pressure': spec.crack_face_pressure if not pressure_form else (i.pressure if (tw or option.surface == 'inside') else 0.0),
               'pressure_unit': stress_unit, 'equation': solved['k_equation'],
               'description': (f"Sphere crack under internal pressure (Eq. {solved['k_equation']}); crack-face pressure is included for an inside or "
                               "through-wall crack; Pm/Pb from Eqs. 9C.109/9C.110. The template's cylinder hoop polynomial is not used." if pressure_form else
                               f"Sphere crack: Eq. {solved['k_equation']} with the entered "
                               + ('membrane and bending stresses' if tw else 'stress polynomial (x from the cracked surface)')
                               + ' and crack-face pressure p for an inside or through-wall crack. The template\'s cylinder hoop polynomial is not used.')}
    trace = [{'name': 'Thickness / inside radius', 'symbol': 't/Ri', 'value': solved['t_over_ri'], 'unit': 'ratio',
              'reference': 'Geometry; ' + ('Tables 9B.16/9B.17' if tw else 'Table 9B.18' if option.shape == '360' else 'Tables 9B.19/9B.20') + ' axis'}]
    if not tw:
        trace.append({'name': 'Relative crack depth', 'symbol': 'a/t', 'value': solved['a_over_t'], 'unit': 'ratio', 'reference': 'Geometry'})
    if option.shape == 'semi_elliptical':
        trace += [{'name': 'Aspect ratio', 'symbol': 'a/c', 'value': solved['a_over_c'], 'unit': 'ratio', 'reference': 'Tables 9B.19/9B.20 axis'},
                  {'name': 'Shape factor', 'symbol': 'Q', 'value': solved['q'], 'unit': 'ratio', 'reference': 'Eq. 9B.15'}]
    for key, name, symbol, eq in (('pm', 'Primary membrane stress', 'Pm', '9C.109' if pressure_form else '9C.4'),
                                  ('pb', 'Primary bending stress', 'Pb', '9C.110' if pressure_form else '9C.5'),
                                  ('lambda', 'Shell parameter', 'λ', '9C.7'), ('lambda_a', 'Shell parameter (crack depth)', 'λa', '9C.19'),
                                  ('mt', 'Bulging factor (sphere)', 'Mt', '9C.15'), ('ms', 'Surface correction factor', 'Ms', '9C.18' if option.shape == 'semi_elliptical' else '9C.65'),
                                  ('g', 'Bending factor', 'g', '9C.32')):
        if key in reference:
            ratio = key not in ('pm', 'pb')
            trace.append({'name': name, 'symbol': symbol, 'value': reference[key]*(1 if ratio else trace_scale),
                          'unit': 'ratio' if ratio else ('MPa' if si else 'ksi'), 'reference': eq})
    trace += [{'name': 'Reference stress', 'symbol': 'σref', 'value': reference['sigma_ref']*trace_scale, 'unit': 'MPa' if si else 'ksi',
               'reference': reference['equations'][0] + f' ({reference_method})'},
              {'name': 'Load ratio', 'symbol': 'Lr', 'value': lr, 'unit': 'ratio', 'reference': 'σref / σys'},
              {'name': 'Resolved fracture toughness', 'symbol': 'Kmat', 'value': values['toughness']*factor, 'unit': k_unit,
               'reference': material.get('equation', material['source'])}]
    lookup = next(iter(solved['coefficients'].values()))
    tables = 'Tables 9B.16/9B.17' if tw else 'Table 9B.18' if option.shape == '360' else f"Table {lookup['table']}"
    provenance = {'mode': 'sphere_tables', 'method': method, 'surface': cracked, 'table': tables.replace('Tables ', '').replace('Table ', ''),
                  'source': (f'Supplied API 579-1/ASME FFS-1:2021 {tables} (PDF ' + ('717–718' if tw else '719–720' if option.shape == '360' else '721–740')
                             + '); interpolation as recorded (project choice, EDR-B14); publication status unverified.'),
                  'verification': 'transcribed_pending_review', 'entered_by': 'Automatic table lookup',
                  'geometry': {k: v for k, v in (('t_over_ri', solved['t_over_ri']), ('a_over_t', solved['a_over_t']), ('a_over_c', solved['a_over_c'])) if v is not None},
                  'table_lookup': lookup}
    clauses = {'KSTC': ('9B.6.1', '9C.6.1'), 'KSSCCL1': ('9B.6.2', '9C.6.2'), 'KSSCCL2': ('9B.6.3', '9C.6.3'),
               'KSSCCE1': ('9B.6.5', '9C.6.5'), 'KSSCCE2': ('9B.6.6', '9C.6.6')}[method]
    solution = {'method': method, 'reference_method': reference_method, 'shape': option.shape, 'surface': cracked, 'loading': option.loading,
                'k_equation': solved['k_equation'], 'q': solved['q'], 't_over_ri': solved['t_over_ri'], 'a_over_t': solved['a_over_t'],
                'a_over_c': solved['a_over_c'], 'reference_stress': reference, 'lr': lr, 'stress_unit': stress_unit,
                'length_unit': solved['length_unit'], 'k_unit': solved['k_unit'],
                'points': [{'position': pt['position'], 'g': pt['g'], 'kp': pt['kp'], 'k_residual': pt['k_residual']} for pt in solved['points']],
                'notes': solved['notes'], 'clauses': list(clauses), 'calculator_version': sphere_solution.CALCULATOR_VERSION}
    payload = {'request': request_record(request), 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
               'coefficients': {k: v for k, v in provenance.items() if k != 'table_lookup'}, 'material': material,
               'stress_profiles': profiles, 'primary_loading': loading, 'sphere_solution': solution}
    result = {
        'status': 'partial', 'disposition': 'not_evaluated', 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
        'points': points, 'trace': trace, 'lr': lr, 'sif_unit': k_unit,
        'source': (f'Sphere crack {method}/{reference_method}: supplied API 579-1/ASME FFS-1:2021 {clauses[0]} and {clauses[1]} '
                   f"(PDF {', '.join(str(p) for p in solved['source_pdf_pages'][:9])}). Starting input template: {example['source']}"),
        'coefficient_source': provenance['source'], 'coefficient_provenance': provenance, 'method': method, 'component_geometry': 'sphere',
        'reference_stress_basis': f"{reference_method}: Eqs. {', '.join(reference['equations'])}.",
        'primary_loading': loading, 'material': material, 'stress_profiles': profiles, 'sphere_solution': solution,
        'resolved_inputs_us': {'toughness': values['toughness'], 'residual_profile': values['residual_profile'],
                               'secondary_profile': values['secondary_profile']},
        'limitations': [
            ('Through-wall crack in a sphere: K and FAD at the inside surface (base) and the outside surface (edge); the entered depth a is not used. '
             'λ is limited per t/Ri row (register EDR-C36).' if tw else
             '360° crack in a sphere: deepest point only (base); the entered half-length c is not used.' if option.shape == '360' else
             'Semi-elliptical crack in a sphere: deepest point (base) and surface point (edge); K(φ) = K(π − φ).'),
            f'Influence coefficients from {tables} by interpolation (project choice); transcription pending independent review (EDR-B14).',
            loading['description'],
            'Residual and secondary profiles are applied as the stress normal to the crack plane, x from the cracked surface (EDR-C41). '
            'The cylinder weld residual-profile methods are not available for spheres.',
            'The template\'s A0/A1 coefficients and cylinder hoop polynomial are not used (EDR-C40).',
            'No published worked example exists for these sphere solutions; the pressure forms are checked against the thick-sphere Lamé stress.',
            'Code applicability and final FFS acceptance are not established.',
        ] + property_warnings,
    }
    characterization = characterization_record(request)
    if characterization is not None:
        result['characterization'] = characterization
    if request.fad is not None:
        result['fad'] = evaluate_fad(request, example, values, points, lr, factor)
        payload['resolved_interaction'] = [{'position': p['position'], 'xi': p['xi'], 'source': p['xi_source']}
                                          | ({'lookup': p['xi_lookup']} if 'xi_lookup' in p else {})
                                          for p in result['fad']['points']]
        if request.fad.interaction_mode == 'table_9_3':
            result['limitations'].append('Automatic ξ uses Table 9.3 from the supplied copy with unverified publication status. '
                                        'Bilinear interpolation is an explicit implementation choice pending independent review.')
        if not result['fad']['complete']:
            result['limitations'].append('The FAD calculation is incomplete: see the missing interaction inputs for each point.')
    else:
        result['limitations'].append('Current-input FAD calculation was not requested.')
    result['applicability'] = evaluate_applicability(request, result)
    payload['applicability'] = result['applicability']
    result['input_hash'] = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return result


PLATE_POSITIONS = {'tip': ('base', None, 'crack_tip'), 'deepest': ('base', 90, 'deepest_point'), 'surface': ('edge', 0, 'surface_point')}


def _calculate_arbitrary(request, example, values, material, profiles, property_warnings):
    """KPSCL2, KPSCE3, KCSCLL3, KCSCLE3, KCSCCL3, KCSCCE3, KSSCCL3, KSSCCE3 with their paired reference stresses: K = ∫h(x,a)σ(x)dx (Eq. 9B.261)
    over the entered distribution, by the 9B.14 weight-function calculator in the assessment's units (0.99.9, EDR-H48). The residual and
    secondary profiles are integrated through the same weight function at each crack-front point."""
    si = request.inputs.unit_system == 'SI'
    option = request.arbitrary
    sp = arbitrary_spec(request, values)
    solved = wf_solution.weight_function(sp)
    reference = solved['reference_stress']
    sf = MPA_PER_PSI if si else 1.0
    kf = 1/math.sqrt(1000) if si else 1.0               # calculator stress·√mm → MPa√m
    k_display = 1.0 if si else 0.001                     # psi√in → ksi√in; MPa√m unchanged
    factor = MPA_ROOT_M_PER_PSI_ROOT_IN if si else 0.001
    length_us = 1/25.4 if si else 1.0
    a, t = request.inputs.depth, request.inputs.thickness
    residual_pts = profile_points([v*sf for v in values['residual_profile']])
    secondary_pts = profile_points([v*sf for v in values['secondary_profile']])
    fw = solved['fw']
    points = []
    for pt in solved['points']:
        deepest = pt['position'] == 'deepest'
        kr = wf_solution.wf_integrate(residual_pts, a, t, pt['wf'], deepest)*fw*kf
        ks = wf_solution.wf_integrate(secondary_pts, a, t, pt['wf'], deepest)*fw*kf
        if not all(math.isfinite(v) for v in (kr, ks)):
            raise ValueError('Inputs exceed the supported numerical range.')
        pt['k_residual_route'], pt['k_secondary_route'] = kr, ks
        position, angle, location = PLATE_POSITIONS[pt['position']]
        points.append({'position': position, 'angle': angle, 'location': location, 'crack_front_point': pt['position'],
                       'fad_length': pt['fad_length']*length_us, 'gi': [pt['g0'], pt['g1'], *pt['g2_g4']],
                       'kp': pt['kp']*k_display, 'k_residual': kr*k_display, 'k_secondary': ks*k_display, 'k_sr': (kr + ks)*k_display})
    lr = solved['lr']
    method, reference_method = solved['solution'].split(' / ')
    stress_unit = solved['stress_unit']
    trace_scale = 1.0 if si else 0.001
    k_unit = 'MPa√m' if si else 'ksi√in'
    fam = option.family
    shell = not fam.startswith('plate')
    loading = {'surface': option.surface if shell else 'plate_surface', 'component': 'plate' if fam.startswith('plate') else 'sphere' if fam.startswith('sphere') else 'cylinder',
               'crack_orientation': 'circumferential' if fam.startswith('cyl_circ') else None, 'stress_coordinate': 'crack_surface_x_over_t',
               'crack_face_pressure': 0.0, 'pressure_unit': stress_unit, 'equation': '9B.261',
               'description': (f'Arbitrary through-wall stress σ(x) by the 9B.14 weight function ({len(option.stress_points)} entered points, x from the cracked surface, '
                               'piecewise linear, integrated in closed form); any crack-face pressure is part of σ(x). Pm and Pb for the reference stress are the exact '
                               'Eqs. 9C.1/9C.2 integrals of σ(x)' + ('; the assessment pressure feeds only σmc.' if fam.startswith('cyl_circ') else '.')
                               + ' Residual and secondary profiles are integrated through the same weight function.')}
    trace = [{'name': 'Relative crack depth', 'symbol': 'a/t', 'value': solved['a_over_t'], 'unit': 'ratio', 'reference': 'Geometry'}]
    if solved['a_over_c'] is not None:
        trace += [{'name': 'Aspect ratio', 'symbol': 'a/c', 'value': solved['a_over_c'], 'unit': 'ratio', 'reference': 'Geometry'},
                  {'name': 'Shape factor', 'symbol': 'Q', 'value': solved['q'], 'unit': 'ratio', 'reference': 'Eqs. 9B.15/9B.16'}]
    if fam == 'plate_semi':
        trace.append({'name': 'Finite-width factor', 'symbol': 'fw', 'value': fw, 'unit': 'ratio', 'reference': 'Eq. 9B.48 (Eq. 9B.19)'})
    trace += [{'name': 'Primary membrane stress', 'symbol': 'Pm', 'value': solved['pm']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': 'Eq. 9C.1 of σ(x)'},
              {'name': 'Primary bending stress', 'symbol': 'Pb', 'value': solved['pb']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': 'Eq. 9C.2 of σ(x)'},
              {'name': 'Reference stress', 'symbol': 'σref', 'value': reference['sigma_ref']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': reference['branch']},
              {'name': 'Load ratio', 'symbol': 'Lr', 'value': lr, 'unit': 'ratio', 'reference': 'σref / σys'},
              {'name': 'Resolved fracture toughness', 'symbol': 'Kmat', 'value': values['toughness']*factor, 'unit': k_unit, 'reference': material.get('equation', material['source'])}]
    lookups = {k: v for k, v in solved['coefficients'].items() if k != 'rows'}
    tables = {'plate_infinite': 'Table 9B.2 equation form', 'plate_semi': 'Table 9B.12 at t/Ri = 0' if option.plate_coefficients == 'table_9b_12' else '9B.3.6 closed form (Eqs. 9B.49–9B.70)',
              'cyl_long_infinite': 'Table 9B.10', 'cyl_long_semi': 'Table 9B.12/9B.13', 'cyl_circ_360': 'Table 9B.11', 'cyl_circ_semi': 'Tables 9B.14/9B.15',
              'sphere_360': 'Table 9B.18', 'sphere_semi': 'Tables 9B.19/9B.20'}[fam]
    provenance = {'mode': 'weight_function', 'method': method, 'surface': option.surface if shell else 'plate_surface', 'table': f'9B.14 weight function with G0/G1 from {tables}',
                  'source': f'Supplied API 579-1/ASME FFS-1:2021 9B.14 (Eqs. 9B.261–9B.272) with G0/G1 from {tables}; closed-form piecewise-linear integration (EDR-C71); publication status unverified.',
                  'verification': 'transcribed_pending_review', 'entered_by': 'Automatic',
                  'geometry': {k: v for k, v in (('a_over_t', solved['a_over_t']), ('a_over_c', solved['a_over_c'])) if v is not None}, 'table_lookup': lookups}
    clauses = solved['clause'].split(' / ')
    solution = {'method': method, 'reference_method': reference_method, 'family': fam, 'surface': option.surface, 'clause': solved['clause'],
                'k_equation': '9B.261', 'q': solved['q'], 'fw': fw, 'a_over_t': solved['a_over_t'], 'a_over_c': solved['a_over_c'],
                'pm': solved['pm']*trace_scale, 'pb': solved['pb']*trace_scale, 'stress_points': [list(p) for p in option.stress_points],
                'reference_stress': {**reference, 'stress_unit': stress_unit, **{k: reference[k]*trace_scale for k in ('pm', 'pb', 'sigma_ref', 'sigma_mc', 'sigma_m_eq') if k in reference}},
                'lr': lr, 'stress_unit': stress_unit, 'length_unit': solved['length_unit'], 'k_unit': solved['k_unit'],
                'points': [{'position': pt['position'], 'g0': pt['g0'], 'g1': pt['g1'], 'g2_g4': pt['g2_g4'], 'wf': pt['wf'], 'kp': pt['kp'],
                            'k_residual': pt['k_residual_route'], 'k_secondary': pt['k_secondary_route']} for pt in solved['points']],
                'profile_segments': 2000, 'notes': solved['notes'], 'clauses': clauses, 'calculator_version': wf_solution.CALCULATOR_VERSION}
    payload = {'request': request_record(request), 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
               'coefficients': {k: v for k, v in provenance.items() if k != 'table_lookup'}, 'material': material,
               'stress_profiles': profiles, 'primary_loading': loading, 'arbitrary_solution': solution}
    full = fam.endswith('infinite') or fam.endswith('360')
    result = {
        'status': 'partial', 'disposition': 'not_evaluated', 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
        'points': points, 'trace': trace, 'lr': lr, 'sif_unit': k_unit,
        'source': (f'Arbitrary-stress solution {method}/{reference_method}: supplied API 579-1/ASME FFS-1:2021 {clauses[0]} and {clauses[1]} with 9B.14 '
                   f"(PDF {', '.join(str(p) for p in solved['source_pdf_pages'])}). Starting input template: {example['source']}"),
        'coefficient_source': provenance['source'], 'coefficient_provenance': provenance, 'method': method, 'component_geometry': 'arbitrary',
        'reference_stress_basis': f"{reference['branch']}: Eqs. {', '.join(reference['equations'])} with Pm/Pb of the entered σ(x).",
        'primary_loading': loading, 'material': material, 'stress_profiles': profiles, 'arbitrary_solution': solution,
        'resolved_inputs_us': {'toughness': values['toughness'], 'residual_profile': values['residual_profile'], 'secondary_profile': values['secondary_profile']},
        'limitations': [
            ('Infinite-length or 360° crack: deepest point only (base); the entered half-length c is not used.' if full else
             'Semi-elliptical crack: deepest point (base) and surface point (edge).'),
            loading['description'],
            'The stress distribution must come from a stress analysis of the uncracked component; the workbench does not compute it. G2–G4 follow the 9B.14.3 '
            'relations, which can differ slightly from tables that print their own G2–G4 (test_weight_function documents the bounds).',
            'Residual and secondary profiles are sampled piecewise linearly (2000 segments; exact for a uniform profile) and integrated through the weight function.',
            'The 9B.14.4 crack-front-angle forms are not used here; they remain a diagnostic in the weight-function tool (EDR-C123).',
            'Code applicability and final FFS acceptance are not established.',
        ] + property_warnings,
    }
    characterization = characterization_record(request)
    if characterization is not None:
        result['characterization'] = characterization
    if request.fad is not None:
        result['fad'] = evaluate_fad(request, example, values, points, lr, factor)
        payload['resolved_interaction'] = [{'position': p['position'], 'xi': p['xi'], 'source': p['xi_source']}
                                          | ({'lookup': p['xi_lookup']} if 'xi_lookup' in p else {})
                                          for p in result['fad']['points']]
        if request.fad.interaction_mode == 'table_9_3':
            result['limitations'].append('Automatic ξ uses Table 9.3 from the supplied copy with unverified publication status. '
                                        'Bilinear interpolation is an explicit implementation choice pending independent review.')
        if not result['fad']['complete']:
            result['limitations'].append('The FAD calculation is incomplete: see the missing interaction inputs for each point.')
    else:
        result['limitations'].append('Current-input FAD calculation was not requested.')
    result['applicability'] = evaluate_applicability(request, result)
    payload['applicability'] = result['applicability']
    result['input_hash'] = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return result


def _calculate_hole(request, example, values, material, profiles, property_warnings):
    """KPHTC1/KPHTC2 (through-wall) or KPHSC1/KPHSC2 (surface, corner) with RPHTC1/RPHTC2/RPHSC1/RPHSC2 at a hole in a plate (9B.4/9C.4), by
    the plate-with-hole calculator in the assessment's units (0.99.8, EDR-H47)."""
    si = request.inputs.unit_system == 'SI'
    option = request.hole
    through = option.shape in ('tc1', 'tc2')
    sp = hole_spec(request, values)
    solved = hole_solution.hole(sp)
    reference = solved['reference_stress']
    k_display = 1.0 if si else 0.001
    factor = MPA_ROOT_M_PER_PSI_ROOT_IN if si else 0.001
    length_us = 1/25.4 if si else 1.0
    points = []
    for pt in solved['points']:
        position, angle, location = PLATE_POSITIONS[pt['position']]
        f = pt['factors']
        gi = [f['mm'], f['mb']] if 'mb' in f else [f['mm']]
        points.append({'position': position, 'angle': angle, 'location': location, 'crack_front_point': pt['position'],
                       'fad_length': pt['fad_length']*length_us, 'gi': gi,
                       'kp': pt['kp']*k_display, 'k_residual': pt['k_residual']*k_display, 'k_secondary': pt['k_secondary']*k_display,
                       'k_sr': (pt['k_residual'] + pt['k_secondary'])*k_display})
    lr = solved['lr']
    method, reference_method = solved['solution'].split(' / ')
    stress_unit = solved['stress_unit']
    trace_scale = 1.0 if si else 0.001
    k_unit = 'MPa√m' if si else 'ksi√in'
    loading = {'surface': 'through_wall' if through else 'plate_surface', 'component': 'plate_with_hole', 'stress_coordinate': 'crack_surface_x_over_t',
               'crack_face_pressure': option.crack_face_pressure, 'pressure_unit': stress_unit, 'equation': solved['k_equation'],
               'description': (f"Crack at a hole in a plate: Eq. {solved['k_equation']} with the entered membrane" + ('' if option.shape == 'sc1' else ' and bending')
                               + ' stress' + (f' and biaxiality ratio B = {option.biaxiality:g}' if through else '')
                               + (f' and crack-face pressure {option.crack_face_pressure:g} {stress_unit}' if option.crack_face_pressure else '')
                               + f"; hole radius Rh = {option.hole_radius:g} {solved['length_unit']}"
                               + (f", plate half-width W = {option.half_width:g} {solved['length_unit']}" if option.half_width else ', wide plate (fw = 1)')
                               + f"; {'two symmetric cracks' if option.cracks == 'two' else 'one crack (Eq. 9B.120 estimate)'}."
                               + ' Residual and secondary profiles enter through their membrane equivalents (Eq. 9B.4, EDR-C76). The assessment inside radius and pressure and the template hoop polynomial are not used.')}
    trace = [{'name': 'Hole radius / thickness', 'symbol': 'Rh/t', 'value': solved['rh_over_t'], 'unit': 'ratio', 'reference': '9B.4.x.2 limits'}]
    if through:
        trace.append({'name': 'Crack length / hole radius', 'symbol': 'ζ', 'value': solved['zeta'], 'unit': 'ratio', 'reference': 'Eqs. 9B.102/9B.108, c/Rh'})
    else:
        trace += [{'name': 'Relative crack depth', 'symbol': 'a/t', 'value': solved['a_over_t'], 'unit': 'ratio', 'reference': 'Geometry'},
                  {'name': 'Aspect ratio', 'symbol': 'a/c', 'value': solved['a_over_c'], 'unit': 'ratio', 'reference': 'Geometry'},
                  {'name': 'Shape factor', 'symbol': 'Q', 'value': solved['q'], 'unit': 'ratio', 'reference': 'Eqs. 9B.15/9B.16'}]
    trace += [{'name': 'Primary membrane stress', 'symbol': 'Pm', 'value': reference['pm']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': 'σm (9B.4.x.2, strength of materials)'},
              {'name': 'Primary bending stress', 'symbol': 'Pb', 'value': reference['pb']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': 'σb' if 'mb' in solved['points'][0]['factors'] else '0 (membrane solution)'},
              {'name': 'Reference-stress α', 'symbol': 'α', 'value': reference['alpha'], 'unit': 'ratio', 'reference': reference['equations'][-1]},
              {'name': 'Reference stress', 'symbol': 'σref', 'value': reference['sigma_ref']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': reference['equations'][0] + f' ({reference_method})'},
              {'name': 'Load ratio', 'symbol': 'Lr', 'value': lr, 'unit': 'ratio', 'reference': 'σref / σys'},
              {'name': 'Resolved fracture toughness', 'symbol': 'Kmat', 'value': values['toughness']*factor, 'unit': k_unit, 'reference': material.get('equation', material['source'])}]
    tables = {'tc1': 'closed-form Eqs. 9B.97–9B.102 (F1, F2 by ζ; Mb)', 'tc2': 'closed-form Eqs. 9B.103–9B.108', 'sc1': 'closed-form Eqs. 9B.109–9B.120',
              'sc2': 'closed-form Eqs. 9B.121–9B.156 (Mm, Mb = Mm(μ)·H)'}[option.shape]
    provenance = {'mode': 'hole_solution', 'method': method, 'surface': 'through' if through else 'plate_surface', 'table': tables,
                  'source': f'Supplied API 579-1/ASME FFS-1:2021 9B.4 {tables}; project choices EDR-C75/C76/C82; publication status unverified.',
                  'verification': 'transcribed_pending_review', 'entered_by': 'Automatic',
                  'geometry': {k: v for k, v in (('rh_over_t', solved['rh_over_t']), ('zeta', solved['zeta']), ('a_over_t', solved['a_over_t']), ('a_over_c', solved['a_over_c'])) if v is not None},
                  'table_lookup': {}}
    clauses = {'tc1': ('9B.4.1', '9C.4.1'), 'tc2': ('9B.4.2', '9C.4.2'), 'sc1': ('9B.4.3', '9C.4.3'), 'sc2': ('9B.4.4', '9C.4.4')}[option.shape]
    solution = {'method': method, 'reference_method': reference_method, 'shape': option.shape, 'cracks': option.cracks, 'hole_radius': option.hole_radius,
                'half_width': option.half_width, 'biaxiality': option.biaxiality, 'k_equation': solved['k_equation'], 'q': solved['q'], 'zeta': solved['zeta'],
                'rh_over_t': solved['rh_over_t'], 'a_over_t': solved['a_over_t'], 'a_over_c': solved['a_over_c'],
                'reference_stress': {**reference, 'stress_unit': stress_unit, **{k: reference[k]*trace_scale for k in ('pm', 'pb', 'sigma_ref') if k in reference}},
                'residual_membrane': sp.residual_stress*trace_scale, 'secondary_membrane': sp.secondary_stress*trace_scale, 'lr': lr, 'stress_unit': stress_unit,
                'length_unit': solved['length_unit'], 'k_unit': solved['k_unit'],
                'points': [{'position': pt['position'], 'factors': pt['factors'], 'kp': pt['kp'], 'k_residual': pt['k_residual'], 'k_secondary': pt['k_secondary']} for pt in solved['points']],
                'notes': solved['notes'], 'limits': solved['limits'], 'clauses': list(clauses), 'calculator_version': hole_solution.CALCULATOR_VERSION}
    payload = {'request': request_record(request), 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
               'coefficients': {k: v for k, v in provenance.items() if k != 'table_lookup'}, 'material': material,
               'stress_profiles': profiles, 'primary_loading': loading, 'hole_solution': solution}
    result = {
        'status': 'partial', 'disposition': 'not_evaluated', 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
        'points': points, 'trace': trace, 'lr': lr, 'sif_unit': k_unit,
        'source': (f'Crack at a hole in a plate {method}/{reference_method}: supplied API 579-1/ASME FFS-1:2021 {clauses[0]} and {clauses[1]} '
                   f"(PDF {', '.join(str(p) for p in solved['source_pdf_pages'])}). Starting input template: {example['source']}"),
        'coefficient_source': provenance['source'], 'coefficient_provenance': provenance, 'method': method, 'component_geometry': 'hole',
        'reference_stress_basis': f"{reference_method}: Eqs. {', '.join(reference['equations'])}.",
        'primary_loading': loading, 'material': material, 'stress_profiles': profiles, 'hole_solution': solution,
        'resolved_inputs_us': {'toughness': values['toughness'], 'residual_profile': values['residual_profile'], 'secondary_profile': values['secondary_profile']},
        'limitations': [
            ('Through-wall crack at a hole: one crack-tip value (base); the entered depth a is not used; c is the crack length from the hole edge.' if through else
             'Surface or corner crack at a hole: deepest point (base) and surface point (edge); c is the crack half-length (quarter length for the corner crack).'),
            loading['description'],
            'The stresses σm and σb are strength-of-materials values for the uncracked plate (9B.4.x.2); the workbench does not compute them. Residual and secondary '
            'profiles are reduced to their membrane equivalents and applied through the membrane factor (EDR-C76).',
            'The hole is a major structural discontinuity for the Level 2 limits of 9.2.2(e)(1)(v). No published worked example exists for these solutions; '
            'checks use the Bowie limits and the printed forms (EDR-C75/C82).',
            'Code applicability and final FFS acceptance are not established.',
        ] + property_warnings,
    }
    characterization = characterization_record(request)
    if characterization is not None:
        result['characterization'] = characterization
    if request.fad is not None:
        result['fad'] = evaluate_fad(request, example, values, points, lr, factor)
        payload['resolved_interaction'] = [{'position': p['position'], 'xi': p['xi'], 'source': p['xi_source']}
                                          | ({'lookup': p['xi_lookup']} if 'xi_lookup' in p else {})
                                          for p in result['fad']['points']]
        if request.fad.interaction_mode == 'table_9_3':
            result['limitations'].append('Automatic ξ uses Table 9.3 from the supplied copy with unverified publication status. '
                                        'Bilinear interpolation is an explicit implementation choice pending independent review.')
        if not result['fad']['complete']:
            result['limitations'].append('The FAD calculation is incomplete: see the missing interaction inputs for each point.')
    else:
        result['limitations'].append('Current-input FAD calculation was not requested.')
    result['applicability'] = evaluate_applicability(request, result)
    payload['applicability'] = result['applicability']
    result['input_hash'] = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return result


def _calculate_plate(request, example, values, material, profiles, property_warnings):
    """KPTC/RPTC, KPSCL1/RPSCL1, KPSCE1/RPSCE1 or KPSCE2/RPSCE2 in a flat plate (Annex 9B.3 / 9C.3)."""
    si = request.inputs.unit_system == 'SI'
    option = request.plate
    tw = option.shape == 'through_wall'
    sp = plate_spec(request, values)
    solved = plate_solution.plate(sp)
    reference = solved['reference_stress']
    sf = MPA_PER_PSI if si else 1.0
    secondary = [v*sf for v in values['secondary_profile']]
    k_display = 1.0 if si else 0.001
    factor = MPA_ROOT_M_PER_PSI_ROOT_IN if si else 0.001
    length_us = 1/25.4 if si else 1.0
    fw = solved['coefficients'].get('fw', 1.0)
    points = []
    for pt in solved['points']:
        ks = plate_secondary_k(pt, secondary, sp, solved['q'], fw, si)
        if not math.isfinite(ks):
            raise ValueError('Inputs exceed the supported numerical range.')
        position, angle, location = PLATE_POSITIONS[pt['position']]
        g = pt['g']
        points.append({'position': position, 'angle': angle, 'location': location, 'crack_front_point': pt['position'],
                       'fad_length': pt['fad_length']*length_us,
                       'gi': [g['Mb'], g['fw'], g['psi']] if tw else [g[f'G{k}'] for k in range(5)],
                       'kp': pt['kp']*k_display, 'k_residual': pt['k_residual']*k_display, 'k_secondary': ks*k_display,
                       'k_sr': (pt['k_residual'] + ks)*k_display})
    lr = solved['lr']
    method, reference_method = solved['solution'].split(' / ')
    stress_unit = solved['stress_unit']
    trace_scale = 1.0 if si else 0.001
    k_unit = 'MPa√m' if si else 'ksi√in'
    loading = {'surface': 'through_wall' if tw else 'plate_surface', 'component': 'plate', 'stress_coordinate': 'crack_surface_x_over_t',
               'crack_face_pressure': option.crack_face_pressure, 'pressure_unit': stress_unit, 'equation': solved['k_equation'],
               'description': (f"Flat plate: Eq. {solved['k_equation']} with the entered "
                               + ('membrane and bending stresses' if option.loading == 'membrane_bending' else 'stress polynomial (x from the cracked surface)')
                               + (f' and crack-face pressure {option.crack_face_pressure:g} {stress_unit}' if option.crack_face_pressure else '')
                               + ('. The assessment inside radius is the shell radius of the 9B.3.4.2(d) modification; the pressure and the template\'s cylinder hoop polynomial are not used.'
                                  if option.shell != 'none' else '. The assessment inside radius and pressure and the template\'s cylinder hoop polynomial are not used.'))}
    trace = []
    if not tw:
        trace.append({'name': 'Relative crack depth', 'symbol': 'a/t', 'value': solved['a_over_t'], 'unit': 'ratio', 'reference': 'Geometry'})
    shell_record = solved['coefficients'].get('shell_correction')          # 0.99.6 (EDR-H45): the plate tool's options in saved assessments
    if option.shape == 'semi_elliptical':
        trace += [{'name': 'Aspect ratio', 'symbol': 'a/c', 'value': solved['a_over_c'], 'unit': 'ratio', 'reference': 'Geometry'},
                  {'name': 'Shape factor', 'symbol': 'Q', 'value': solved['q'], 'unit': 'ratio', 'reference': 'Eqs. 9B.15/9B.16'},
                  {'name': 'Finite-width factor', 'symbol': 'fw', 'value': fw, 'unit': 'ratio',
                   'reference': 'Eq. 9B.19' + ('; membrane term by Eqs. 9B.41/9B.42' if option.width_correction == 'eq_9b_41' else '') + (' (1 with the shell modification)' if shell_record else '')}]
        if shell_record:
            trace.append({'name': 'Shell surface correction (9B.3.4.2(d))', 'symbol': 'Ms', 'value': shell_record['ms'], 'unit': 'ratio',
                          'reference': '9C.18 with Mt(λa), λa by 9C.19; applied to the membrane term and to Pm'})
    for key, name, symbol, eq in (('pm', 'Primary membrane stress', 'Pm', '9C.4' if option.loading == 'polynomial' else 'σm'),
                                  ('pb', 'Primary bending stress', 'Pb', '9C.5' if option.loading == 'polynomial' else 'σb'),
                                  ('alpha', 'Reference-stress α', 'α', reference['equations'][-1] if not tw else '9C.28'), ('g', 'Bending factor', 'g', '9C.32')):
        if key in reference:
            ratio = key in ('alpha', 'g')
            trace.append({'name': name, 'symbol': symbol, 'value': reference[key]*(1 if ratio else trace_scale),
                          'unit': 'ratio' if ratio else ('MPa' if si else 'ksi'), 'reference': eq})
    trace += [{'name': 'Reference stress', 'symbol': 'σref', 'value': reference['sigma_ref']*trace_scale, 'unit': 'MPa' if si else 'ksi',
               'reference': reference['equations'][0] + f' ({reference_method})'},
              {'name': 'Load ratio', 'symbol': 'Lr', 'value': lr, 'unit': 'ratio', 'reference': 'σref / σys'},
              {'name': 'Resolved fracture toughness', 'symbol': 'Kmat', 'value': values['toughness']*factor, 'unit': k_unit,
               'reference': material.get('equation', material['source'])}]
    g_route = ('Table 9B.3 fits (Eqs. 9B.44/9B.45)' if 'table_9b_3' in solved['coefficients'] else
               'Eqs. 9B.46/9B.47 from the KPSCE1 factors (a/c < 0.2), G2–G4 by 9B.14.3' if solved['coefficients'].get('eqs_9b_46_9b_47') else
               'Table 9B.12 at t/Ri = 0 (9B.3.5.2(h))')
    tables = {'KPTC': 'closed form (Eqs. 9B.9–9B.11)', 'KPSCL1': 'Table 9B.2 equation form (Eq. 9B.13)',
              'KPSCE1': f'Newman–Raju (Eqs. 9B.17–9B.40); residual via {g_route}', 'KPSCE2': g_route}[method]
    if option.shape == 'semi_elliptical' and shell_record:
        tables += f"; shell modification 9B.3.4.2(d) ({option.shell.replace('_', ' ')}, Ms by 9C.18)"
    provenance = {'mode': 'plate_solution', 'method': method, 'surface': 'through' if tw else 'plate_surface', 'table': tables,
                  'source': f'Supplied API 579-1/ASME FFS-1:2021 {tables}; project choices EDR-B15, C42–C45; publication status unverified.',
                  'verification': 'transcribed_pending_review', 'entered_by': 'Automatic',
                  'geometry': {k: v for k, v in (('a_over_t', solved['a_over_t']), ('a_over_c', solved['a_over_c']), ('c_over_w', solved['c_over_w'])) if v is not None},
                  'table_lookup': solved['coefficients']}
    clauses = {'KPTC': ('9B.3.1', '9C.3.1'), 'KPSCL1': ('9B.3.2', '9C.3.2'), 'KPSCE1': ('9B.3.4', '9C.3.4'), 'KPSCE2': ('9B.3.5', '9C.3.5')}[method]
    solution = {'method': method, 'reference_method': reference_method, 'shape': option.shape, 'loading': option.loading, 'half_width': option.half_width,
                'k_equation': solved['k_equation'], 'q': solved['q'], 'a_over_t': solved['a_over_t'], 'a_over_c': solved['a_over_c'],
                'c_over_w': solved['c_over_w'], 'fw': fw, 'reference_stress': reference, 'lr': lr, 'stress_unit': stress_unit,
                'length_unit': solved['length_unit'], 'k_unit': solved['k_unit'],
                'points': [{'position': pt['position'], 'g': pt['g'], 'kp': pt['kp'], 'k_residual': pt['k_residual']} for pt in solved['points']],
                'notes': solved['notes'], 'clauses': list(clauses), 'calculator_version': plate_solution.CALCULATOR_VERSION,
                **({'coefficients_route': option.coefficients, 'width_correction': option.width_correction, 'shell': option.shell,
                    'g_source': g_route, 'shell_correction': shell_record} if option.shape == 'semi_elliptical' else {})}
    payload = {'request': request_record(request), 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
               'coefficients': {k: v for k, v in provenance.items() if k != 'table_lookup'}, 'material': material,
               'stress_profiles': profiles, 'primary_loading': loading, 'plate_solution': solution}
    result = {
        'status': 'partial', 'disposition': 'not_evaluated', 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
        'points': points, 'trace': trace, 'lr': lr, 'sif_unit': k_unit,
        'source': (f'Plate crack {method}/{reference_method}: supplied API 579-1/ASME FFS-1:2021 {clauses[0]} and {clauses[1]} '
                   f"(PDF {', '.join(str(p) for p in solved['source_pdf_pages'])}). Starting input template: {example['source']}"),
        'coefficient_source': provenance['source'], 'coefficient_provenance': provenance, 'method': method, 'component_geometry': 'plate',
        'reference_stress_basis': f"{reference_method}: Eqs. {', '.join(reference['equations'])}.",
        'primary_loading': loading, 'material': material, 'stress_profiles': profiles, 'plate_solution': solution,
        'resolved_inputs_us': {'toughness': values['toughness'], 'residual_profile': values['residual_profile'],
                               'secondary_profile': values['secondary_profile']},
        'limitations': [
            ('Through-wall crack in a plate: one crack-tip value (base); the entered depth a is not used.' if tw else
             'Infinite-length surface crack in a plate: deepest point only (base); c is not used.' if option.shape == 'infinite' else
             'Semi-elliptical surface crack in a plate: deepest point (base) and surface point (edge).'),
            ('Finite plate half-width W = ' + f'{option.half_width:g}' + f" {solved['length_unit']} from the crack centre line." if option.half_width else 'Infinite plate width (fw = 1).'),
            loading['description'],
            'Residual and secondary profiles are applied normal to the crack plane, x from the cracked surface (EDR-C47). The cylinder weld residual-profile methods are not available for plates.',
            'No published worked example exists for these plate solutions; checks use classical limits and Newman–Raju versus Table 9B.12.',
            'Code applicability and final FFS acceptance are not established.',
        ] + property_warnings,
    }
    characterization = characterization_record(request)
    if characterization is not None:
        result['characterization'] = characterization
    if request.fad is not None:
        result['fad'] = evaluate_fad(request, example, values, points, lr, factor)
        payload['resolved_interaction'] = [{'position': p['position'], 'xi': p['xi'], 'source': p['xi_source']}
                                          | ({'lookup': p['xi_lookup']} if 'xi_lookup' in p else {})
                                          for p in result['fad']['points']]
        if request.fad.interaction_mode == 'table_9_3':
            result['limitations'].append('Automatic ξ uses Table 9.3 from the supplied copy with unverified publication status. '
                                        'Bilinear interpolation is an explicit implementation choice pending independent review.')
        if not result['fad']['complete']:
            result['limitations'].append('The FAD calculation is incomplete: see the missing interaction inputs for each point.')
    else:
        result['limitations'].append('Current-input FAD calculation was not requested.')
    result['applicability'] = evaluate_applicability(request, result)
    payload['applicability'] = result['applicability']
    result['input_hash'] = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return result


def _calculate_embedded(request, example, values, material, profiles, property_warnings):
    """Embedded crack (KPECL, KPECE1/2 and the cylinder/sphere identifiers): the governing tip of A and B (base) and the crack end C (edge)."""
    si = request.inputs.unit_system == 'SI'
    option = request.embedded
    sp = embedded_spec(request, values)
    solved = embedded_solution.embedded(sp)
    reference = solved['reference_stress']
    k_display = 1.0 if si else 0.001
    factor = MPA_ROOT_M_PER_PSI_ROOT_IN if si else 0.001
    length_us = 1/25.4 if si else 1.0
    by_name = {pt['position']: pt for pt in solved['points']}

    def engine_point(pt, position):
        g = pt['g']
        return {'position': position, 'angle': {'A': -90, 'B': 90, 'C': 0}[pt['position']], 'location': f"point_{pt['position'].lower()}",
                'crack_front_point': pt['position'], 'fad_length': pt['fad_length']*length_us,
                'gi': [g[f'G{k}'] for k in range(5)] if 'G0' in g else [g['Mm'], g['Mb']],
                'kp': pt['kp']*k_display, 'k_residual': pt['k_residual']*k_display, 'k_secondary': pt['k_secondary']*k_display,
                'k_sr': (pt['k_residual'] + pt['k_secondary'])*k_display}

    lr = solved['lr']
    edge = [engine_point(by_name['C'], 'edge')] if 'C' in by_name else []
    candidates = [[engine_point(by_name[tip], 'base'), *edge] for tip in ('A', 'B')]
    fad = None
    pick = 0
    if request.fad is not None:
        evaluated = [evaluate_fad(request, example, values, c, lr, factor) for c in candidates]
        krs = [next(p['kr'] for p in e['points'] if p['position'] == 'base') for e in evaluated]
        if None not in krs:
            pick = 1 if krs[1] > krs[0] + 1e-12 else 0
        else:
            pick = 1 if candidates[1][0]['kp'] + candidates[1][0]['k_sr'] > candidates[0][0]['kp'] + candidates[0][0]['k_sr'] + 1e-15 else 0
        fad = evaluated[pick]
    elif candidates[1][0]['kp'] > candidates[0][0]['kp'] + 1e-15:
        pick = 1
    points = candidates[pick]
    base_tip = 'AB'[pick]
    method, reference_method = solved['solution'].split(' / ')
    stress_unit = solved['stress_unit']
    trace_scale = 1.0 if si else 0.001
    k_unit = 'MPa√m' if si else 'ksi√in'
    loading = {'surface': 'embedded', 'component': option.component, 'stress_coordinate': 'reference_surface_x_over_t',
               'crack_face_pressure': option.crack_face_pressure, 'pressure_unit': stress_unit, 'equation': solved['k_equation'],
               'description': (f"Embedded crack ({option.component}): Eq. {solved['k_equation']} with the entered "
                               + ('membrane and bending stresses (σb in tension at x = t)' if option.loading == 'membrane_bending' else 'stress polynomial (x from the reference surface)')
                               + (f' and crack-face pressure {option.crack_face_pressure:g} {stress_unit}' if option.crack_face_pressure else '')
                               + '. The template\'s cylinder hoop polynomial and the assessment pressure are not used.')}
    trace = [{'name': 'Crack-centre depth ratio', 'symbol': 'd1/t', 'value': solved['d1_over_t'], 'unit': 'ratio', 'reference': 'Geometry'},
             {'name': 'Half-height ratio', 'symbol': 'a/t', 'value': solved['a_over_t'], 'unit': 'ratio', 'reference': 'Geometry'},
             {'name': 'Half-height to nearer-surface depth', 'symbol': 'a/d1', 'value': solved['a_over_d1'], 'unit': 'ratio', 'reference': 'Tables 9B.4/9B.5 axis'}]
    if option.shape == 'elliptical':
        trace += [{'name': 'Aspect ratio', 'symbol': 'a/c', 'value': solved['a_over_c'], 'unit': 'ratio', 'reference': 'Geometry'},
                  {'name': 'Shape factor', 'symbol': 'Q', 'value': solved['q'], 'unit': 'ratio', 'reference': 'Eq. 9B.15'},
                  {'name': 'Finite-width factor', 'symbol': 'fw', 'value': solved['fw'], 'unit': 'ratio', 'reference': 'Eq. 9B.19 (1 for shells)'}]
    trace += [{'name': 'Primary membrane stress', 'symbol': 'Pm', 'value': reference['pm']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': '9C.4'},
              {'name': 'Primary bending stress at the nearer surface', 'symbol': 'Pb', 'value': reference['pb']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': '9C.5 / EDR-C50'},
              {'name': 'Ligament to the nearer surface', 'symbol': 'd', 'value': reference['d'], 'unit': solved['length_unit'], 'reference': '9C.36 / 9C.38 (EDR-C50)'},
              {'name': 'Reference-stress α', 'symbol': 'α', 'value': reference['alpha'], 'unit': 'ratio', 'reference': reference['equations'][-1]},
              {'name': 'Reference stress', 'symbol': 'σref', 'value': reference['sigma_ref']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': f'9C.35 ({reference_method})'},
              {'name': 'Load ratio', 'symbol': 'Lr', 'value': lr, 'unit': 'ratio', 'reference': 'σref / σys'},
              {'name': 'Resolved fracture toughness', 'symbol': 'Kmat', 'value': values['toughness']*factor, 'unit': k_unit,
               'reference': material.get('equation', material['source'])}]
    tables = {'KPECL': 'Table 9B.4', 'KPECE1': 'Eqs. 9B.72–9B.89 (Table 9B.5 for residual/secondary)', 'KPECE2': 'Table 9B.5'}[solved['plate_solution']]
    provenance = {'mode': 'embedded_solution', 'method': method, 'surface': 'embedded', 'table': tables,
                  'source': f'Supplied API 579-1/ASME FFS-1:2021 {tables} via {solved["plate_solution"]}; project choices EDR-A19, B16, C48–C52; publication status unverified.',
                  'verification': 'transcribed_pending_review', 'entered_by': 'Automatic',
                  'geometry': {k: v for k, v in (('d1_over_t', solved['d1_over_t']), ('a_over_t', solved['a_over_t']), ('a_over_c', solved['a_over_c'])) if v is not None},
                  'table_lookup': solved['coefficients']}
    solution = {'method': method, 'reference_method': reference_method, 'plate_solution': solved['plate_solution'], 'component': option.component,
                'orientation': option.orientation, 'shape': option.shape, 'loading': option.loading, 'd1': option.d1, 'half_width': option.half_width,
                'k_equation': solved['k_equation'], 'q': solved['q'], 'fw': solved['fw'], 'reversed_field': solved['reversed_field'],
                'd1_over_t': solved['d1_over_t'], 'a_over_t': solved['a_over_t'], 'a_over_d1': solved['a_over_d1'], 'a_over_c': solved['a_over_c'],
                'reference_stress': reference, 'lr': lr, 'stress_unit': stress_unit, 'length_unit': solved['length_unit'], 'k_unit': solved['k_unit'],
                'points': [{'position': pt['position'], 'g': pt['g'], 'factors': pt.get('factors'), 'kp': pt['kp'], 'k_residual': pt['k_residual'],
                            'k_secondary': pt['k_secondary']} for pt in solved['points']],
                'base_tip': base_tip, 'notes': solved['notes'], 'calculator_version': embedded_solution.CALCULATOR_VERSION}
    payload = {'request': request_record(request), 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
               'coefficients': {k: v for k, v in provenance.items() if k != 'table_lookup'}, 'material': material,
               'stress_profiles': profiles, 'primary_loading': loading, 'embedded_solution': solution}
    result = {
        'status': 'partial', 'disposition': 'not_evaluated', 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
        'points': points, 'trace': trace, 'lr': lr, 'sif_unit': k_unit,
        'source': (f'Embedded crack {method}/{reference_method} via {solved["plate_solution"]}: supplied API 579-1/ASME FFS-1:2021 9B.3.7–9B.3.9 and 9C.3.7–9C.3.9 '
                   f"(PDF {', '.join(str(p) for p in solved['source_pdf_pages'])}). Starting input template: {example['source']}"),
        'coefficient_source': provenance['source'], 'coefficient_provenance': provenance, 'method': method, 'component_geometry': 'embedded',
        'reference_stress_basis': f"{reference_method}: Eqs. {', '.join(reference['equations'])} (ligament to the nearer surface).",
        'primary_loading': loading, 'material': material, 'stress_profiles': profiles, 'embedded_solution': solution,
        'resolved_inputs_us': {'toughness': values['toughness'], 'residual_profile': values['residual_profile'],
                               'secondary_profile': values['secondary_profile']},
        'limitations': [
            f'Embedded crack: the governing tip of A (nearer x = 0) and B (nearer x = t) is reported as the base (here {base_tip}); both are recorded.'
            + (' The crack end C is reported as the edge.' if edge else ' The entered half-length c is not used (infinite length).'),
            'The assessment depth is the crack half-height a (crack height 2a); d1 is the depth of the crack centre from x = 0.',
            loading['description'],
            ('Cylinder or sphere: the plate solution with fw = 1 (Ri/t ≥ 5), register EDR-C48.' if option.component != 'plate' else
             f'Plate half-width W = {option.half_width:g} {solved["length_unit"]}.' if option.half_width else 'Infinite plate width.'),
            'Residual and secondary profiles are applied normal to the crack plane with x from the reference surface (EDR-C52).',
            'KPECE1 uses the Eq. 9B.86 sign reading of EDR-A19. No published worked example exists for the embedded-crack solutions.',
            'Code applicability and final FFS acceptance are not established.',
        ] + property_warnings,
    }
    characterization = characterization_record(request)
    if characterization is not None:
        result['characterization'] = characterization
    if fad is not None:
        result['fad'] = fad
        payload['resolved_interaction'] = [{'position': p['position'], 'xi': p['xi'], 'source': p['xi_source']}
                                          | ({'lookup': p['xi_lookup']} if 'xi_lookup' in p else {})
                                          for p in fad['points']]
        if request.fad.interaction_mode == 'table_9_3':
            result['limitations'].append('Automatic ξ uses Table 9.3 from the supplied copy with unverified publication status. '
                                        'Bilinear interpolation is an explicit implementation choice pending independent review.')
        if not fad['complete']:
            result['limitations'].append('The FAD calculation is incomplete: see the missing interaction inputs for each point.')
    else:
        result['limitations'].append('Current-input FAD calculation was not requested.')
    result['applicability'] = evaluate_applicability(request, result)
    payload['applicability'] = result['applicability']
    result['input_hash'] = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return result


def _calculate_nozzle(request, example, values, material, profiles, property_warnings):
    """Nozzle corner crack (KNCC1/KNCC2): the bisector point (base) and, for KNCC1, the wall-surface point (edge)."""
    si = request.inputs.unit_system == 'SI'
    option = request.nozzle
    sp = nozzle_spec(request, values)
    solved = nozzle_solution.nozzle(sp)
    reference = solved['reference_stress']
    k_display = 1.0 if si else 0.001
    factor = MPA_ROOT_M_PER_PSI_ROOT_IN if si else 0.001
    length_us = 1/25.4 if si else 1.0
    position = {'bisector': 'base', 'surface': 'edge'}
    points = [{'position': position[pt['position']], 'angle': 45 if pt['position'] == 'bisector' else 0, 'location': pt['position'],
               'crack_front_point': pt['position'], 'fad_length': pt['fad_length']*length_us,
               'gi': ([pt['factors']['mf'], pt['factors']['mb'], pt['factors']['kta']] if 'mf' in pt['factors'] else list(pt['factors']['terms'])),
               'kp': pt['kp']*k_display, 'k_residual': pt['k_residual']*k_display, 'k_secondary': pt['k_secondary']*k_display,
               'k_sr': (pt['k_residual'] + pt['k_secondary'])*k_display} for pt in solved['points']]
    lr = solved['lr']
    fad = evaluate_fad(request, example, values, points, lr, factor) if request.fad is not None else None
    method, reference_method = solved['solution'].split(' / ')
    stress_unit = solved['stress_unit']
    trace_scale = 1.0 if si else 0.001
    k_unit = 'MPa√m' if si else 'ksi√in'
    membrane = option.loading == 'membrane'
    loading = {'surface': 'corner', 'component': 'nozzle', 'shell': option.shell, 'stress_coordinate': 'corner_membrane' if membrane else 'corner_bisector_x',
               'crack_face_pressure': option.crack_face_pressure, 'pressure_unit': stress_unit, 'equation': solved['k_equation'],
               'description': ((f'Nozzle corner crack: Eq. 9B.216 with σnom = {option.nominal_stress:g} {stress_unit} and ktn = {option.scf:g}' if membrane else
                                'Nozzle corner crack: Eq. 9B.224 with the entered cubic stress along the bisector (x from the corner, Eq. 9B.225)')
                               + (f' and crack-face pressure {option.crack_face_pressure:g} {stress_unit}' if option.crack_face_pressure else '')
                               + ". The template's cylinder hoop polynomial and the assessment pressure are not used.")}
    trace = [{'name': 'Crack radius to shell thickness', 'symbol': 'a/t', 'value': solved['a_over_t'], 'unit': 'ratio', 'reference': 'Geometry'},
             {'name': 'Crack radius to nozzle thickness', 'symbol': 'a/tn', 'value': solved['a_over_tn'], 'unit': 'ratio', 'reference': 'Geometry'}]
    if membrane:
        f = solved['points'][0]['factors']
        trace += [{'name': 'Shell-type exponent', 'symbol': 'B', 'value': f['b'], 'unit': 'ratio', 'reference': f"Eq. {nozzle_solution.B_EQUATION[option.shell]}"},
                  {'name': 'Stress concentration factor', 'symbol': 'ktn', 'value': option.scf, 'unit': 'ratio', 'reference': 'Eq. 9B.223 (entered)'}]
    trace += [{'name': 'Nozzle inside radius', 'symbol': 'rn', 'value': reference['rn'], 'unit': solved['length_unit'], 'reference': 'Eq. 9C.113'},
              {'name': 'Reinforcement length', 'symbol': 'q', 'value': reference['q'], 'unit': solved['length_unit'], 'reference': 'Eq. 9C.112'},
              {'name': 'Primary membrane stress', 'symbol': 'Pm', 'value': reference['pm']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': reference['pm_basis']},
              {'name': 'Reference stress', 'symbol': 'σref', 'value': reference['sigma_ref']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': f'9C.111 ({reference_method})'},
              {'name': 'Load ratio', 'symbol': 'Lr', 'value': lr, 'unit': 'ratio', 'reference': 'σref / σys'},
              {'name': 'Resolved fracture toughness', 'symbol': 'Kmat', 'value': values['toughness']*factor, 'unit': k_unit,
               'reference': material.get('equation', material['source'])}]
    equations = 'Eqs. 9B.216–9B.222' if membrane else 'Eqs. 9B.224/9B.225'
    provenance = {'mode': 'nozzle_solution', 'method': method, 'surface': 'corner', 'table': equations,
                  'source': f'Supplied API 579-1/ASME FFS-1:2021 {equations} and 9C.111–9C.113; project choices EDR-C53–C57; publication status unverified.',
                  'verification': 'transcribed_pending_review', 'entered_by': 'Automatic',
                  'geometry': {'a_over_t': solved['a_over_t'], 'a_over_tn': solved['a_over_tn']}}
    solution = {'method': method, 'reference_method': reference_method, 'shell': option.shell, 'loading': option.loading,
                'nozzle_thickness': option.nozzle_thickness, 'nozzle_diameter': option.nozzle_diameter, 'nominal_stress': option.nominal_stress,
                'scf': option.scf, 'k_equation': solved['k_equation'], 'a_over_t': solved['a_over_t'], 'a_over_tn': solved['a_over_tn'],
                'reference_stress': reference, 'lr': lr, 'stress_unit': stress_unit, 'length_unit': solved['length_unit'], 'k_unit': solved['k_unit'],
                'residual': sp.residual_stress if membrane else sp.residual_profile, 'secondary': sp.secondary_stress if membrane else sp.secondary_profile,
                'residual_mapping': sp.residual_mapping,
                'points': [{'position': pt['position'], 'factors': pt['factors'], 'kp': pt['kp'], 'k_residual': pt['k_residual'],
                            'k_secondary': pt['k_secondary']} for pt in solved['points']],
                'notes': solved['notes'], 'calculator_version': nozzle_solution.CALCULATOR_VERSION}
    payload = {'request': request_record(request), 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
               'coefficients': provenance, 'material': material, 'stress_profiles': profiles, 'primary_loading': loading, 'nozzle_solution': solution}
    result = {
        'status': 'partial', 'disposition': 'not_evaluated', 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
        'points': points, 'trace': trace, 'lr': lr, 'sif_unit': k_unit,
        'source': (f'Nozzle corner crack {method}/{reference_method}: supplied API 579-1/ASME FFS-1:2021 9B.8 and 9C.8 '
                   f"(PDF {', '.join(str(p) for p in solved['source_pdf_pages'])}). Starting input template: {example['source']}"),
        'coefficient_source': provenance['source'], 'coefficient_provenance': provenance, 'method': method, 'component_geometry': 'nozzle',
        'reference_stress_basis': f"{reference_method}: Eqs. {', '.join(reference['equations'])} (Pm: {reference['pm_basis']}).",
        'primary_loading': loading, 'material': material, 'stress_profiles': profiles, 'nozzle_solution': solution,
        'resolved_inputs_us': {'toughness': values['toughness'], 'residual_profile': values['residual_profile'],
                               'secondary_profile': values['secondary_profile']},
        'limitations': [
            ('Nozzle corner crack KNCC1: the bisector (φ = π/4) is reported as the base and the wall surfaces (φ = 0, π/2) as the edge.' if membrane else
             'Nozzle corner crack KNCC2: one point on the bisector (φ = π/4), reported as the base.'),
            'The assessment depth is the corner crack radius a and the assessment thickness the shell thickness t; dn is measured between the nozzle wall mid-planes (EDR-C53).',
            loading['description'],
            ('Residual and secondary stresses are the uniform values at the corner, without kta (EDR-C54).' if membrane else
             'Residual and secondary profiles are re-expressed along the bisector as σi = Pi/t^i (cubic only, EDR-C57).'),
            'The stress at the corner must come from a stress analysis of the uncracked nozzle (9B.8.3); the workbench does not compute it.',
            'No published worked example exists for the nozzle corner-crack solutions.',
            'Code applicability and final FFS acceptance are not established.',
        ] + property_warnings,
    }
    characterization = characterization_record(request)
    if characterization is not None:
        result['characterization'] = characterization
    if fad is not None:
        result['fad'] = fad
        payload['resolved_interaction'] = [{'position': p['position'], 'xi': p['xi'], 'source': p['xi_source']}
                                          | ({'lookup': p['xi_lookup']} if 'xi_lookup' in p else {})
                                          for p in fad['points']]
        if request.fad.interaction_mode == 'table_9_3':
            result['limitations'].append('Automatic ξ uses Table 9.3 from the supplied copy with unverified publication status. '
                                        'Bilinear interpolation is an explicit implementation choice pending independent review.')
        if not fad['complete']:
            result['limitations'].append('The FAD calculation is incomplete: see the missing interaction inputs for each point.')
    else:
        result['limitations'].append('Current-input FAD calculation was not requested.')
    result['applicability'] = evaluate_applicability(request, result)
    payload['applicability'] = result['applicability']
    result['input_hash'] = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return result


def _calculate_bar(request, example, values, material, profiles, property_warnings):
    """Round bar or bolt crack (KBSCL, KBSCS, KBSCC, KBSC): one point, the deepest point, reported as the base."""
    si = request.inputs.unit_system == 'SI'
    option = request.bar
    sp = bar_spec(request, values)
    solved = bar_solution.bar(sp)
    reference = solved['reference_stress']
    k_display = 1.0 if si else 0.001
    factor = MPA_ROOT_M_PER_PSI_ROOT_IN if si else 0.001
    length_us = 1/25.4 if si else 1.0
    pt = solved['points'][0]
    points = [{'position': 'base', 'angle': 90, 'location': 'deepest', 'crack_front_point': 'deepest', 'fad_length': sp.depth*length_us,
               'gi': [pt['factors']['mm'], pt['factors']['mb']], 'kp': pt['kp']*k_display, 'k_residual': pt['k_residual']*k_display,
               'k_secondary': pt['k_secondary']*k_display, 'k_sr': (pt['k_residual'] + pt['k_secondary'])*k_display}]
    lr = solved['lr']
    fad = evaluate_fad(request, example, values, points, lr, factor) if request.fad is not None else None
    method, reference_method = solved['solution'].split(' / ')
    stress_unit = solved['stress_unit']
    trace_scale = 1.0 if si else 0.001
    k_unit = 'MPa√m' if si else 'ksi√in'
    rname = 'Rth' if option.shape == 'bolt' else 'Ro'
    loading = {'surface': 'outside', 'component': 'bolt' if option.shape == 'bolt' else 'bar', 'stress_coordinate': 'bar_membrane_bending',
               'crack_face_pressure': 0.0, 'pressure_unit': stress_unit, 'equation': solved['k_equation'],
               'description': (f"Round bar or bolt: Eq. {solved['k_equation']} with σm = {solved['membrane_stress']:.6g} and σb = {solved['bending_stress']:.6g} {stress_unit}"
                               + (f' from F and M with R = {rname}' if option.loading == 'force_moment' else '')
                               + '. The template\'s cylinder hoop polynomial, inside radius and pressure are not used.')}
    f = pt['factors']
    trace = [{'name': f'Bar radius ({rname} = D/2)', 'symbol': rname, 'value': sp.radius, 'unit': solved['length_unit'], 'reference': 'Assessment thickness / 2 (EDR-C61)'},
             {'name': 'Crack-depth parameter', 'symbol': 'ζ', 'value': f['zeta'], 'unit': 'ratio', 'reference': solved['k_equation']},
             {'name': 'Membrane factor', 'symbol': 'Mm', 'value': f['mm'], 'unit': 'ratio', 'reference': solved['k_equation']},
             {'name': 'Bending factor', 'symbol': 'Mb', 'value': f['mb'], 'unit': 'ratio', 'reference': solved['k_equation']},
             {'name': 'Primary membrane stress', 'symbol': 'Pm', 'value': reference['pm']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': '9C.119 / entered'},
             {'name': 'Primary global bending stress', 'symbol': 'Pbg', 'value': reference['pbg']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': '9C.120 / entered'},
             {'name': 'Reference stress', 'symbol': 'σref', 'value': reference['sigma_ref']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': f"{reference['equations'][0]} ({reference_method})"},
             {'name': 'Load ratio', 'symbol': 'Lr', 'value': lr, 'unit': 'ratio', 'reference': 'σref / σys'},
             {'name': 'Resolved fracture toughness', 'symbol': 'Kmat', 'value': values['toughness']*factor, 'unit': k_unit,
              'reference': material.get('equation', material['source'])}]
    provenance = {'mode': 'bar_solution', 'method': method, 'surface': 'outside', 'table': f"Eq. {solved['k_equation']} (closed form)",
                  'source': f"Supplied API 579-1/ASME FFS-1:2021 9B.11 and 9C.11 ({method}/{reference_method}); project choices EDR-C58–C61; publication status unverified.",
                  'verification': 'transcribed_pending_review', 'entered_by': 'Automatic', 'geometry': {'a_over_r': solved['a_over_r'], 'zeta': f['zeta']}}
    solution = {'method': method, 'reference_method': reference_method, 'shape': option.shape, 'loading': option.loading, 'radius': sp.radius,
                'membrane_stress': solved['membrane_stress'], 'bending_stress': solved['bending_stress'], 'axial_force': option.axial_force,
                'bending_moment': option.bending_moment, 'k_equation': solved['k_equation'], 'a_over_r': solved['a_over_r'],
                'reference_stress': reference, 'lr': lr, 'stress_unit': stress_unit, 'length_unit': solved['length_unit'], 'k_unit': solved['k_unit'],
                'residual': sp.residual_stress, 'secondary': sp.secondary_stress,
                'points': [{'position': pt['position'], 'factors': f, 'kp': pt['kp'], 'k_residual': pt['k_residual'], 'k_secondary': pt['k_secondary']}],
                'notes': solved['notes'], 'calculator_version': bar_solution.CALCULATOR_VERSION}
    payload = {'request': request_record(request), 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
               'coefficients': provenance, 'material': material, 'stress_profiles': profiles, 'primary_loading': loading, 'bar_solution': solution}
    result = {
        'status': 'partial', 'disposition': 'not_evaluated', 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
        'points': points, 'trace': trace, 'lr': lr, 'sif_unit': k_unit,
        'source': (f'Round bar or bolt crack {method}/{reference_method}: supplied API 579-1/ASME FFS-1:2021 9B.11 and 9C.11 '
                   f"(PDF {', '.join(str(p) for p in solved['source_pdf_pages'])}). Starting input template: {example['source']}"),
        'coefficient_source': provenance['source'], 'coefficient_provenance': provenance, 'method': method, 'component_geometry': 'bar',
        'reference_stress_basis': f"{reference_method}: Eqs. {', '.join(reference['equations'])}.",
        'primary_loading': loading, 'material': material, 'stress_profiles': profiles, 'bar_solution': solution,
        'resolved_inputs_us': {'toughness': values['toughness'], 'residual_profile': values['residual_profile'],
                               'secondary_profile': values['secondary_profile']},
        'limitations': [
            'Round bar or bolt: one crack-front point, the deepest point, reported as the base.',
            f'The assessment thickness is the bar diameter D = 2{rname} and the depth is the crack depth a (EDR-C61).',
            loading['description'],
            'Residual and secondary stresses are uniform values applied through Mm (EDR-C59, EDR-C61).',
            *(['KBSC is for UNF bolts; the bending solution excludes the thread effect, and Rth is used throughout (EDR-C58).'] if option.shape == 'bolt' else []),
            'No published worked example exists for the bar and bolt solutions.',
            'Code applicability and final FFS acceptance are not established.',
        ] + property_warnings,
    }
    characterization = characterization_record(request)
    if characterization is not None:
        result['characterization'] = characterization
    if fad is not None:
        result['fad'] = fad
        payload['resolved_interaction'] = [{'position': p['position'], 'xi': p['xi'], 'source': p['xi_source']}
                                          | ({'lookup': p['xi_lookup']} if 'xi_lookup' in p else {})
                                          for p in fad['points']]
        if request.fad.interaction_mode == 'table_9_3':
            result['limitations'].append('Automatic ξ uses Table 9.3 from the supplied copy with unverified publication status. '
                                        'Bilinear interpolation is an explicit implementation choice pending independent review.')
        if not fad['complete']:
            result['limitations'].append('The FAD calculation is incomplete: see the missing interaction inputs for each point.')
    else:
        result['limitations'].append('Current-input FAD calculation was not requested.')
    result['applicability'] = evaluate_applicability(request, result)
    payload['applicability'] = result['applicability']
    result['input_hash'] = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return result


def _calculate_ring(request, example, values, material, profiles, property_warnings):
    """Ring-stiffened cylinder (KRCSCCL1/KRCSCCL2): one point, the 360° crack front at the fillet-weld toe, reported as the base."""
    si = request.inputs.unit_system == 'SI'
    option = request.ring
    sp = ring_spec(request, values)
    solved = ring_solution.ring(sp)
    reference = solved['reference_stress']
    k_display = 1.0 if si else 0.001
    factor = MPA_ROOT_M_PER_PSI_ROOT_IN if si else 0.001
    length_us = 1/25.4 if si else 1.0
    pt = solved['points'][0]
    points = [{'position': 'base', 'angle': 90, 'location': 'ring_toe', 'crack_front_point': 'deepest', 'fad_length': sp.depth*length_us,
               'gi': [pt['mp'], pt['g0_residual']], 'kp': pt['kp']*k_display, 'k_residual': pt['k_residual']*k_display,
               'k_secondary': pt['k_secondary']*k_display, 'k_sr': (pt['k_residual'] + pt['k_secondary'])*k_display}]
    lr = solved['lr']
    fad = evaluate_fad(request, example, values, points, lr, factor) if request.fad is not None else None
    method, reference_method = solved['solution'].split(' / ')
    stress_unit = solved['stress_unit']
    trace_scale = 1.0 if si else 0.001
    k_unit = 'MPa√m' if si else 'ksi√in'
    both = option.cracks == 'both'
    loading = {'surface': 'inside', 'component': 'ring_stiffened', 'stress_coordinate': 'table_9b_21_pressure',
               'crack_face_pressure': 0.0, 'pressure_unit': stress_unit, 'equation': solved['k_equation'],
               'description': (f"Ring-stiffened cylinder: K = p·Mp·√(πa) (Eq. {solved['k_equation']}) with the assessment pressure and Mp from Table 9B.21"
                               f" ({'both fillet-weld toes' if both else 'one fillet-weld toe'}). The fillet-weld effect and crack-face pressure are part of the"
                               " published Mp; the template's hoop polynomial and A0/A1 coefficients are not used.")}
    lookup = solved['table_lookup']
    trace = [{'name': 'Radius-to-thickness ratio', 'symbol': 'Ri/t', 'value': solved['ri_over_t'], 'unit': 'ratio', 'reference': 'Geometry'},
             {'name': 'Table entry radius ratio', 'symbol': 'Ri/t (used)', 'value': lookup['ri_over_t_used'], 'unit': 'ratio', 'reference': '9B.9.1.2(c)(3) clamp 10–300'},
             {'name': 'Ring-area parameter', 'symbol': 'Ar/t²', 'value': solved['ar_over_t2'], 'unit': 'ratio', 'reference': '9B.9.1.2(c)(2) (EDR-C63)'},
             {'name': 'Crack-depth ratio', 'symbol': 'a/t', 'value': solved['a_over_t'], 'unit': 'ratio', 'reference': 'Geometry'},
             {'name': 'Pressure coefficient', 'symbol': 'Mp', 'value': pt['mp'], 'unit': 'ratio', 'reference': 'Table 9B.21 (trilinear)'},
             {'name': 'Primary membrane stress', 'symbol': 'Pm', 'value': reference['pm']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': '9C.114'},
             {'name': 'Primary bending stress', 'symbol': 'Pb', 'value': reference['pb']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': '9C.115'},
             {'name': 'Pressure hoop stress', 'symbol': 'σmc', 'value': reference['sigma_mc']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': '9C.82/9C.83'},
             {'name': 'Reference stress', 'symbol': 'σref', 'value': reference['sigma_ref']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': f'9C.77 ({reference_method})'},
             {'name': 'Load ratio', 'symbol': 'Lr', 'value': lr, 'unit': 'ratio', 'reference': 'σref / σys'},
             {'name': 'Resolved fracture toughness', 'symbol': 'Kmat', 'value': values['toughness']*factor, 'unit': k_unit,
              'reference': material.get('equation', material['source'])}]
    provenance = {'mode': 'ring_solution', 'method': method, 'surface': 'inside', 'table': 'Table 9B.21',
                  'source': 'Supplied API 579-1/ASME FFS-1:2021 Table 9B.21 (Eqs. 9B.226/9B.227) and 9C.9 with 9C.5.8.1; project choices EDR-B17, C63–C66; publication status unverified.',
                  'verification': 'transcribed_pending_review', 'entered_by': 'Automatic',
                  'geometry': {'ri_over_t': solved['ri_over_t'], 'ar_over_t2': solved['ar_over_t2'], 'a_over_t': solved['a_over_t']},
                  'table_lookup': {'table_9b_21': {k: lookup[k] for k in ('corners', 'ri_over_t_used', 'dataset_sha256', 'interpolation')},
                                   'residual_g0': solved['residual_lookup']}}
    solution = {'method': method, 'reference_method': reference_method, 'cracks': option.cracks, 'ring_area': option.ring_area,
                'stress_id': option.stress_id, 'stress_od': option.stress_od, 'k_equation': solved['k_equation'],
                'ri_over_t': solved['ri_over_t'], 'ar_over_t2': solved['ar_over_t2'], 'a_over_t': solved['a_over_t'],
                'reference_stress': reference, 'lr': lr, 'stress_unit': stress_unit, 'length_unit': solved['length_unit'], 'k_unit': solved['k_unit'],
                'residual': sp.residual_stress, 'secondary': sp.secondary_stress,
                'residual_profile': sp.residual_profile, 'secondary_profile': sp.secondary_profile,
                'points': [{'position': pt['position'], 'mp': pt['mp'], 'g0_residual': pt['g0_residual'], 'g_residual': pt['g_residual'], 'kp': pt['kp'],
                            'k_residual': pt['k_residual'], 'k_secondary': pt['k_secondary']}],
                'notes': solved['notes'], 'calculator_version': ring_solution.CALCULATOR_VERSION}
    payload = {'request': request_record(request), 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
               'coefficients': {k: v for k, v in provenance.items() if k != 'table_lookup'}, 'material': material,
               'stress_profiles': profiles, 'primary_loading': loading, 'ring_solution': solution}
    result = {
        'status': 'partial', 'disposition': 'not_evaluated', 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
        'points': points, 'trace': trace, 'lr': lr, 'sif_unit': k_unit,
        'source': (f'Ring-stiffened cylinder {method}/{reference_method}: supplied API 579-1/ASME FFS-1:2021 9B.9 and 9C.9 '
                   f"(PDF {', '.join(str(p) for p in solved['source_pdf_pages'])}). Starting input template: {example['source']}"),
        'coefficient_source': provenance['source'], 'coefficient_provenance': provenance, 'method': method, 'component_geometry': 'ring',
        'reference_stress_basis': f"{reference_method}: Eqs. {', '.join(reference['equations'])} (RCSCCL2 form with the ring surface stresses).",
        'primary_loading': loading, 'material': material, 'stress_profiles': profiles, 'ring_solution': solution,
        'resolved_inputs_us': {'toughness': values['toughness'], 'residual_profile': values['residual_profile'],
                               'secondary_profile': values['secondary_profile']},
        'limitations': [
            f"Ring-stiffened cylinder: one crack-front point (the 360° front at the fillet-weld toe{'s' if both else ''}), reported as the base. "
            'The entered half-length c is not used (full circumference).',
            loading['description'],
            'Internal ring under internal pressure only (Figure 9B.28(a)); the external-ring vacuum case of 9B.9.1.2(f) is not implemented.',
            'The ring-area parameter is read as the dimensionless Ar/t² (EDR-C63).',
            'Residual and secondary stresses are uniform values applied through G0 of the 360° circumferential crack (Table 9B.11), which does not include the fillet-weld geometry effect (EDR-C64).',
            'σs,ID and σs,OD come from a stress analysis of the uncracked cylinder at the ring (9C.9.1.2(b)); the workbench does not compute them.',
            'No published worked example exists for the ring-stiffened solutions.',
            'Code applicability and final FFS acceptance are not established.',
        ] + property_warnings,
    }
    characterization = characterization_record(request)
    if characterization is not None:
        result['characterization'] = characterization
    if fad is not None:
        result['fad'] = fad
        payload['resolved_interaction'] = [{'position': p['position'], 'xi': p['xi'], 'source': p['xi_source']}
                                          | ({'lookup': p['xi_lookup']} if 'xi_lookup' in p else {})
                                          for p in fad['points']]
        if request.fad.interaction_mode == 'table_9_3':
            result['limitations'].append('Automatic ξ uses Table 9.3 from the supplied copy with unverified publication status. '
                                        'Bilinear interpolation is an explicit implementation choice pending independent review.')
        if not fad['complete']:
            result['limitations'].append('The FAD calculation is incomplete: see the missing interaction inputs for each point.')
    else:
        result['limitations'].append('Current-input FAD calculation was not requested.')
    result['applicability'] = evaluate_applicability(request, result)
    payload['applicability'] = result['applicability']
    result['input_hash'] = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return result


def _calculate_fillet(request, example, values, material, profiles, property_warnings):
    """Fillet-weld tee-joint crack (KFWSCE1): the deepest point (base, the source's B) and the surface point (edge, the source's A)."""
    si = request.inputs.unit_system == 'SI'
    option = request.fillet
    sp = fillet_spec(request, values)
    solved = fillet_solution.fillet(sp)
    reference = solved['reference_stress']
    k_display = 1.0 if si else 0.001
    factor = MPA_ROOT_M_PER_PSI_ROOT_IN if si else 0.001
    length_us = 1/25.4 if si else 1.0
    position = {'deepest': 'base', 'surface': 'edge'}
    points = [{'position': position[pt['position']], 'angle': 90 if pt['position'] == 'deepest' else 0, 'location': pt['position'],
               'crack_front_point': 'B' if pt['position'] == 'deepest' else 'A', 'fad_length': pt['fad_length']*length_us,
               'gi': [pt['mkm']['mk'], pt['mkb']['mk'], pt['mm'], pt['mb']],
               'kp': pt['kp']*k_display, 'k_residual': pt['k_residual']*k_display, 'k_secondary': pt['k_secondary']*k_display,
               'k_sr': (pt['k_residual'] + pt['k_secondary'])*k_display} for pt in solved['points']]
    lr = solved['lr']
    fad = evaluate_fad(request, example, values, points, lr, factor) if request.fad is not None else None
    method, reference_method = solved['solution'].split(' / ')
    stress_unit = solved['stress_unit']
    trace_scale = 1.0 if si else 0.001
    k_unit = 'MPa√m' if si else 'ksi√in'
    loading = {'surface': 'outside', 'component': 'fillet_tee', 'stress_coordinate': 'tee_joint_membrane_bending',
               'crack_face_pressure': option.crack_face_pressure, 'pressure_unit': stress_unit, 'equation': solved['k_equation'],
               'description': (f"Fillet-weld tee joint: Eq. 9B.250 with σm = {option.membrane_stress:g} and σb = {option.bending_stress:g} {stress_unit}"
                               + (f' and crack-face pressure {option.crack_face_pressure:g} {stress_unit}' if option.crack_face_pressure else '')
                               + ". The weld-toe factors Mkm/Mkb come from Table 9B.22; the template's hoop polynomial, pressure and A0/A1 coefficients are not used.")}
    trace = [{'name': 'Crack-depth ratio', 'symbol': 'a/t', 'value': solved['a_over_t'], 'unit': 'ratio', 'reference': 'Geometry'},
             {'name': 'Aspect ratio', 'symbol': 'a/c', 'value': solved['a_over_c'], 'unit': 'ratio', 'reference': 'Geometry'},
             {'name': 'Weld-toe radius ratio', 'symbol': 'rw/t', 'value': solved['rw_over_t'], 'unit': 'ratio', 'reference': '9B.12.1.2(b)(3)'},
             {'name': 'Attachment length ratio', 'symbol': 'L/t', 'value': solved['l_over_t'], 'unit': 'ratio', 'reference': '9B.12.1.2(b)(5)'},
             {'name': 'Weld angle', 'symbol': 'α', 'value': option.weld_angle_degrees, 'unit': '°', 'reference': '9B.12.1.2(b)(4)'},
             {'name': 'Shape factor', 'symbol': 'Q', 'value': solved['q'], 'unit': 'ratio', 'reference': 'Eq. 9B.15'},
             {'name': 'Finite-width factor', 'symbol': 'fw', 'value': solved['fw'], 'unit': 'ratio', 'reference': 'Eq. 9B.19'},
             {'name': 'Deepest-point weld-toe factor', 'symbol': 'Mkm (B)', 'value': solved['points'][0]['mkm']['mk'], 'unit': 'ratio', 'reference': 'Eq. 9B.251, Table 9B.22'},
             {'name': 'Surface-point weld-toe factor', 'symbol': 'Mkm (A)', 'value': solved['points'][1]['mkm']['mk'], 'unit': 'ratio', 'reference': 'Eq. 9B.251, Table 9B.22'},
             {'name': 'Primary membrane stress', 'symbol': 'Pm', 'value': reference['pm']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': 'Entered σm'},
             {'name': 'Primary bending stress', 'symbol': 'Pb', 'value': reference['pb']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': 'Entered σb'},
             {'name': 'Reference stress', 'symbol': 'σref', 'value': reference['sigma_ref']*trace_scale, 'unit': 'MPa' if si else 'ksi', 'reference': f"9C.3.4.1 ({reference_method}, EDR-C68)"},
             {'name': 'Load ratio', 'symbol': 'Lr', 'value': lr, 'unit': 'ratio', 'reference': 'σref / σys'},
             {'name': 'Resolved fracture toughness', 'symbol': 'Kmat', 'value': values['toughness']*factor, 'unit': k_unit,
              'reference': material.get('equation', material['source'])}]
    provenance = {'mode': 'fillet_solution', 'method': method, 'surface': 'outside', 'table': 'Eqs. 9B.251–9B.260, Table 9B.22',
                  'source': 'Supplied API 579-1/ASME FFS-1:2021 9B.12.1 (Table 9B.22) and 9C.12.1 with 9C.3.4.1; project choices EDR-B18, C67–C70; publication status unverified.',
                  'verification': 'transcribed_pending_review', 'entered_by': 'Automatic',
                  'geometry': {'a_over_t': solved['a_over_t'], 'a_over_c': solved['a_over_c'], 'rw_over_t': solved['rw_over_t'], 'l_over_t': solved['l_over_t']}}
    solution = {'method': method, 'reference_method': reference_method, 'half_width': option.half_width, 'weld_toe_radius': option.weld_toe_radius,
                'weld_angle_degrees': option.weld_angle_degrees, 'attachment_length': option.attachment_length,
                'membrane_stress': option.membrane_stress, 'bending_stress': option.bending_stress, 'restraint': option.restraint,
                'k_equation': solved['k_equation'], 'q': solved['q'], 'fw': solved['fw'],
                'a_over_t': solved['a_over_t'], 'a_over_c': solved['a_over_c'], 'rw_over_t': solved['rw_over_t'], 'l_over_t': solved['l_over_t'],
                'reference_stress': reference, 'lr': lr, 'stress_unit': stress_unit, 'length_unit': solved['length_unit'], 'k_unit': solved['k_unit'],
                'residual': sp.residual_stress, 'residual_bending': sp.residual_bending, 'secondary': sp.secondary_stress, 'secondary_bending': sp.secondary_bending,
                'points': [{'position': pt['position'], 'mkm': pt['mkm'], 'mkb': pt['mkb'], 'mm': pt['mm'], 'mb': pt['mb'],
                            'kp': pt['kp'], 'k_residual': pt['k_residual'], 'k_secondary': pt['k_secondary']} for pt in solved['points']],
                'notes': solved['notes'], 'calculator_version': fillet_solution.CALCULATOR_VERSION}
    payload = {'request': request_record(request), 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
               'coefficients': provenance, 'material': material, 'stress_profiles': profiles, 'primary_loading': loading, 'fillet_solution': solution}
    result = {
        'status': 'partial', 'disposition': 'not_evaluated', 'engine_version': ENGINE_VERSION, 'standard': STANDARD, 'edition': EDITION,
        'points': points, 'trace': trace, 'lr': lr, 'sif_unit': k_unit,
        'source': (f'Fillet-weld tee-joint crack {method}/{reference_method}: supplied API 579-1/ASME FFS-1:2021 9B.12.1 and 9C.12.1 '
                   f"(PDF {', '.join(str(p) for p in solved['source_pdf_pages'])}). Starting input template: {example['source']}"),
        'coefficient_source': provenance['source'], 'coefficient_provenance': provenance, 'method': method, 'component_geometry': 'fillet',
        'reference_stress_basis': f"{reference_method}: Eqs. {', '.join(reference['equations'])} with the entered σm and σb (EDR-C68).",
        'primary_loading': loading, 'material': material, 'stress_profiles': profiles, 'fillet_solution': solution,
        'resolved_inputs_us': {'toughness': values['toughness'], 'residual_profile': values['residual_profile'],
                               'secondary_profile': values['secondary_profile']},
        'limitations': [
            "Fillet-weld tee joint: the deepest point (the source's B) is the base and the surface point (A) the edge.",
            loading['description'],
            'The weld-toe factors are floored at 1.0, so K never falls below the plate KPSCE1 value (EDR-C69).',
            'Residual and secondary stresses are uniform values applied through Mkm·Mm (EDR-C67).',
            'The stresses come from strength-of-materials equations for the uncracked joint (9B.12.1.2(c)); the workbench does not compute them.',
            'No published worked example exists for KFWSCE1.',
            'Code applicability and final FFS acceptance are not established.',
        ] + property_warnings,
    }
    characterization = characterization_record(request)
    if characterization is not None:
        result['characterization'] = characterization
    if fad is not None:
        result['fad'] = fad
        payload['resolved_interaction'] = [{'position': p['position'], 'xi': p['xi'], 'source': p['xi_source']}
                                          | ({'lookup': p['xi_lookup']} if 'xi_lookup' in p else {})
                                          for p in fad['points']]
        if request.fad.interaction_mode == 'table_9_3':
            result['limitations'].append('Automatic ξ uses Table 9.3 from the supplied copy with unverified publication status. '
                                        'Bilinear interpolation is an explicit implementation choice pending independent review.')
        if not fad['complete']:
            result['limitations'].append('The FAD calculation is incomplete: see the missing interaction inputs for each point.')
    else:
        result['limitations'].append('Current-input FAD calculation was not requested.')
    result['applicability'] = evaluate_applicability(request, result)
    payload['applicability'] = result['applicability']
    result['input_hash'] = hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return result
