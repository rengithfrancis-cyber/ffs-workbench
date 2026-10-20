"""Annex 9E crack opening area for through-wall cracks in cylinders and spheres (9E.1, 9E.2.1–9E.2.4; PDF 859–870).

Longitudinal cracks (9E.2.1): Eq. 9E.1 (pressure), Eq. 9E.4 (linear distribution σ0 + σ1·x/t) and Eq. 9E.5 (membrane and
through-wall bending) with Hp, H0, H1 from Tables 9E.1 (inside surface) and 9E.2 (outside surface).

Circumferential cracks (9E.2.2): Eq. 9E.10 (pressure), 9E.13/9E.14 (linear or membrane/bending) and 9E.19 (global bending
moment) with H0, H1, H5 from Tables 9E.3/9E.4; their row groups are printed as Hp, H0, H1, and the c -> 0 limits identify
them as H0, H1, H5 (EDR-A05).

Meridional cracks in spheres (9E.2.3): Eq. 9E.22 (pressure) and 9E.25/9E.26 with eighth-order polynomial Hp, H0, H1 from
Tables 9E.5/9E.6 (Ri/t 3–100). The source states no lambda range; a project limit lambda <= 8 is applied (EDR-C10).

Stress distribution (9E.2.x.2, "σ0 and σ1 determined in accordance with Annex 9B"): the membrane and bending stresses may be
entered directly, as the linear coefficients σ0, σ1 (x from the inside surface, EDR-C103), or as a fourth-order polynomial
whose statically equivalent membrane and bending stresses follow Eqs. 9B.4/9B.5 (EDR-C105).

Plasticity (9E.2.4): Eq. 9E.32 for 0 <= Lr <= 1.2, with Lr entered with its basis or computed from the Part 9 through-wall
reference stress (RCTCL Eq. 9C.47 with Eqs. 9C.48/9C.49 and 9C.8; RCTCC1/RCTCC2 Eqs. 9C.51–9C.63; RSTC Eq. 9C.47 with
9C.109/9C.110 and 9C.15) when a yield strength is given. Lr > 1.2 reports the elastic COA.

Applicability (9E.1): every result records the 9E.1.1 scope and the 9E.1.2 conditions — remote from a structural
discontinuity (9E.1.2.1) and mean material properties (9E.1.2.2) as the engineer's declarations, the crack taper and closure
check (9E.1.2.3), the residual-stress rotation statement (9E.1.2.4) and the net-section moment orientation (9E.1.2.5).

Any consistent unit set may be used: lengths and stresses in the input units give COA in length². Leak-rate and
leak-before-break procedures belong to Part 9 (9.5.2) and are not part of this module.
"""
from copy import deepcopy
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace

from .sphere import mt_sphere, pressure_pm_pb
from .through_wall import _circumferential_reference, folias_mt

COA_VERSION = '1.3.0'   # 1.3.0: 9E.1 conditions, Annex 9B stress distributions, computed through-wall Lr (0.98.3)
DATASETS = {'longitudinal': ('table_9e_1_2_2021.json', '16858da825a5bb54794f78c50620023c757c94429e799420807f9bfa67594455'),
            'circumferential': ('table_9e_3_4_2021.json', '2a8eb871c976200d9c68dc3ffa4fe651443858b15e6a945932fc6f2d97256451'),
            'sphere_meridional': ('table_9e_5_6_2021.json', '0779998bd0747a837f39f926d2be85edf974d407efb1919d94470cfba37d7e4f')}
PARAMETERS = {'longitudinal': ('Hp', 'H0', 'H1'), 'circumferential': ('H0', 'H1', 'H5'), 'sphere_meridional': ('Hp', 'H0', 'H1')}
SCOPE = ('Annex 9E gives elastic crack opening areas for through-wall cracks in cylinders and spheres under membrane and/or bending '
         'stresses (reference [1]) with a plasticity correction (9E.2.4); the alternative COA methods of references [2]–[6] are not implemented.')


@lru_cache(maxsize=3)
def _dataset(orientation='longitudinal'):
    filename, expected = DATASETS[orientation]
    raw = Path(__file__).with_name('data').joinpath(filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f'Annex 9E {orientation} COA dataset integrity check failed.')
    return json.loads(raw)


def fit(coefficients, lam):
    # Tables 9E.1/9E.2: (A0..A3)/(1 + A4..A7 terms); Tables 9E.3/9E.4: (A0..A2)/(1 + A3..A5 terms);
    # Tables 9E.5/9E.6: polynomial A0 + A1·λ + … + A8·λ⁸.
    if len(coefficients) == 9:
        return sum(a*lam**i for i, a in enumerate(coefficients))
    half = len(coefficients)//2
    numerator = sum(a*lam**i for i, a in enumerate(coefficients[:half]))
    denominator = 1 + sum(a*lam**(i+1) for i, a in enumerate(coefficients[half:]))
    if not denominator > 0:
        raise ValueError('The Table 9E fit is not defined at this shell parameter (non-positive denominator).')
    return numerator/denominator


def parameters(surface, ri_over_t, lam, orientation='longitudinal'):
    """H parameters at Ri/t, interpolating linearly in Ri/t between tabulated rows."""
    data = _dataset(orientation)
    rows = data['ri_over_t']
    if ri_over_t < rows[0] and not math.isclose(ri_over_t, rows[0], rel_tol=1e-12):
        raise ValueError(f'Ri/t = {ri_over_t:.6g} is below the Annex 9E tables (Ri/t ≥ {rows[0]:g}); extrapolation is not supported.')
    if 'lambda_limit' in data and lam > data['lambda_limit']:
        raise ValueError(f"λ = {lam:.6g} exceeds the project limit λ ≤ {data['lambda_limit']:g} for the Table 9E.5/9E.6 polynomials "
                         '(the source states no range; the fits stay positive and increasing only to about λ = 9).')
    used = min(max(ri_over_t, rows[0]), rows[-1])  # table note 2: Ri/t > 100 uses 100
    exact = next((r for r in rows if math.isclose(used, r, rel_tol=1e-12)), None)
    bracket = [exact] if exact is not None else [max(r for r in rows if r < used), min(r for r in rows if r > used)]
    weights = [1.0] if exact is not None else [(bracket[1]-used)/(bracket[1]-bracket[0]), (used-bracket[0])/(bracket[1]-bracket[0])]
    table = data['coefficients'][surface]
    values = {name: math.fsum(w*fit(table[name][str(r)], lam) for r, w in zip(bracket, weights)) for name in PARAMETERS[orientation]}
    return values, {'ri_over_t': ri_over_t, 'ri_over_t_used': used, 'rows': bracket, 'weights': weights}


def plasticity_factor(lr):
    if not 0 <= lr <= 1.2:
        raise ValueError('Eq. 9E.32 is valid for 0 ≤ Lr ≤ 1.2.')
    return 1.008 - 0.33015*lr**2 + 5.53696*lr**4 - 3.96974*lr**6 + 2.00844*lr**8


def equivalent_membrane_bending(coefficients):
    """Statically equivalent membrane and bending stresses of an Annex 9B through-wall distribution σ(x) = Σ σi (x/t)^i, x from
    the inside surface: Eqs. 9B.4 and 9B.5 (a linear distribution σ0 + σ1·x/t gives σm = σ0 + σ1/2 and σb = −σ1/2)."""
    s0, s1, s2, s3, s4 = (list(coefficients) + [0.0]*5)[:5]
    membrane = s0 + s1/2 + s2/3 + s3/4 + s4/5                                          # Eq. 9B.4
    bending = -(s1/2 + s2/2 + 9*s3/20 + 6*s4/15)                                        # Eq. 9B.5
    return membrane, bending


def stress_basis(spec):
    """Membrane and bending stresses for Eq. 9E.5/9E.14/9E.26 from the entered form (9E.2.x.2: 'determined in accordance with Annex 9B')."""
    distribution = getattr(spec, 'stress_distribution', None)
    if distribution is None:
        return spec.membrane, spec.bending, {'form': 'membrane_bending', 'membrane': spec.membrane, 'bending': spec.bending, 'equations': []}
    form, coefficients = distribution.form, list(distribution.coefficients)
    membrane, bending = equivalent_membrane_bending(coefficients)
    basis = {'form': form, 'coefficients': coefficients, 'membrane': membrane, 'bending': bending,
             'sigma0': membrane + bending, 'sigma1': -2*bending,
             'equations': ['9B.4', '9B.5'] if form == 'fourth_order' else [],
             'convention': 'x measured from the inside surface; σ0 = σm + σb and σ1 = −2σb for the linear form (exact identity)'}
    if form == 'fourth_order':
        basis['note'] = ('The COA solution is written for a membrane and through-wall bending distribution; the fourth-order polynomial is '
                         'replaced by its statically equivalent membrane and bending stresses (Eqs. 9B.4/9B.5, EDR-C105).')
    return membrane, bending, basis


def through_wall_load_ratio(spec, lam, membrane, bending):
    """Lr of the through-wall crack from the Part 9 reference stress (9E.2.4: 'computed using the procedures in Part 9')."""
    ri, t, p, orientation = spec.inside_radius, spec.thickness, spec.pressure, spec.orientation
    ro = ri + t
    if orientation == 'longitudinal':
        pm, pb = p*ri/t + membrane, p/2 + bending                                    # Eqs. 9C.48/9C.49 with the entered membrane and bending superposed
        if pm <= 0:
            raise ValueError('A compressive or zero primary membrane stress is outside the RCTCL reference-stress branch: enter the through-wall Lr and its basis.')
        mt = folias_mt(lam)                                                           # Eq. 9C.8
        ref = (pb + math.sqrt(pb**2 + 9*(mt*pm)**2))/3                                # Eq. 9C.47
        record = {'branch': 'RCTCL', 'pm': pm, 'pb': pb, 'mt': mt, 'sigma_ref': ref, 'equations': ['9C.47', '9C.48', '9C.49', '9C.8']}
    elif orientation == 'sphere_meridional':
        pm0, pb0 = pressure_pm_pb(p, ri, t)                                           # Eqs. 9C.109/9C.110
        pm, pb = pm0 + membrane, pb0 + bending
        if pm <= 0:
            raise ValueError('A compressive or zero primary membrane stress is outside the RSTC reference-stress branch: enter the through-wall Lr and its basis.')
        mt = mt_sphere(lam)                                                           # Eq. 9C.15
        ref = (pb + math.sqrt(pb**2 + 9*(mt*pm)**2))/3                                # Eq. 9C.47
        record = {'branch': 'RSTC', 'pm': pm, 'pb': pb, 'mt': mt, 'sigma_ref': ref, 'equations': ['9C.47', '9C.109', '9C.110', '9C.15']}
    else:
        if spec.half_length >= math.pi*(ri + t/2):
            raise ValueError('The circumferential crack half-length must be less than half the mean circumference (θ = c/Rm < π).')
        pressure_mode = bool(p or spec.moment)
        if pressure_mode and bending:
            raise ValueError('With internal pressure or a net-section moment the circumferential reference stress (9C.5.2/9C.5.3) takes no '
                             'through-wall bending stress: enter the through-wall Lr and its basis.')
        proxy = SimpleNamespace(inside_radius=ri, thickness=t, half_length=spec.half_length, pressure=p,
                                axial_force=membrane*math.pi*(ro**2 - ri**2), moment=abs(spec.moment),
                                yield_strength=spec.yield_strength, membrane_stress=membrane, bending_stress=bending)
        record = dict(_circumferential_reference(proxy, pressure_mode))
        if membrane and pressure_mode:
            record['axial_force_equivalent'] = proxy.axial_force
            record['note'] = 'The entered membrane stress enters Eq. 9C.57 as the net-section axial force σm·π(Ro² − Ri²).'
        if spec.moment < 0:
            record['moment_note'] = 'The reference stress uses the moment magnitude (Eq. 9C.61); its closing orientation is reported under 9E.1.2.5.'
    record['yield_strength'] = spec.yield_strength
    record['lr'] = record['sigma_ref']/spec.yield_strength
    return record


def _declaration(value, clause, met, unmet, missing):
    if value is True:
        return {'clause': clause, 'status': 'declared_met', 'statement': met}
    if value is False:
        return {'clause': clause, 'status': 'declared_not_met', 'statement': unmet}
    return {'clause': clause, 'status': 'not_declared', 'statement': missing}


def crack_opening_area(spec, unit_system):
    ri, t, c, e = spec.inside_radius, spec.thickness, spec.half_length, spec.modulus
    ro = ri + t
    lam = 1.818*c/math.sqrt(ri*t)
    length = 'mm' if unit_system == 'SI' else 'in'
    orientation = spec.orientation
    data = _dataset(orientation)
    membrane, bending, basis = stress_basis(spec)
    yield_strength = getattr(spec, 'yield_strength', None)
    load_ratio, load_ratio_source, lr_basis = spec.load_ratio, spec.load_ratio_source, None
    if load_ratio is None and yield_strength is not None:
        lr_basis = through_wall_load_ratio(spec, lam, membrane, bending)
        load_ratio = lr_basis['lr']
        load_ratio_source = (f"Computed from the {lr_basis['branch']} through-wall reference stress (Eqs. {', '.join(lr_basis['equations'])}) "
                             f"with the entered yield strength (9E.2.4).")
    gamma = plasticity_factor(load_ratio) if load_ratio is not None and load_ratio <= 1.2 else None
    results = {}
    for surface in ('inside', 'outside'):
        h, interpolation = parameters(surface, ri/t, lam, orientation)
        shape = 2*math.pi*c**2/e
        moment = 0.0
        if orientation == 'longitudinal':
            pressure = h['Hp']*(spec.pressure*ro/t)*shape                                   # Eq. 9E.1
        elif orientation == 'sphere_meridional':
            pressure = h['Hp']*(spec.pressure*ro**2/(ro**2-ri**2))*shape                    # Eq. 9E.22
        else:
            pressure = h['H0']*(spec.pressure*ro**2/(ro**2-ri**2))*shape                    # Eq. 9E.10
            moment = h['H5']*(spec.moment*ro/((math.pi/4)*(ro**4-ri**4)))*shape             # Eq. 9E.19
        stress = (membrane*h['H0'] + bending*(h['H0']-2*h['H1']))*shape                      # Eq. 9E.5 / 9E.14 / 9E.26 (= 9E.4 / 9E.13 / 9E.25)
        elastic = pressure + stress + moment
        corrected = gamma*elastic if gamma is not None else None
        for value in (pressure, stress, elastic):
            if not math.isfinite(value):
                raise ValueError('Crack opening area exceeds the supported numerical range.')
        results[surface] = {'table': data['tables'][surface], **h, 'interpolation': interpolation,
                            'coa_pressure': pressure, 'coa_membrane_bending': stress, 'coa_global_bending': moment, 'coa_elastic': elastic,
                            'coa': corrected, 'closed': elastic <= 0}
    inside, outside = results['inside'], results['outside']
    closed = [s for s in ('inside', 'outside') if results[s]['closed']]
    taper = outside['coa_elastic']/inside['coa_elastic'] if inside['coa_elastic'] > 0 else None

    # 9E.1 scope and conditions, recorded on every result and printed in the report.
    conditions = [{'clause': '9E.1.1', 'status': 'stated', 'statement': SCOPE},
                  _declaration(getattr(spec, 'remote_from_discontinuity', None), '9E.1.2.1',
                               'Declared: the crack is in the centre of an effectively infinite body, away from structural discontinuities.',
                               'Declared not met: the crack is near a structural discontinuity; the membrane and bending stresses entered must come '
                               'from a stress analysis model that includes the discontinuity (9E.1.2.1).',
                               'Not declared: the solutions assume a crack away from structural discontinuities (for example a nozzle intersection); '
                               'near one, the stresses entered must come from a model of the discontinuity.'),
                  _declaration(getattr(spec, 'mean_properties', None), '9E.1.2.2',
                               'Declared: mean material properties relevant to the expected condition of the component are used (E entered as a mean '
                               'value; time-dependent changes, weld property variation and residual welding stresses considered).',
                               'Declared not met: the properties entered are not mean values for the expected condition; the COA is not a best estimate.',
                               'Not declared: mean material properties for the expected condition should be used (degradation, relaxation, '
                               'redistribution, weld variation and residual stresses considered).')]
    if len(closed) == 2:
        conditions.append({'clause': '9E.1.2.3', 'status': 'not_met',
                           'statement': 'Complete crack closure: the elastic COA is non-positive at both surfaces, so a leak-before-break analysis cannot be justified.'})
    elif closed:
        conditions.append({'clause': '9E.1.2.3', 'status': 'warning',
                           'statement': f'Crack closure at the {closed[0]} surface (non-positive elastic COA): the leak path is closed there and the leak area '
                                        'is zero; through-wall bending has rotated the crack faces shut.'})
    else:
        conditions.append({'clause': '9E.1.2.3', 'status': 'checked',
                           'statement': f'Open at both surfaces; taper (outside/inside elastic COA) = {taper:.4g}. Through-wall bending rotates the crack faces; '
                                        'the reference [7] taper model is not implemented.'})
    residual = (getattr(spec, 'residual_rotation', '') or '').strip()
    conditions.append({'clause': '9E.1.2.4', 'status': 'stated' if residual else 'not_stated',
                       'statement': ('Residual-stress crack-face rotation (reference [8]) — engineer\'s evaluation: ' + residual) if residual else
                                    'Residual-stress crack-face rotation is not included in the COA; its effect should be evaluated (reference [8]) and recorded.'})
    if orientation != 'circumferential':
        conditions.append({'clause': '9E.1.2.5', 'status': 'not_applicable', 'statement': 'Net-section moment orientation applies to circumferential cracks in cylinders.'})
    elif spec.moment == 0:
        conditions.append({'clause': '9E.1.2.5', 'status': 'not_applicable', 'statement': 'No net-section bending moment entered.'})
    elif spec.moment > 0:
        conditions.append({'clause': '9E.1.2.5', 'status': 'checked',
                           'statement': 'Net-section moment entered as opening (positive: the crack is centred on the tensile side). A crack not centred on the '
                                        'tensile side opens asymmetrically, which the Eq. 9E.19 solution does not model.'})
    else:
        reduction = {s: (-results[s]['coa_global_bending']/(results[s]['coa_pressure'] + results[s]['coa_membrane_bending'])
                         if results[s]['coa_pressure'] + results[s]['coa_membrane_bending'] > 0 else None) for s in results}
        text = ', '.join(f"{s} {reduction[s]*100:.1f} %" if reduction[s] is not None else f'{s} n/a' for s in reduction)
        conditions.append({'clause': '9E.1.2.5', 'status': 'not_met' if closed else 'warning',
                           'statement': f'Net-section moment entered as closing (negative: the crack lies on the compressive side); its term reduces the '
                                        f'opening by {text} of the pressure and membrane/bending opening'
                                        + (f'; closure at the {", ".join(closed)} surface.' if closed else '; partial closure, no surface fully closed.')})
    if load_ratio is None:
        conditions.append({'clause': '9E.2.4', 'status': 'not_applied', 'statement': 'No load ratio supplied: plasticity correction not applied; COA values are elastic only.'})
    elif gamma is None:
        conditions.append({'clause': '9E.2.4', 'status': 'outside_range', 'statement': f'Lr = {load_ratio:.4g} > 1.2: Eq. 9E.32 is not valid; the elastic COA is reported.'})
    else:
        conditions.append({'clause': '9E.2.4', 'status': 'applied', 'statement': f'γp = {gamma:.6g} at Lr = {load_ratio:.4g} ({load_ratio_source or "basis not stated"}).'})

    notes = [('Linear-elastic superposition of Eq. 9E.1 (pressure) and Eq. 9E.5 (membrane and through-wall bending).' if orientation == 'longitudinal' else
              'Meridional crack in a sphere: linear-elastic superposition of Eq. 9E.22 (pressure) and Eq. 9E.26 (membrane and through-wall bending) '
              'with the Table 9E.5/9E.6 polynomials, used only for λ ≤ 8 (project limit).' if orientation == 'sphere_meridional' else
              'Linear-elastic superposition of Eq. 9E.10 (pressure), Eq. 9E.14 (membrane and through-wall bending) and Eq. 9E.19 (global bending). '
              'Table row groups printed as Hp, H0, H1 are used as H0, H1, H5, as their c → 0 limits require. The orientation of the net-section '
              'moment relative to the crack may cause asymmetric or partial closure (9E.1.2.5).'),
             'The solutions assume a crack remote from structural discontinuities (9E.1.2.1); mean material properties '
             'should be used (9E.1.2.2). Residual-stress crack-face rotation (9E.1.2.4) is not included.']
    if basis['form'] != 'membrane_bending':
        notes.append(f"Stress distribution entered as the {basis['form'].replace('_', '-')} Annex 9B form: σm = {membrane:.6g}, σb = {bending:.6g} "
                     f"(σ0 = {basis['sigma0']:.6g}, σ1 = {basis['sigma1']:.6g}; x from the inside surface).")
    if closed:
        notes.append('Non-positive elastic COA at a surface indicates crack closure there; if complete closure occurs, '
                     'a leak-before-break analysis cannot be justified (9E.1.2.3).')
    if ri/t > 100:
        notes.append('Ri/t > 100: Ri/t = 100 is used for Hp, H0 and H1 (table note 2).')
    if load_ratio is None:
        notes.append('No load ratio supplied: plasticity correction (9E.2.4) not applied; COA values are elastic only.')
    elif gamma is None:
        notes.append(f'Lr = {load_ratio:.4g} > 1.2: Eq. 9E.32 is not valid; the elastic COA is reported (9E.2.4).')
    equations = {'longitudinal': ['9E.1', '9E.5'], 'circumferential': ['9E.10', '9E.14', '9E.19'],
                 'sphere_meridional': ['9E.22', '9E.26']}[orientation]
    if basis['form'] != 'membrane_bending':
        equations = equations + [{'longitudinal': '9E.4', 'circumferential': '9E.13', 'sphere_meridional': '9E.25'}[orientation]] + basis['equations']
    if gamma is not None:
        equations = equations + ['9E.31', '9E.32']
    if lr_basis is not None:
        equations = equations + lr_basis['equations']
    clause = {'longitudinal': '9E.2.1', 'circumferential': '9E.2.2', 'sphere_meridional': '9E.2.3'}[orientation]
    return {'coa_version': COA_VERSION, 'orientation': orientation, 'clause': clause, 'equations': equations,
            'lambda': lam, 'outside_radius': ro, 'plasticity_factor': gamma, 'load_ratio': load_ratio,
            'load_ratio_source': load_ratio_source, 'load_ratio_basis': lr_basis, 'stress_basis': basis,
            'length_unit': length, 'area_unit': length+'²', 'surfaces': results, 'taper': taper, 'closed_surfaces': closed,
            'conditions': conditions,
            'dataset': {'id': data['id'], 'version': data['version'], 'sha256': DATASETS[orientation][1],
                        'source': deepcopy(data['source']), 'interpolation': data['interpolation'], 'verification': data['verification']},
            'notes': notes, 'source_pdf_pages': [859, 860, 861, 862, 863, 865, 866, 867, 868, 869, 870]}
