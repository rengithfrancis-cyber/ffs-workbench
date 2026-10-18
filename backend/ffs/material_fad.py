"""Level 3 Method B material-specific FAD (owner decision 2026-10-17; supplied 2021 PDF).

Sources (read on the rendered pages): 9.4.4.1(b) STEPs 1–5 with Eqs. 9.19/9.20 (PDF 473); the Lr
cut-off menu of Figure 9.19 Note 2 (PDF 515), applied through option (e) Lr,max = sigma_f/sigma_ys with
the flow stress of Eq. 2E.9 (PDF 150); the engineering-to-true conversion Eqs. 2E.37/2E.38, valid to the
true ultimate stress (Annex 2E.3.3.1, PDF 152).

The provider is explicit and versioned: a calculation selects it by supplying the material curve, the
general Eq. 9.22 curve stays the default everywhere, and the general curve's numerics are untouched.
Method B is for base and weld metal only — the clause says the method "should not be used" for HAZ
flaws, so HAZ is refused. epsilon_ref is the total true strain read from the entered curve at the true
stress Lr·sigma_ys (piecewise-linear between the entered points; the segment from the origin to the
first point must be elastic within 5%, and nothing is extrapolated past the last point — the cut-off is
capped by data coverage instead). Interpretations: register EDR-C85.
"""
import hashlib
import json
import math

MATERIAL_FAD_VERSION = '1.0.0'


def _canonical_fingerprint(block):
    content = {key: value for key, value in block.items() if key != 'fingerprint'}
    return hashlib.sha256(json.dumps(content, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def material_fad_curve(spec, assessment_yield=None):
    """Validate the entered stress–strain data and build the Eq. 9.19/9.20 curve block (pure data)."""
    if spec.metal == 'haz':
        raise ValueError('Method B is only suitable for base and weld materials; it should not be used for '
                         'crack-like flaws in the HAZ (9.4.4.1(b)). Enter base- or weld-metal data.')
    ys, uts, modulus = spec.yield_strength, spec.tensile_strength, spec.modulus
    if not uts > ys:
        raise ValueError('The tensile strength must exceed the 0.2% offset yield strength.')
    if not modulus > 10*uts:
        raise ValueError('The elastic modulus is implausibly low against the tensile strength; '
                         'check the units (stress unit of the assessment).')
    if assessment_yield is not None and not math.isclose(ys, assessment_yield, rel_tol=1e-9, abs_tol=1e-12):
        raise ValueError('The Method B curve uses the same 0.2% offset yield strength as Lr: the entered '
                         'curve yield must equal the assessment yield strength.')
    points = [tuple(p) for p in spec.points]
    if len(points) < 7:
        raise ValueError('Enter at least seven stress–strain points; 9.4.4.1(b) STEP 1 recommends sampling '
                         'at stress/yield ratios 0.7, 0.8, 0.98, 1.0, 1.02, 1.1, 1.2 and every 0.1 up to the '
                         'tensile strength.')
    strains = [p[0] for p in points]
    stresses = [p[1] for p in points]
    if any(s <= 0 for s in strains) or any(v <= 0 for v in stresses):
        raise ValueError('Stress–strain points must have positive strain and stress.')
    if any(b <= a for a, b in zip(strains, strains[1:])):
        raise ValueError('Strains must increase strictly from point to point.')
    if any(b <= a for a, b in zip(stresses, stresses[1:])):
        raise ValueError('Stresses must increase strictly from point to point: a flat or falling segment '
                         'makes the strain at a given stress ambiguous (noninvertible data are refused).')
    if spec.data_type == 'engineering':
        if max(stresses) < uts*(1 - 1e-9):
            raise ValueError('The engineering curve must extend to the tensile strength '
                             '(9.4.4.1(b) STEP 1: intervals of 0.1·sigma_ys up to sigma_uts).')
        if max(stresses) > uts*(1 + 1e-9):
            raise ValueError('Engineering stresses beyond the tensile strength are post-necking and outside '
                             'the Eq. 2E.37/2E.38 validity (true stress up to the true ultimate stress only).')
        true_curve = [(math.log(1 + e), s*(1 + e)) for e, s in points]        # 2E.38 / 2E.37
        conversion = 'Engineering data converted by Eqs. 2E.37/2E.38 (Annex 2E.3.3.1, PDF 152).'
    else:
        if spec.strain_basis != 'total_true':
            raise ValueError('True-curve input must be the total true strain (elastic plus plastic). '
                             'Plastic-strain tables are not accepted; convert them to total strain first.')
        if max(stresses) < uts*(1 - 1e-9):
            raise ValueError('The true curve must extend at least to the engineering tensile strength '
                             '(the true ultimate stress is never below it).')
        true_curve = points
        conversion = 'Entered directly as a true stress–strain curve (total true strain); accepted as supplied.'
    # The sampling floor applies to the entered curve (a true-entry first point sits a strain's worth
    # above the engineering ratio, hence the 1% allowance).
    if stresses[0] > 0.7*ys*(1.01 if spec.data_type == 'true' else 1 + 1e-9):
        raise ValueError('The first stress–strain point must lie at or below 0.7 times the yield strength '
                         '(the lowest recommended sampling ratio of 9.4.4.1(b) STEP 1), so the segment '
                         'from the origin is anchored by data.')
    e1, s1 = true_curve[0]
    if e1 < s1/modulus*(1 - 1e-6):
        raise ValueError('The first point\'s total strain is below the elastic strain stress/modulus; '
                         'check the strain basis (total true strain, not plastic strain) and the modulus.')
    flow = (ys + uts)/2                                                        # Eq. 2E.9
    coverage = true_curve[-1][1]/ys
    lr_max_material = min(flow/ys, coverage)
    cutoff_basis = (f'Lr,max(material) = {lr_max_material:.6g}: the smaller of the flow-stress ratio '
                    f'sigma_f/sigma_ys = {flow/ys:.6g} (Figure 9.19 Note 2(e), flow stress by Eq. 2E.9) and '
                    f'the entered-data coverage {coverage:.6g} (no extrapolation past the last true point). '
                    'The assessment Lr cut-off applies on top when smaller.')
    block = {'provider_version': MATERIAL_FAD_VERSION, 'mode': 'material_9_19', 'metal': spec.metal,
             'yield_strength': ys, 'tensile_strength': uts, 'modulus': modulus, 'flow_stress': flow,
             'lr_max_material': lr_max_material, 'cutoff_basis': cutoff_basis,
             'data_type': spec.data_type, 'conversion': conversion, 'source': spec.source,
             'entered_points': [list(p) for p in points], 'true_curve': [list(p) for p in true_curve],
             'equations': ['9.19', '9.20', '2E.37', '2E.38', '2E.9'], 'pdf_pages': [473, 515, 150, 152],
             'notes': ['Method B material-specific FAD (9.4.4.1(b)); the general Eq. 9.22 curve remains the '
                       'application default and is unchanged.',
                       'epsilon_ref is the total true strain at the true stress Lr·sigma_ys, piecewise-linear '
                       'between the entered points; below the first point the chord from the origin is used, '
                       'which overestimates the strain of a convex curve and is therefore conservative there '
                       '(EDR-C85). Nothing is extrapolated past the last point.',
                       'The plasticity interaction factor keeps the Level 2 route (STEP 4 permits it); the '
                       'Annex 9A alternative is not implemented.',
                       'The stress–strain data must be for the material containing the flaw at the assessment '
                       'temperature (STEP 1); that basis is carried in the recorded source text.',
                       'The 9.4.4.2 sensitivity/uncertainty treatment of a full Level 3 assessment is not '
                       'performed; this is a numerical envelope option and no Level 3 acceptance is claimed.']}
    ordinates, lr = [[0.0, 1.0]], 0.01
    while lr < lr_max_material - 1e-12:
        ordinates.append([round(lr, 10), kr_material(block, lr)])
        lr += 0.01
    ordinates.append([lr_max_material, kr_material(block, lr_max_material)])
    block['ordinates'] = ordinates
    block['fingerprint'] = _canonical_fingerprint(block)
    return block


def strain_at(block, stress):
    """Total true strain at the given true stress: the entered curve, piecewise linear, origin-joined."""
    curve = block['true_curve']
    if stress <= 0:
        return 0.0
    previous = (0.0, 0.0)
    for e, s in curve:
        if stress <= s:
            e0, s0 = previous
            return e0 + (e - e0)*(stress - s0)/(s - s0)
        previous = (e, s)
    raise ValueError(f'The true stress {stress:.6g} is beyond the entered curve (last point '
                     f'{curve[-1][1]:.6g}); the material cut-off prevents extrapolation.')


def kr_material(block, lr):
    """Eqs. 9.19/9.20 with the exact Lr = 0 endpoint."""
    if lr == 0:
        return 1.0                                                             # Eq. 9.20
    if lr < 0 or lr > block['lr_max_material'] + 1e-12:
        raise ValueError('Lr is outside 0 <= Lr <= Lr,max(material) for the Eq. 9.19 curve.')
    ys, modulus = block['yield_strength'], block['modulus']
    eps_ref = strain_at(block, lr*ys)
    return (modulus*eps_ref/(lr*ys) + (lr**3)*ys/(2*modulus*eps_ref))**-0.5    # Eq. 9.19
