"""Round bars and bolts: KBSCL/RBSCL (360° surface crack), KBSCS/RBSCS (straight-front surface crack), KBSCC/RBSCC
(semi-circular surface crack) and KBSC/RBSC (bolt, semi-circular or straight-front crack at the thread root).

Sources (supplied 2021 PDF, equations read on the rendered pages): 9B.11.1-9B.11.4 Eqs. 9B.228-9B.249 (PDF 560-562);
9C.11.1-9C.11.4 Eqs. 9C.116-9C.123 (PDF 797-799); Figures 9B.30-9B.32 (PDF 770-771).

Geometry: Ro is the bar radius (Rth, the thread-root radius, for a bolt); a is the crack depth from the surface (Figures 9B.30-9B.32).
σm and σb are the membrane and outer-fibre bending stresses of the uncracked section, entered directly or from the axial force F
and bending moment M by σm = F/(πR²), σb = 4M/(πR³) (Eqs. 9B.232/9B.233, 9C.119/9C.120) with R = Ro, or Rth for a bolt (EDR-C58).
One crack-front point (the deepest point; for the 360° crack, the most highly stressed point under bending). Interpretations:
register EDR-C58 to EDR-C60. A stateless calculator in consistent units (US in, psi, psi√in; SI mm, MPa, MPa√m).
"""
import math

from .fad import fad_ordinate, step_8_9
from .interaction_table import InteractionUnavailable, lookup_xi

CALCULATOR_VERSION = '1.1.0'   # 1.1.0 (0.98.11): the printed notes of 9B.11.x.2 and 9C.11.x.2 listed with every result
SOLUTIONS = {'360': ('KBSCL / RBSCL', '9B.228', '9B.30'), 'straight': ('KBSCS / RBSCS', '9B.234', '9B.31'),
             'semi_circular': ('KBSCC / RBSCC', '9B.240', '9B.31'), 'bolt': ('KBSC / RBSC', '9B.246', '9B.32')}
LIMITS = {'360': (0.0, 1.0, 'ζ = 1 − a/Ro < 1 (9B.11.1.2(b))'), 'straight': (0.0625, 0.625, '0.0625 ≤ ζ = a/2Ro ≤ 0.625 (9B.11.2.2(b))'),
          'semi_circular': (0.0, 0.6, 'ζ = a/2Ro ≤ 0.6 (9B.11.3.2(b))'), 'bolt': (0.004, 0.5, '0.004 ≤ ζ = a/2Rth ≤ 0.5 (9B.11.4.2(b))')}


CLAUSES = {'360': ('9B.11.1.2', '9C.11.1.2', '9B.30'), 'straight': ('9B.11.2.2', '9C.11.2.2', '9B.31'), 'semi_circular': ('9B.11.3.2', '9C.11.3.2', '9B.31'),
           'bolt': ('9B.11.4.2', '9C.11.4.2', '9B.32')}


def _limit(clause, condition, value, satisfied, note=''):
    return {'clause': clause, 'condition': condition, 'value': value, 'satisfied': bool(satisfied), 'note': note}


def solution_limits(spec, f):
    """The printed notes of 9B.11.1.2–9B.11.4.2 and 9C.11.1.2–9C.11.4.2 evaluated for the inputs (0.98.11)."""
    shape = spec.shape
    k_notes, r_notes, figure = CLAUSES[shape]
    lo, hi, text = LIMITS[shape]
    z = f['zeta']
    out = [_limit(f'{k_notes}(a)', f'component and crack geometry of Figure {figure}', None, True, 'drawn with the result'),
           _limit(f'{k_notes}(b)', text, z, (0 < z < 1) if shape == '360' else (lo - 1e-12 <= z <= hi + 1e-12))]
    if shape == 'bolt':
        out += [_limit('9B.11.4.2(c)', 'UNF bolts; the bending solution does not include the thread effect', None, True, 'stated'),
                _limit('9B.11.4.2(d)', 'the membrane solution applies to round bars with the exponential term set to zero', f['thread_term'], True, 'thread term kept (bolt)')]
    else:
        out.append(_limit(f'{k_notes}(c)', 'σm = F/(πRo²) and σb = 4M/(πRo³) (Eqs. 9B.232/9B.233, 9B.238/9B.239)', spec.loading, True,
                          'from the entered force and moment' if spec.loading == 'force_moment' else 'stresses entered directly'))
    out.append(_limit(f'{r_notes}(a)', f'reference-stress geometry of Figure {figure}', None, True))
    if shape == '360':
        out.append(_limit('9C.11.1.2(b)', 'Pm = F/(πRo²) and Pbg = 4M/(πRo³) (Eqs. 9C.119/9C.120)', spec.loading, True))
    elif shape == 'semi_circular':
        out.append(_limit('9C.11.3.2(b)', 'the semi-circular flaw is evaluated as an equivalent straight-front flaw (RBSCS)', None, True, 'applied'))
    elif shape == 'bolt':
        out.append(_limit('9C.11.4.1 / 9C.11.4.2(b)', 'RBSCS with Rth in place of Ro; semi-circular or straight-front crack', None, True, 'applied'))
    else:
        out.append(_limit('9C.11.2.2(b)', 'Pm and Pbg per 9C.11.1.2(b)', spec.loading, True))
    return out


def factors(shape, a, r):
    """Mm and Mb with ζ for the selected crack (Eqs. 9B.229-9B.231, 9B.235-9B.237, 9B.241-9B.245, 9B.247-9B.249)."""
    if shape == '360':
        z = 1 - a/r                                                                            # 9B.231
        mm = 0.50/z**1.5*(1 + 0.5*z + 0.375*z**2 - 0.363*z**3 + 0.731*z**4)                     # 9B.229
        mb = 0.375/z**2.5*(1 + 0.5*z + 0.375*z**2 + 0.313*z**3 + 0.273*z**4 + 0.537*z**5)       # 9B.230
        return {'zeta': z, 'mm': mm, 'mb': mb}
    z = a/(2*r)                                                                                # 9B.237, 9B.244, 9B.249
    if shape == 'straight':
        return {'zeta': z, 'mm': 0.926 - 1.771*z + 26.421*z**2 - 78.481*z**3 + 87.911*z**4,     # 9B.235
                'mb': 1.04 - 3.64*z + 16.86*z**2 - 32.59*z**3 + 28.41*z**4}                    # 9B.236
    if shape == 'semi_circular':
        psi = math.pi*a/(4*r)                                                                  # 9B.245
        g = 1.84/math.pi*math.sqrt(math.tan(psi)/psi)/math.cos(psi)                            # 9B.243
        return {'zeta': z, 'psi': psi, 'g': g, 'mm': g*(0.752 + 2.02*z + 0.37*(1 - math.sin(psi))**3),   # 9B.241
                'mb': g*(0.923 + 0.199*(1 - math.sin(psi))**4)}                                # 9B.242
    thread = 2.043*math.exp(-31.332*z)
    return {'zeta': z, 'thread_term': thread,
            'mm': thread + 0.6507 + 0.5367*z + 3.0469*z**2 - 19.504*z**3 + 45.647*z**4,         # 9B.247
            'mb': 0.6301 + 0.03488*z - 3.3365*z**2 + 13.406*z**3 - 6.0021*z**4}                # 9B.248


def bar_reference(shape, a, r, pm, pbg):
    """RBSCL (Eqs. 9C.116-9C.118) or RBSCS (Eqs. 9C.121-9C.123; RBSCC and RBSC use it, RBSC with Rth in place of Ro)."""
    if shape == '360':
        nr = pm*r**2/(r - a)**2                                                                # 9C.117
        mr = pbg*3*math.pi/16*(r**4/(r*(r - a)**3))                                            # 9C.118
        return {'equations': ['9C.116', '9C.117', '9C.118'], 'pm': pm, 'pbg': pbg, 'nr': nr, 'mr': mr,
                'sigma_ref': mr/2 + math.sqrt(nr**2 + mr**2/4)}                                # 9C.116
    beta = math.asin((r - a)/r)                                                                # 9C.122
    x = a/(2*r)
    omega = 1.0002 - 3.9927*x**1.5 + 5.8491*x**2.5 - 2.8550*x**3                               # 9C.123
    if omega <= 0:
        raise ValueError('ω of Eq. 9C.123 is not positive at this a/2R; the reference stress is undefined.')
    den = math.pi/2 + math.sin(2*beta)/2 + beta
    return {'equations': ['9C.121', '9C.122', '9C.123'], 'pm': pm, 'pbg': pbg, 'beta': beta, 'omega': omega, 'denominator': den,
            'sigma_ref': math.pi*pm/den + 3*math.pi*pbg/(16*omega)}                            # 9C.121


def bar(spec):
    si = spec.unit_system == 'SI'
    kf = 1/math.sqrt(1000) if si else 1.0
    shape, a, r = spec.shape, spec.depth, spec.radius
    notes = []
    if spec.loading == 'force_moment':
        sm, sb = spec.axial_force/(math.pi*r**2), 4*spec.bending_moment/(math.pi*r**3)          # 9B.232/9B.233, 9C.119/9C.120
        notes.append(f'σm = F/(πR²) and σb = 4M/(πR³) with R = {"Rth (thread root, EDR-C58)" if shape == "bolt" else "Ro"}.')
    else:
        sm, sb = spec.membrane_stress, spec.bending_stress
    if not 0 < a < (r if shape == '360' else 2*r):
        raise ValueError('The crack depth must be positive and inside the section.')
    f = factors(shape, a, r)
    lo, hi, text = LIMITS[shape]
    z = f['zeta']
    if shape == '360':
        if not 0 < z < 1:
            raise ValueError(f'Outside the implemented range: {text}.')
    elif not lo - 1e-12 <= z <= hi + 1e-12:
        raise ValueError(f'ζ = {z:.4g} is outside the implemented range: {text}.')
    root = math.sqrt(math.pi*a)
    kp = (f['mm']*sm + f['mb']*sb)*root                                                        # 9B.228/9B.234/9B.240/9B.246
    kr = f['mm']*spec.residual_stress*root                                                     # uniform residual through Mm (EDR-C59)
    ks = f['mm']*(getattr(spec, 'secondary_stress', 0.0) or 0.0)*root                        # engine use only (EDR-C61)
    if sm < 0 or sb < 0:
        raise ValueError('Compressive membrane or bending stress is outside the tensile branch implemented here.')
    kp_f, kr_f, step89 = step_8_9(kp, kr)                                                  # 0.99.23 (EDR-H62): 9.4.3.2 STEPs 8/9
    reference = bar_reference(shape, a, r, sm, sb)
    ref = reference['sigma_ref']
    if not (math.isfinite(ref) and ref > 0):
        raise ValueError('The reference stress is not positive and finite for these inputs.')
    lr = ref/spec.yield_strength
    limit = fad_ordinate(lr) if lr <= spec.lr_max else None
    constraint = spec.constraint
    divisor = 6 if constraint == 'plane_strain' else 2
    eff = a + (kr_f/spec.yield_strength)**2/(divisor*math.pi)
    phi0 = math.sqrt(eff/a)
    xi, source, missing, x = 1.0, 'No residual stress: interaction contribution is zero.', None, None
    if kr_f > 0:
        if kp_f == 0:
            source = 'K-primary = 0: Φ = Φ0 (9.4.3.2(j)(3)).'
        else:
            x = phi0*kr_f*lr/kp_f
            try:
                xi, source = lookup_xi(lr, x)['xi'], 'Table 9.3 (automatic, bilinear interpolation pending review)'
            except InteractionUnavailable as exc:
                xi, missing = None, str(exc)
    phi = phi0*xi if xi is not None else None
    krat = (kp_f + phi*kr_f)*kf/spec.toughness if phi is not None else None
    within = None if krat is None or limit is None else krat <= limit
    status = 'outside_envelope' if lr > spec.lr_max or within is False else 'incomplete' if krat is None else 'within_envelope'
    point = {'position': 'deepest', 'factors': f, 'kp': kp*kf, 'k_residual': kr*kf, 'k_secondary': ks*kf, 'constraint': constraint,
             **({'step_8_9': step89} if step89 else {}),
             'fad': {'effective_length': eff, 'phi0': phi0, 'x': x, 'xi': xi, 'xi_source': source, 'missing': missing, 'phi': phi, 'kr': krat,
                     'kr_limit': limit, 'within_envelope': within}}
    if shape == 'bolt':
        notes.append('KBSC is for UNF bolts; the bending solution does not include the thread effect (9B.11.4.2(c)). Rth is the thread-root radius.')
    if shape == 'semi_circular':
        notes.append('RBSCC evaluates the semi-circular crack as an equivalent straight-front crack (9C.11.3.2(b)).')
    if shape == '360':
        notes.append('The 360° crack under bending: K is the value at the most highly stressed point of the crack front.')
    notes += ['Residual stress, if entered, is a uniform value applied through Mm (EDR-C59).',
              'Applicability, load classification, toughness basis and engineering review are not established by this calculator.']
    solution, k_equation, figure = SOLUTIONS[shape]
    return {'calculator_version': CALCULATOR_VERSION, 'solution': solution, 'limits': solution_limits(spec, f), 'shape': shape, 'k_equation': k_equation, 'figure': figure,
            'membrane_stress': sm, 'bending_stress': sb, 'a_over_r': a/r, 'points': [point],
            'k_unit': 'MPa√m' if si else 'psi√in', 'stress_unit': 'MPa' if si else 'psi', 'length_unit': 'mm' if si else 'in',
            'reference_stress': reference, 'lr': lr, 'lr_max': spec.lr_max, 'fad_status': status, 'governing_point': 'deepest' if krat is not None else None,
            'disposition': 'not_evaluated', 'notes': notes, 'source_pdf_pages': [560, 561, 562, 770, 771, 797, 798, 799]}
