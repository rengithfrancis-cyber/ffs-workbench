"""Explicit property/profile providers for the selected worked-example branches.

All equations use inch/psi/°F internally. Source and applicability statements are
recorded user evidence, not an automated material or weld applicability decision.
"""
import math

from .examples import ROUTES
from .master_curve import DELTA_T0, charpy_t28, master_curve_kjc, option_a_t0, t0_from_charpy_reference, t0_from_toughness_test
from .residual_9d import annex_9d_profile
from .units import MPA_PER_PSI, MPA_ROOT_M_PER_PSI_ROOT_IN, MM_PER_INCH


def annex_9d_geometry(request):
    """0.99.41 (R-59, EDR-H82): the physical geometry and crack orientation the Annex 9D clause is chosen for — 'plate', 'sphere',
    'circumferential' or 'longitudinal' (cylinder) — whichever route carries it: a component block, a hole in a plate, or an arbitrary-stress
    (9B.14 weight-function) family. Before 0.99.41 the arbitrary families and the hole fell through to the longitudinal-cylinder rules."""
    family = getattr(getattr(request, 'arbitrary', None), 'family', None) or ''
    if getattr(request, 'plate', None) is not None or getattr(request, 'hole', None) is not None or family.startswith('plate'):
        return 'plate'
    if getattr(request, 'sphere', None) is not None or family.startswith('sphere'):
        return 'sphere'
    if getattr(request, 'circumferential', None) is not None or family.startswith('cyl_circ'):
        return 'circumferential'
    return 'longitudinal'


def whole_wall_consumer(request):
    """0.99.43 (EDR-H84, Codex H1): routes whose solution takes the residual profile as its statically equivalent membrane (and bending)
    stress over the whole wall (Eqs. 9B.4/9B.5) — every crack at a hole and every through-wall crack. A profile fitted over the crack face
    only (0 ≤ x ≤ a) is not valid beyond x = a, so these routes need a whole-thickness profile."""
    from .relevance import geometry, through_wall     # 0.99.44 (EDR-H85): the one through-wall rule, shared with the input relevance
    if geometry(request) == 'hole':
        return 'a crack at a hole (the residual enters as its whole-wall membrane equivalent)'
    if through_wall(request):
        return 'a through-wall crack (the residual enters as its whole-wall membrane and bending equivalent)'
    return None


def check_annex_9d_target(request, option, detail):
    """The Annex 9D clause must be the one for the crack geometry being assessed (9.3.4.3(c); EDR-C87 to C90)."""
    weld = option.weld
    partial = detail.get('fit_range_x_over_t', 1.0) < 1.0
    flaw = detail.get('flaw_orientation')
    shell = option.shell or 'cylinder'
    butt = weld in ('longitudinal_seam', 'circumferential_girth')
    if request.bar is not None:
        raise ValueError('Annex 9D gives residual stresses at welded joints; the bar and bolt solutions have no weld joint here. Enter the '
                         'residual stress as a uniform value with its basis.')
    consumer = whole_wall_consumer(request)
    # 0.99.44 (EDR-H85): a 9D.12 repair profile is always fitted over the crack face (residual_9d.fit_crack_face), whatever its recorded
    # range, so it is refused here by the weld, not by fit_range_x_over_t (which is a/t and does not by itself prove a partial range).
    if consumer and (partial or weld == 'repair'):
        raise ValueError(f'The selected profile is fitted over the crack face only (0 ≤ x ≤ a) and is not valid beyond x = a, but the route assesses '
                         f'{consumer}. Select the full-thickness fit (a repair-weld profile, fitted over the crack face, cannot be used here).')
    if request.fillet is not None:
        if weld != 'tee_joint':
            raise ValueError('A crack at a fillet-weld toe takes the 9D.11 tee-joint distribution (main plate 9D.11.1 or stay plate 9D.11.2); '
                             'select the tee joint.')
        if partial:
            raise ValueError('KFWSCE1 is a membrane-and-bending solution: fit the 9D.11.1 distribution over the whole thickness (full-thickness '
                             'fit), not over the crack face.')
        return
    if request.ring is not None:
        if weld != 'tee_joint':
            raise ValueError('A 360° crack at a ring-stiffener fillet-weld toe takes the 9D.11 tee-joint distribution with the shell as the main '
                             'plate (EDR-C88); select the tee joint.')
        return
    if request.nozzle is not None:
        if weld not in ('corner_joint', 'branch_connection'):
            raise ValueError('A nozzle corner crack takes the 9D.10 corner-joint or piping branch-connection distribution; select one of those.')
        return
    geometry = annex_9d_geometry(request)
    if geometry == 'plate' and getattr(request, 'embedded', None) is None:
        if weld in ('corner_joint', 'branch_connection'):
            raise ValueError('The 9D.10 distributions are for nozzle corner joints and branch connections; for a plate select a tee joint '
                             '(9D.11), a butt weld (9D.9 → 9D.6 for tank courses, 9D.5/9D.6 otherwise) or a repair weld (9D.12).')
        return
    if geometry == 'sphere' and getattr(request, 'embedded', None) is None:
        if not butt and weld != 'repair':
            raise ValueError('A sphere or head crack takes the 9D.7 (circumferential weld) or 9D.8 (meridional weld) distributions, or a repair '
                             'weld (9D.12); select a butt weld with shell = sphere.')
        if butt and shell != 'sphere':
            raise ValueError('Select shell = sphere so the butt-weld clause is read as 9D.7 (circumferential weld) or 9D.8 (meridional seam).')
        return
    if request.embedded is not None:
        component = request.embedded.component
        if partial or weld == 'repair':
            raise ValueError('An embedded crack needs the residual distribution over the whole thickness; the 9D.12 repair profile and crack-face '
                             'fits are surface-crack representations. Select a full-thickness profile.')
        if weld in ('corner_joint', 'branch_connection'):
            raise ValueError('The 9D.10 distributions are for nozzle corner cracks; select a butt weld or a tee joint for the embedded crack.')
        if component == 'cylinder' and butt and flaw != request.embedded.orientation:
            raise ValueError(f'The selected butt-weld profile is for a {flaw} flaw; the embedded crack is {request.embedded.orientation}. Choose the '
                             'weld and stress direction that act normal to the crack plane.')
        if component == 'cylinder' and shell == 'sphere':
            raise ValueError('Select shell = cylinder (or storage tank) for an embedded crack in a cylinder.')
        if component == 'sphere' and butt and shell != 'sphere':
            raise ValueError('Select shell = sphere so the butt-weld clause is read as 9D.7 or 9D.8 for the embedded crack in a sphere.')
        if component != 'plate' and weld == 'tee_joint':
            raise ValueError('The 9D.11 tee-joint distribution applies to plate attachments; select a butt weld for the embedded crack in a shell.')
        return
    if geometry == 'circumferential':
        if not butt:
            raise ValueError('A circumferential flaw takes the girth-weld distribution perpendicular to the weld (9D.5.1) or the seam distribution '
                             'parallel to the weld (9D.6.2); repair, corner-joint and tee-joint profiles are not available for it.')
        if shell == 'sphere':
            raise ValueError('Select shell = cylinder or storage tank for a cylinder circumferential flaw.')
        if flaw != 'circumferential':
            raise ValueError(f'The selected butt-weld profile is for a {flaw} flaw. A circumferential flaw needs the girth weld with stress '
                             'perpendicular to the weld (9D.5.1) or the seam with stress parallel to the weld (9D.6.2).')
        return
    # The cylinder templates: a longitudinal surface or through-wall crack.
    if weld == 'tee_joint':
        raise ValueError('The 9D.11 tee-joint distribution is for fillet-welded attachments (fillet-weld, ring-stiffener and plate cracks); the '
                         'cylinder templates take seam, girth, repair and corner-joint profiles.')
    if butt and shell == 'sphere':
        raise ValueError('Select the sphere crack option to use the 9D.7/9D.8 sphere clauses.')
    if butt and flaw != 'longitudinal':
        raise ValueError(f'The selected butt-weld profile is for a {flaw} flaw. The longitudinal cylinder crack needs the seam with stress '
                         'perpendicular to the weld (9D.6.1) or the girth weld with stress parallel (9D.5.2); use the circumferential crack '
                         'option for a circumferential flaw.')



ANNEX_9D_WELDS = ('longitudinal_seam', 'circumferential_girth', 'repair', 'corner_joint', 'branch_connection', 'tee_joint')
BUTT = ('longitudinal_seam', 'circumferential_girth')


def butt_flaw(weld, direction):
    """The flaw orientation a butt-weld profile is read for (9D.5/9D.6): seam perpendicular (blank) or girth parallel (blank) → longitudinal."""
    if weld == 'longitudinal_seam':
        return 'circumferential' if direction == 'parallel' else 'longitudinal'
    return 'circumferential' if direction == 'perpendicular' else 'longitudinal'


def annex_9d_choices(request):
    """0.99.38 (UI-014, EDR-H78): the Annex 9D choices check_annex_9d_target accepts for this request's route, so the form offers only those.
    {weld: {'shells': [...], 'directions': [...], 'fits': [...]}}; tests/test_residual_choices_09938.py proves it equals the guard exactly."""
    out = {}
    for weld in ANNEX_9D_WELDS:
        butt = weld in BUTT
        shells = ['cylinder', 'sphere', 'storage_tank'] if butt else [None]
        # 0.99.42 (R-63, EDR-H83): the tee joint reads 9D.11.1.1 (perpendicular) or 9D.11.1.2 (parallel) from its direction, so both are
        # real choices the guard accepts; the other non-butt joints take no direction.
        directions = ['perpendicular', 'parallel'] if butt or weld == 'tee_joint' else [None]
        allowed = {}
        for shell in shells:
            for direction in directions:
                # 0.99.43 (Codex H1): a 9D.12 repair profile is always fitted over the crack face (crack_depth_fit or uniform_upper_bound)
                for fit in (('crack_face',) if weld == 'repair' else ('full_thickness', 'crack_face')):
                    option = type('O', (), {'weld': weld, 'shell': shell})
                    detail = {'flaw_orientation': butt_flaw(weld, direction) if butt else None, 'fit_range_x_over_t': 0.5 if fit == 'crack_face' else 1.0}
                    try:
                        check_annex_9d_target(request, option, detail)
                    except ValueError:
                        continue
                    a = allowed.setdefault('shells', set()); a.add(shell)
                    allowed.setdefault('directions', set()).add(direction)
                    allowed.setdefault('fits', set()).add(fit)
        if allowed:
            out[weld] = {k: sorted(x for x in v if x is not None) for k, v in allowed.items()}
    return out


# Table 9F.2 (in·lb/in², °F) and 9F.2M (kJ/m², °C): Jc for austenitic stainless steels, Types 304/308/309/316/321/347 (PDF 917).
TABLE_9F_2 = {'US': {'bands': ((32.0, 257.0), (752.0, 1022.0)),
                     'wrought': {'mean': (3840.0, 2400.0), 'lower_bound': (1224.0, 552.0)},
                     'gta_weld': {'mean': (2808.0, 1668.0), 'lower_bound': (1096.8, 1028.4)},
                     'sa_weld': {'mean': (838.8, None), 'lower_bound': (384.0, None)}},
              'SI': {'bands': ((0.0, 125.0), (400.0, 550.0)),
                     'wrought': {'mean': (672.0, 421.0), 'lower_bound': (215.0, 96.0)},
                     'gta_weld': {'mean': (492.0, 293.0), 'lower_bound': (192.0, 180.0)},
                     'sa_weld': {'mean': (147.0, None), 'lower_bound': (67.0, None)}}}


def k_from_j(j, modulus, poisson, si):
    """Eq. 9F.36: KJc = (J·E/(1 − ν²))^½. US: J in in·lb/in², E in psi → psi√in. SI: J in kJ/m² (= N/mm), E in MPa → MPa√m."""
    k = math.sqrt(j*modulus/(1 - poisson**2))
    return k/math.sqrt(1000) if si else k


def estimated_toughness(material, values, si):
    """9F.4.4.2 Option A (upper-shelf Charpy correlation) or 9F.4.12 (Table 9F.2 austenitic values); returns (psi√in, record)."""
    kf = MPA_ROOT_M_PER_PSI_ROOT_IN if si else 1.0
    t_f = values['temperature']                       # assessment temperature, °F (US internal)
    if material.mode == 'upper_shelf_charpy' and material.option == 'B':
        k_display = (220.0 if si else 200.0) if material.chemistry == 'qualified' else (110.0 if si else 100.0)
        eq = '9F.92' if material.chemistry == 'qualified' else '9F.91'
        record = {'mode': 'upper_shelf_charpy', 'option': 'B', 'chemistry': material.chemistry, 'equations': [eq],
                  'equation': f'9F.4.4.2 Option B ({eq}): K_mat-US = {k_display:g} {"MPa√m" if si else "ksi√in"}'
                              + (' for low-sulfur carbon steel, 1.25Cr-0.5Mo with X̄ ≤ 15 or 2.25Cr-1Mo with J ≤ 150' if material.chemistry == 'qualified' else ' (unknown chemistry)'),
                  'source': material.reference_source, 'applicability_note': material.applicability_note, 'source_pdf_pages': [889],
                  'warning': 'Upper-shelf toughness by 9F.4.4.2 Option B: the assessment temperature must be on the upper shelf; the chemistry qualification is a user statement.'}
        return (k_display/kf if si else k_display*1000), record   # psi√in internal
    if material.mode == 'upper_shelf_charpy':
        cv = material.cv_upper_shelf
        if si:
            factor, eq = (0.74, '9F.86') if material.correlation == 'median' else (0.53, '9F.88')
        else:
            factor, eq = (6.248, '9F.87') if material.correlation == 'median' else (4.482, '9F.89')
        j1mm = factor*cv**1.28
        jcrit = 0.7*j1mm
        k_display = k_from_j(jcrit, material.modulus, material.poisson, si)
        record = {'mode': 'upper_shelf_charpy', 'correlation': material.correlation, 'cv_upper_shelf': cv, 'cv_unit': 'J' if si else 'ft·lb',
                  'j1mm': j1mm, 'j_crit': jcrit, 'j_unit': 'kJ/m²' if si else 'in·lb/in²', 'modulus': material.modulus, 'poisson': material.poisson,
                  'equations': [eq, '9F.90', '9F.36'], 'equation': f'9F.4.4.2 Option A: J1mm = {factor}·CV^1.28 ({eq}); Jcrit = 0.7·J1mm (9F.90); KJc = (Jcrit·E/(1 − ν²))^½ (9F.36)',
                  'source': material.reference_source, 'applicability_note': material.applicability_note, 'source_pdf_pages': [888, 889],
                  'warning': ('Upper-shelf toughness from the Wallin Charpy correlation (9F.4.4.2 Option A): carbon and low-alloy steels on the upper '
                              'shelf only, full-size Charpy energy, 17 % COV on J1mm; the assessment temperature must be on the upper shelf and '
                              'in-service degradation (9F.4.6/9F.4.7) is not applied.')}
        return k_display/kf, record
    table = TABLE_9F_2['SI' if si else 'US']
    t = (t_f - 32)*5/9 if si else t_f
    unit_t = '°C' if si else '°F'
    (lo1, hi1), (lo2, hi2) = table['bands']
    low, high = table[material.condition][material.bound]
    if t < lo1 or t > hi2:
        raise ValueError(f'Table 9F.2 covers {lo1:g} to {hi2:g} {unit_t}; the assessment temperature {t:g} {unit_t} is outside it.')
    if t <= hi1:
        jc, basis = low, f'{lo1:g}–{hi1:g} {unit_t} band'
    elif high is None:
        raise ValueError(f'Table 9F.2 gives no submerged-arc weld values above {hi1:g} {unit_t}; the assessment temperature is {t:g} {unit_t}.')
    elif t >= lo2:
        jc, basis = high, f'{lo2:g}–{hi2:g} {unit_t} band'
    else:
        jc = low + (high - low)*(t - hi1)/(lo2 - hi1)
        basis = f'linear interpolation between {hi1:g} and {lo2:g} {unit_t} (note 3)'
    k_display = k_from_j(jc, material.modulus, material.poisson, si)
    record = {'mode': 'austenitic_table', 'condition': material.condition, 'bound': material.bound, 'temperature': t, 'temperature_unit': unit_t,
              'j_c': jc, 'j_unit': 'kJ/m²' if si else 'in·lb/in²', 'band_basis': basis, 'modulus': material.modulus, 'poisson': material.poisson,
              'equations': ['Table 9F.2M' if si else 'Table 9F.2', '9F.36'],
              'equation': f'9F.4.12: Jc from Table {"9F.2M" if si else "9F.2"} ({material.condition.replace("_", " ")}, {material.bound.replace("_", " ")}, {basis}); KJc = (Jc·E/(1 − ν²))^½ (9F.36)',
              'source': material.reference_source, 'applicability_note': material.applicability_note, 'source_pdf_pages': [917],
              'warning': ('Austenitic toughness from Table 9F.2 (9F.4.12): Types 304/308/309/316/321/347 without thermal degradation and without a '
                          'transition region (high-ferrite castings and embrittled material excluded); lower bound is the 90/95 % tolerance limit.')}
    return k_display/kf, record


def _specified_yield(material, si):
    """0.99.49 (owner feedback, EDR-H91): the specified minimum yield strength is entered in the input stress unit (psi or MPa). A value
    below 10 ksi / 69 MPa is below any structural steel, so it is a unit mistake (the owner typed 36 for a 36 ksi steel into the psi field,
    which gave Tref −78 °F instead of +74 °F and a toughness at the cap); it is refused where it is typed instead of being carried into
    Eqs. 9F.22/9F.23, 9F.40–9F.43 or 9F.54–9F.75."""
    from .toughness_9f import check_specified_yield
    return check_specified_yield(material.specified_yield, si)


def resolve_properties(request, values, method):
    example = ROUTES[request.example_id]
    outside = example['surface'] == 'outside' and not example.get('generic')     # the report reproductions; the outside families (0.99.5) are general
    if outside:
        if not all(math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-10)
                   for a, b in zip(values['primary_stress'], example['inputs']['primary_stress'])):
            raise ValueError('Outside-surface report reproduction requires the original primary polynomial. Arbitrary outside-surface stress coordinates are not verified.')
        if request.stress_profiles.residual.mode != 'uniform' or request.stress_profiles.secondary.mode != 'none':
            raise ValueError('Outside-surface report reproduction supports uniform residual stress and no secondary stress only. Polynomial and weld profile coordinates require verification.')
    si = request.inputs.unit_system == 'SI'
    sf = MPA_PER_PSI if si else 1.0
    kf = MPA_ROOT_M_PER_PSI_ROOT_IN if si else 1.0
    lf = MM_PER_INCH if si else 1.0
    material = request.material
    warnings = []
    if material.mode == 'supplied':
        toughness = values['toughness']
        material_record = {'mode': 'supplied', 'source': 'Supplied fracture toughness input.'}
    elif material.mode in ('upper_shelf_charpy', 'austenitic_table'):
        toughness, material_record = estimated_toughness(material, values, si)
        warnings.append(material_record['warning'])
    elif material.mode == 'master_curve':
        t0_detail, t0_notes = {}, []
        if material.t0_method == 'supplied':
            t0, t0_equations = material.reference_temperature, []
        elif material.t0_method == 'exemption_curve':
            t0, t0_equations = option_a_t0(material.exemption_curve, material.sulfur, _specified_yield(material, si), si)
        elif material.t0_method in ('cvn_single', 'cvn_t28'):
            _specified_yield(material, si)
            if material.t0_method == 'cvn_single':
                t_ref, t0_detail, t0_equations, t0_notes = charpy_t28(material, si)
                upper = t0_detail['cv_upper_shelf']
            else:
                t_ref, upper, t0_equations = material.t_reference, material.cv_upper_shelf, []
                t0_detail = {'t_reference': t_ref, 'cv_upper_shelf': upper}
            t0, equation_t0 = t0_from_charpy_reference(t_ref, material.specified_yield, upper, si)
            t0_equations = t0_equations + [equation_t0]
            t0_detail['delta_t0'] = DELTA_T0[0 if si else 1]
            t0_notes.append('Level 2 shift ΔT0 = +18 °C (+32.4 °F), one standard deviation on T0 from the Charpy reference temperature.')
        else:
            t0, t0_detail, t0_equations = t0_from_toughness_test(material, si)
        if not math.isfinite(t0):
            raise ValueError('Master Curve T0 must be finite.')
        t0_adjustment = None
        if material.t0_adjustments is not None:
            from .t0_shifts import adjust_t0
            t0_static = t0
            t0, t0_adjustment = adjust_t0(t0, material.t0_adjustments, request.inputs.yield_strength, si)
            t0_adjustment['t0_static'] = t0_static
        from .master_curve import crack_front_length
        crack_length, length_basis, literal = crack_front_length(request)   # 0.99.50/51 (R-72, R-77): the flaw's own length, never a stand-in c
        kjc, length, equation = master_curve_kjc(request.inputs.temperature, t0, material.probability, crack_length, si)
        raw = kjc/kf if si else kjc*1000  # psi√in
        if not math.isfinite(raw) or raw <= 0:
            raise ValueError('Master Curve toughness exceeds the supported numerical range.')
        supplied_cap = material.upper_shelf_toughness is not None
        cap = material.upper_shelf_toughness/kf if supplied_cap else 100000.0
        toughness = min(raw, cap)
        material_record = {'mode': 'master_curve', 't0_method': material.t0_method, 'reference_temperature': t0,
                           't0_equations': t0_equations, 't0_detail': t0_detail, 't0_notes': t0_notes,
                           'assessment_temperature': request.inputs.temperature,
                           'temperature_unit': '°C' if si else '°F', 'probability': material.probability,
                           'crack_front_length': length, 'crack_front_basis': length_basis, 'length_unit': 'mm' if si else 'in',
                           'equation': equation+' with L from 9F.83 (supplied 2021 PDF 887–888)',
                           'uncapped_toughness': raw*kf, 'upper_shelf_toughness': cap*kf,
                           'cap_basis': ('User-supplied upper-shelf value (9F.4.4); its basis requires engineering review.' if supplied_cap else
                                         '9F.4.4.2 Option B: upper bound of 9F.4.2.1(e), unknown-chemistry default 100 ksi√in (PDF 882).'),
                           'cap_applied': cap < raw, 'source': material.reference_source,
                           'applicability_note': material.applicability_note}
        if material.t0_method == 'exemption_curve':
            material_record.update(exemption_curve=material.exemption_curve, sulfur=material.sulfur,
                                   specified_yield=material.specified_yield)
        if t0_adjustment is not None:
            material_record['t0_adjustment'] = t0_adjustment
            label = {'static': 'quasi-static', 'dynamic': 'dynamic initiation K1d', 'arrest': 'crack arrest KIR'}[t0_adjustment['loading_rate']]
            warnings.append(f'Master Curve T0 adjusted from {t0_adjustment["t0_static"]:.4g} to {t0:.4g} ({label}; 9F.4.5–9F.4.7). '
                            'The adjustments are correlations with the stated chemistry and loading basis; they require engineering review.')
        if not literal:
            embedded_ring = length_basis.startswith('embedded 360°')   # 0.99.52 (R-80, EDR-H95): a ring inside the wall, read in the crack plane
            warnings.append(f'Master Curve length L (Eq. 9F.83): 2c read as the flaw\'s {"length in the crack plane" if embedded_ring else "surface length"} '
                            f'for this crack ({length_basis}); this reading is an interpretation pending PE confirmation '
                            f'({"EDR-H94, EDR-H95" if embedded_ring else "EDR-H94"}).')
        warnings.append('Master Curve toughness (9F.4.3) for ferritic steels in the transition region at the stated cumulative probability. '
                        'T0 basis, material eligibility, service degradation shifts and the upper-shelf limit require review.')
    elif material.mode == 'asme_viii':
        from .toughness_9f import asme_viii_toughness
        T = request.inputs.temperature
        k_unit, detail = asme_viii_toughness(T, material.exemption_curve, _specified_yield(material, si)/(1.0 if si else 1000.0), material.rate, si)
        if not math.isfinite(k_unit) or k_unit <= 0:
            raise ValueError('9F.40–9F.43 give no positive toughness for this yield strength and temperature.')
        toughness = k_unit/kf if si else k_unit*1000
        material_record = {'mode': 'asme_viii', 'exemption_curve': material.exemption_curve, 'specified_yield': material.specified_yield,
                           'rate': material.rate, 'assessment_temperature': T, 'temperature_unit': '°C' if si else '°F', **detail,
                           'equation': f'9F.3.5, Eq. {detail["equation"]}: {"K_Id" if material.rate == "dynamic" else "K_IC"} = '
                                       f'{"0.1594·" if si else ""}σmsys(√3 + (√3 − {"186.16" if si else "27"}/σmsys)·tanh[(T − (D{" − " + str(detail["shift"]) if detail["shift"] else ""}))/C]), '
                                       f'D = {detail["D"]:g}, C = {detail["C"]:g} (9F.27/9F.28)',
                           'source': material.reference_source, 'applicability_note': material.applicability_note}
        warnings.append('ASME VIII Div 1/2 toughness (9F.3.5): the exemption-curve assignment and the specified minimum yield are user statements; '
                        'the curve is consistent with the code toughness rules, not a measured toughness.')
    elif material.mode == 'test_data':
        if material.test_input == 'j':
            k_unit = k_from_j(material.test_j, material.modulus, material.poisson, si)/(1.0 if si else 1.0)
            eqs_ = ['9F.76']; form = 'K = (J·E/(1 − ν²))^½ (9F.76/9F.36)'
        else:
            flow = (material.test_yield + material.test_tensile)/2
            k_unit = math.sqrt(material.test_m*flow*material.modulus*material.test_ctod/(1 - material.poisson**2))
            k_unit = k_unit/math.sqrt(1000) if si else k_unit
            eqs_ = ['9F.77', '9F.78']; form = 'K = (m·σf·E·δ/(1 − ν²))^½ with σf = (σys + σuts)/2 (9F.77/9F.78)'
        toughness = k_unit/kf if si else k_unit
        material_record = {'mode': 'test_data', 'test_input': material.test_input, 'equations': eqs_, 'equation': form,
                           'test_j': material.test_j, 'test_ctod': material.test_ctod, 'test_m': material.test_m, 'modulus': material.modulus,
                           'poisson': material.poisson, 'source': material.reference_source, 'applicability_note': material.applicability_note,
                           'size_note': 'No thickness adjustment: the test result is used as the toughness of the component (the Master Curve route applies 9F.79/9F.80).'}
        warnings.append('Toughness directly from a test J or CTOD: specimen validity, temperature and thickness representativeness are user statements.')
    else:
        tref_detail = None
        if material.tref_method == 'charpy_exemption':
            from .toughness_9f import charpy_tref
            tref_unit, tref_detail = charpy_tref(material.exemption_curve, _specified_yield(material, si)/(1.0 if si else 1000.0), material.steel_type,
                                                 material.charpy_energy, si)
            tref_detail = {'basis': 'charpy_exemption', **tref_detail}
            ref_input = tref_unit
        elif material.tref_method == 'table_9_2':
            # 0.99.73 (owner decision of 2 November 2026, EDR-H98): T_ref from Part 9 Table 9.2 / 9.2M, the Level 1 reference temperature
            # (9F.2.4.4, Eqs. 9F.30–9F.33), by linear interpolation in σmsys within the printed rows; outside them the lookup refuses.
            from .level1 import reference_temperature
            smys = _specified_yield(material, si)/(1.0 if si else 1000.0)                         # MPa, or ksi for the printed US table
            tref_unit, lookup = reference_temperature('SI' if si else 'US', material.steel_type, material.exemption_curve, smys)
            tref_detail = {'basis': 'table_9_2', 'exemption_curve': material.exemption_curve, 'steel_type': material.steel_type,
                           'cv_basis': '20 J / 15 ft·lb (carbon) or 27 J / 20 ft·lb (low alloy), fixed by Table 9.2 (9F.2.4.4)',
                           'equation': {'carbon': '9F.30 (SI) / 9F.31 (US)', 'low_alloy': '9F.32 (SI) / 9F.33 (US)'}[material.steel_type],
                           'tref': tref_unit, **lookup}
            ref_input = tref_unit
        else:
            ref_input = material.reference_temperature
        tref = ref_input*9/5+32 if si else ref_input
        if not math.isfinite(tref) or tref < -459.67:
            raise ValueError('Reference temperature must be finite and at or above absolute zero.')
        delta = values['temperature']-tref
        if material.curve == 'KIC':
            raw = 1000*(33.2+2.806*math.exp(.02*(delta+100)))
            equation = '9F.45 (US); PTB-14:2023 pp. 9-17 and 9-85'
        else:
            raw = 1000*(26.8+1.223*math.exp(.0144*(delta+160)))
            equation = '9F.47 (US); Demethanizer report printed pp. 17 and 63'
        if not math.isfinite(raw):
            raise ValueError('Indexed curve exceeds the supported numerical range.')
        supplied_cap = material.upper_shelf_toughness is not None
        # No chemistry qualification is represented in the current input model.
        # Use 9F.4.2.1(e)(1)'s unknown-chemistry cap in the engine's US basis.
        cap = material.upper_shelf_toughness/kf if supplied_cap else 100000.0
        if not math.isfinite(cap):
            raise ValueError('Upper-shelf cap exceeds the supported numerical range.')
        toughness = min(raw, cap)
        material_record = {'mode': material.mode, 'curve': material.curve,
                           'reference_temperature': ref_input,
                           'assessment_temperature': request.inputs.temperature,
                           'temperature_unit': '°C' if si else '°F',
                           'source': material.reference_source, 'applicability_note': material.applicability_note,
                           'equation': equation, 'uncapped_toughness': raw*kf,
                           'upper_shelf_toughness': cap*kf,
                           'cap_basis': ('User-supplied override; chemistry/test basis requires engineering review.' if supplied_cap else
                                         'Unknown-chemistry default: 100 ksi√in, converted consistently to display units; supplied 2021 9F.4.2.1(e)(1), PDF 882 / printed 9F-12. Publication status unverified.'),
                           'cap_applied': cap < raw}
        material_record['tref_basis'] = material.tref_method
        if tref_detail is not None:
            material_record['tref_derivation'] = tref_detail
        if material.hydrogen is not None:
            material_record['hydrogen'] = material.hydrogen
            material_record['hydrogen_rule'] = ('Hydrogen embrittlement possible or unknown → KIR (crack-arrest lower bound, 9F.4.6.2)' if material.hydrogen != 'no'
                                                else 'No hydrogen embrittlement → KIC')
        if material.tref_method == 'table_9_2':
            warnings.append('Indexed toughness is a numerical ferritic-material curve estimate. Tref is the Part 9 Table 9.2 Level 1 reference temperature '
                            '(9F.2.4.4) for the selected exemption curve, steel group and σmsys, interpolated between the printed rows (owner decision, EDR-H98); '
                            'material applicability and any upper-shelf limit require review.')
        else:
            warnings.append('Indexed toughness is a numerical ferritic-material curve estimate. Tref selection, material applicability and any upper-shelf limit require review; they are not derived from Table 9.2.')
        if not supplied_cap:
            warnings.append('No chemistry qualification or cap override was supplied. Indexed toughness is capped at 100 ksi√in using the supplied 2021 unknown-chemistry rule; Tref and material eligibility still require review.')
        elif cap > 100000:
            warnings.append('The supplied upper-shelf override exceeds the 100 ksi√in unknown-chemistry cap. Establish the qualifying chemistry or test-data basis under 9F.4.2.1(e); the application does not verify that basis.')
    if not math.isfinite(toughness) or toughness <= 0:
        raise ValueError('Resolved toughness exceeds the supported numerical range.')
    values['toughness'] = toughness
    material_record.update(toughness=toughness*kf, unit='MPa√m' if si else 'psi√in')

    profiles = {}
    for kind in ('residual', 'secondary'):
        option = getattr(request.stress_profiles, kind)
        record = {'mode': option.mode, 'coordinate': ('Uniform or zero profile; coordinate independent.' if outside
                                                    else 'x = 0 at the weld-toe (cracked) surface; σ(x) = Σ σi (x/t)^i' if request.fillet is not None
                                                    else 'x = 0 at the cracked surface (the inside surface of the cylinder templates; for an embedded '
                                                         'crack the surface from which d1 is measured); σ(x) = Σ σi (x/t)^i'),
                  'unit': 'MPa' if si else 'psi'}
        if option.mode == 'none':
            vector = [0.0]*5
            record['source'] = 'No secondary stress supplied.'
        elif option.mode == 'uniform':
            vector = [values['residual_stress'], 0.0, 0.0, 0.0, 0.0]
            record['source'] = getattr(option, 'source', None) or 'Supplied uniform residual stress input.'
            if getattr(option, 'source', None):
                record['sourced'] = True
        elif option.mode == 'polynomial':
            vector = [v/sf for v in option.coefficients]
            record['source'] = option.source
            basis = getattr(option, 'basis', None)
            if basis is not None and kind == 'residual':
                # 0.98.13 (EDR-C124): the 9D.2.7 alternative-solution route or a 9D.2.8 welding simulation, recorded with the clause's conditions.
                record['basis'] = basis
                record['basis_clause'] = '9D.2.8' if basis == 'welding_simulation' else '9D.2.7'
                if basis == 'welding_simulation':
                    from .residual_9d import SIMULATION_GUIDANCE   # 0.98.14: the 9D.13 conditions stated with the record
                    record['simulation_guidance'] = [dict(g) for g in SIMULATION_GUIDANCE]
                record['basis_note'] = ('9D.2.8: welding-simulation results are to be interpreted conservatively with respect to the flaw position in the '
                                        'simulated stress field and the overall magnitude; 9D.13 gives the guidance.' if basis == 'welding_simulation' else
                                        '9D.2.7: every assumption behind the alternative residual stress distribution is to be documented with the assessment; '
                                        'a distribution from a single literature source needs specific information confirming its accuracy.')
        elif option.mode == 'annex_9d':
            vector, detail = annex_9d_profile(option, values['thickness'], si, depth_in=values['depth'], length_factor=lf)
            check_annex_9d_target(request, option, detail)
            pt = getattr(option, 'pressure_test', None)
            if pt is not None:
                if option.condition != 'as_welded':
                    raise ValueError('9D.4.2: the effects of test pressure and PWHT shall be evaluated separately, not in combination; '
                                     'apply the pressure-test reduction to the as-welded distribution only.')
                if pt.flaw_timing != 'after_test':
                    raise ValueError('9D.4.2 asks whether the flaw was present before the pressure test; the reduction is applied here only to a '
                                     'flaw that formed after the test (EDR-E05).')
                vector = [v*pt.factor for v in vector]
                detail['pressure_test'] = {'factor': pt.factor, 'basis': pt.basis, 'flaw_timing': pt.flaw_timing,
                                           'note': '9D.4.2: the as-welded distribution is multiplied by the quantified factor; '
                                                   'Annex O of reference [4] is to be used with caution for vessels.'}
            pages = detail['source_pdf_pages']
            record.update(source=option.source, applicability_note=option.applicability_note,
                          equation=', '.join(detail['equations']) + f' (supplied 2021 Annex 9D, PDF {pages[0]}–{pages[-1]})',
                          annex_9d={**{k: v for k, v in detail.items() if not k.endswith('_psi')},
                                    'residual_yield_strength': detail['residual_yield_psi']*sf,
                                    **{k[:-4]: v*sf for k, v in detail.items() if k.endswith('_psi') and k != 'residual_yield_psi'},
                                    'weld_width': option.weld_width, 'distance': option.distance,
                                    **({'repair_depth': option.repair_depth} if option.weld == 'repair' else {}),
                                    **({'mean_radius': option.mean_radius} if option.mean_radius is not None else {}),
                                    'length_unit': 'mm' if si else 'in'})
            warnings.append('Annex 9D residual profile: weld type, PWHT condition, reference surface, yield basis and distance are user '
                            'statements; remote-from-discontinuity profiles only. ' + ('A quantified 9D.4.2 pressure-test reduction is applied (factor '
                            f'{pt.factor:g}); its basis requires engineering review.' if pt is not None else 'No pressure-test reduction (9D.4.2) is applied.'))
        else:
            width, distance, weld_yield = option.weld_width/lf, option.distance/lf, option.weld_yield_strength/sf
            ratio = distance/width
            # Only the explicitly described attenuation interval is implemented.
            if ratio < 1-1e-12 or ratio > 2+1e-12:
                raise ValueError('The Example 9.5 weld branch requires distance / weld width between 1 and 2 inclusive.')
            attenuation = min(1.0, max(0.0, 2-ratio))
            residual_yield = weld_yield+10000
            maximum = 1.230*residual_yield
            vector = [maximum*attenuation, 0.0, 0.0, 0.0, 0.0]
            record.update(source=option.source, applicability_note=option.applicability_note,
                          equation='9D.3.3 / 9D.22 / 9D.24; PTB-14:2023 pp. 9-16–9-17',
                          weld_yield_strength=option.weld_yield_strength, residual_yield_strength=residual_yield*sf,
                          weld_width=option.weld_width, distance=option.distance, length_unit='mm' if si else 'in',
                          distance_over_width=ratio, attenuation=attenuation, maximum_stress=maximum*sf)
            warnings.append('Selected Example 9.5 residual branch: as-welded full-penetration longitudinal seam, parallel flaw, uniform maximum through thickness, distance/weld width from 1 to 2. Other weld conditions and PWHT are not implemented.')
        if not all(math.isfinite(v) for v in vector):
            raise ValueError('Stress profile exceeds the supported numerical range.')
        if (any(v != 0 for v in vector[1:]) and method != 'KCSCLE2' and request.pressure_sif != 'equation_9b_187'
                and request.circumferential is None and request.sphere is None and request.plate is None and getattr(request, 'hole', None) is None and getattr(request, 'arbitrary', None) is None and request.embedded is None and request.nozzle is None and request.bar is None and request.ring is None and request.fillet is None):
            raise ValueError('Nonuniform secondary/residual profiles require KCSCLE2 or full Eq. 9B.187 with A0 and A1.')
        record['coefficients'] = [v*sf for v in vector]
        values[kind+'_profile'] = vector
        profiles[kind] = record
    if getattr(material, 'mode', None) == 'master_curve' and material.constraint_9h is not None:
        from .constraint_9h import apply_9h
        k_input, record = apply_9h(request, profiles, material_record, si)
        values['toughness'] = k_input/kf if si else k_input
        material_record.update(toughness=k_input, constraint_9h=record)
        warnings.append(f'Annex 9H constraint-modified toughness: T0 {record["t0"]:.4g} → T0CM {record["t0_cm"]:.4g} (ΔT0 = {record["delta_t0"]:.4g}); '
                        'the 9H.1.2 limits (material, surface flaw, linearised stresses, brittle fracture only) are user statements.')
    return material_record, profiles, warnings
