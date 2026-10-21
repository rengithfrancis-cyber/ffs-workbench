"""Selected Level 2 numerical chain, as reproduced in supplied worked examples.

This module compares points to an envelope. It does not establish code applicability
or issue an equipment fitness-for-service disposition.
"""
import math

from .interaction_table import InteractionUnavailable, SOURCE as TABLE_SOURCE, lookup_xi
from .material_fad import kr_material, material_fad_curve


PUBLISHED_INTERACTION = {
    'sample-9-5': {'base': 1.101218, 'edge': 1.098344, 'constraints': ('plane_strain', 'plane_stress'),
                 'source': 'PTB-14:2023, printed p. 9-20, Step 10.4; rounded published Table 9.3 lookups'},
    'demethanizer-cd1-1': {'base': 1.1826, 'edge': 1.1827, 'constraints': ('plane_stress', 'plane_stress'),
                         'source': 'Demethanizer report, printed p. 22; rounded published Table 9.3 lookups'},
    'demethanizer-cd2-1': {'base': 1.1905, 'edge': 1.1906, 'constraints': ('plane_stress', 'plane_stress'),
                         'source': 'Demethanizer report, printed p. 44 (PDF 45); rounded published Table 9.3 lookups'},
    'demethanizer-cd1-2': {'base': 1.1825, 'edge': 1.1826, 'constraints': ('plane_stress', 'plane_stress'),
                         'source': 'Demethanizer report, printed p. 33 (PDF 34); rounded published Table 9.3 lookups'},
    'demethanizer-cd2-2': {'base': 1.1904, 'edge': 1.1905, 'constraints': ('plane_stress', 'plane_stress'),
                         'source': 'Demethanizer report, printed p. 55 (PDF 56); rounded published Table 9.3 lookups'},
    'demethanizer-ab1-2': {'base': 1.2012, 'edge': 1.2016, 'constraints': ('plane_stress', 'plane_stress'),
                         'source': 'Demethanizer report, printed p. 78 (PDF 79); rounded published Table 9.3 lookups'},
    'demethanizer-ab2-2': {'base': 1.1943, 'edge': 1.1946, 'constraints': ('plane_stress', 'plane_stress'),
                         'source': 'Demethanizer report, printed p. 97 (PDF 98); rounded published Table 9.3 lookups'},
}


def fad_ordinate(lr):
    # PTB-14:2023, printed p. 9-21, reproducing Eq. (9.22).
    return (1-0.14*lr**2) * (0.3+0.7*math.exp(-0.65*lr**6))


def step_8_9(kp, ksr):
    """9.4.3.2 STEP 8: if K_I^P < 0, set K_I^P = 0; STEP 9: if K_I^SR < 0, set K_I^SR = 0 (PDF 471). Returns the values the FAD uses and a note
    naming what was set to zero (None when nothing was). The recorded K values stay as computed (0.99.23, EDR-H62)."""
    notes = []
    if kp < 0:
        notes.append('K_I^P < 0 set to 0 (STEP 8)')
    if ksr < 0:
        notes.append('K_I^SR < 0 set to 0 (STEP 9)')
    return max(kp, 0.0), max(ksr, 0.0), ('; '.join(notes) if notes else None)


def fad_ordinate_923(lr):
    """Eq. 9.23 (Figure 9.19 note 4, PDF 515): Kr = (1 − Lr^2.5)^0.20, used only with Lr,max = 1.0 (0.99.14, EDR-H53)."""
    return (1.0 - lr**2.5)**0.20 if lr < 1.0 else 0.0


def curve_function(options):
    return fad_ordinate_923 if getattr(options, 'curve', 'eq_9_22') == 'eq_9_23' else fad_ordinate


def published_lookup_allowed(request, example, values):
    if (request.pressure_sif != 'example_g0' or request.crack_length != 'finite' or request.crack_type != 'surface'
            or request.circumferential is not None or request.sphere is not None or request.plate is not None or request.embedded is not None or request.nozzle is not None or request.bar is not None or request.ring is not None or request.fillet is not None):
        return False
    if request.coefficients.mode != 'example':
        return False
    if example['method'] == 'KCSCLE1' and request.pressure_reference == 'include_bending':
        return False
    # Toughness and temperature do not enter X; all loading, geometry and yield inputs do.
    for key in ('inside_radius', 'thickness', 'depth', 'half_length', 'pressure', 'yield_strength'):
        if not math.isclose(values[key], example['inputs'][key], rel_tol=1e-9, abs_tol=1e-10):
            return False
    if any(values['secondary_profile']) or any(values['residual_profile'][1:]):
        return False
    if not math.isclose(values['residual_profile'][0], example['inputs']['residual_stress'], rel_tol=1e-9, abs_tol=1e-10):
        return False
    return all(math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-10)
               for a, b in zip(values['primary_stress'], example['inputs']['primary_stress']))


def assessment_cutoff(options, yield_strength):
    """STEP 12.1: the Lr cut-off of the assessment (Figure 9.19 note 2, PDF 515). Returns (Lr,max, basis text)."""
    red = getattr(options, 'redundancy_cutoff', None)
    if red is not None:
        base, base_text = assessment_cutoff(options.model_copy(update={'redundancy_cutoff': None}), yield_strength)
        if red.lr_max <= base:
            raise ValueError(f'Figure 9.19 note 3 extends the cut-off for a redundant structure; the value {red.lr_max:g} does not exceed the '
                             f'material cut-off {base:.6g}.')
        return red.lr_max, (f'Figure 9.19 note 3 / 9C.2.5.2(b): cut-off extended from {base:.6g} ({base_text}) to {red.lr_max:g} for a redundant '
                            f'structure. Collapse basis: {red.collapse_basis} Constraint: {red.constraint_note}')
    basis = getattr(options, 'lr_max_basis', 'entered')
    if basis == 'entered':
        return options.lr_max, (f'Entered Lr cut-off {options.lr_max:g} (STEP 12.1; the conservative value 1.0 of PTB-14:2023 p. 9-21 unless a '
                                'material basis is recorded).')
    if basis == 'flow_stress':
        uts = options.tensile_strength
        cap = (yield_strength + uts)/(2*yield_strength)
        return cap, (f'Figure 9.19 note 2(e): Lr,max = σf/σys with σf = (σys + σuts)/2 = ({yield_strength:g} + {uts:g})/2 at the assessment '
                     f'temperature → {cap:.6g}. Basis: {options.cutoff_source}')
    from .models import LR_MAX_BASIS
    cap, note = LR_MAX_BASIS[basis]
    return cap, f'{note} → Lr,max = {cap:g}.' + (f' Basis: {options.cutoff_source}' if options.cutoff_source else '')


def evaluate_fad(request, example, values, points, lr, sif_factor):
    options = request.fad
    published = PUBLISHED_INTERACTION.get(request.example_id)
    eligible = bool(published and published_lookup_allowed(request, example, values)
                    and (options.base_constraint, options.edge_constraint) == published['constraints'])
    results = []
    for point in points:
        position = point['position']
        constraint = getattr(options, position+'_constraint')
        length = point.get('fad_length') or (values['depth'] if position == 'base' else values['half_length'])
        kp, ksr, step89 = step_8_9(point['kp']/sif_factor, point['k_sr']/sif_factor)
        divisor = 6 if constraint == 'plane_strain' else 2
        effective = length + (ksr/values['yield_strength'])**2/(divisor*math.pi)
        phi0 = math.sqrt(effective/length)
        kj = phi0*ksr
        x = kj*lr/kp if kp > 0 else None
        xi, source, missing, lookup = None, None, None, None
        if ksr == 0:
            xi, source = 1.0, 'No secondary/residual driving force: interaction contribution is zero.'
            x = 0.0
        elif kp == 0 and options.interaction_mode == 'table_9_3':
            # Step 10.3 bypasses X and Table 9.3: Phi = Phi0. xi=1 is
            # the equivalent multiplier, not an interpolated table value.
            xi, source = 1.0, ('Supplied API 579-1/ASME FFS-1:2021, 9.4.3.2(j)(3), printed p. 9-17 (PDF 471): '
                               'K-primary = 0, so Φ = Φ0; Table 9.3 bypassed. Publication status unverified.')
        elif kp <= 0:
            missing = 'The K-primary ≤ 0 interaction branch is not implemented.'
        elif options.interaction_mode == 'table_9_3':
            try:
                lookup = lookup_xi(lr, x)
                xi, source = lookup['xi'], TABLE_SOURCE
            except InteractionUnavailable as exc:
                missing = str(exc)
        elif options.interaction_mode == 'published_example' and eligible:
            xi, source = published[position], published['source']
        elif options.interaction_mode == 'manual':
            supplied = getattr(options, position)
            if supplied is None or supplied.xi is None or not supplied.source.strip():
                missing = 'Enter Table 9.3 ξ and its source for the displayed Lr and X.'
            elif supplied.bound_lr is None or supplied.bound_x is None:
                missing = 'Bind the entered ξ to the displayed Lr and X after checking its source.'
            elif not (math.isclose(supplied.bound_lr, lr, rel_tol=1e-8, abs_tol=1e-12)
                      and math.isclose(supplied.bound_x, x, rel_tol=1e-8, abs_tol=1e-12)):
                missing = 'Manual ξ belongs to a different Lr/X pair. Review and bind it again.'
            else:
                xi, source = supplied.xi, supplied.source
        else:
            missing = 'Published ξ applies only to the original example loading, coefficients and constraint choices. Enter manual ξ.'
        phi = phi0*xi if xi is not None else None
        kr = (kp+phi*ksr)/values['toughness'] if phi is not None else None
        for value in (effective, phi0, kj, x, phi, kr):
            if value is not None and not math.isfinite(value):
                raise ValueError('Inputs exceed the supported interaction numerical range.')
        results.append({'position': position, 'constraint': constraint,
                        'effective_length': effective*(25.4 if request.inputs.unit_system == 'SI' else 1),
                        'length_unit': 'mm' if request.inputs.unit_system == 'SI' else 'in',
                        'phi0': phi0, 'kj': kj*sif_factor, 'x': x, 'xi': xi, 'xi_source': source,
                        'phi': phi, 'kr': kr, 'missing': missing, **({'step_8_9': step89} if step89 else {}),
                        **({'xi_lookup': lookup} if lookup is not None else {})})
    complete = all(p['kr'] is not None for p in results)
    # Level 3 Method B option (9.4.4.1(b), EDR-C85): an explicit material-specific curve replaces the
    # Eq. 9.22 ordinate for THIS calculation only; the general curve stays the application default and
    # its numerics are untouched. The effective cut-off is the smaller of the assessment cut-off and
    # the material curve's own limit (flow-stress ratio capped by data coverage).
    curve = material_fad_curve(request.fad_curve, assessment_yield=request.inputs.yield_strength) \
        if getattr(request, 'fad_curve', None) is not None else None
    assessment_cap, cap_basis = assessment_cutoff(options, request.inputs.yield_strength)
    lr_cap = min(assessment_cap, curve['lr_max_material']) if curve else assessment_cap
    eq_923 = getattr(options, 'curve', 'eq_9_22') == 'eq_9_23'
    if eq_923 and curve:
        raise ValueError('Eq. 9.23 is an alternative to the general Eq. 9.22 curve (Figure 9.19 note 4); it is not combined with the Level 3 '
                         'Method B material-specific curve.')
    if eq_923 and not math.isclose(assessment_cap, 1.0, rel_tol=0, abs_tol=1e-12):
        raise ValueError(f'Eq. 9.23 applies only when Lr,max = 1.0 (Figure 9.19 note 4); the cut-off here is {assessment_cap:.6g}.')
    general = fad_ordinate_923 if eq_923 else fad_ordinate
    limit = (kr_material(curve, lr) if curve else general(lr)) if lr <= lr_cap else None
    for point in results:
        point['within_envelope'] = (lr <= lr_cap and point['kr'] <= limit) if point['kr'] is not None else None
    status = 'incomplete'
    if lr > lr_cap or any(p['within_envelope'] is False for p in results):
        status = 'outside_envelope'
    elif complete:
        status = 'within_envelope'
    governing = max(results, key=lambda p: p['kr'])['position'] if complete else None
    if curve:
        cutoff_basis = (f'Effective cut-off min(assessment Lr,max = {assessment_cap:.6g} [{cap_basis}], material '
                        f'Lr,max = {curve["lr_max_material"]:.6g}). ') + curve['cutoff_basis']
        curve_reference = ('Level 3 Method B material-specific FAD, Eqs. 9.19/9.20 (9.4.4.1(b), PDF 473) '
                           'from the recorded stress–strain curve; Eq. 9.20 fixes Kr(0) = 1 exactly.')
    else:
        cutoff_basis = cap_basis
        curve_reference = ('Part 9 Eq. 9.23, Kr = (1 − Lr^2.5)^0.20, selected under Figure 9.19 note 4 with Lr,max = 1.0 (PDF 515).' if eq_923 else
                           'Part 9 Eq. 9.22, reproduced in PTB-14:2023 p. 9-21.')
    return {'status': status, 'complete': complete, 'lr': lr, 'lr_max': lr_cap,
            'kr_limit': limit, 'points': results, 'governing_position': governing,
            'cutoff_basis': cutoff_basis, 'lr_max_basis': options.lr_max_basis, 'lr_max_assessment': assessment_cap,
            **({'tensile_strength': options.tensile_strength} if options.tensile_strength is not None else {}),
            **({'cutoff_source': options.cutoff_source} if options.cutoff_source else {}),
            'curve_reference': curve_reference, **({'curve': 'eq_9_23'} if eq_923 else {}),
            **({'material_curve': curve} if curve else {}),
            'scope': 'Numerical envelope check only. Method applicability, material selection and engineering review remain outstanding.'
                     + (' The 9.4.4.2 Level 3 sensitivity/uncertainty treatment is not performed; no Level 3 acceptance is claimed.' if curve else '')}
