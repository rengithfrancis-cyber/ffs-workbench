"""Nozzle corner cracks: KNCC1/RNCC1 (quarter-circular corner crack, membrane stress at the corner with the stress concentration
factor ktn) and KNCC2/RNCC2 (the same crack under a cubic polynomial stress at the corner), crack G of Figure 9B.26.

Sources (supplied 2021 PDF, equations read on the rendered pages): 9B.8.1 Eqs. 9B.216-9B.223 and 9B.8.2 Eqs. 9B.224/9B.225
(PDF 557-558); 9C.8.1 Eqs. 9C.111-9C.113 and 9C.8.2 (PDF 796) with 9C.2.2.3 Eq. 9C.4 (PDF 775); Figures 9B.26/9B.27 (PDF 767-768);
the general solution for cracks A-F (9B.8.3 / 9C.8.3, PDF 558-559, 796).

Geometry (Figure 9B.27): t is the shell thickness, tn the nozzle wall thickness and dn the nozzle diameter dimensioned between the
wall mid-planes (so dn - tn is the inside diameter and rn = (dn - tn)/2 the inside radius, Eq. 9C.113). The crack is a quarter
circle of radius a at the inside corner; φ is measured around the crack front from one wall surface, and x (KNCC2) runs from the
corner along the bisector (φ = π/4). Interpretations: register EDR-C53 to EDR-C56.

A stateless calculator in consistent units (US in, psi, psi√in; SI mm, MPa, MPa√m). In KNCC2 the stress coefficients carry length
units (σ1 in stress/length, σ2 in stress/length², σ3 in stress/length³) because x is not normalised (Eq. 9B.225).
"""
import math

from .fad import fad_ordinate
from .interaction_table import InteractionUnavailable, lookup_xi

CALCULATOR_VERSION = '1.1.0'   # 1.1.0 (0.98.11): the printed notes listed with every result; the 9B.8.3 lists name the weight-function solutions as implemented
B_CONSTANT = {'sphere': 2.0, 'cylinder': 2.7, 'plate': 3.3}            # Eqs. 9B.220-9B.222
B_EQUATION = {'sphere': '9B.220', 'cylinder': '9B.221', 'plate': '9B.222'}
# 9B.8.3 / 9C.8.3: solutions the code lists for the other crack locations of Figure 9B.26, and whether the workbench implements them.
GENERAL_SOLUTION = [
    {'cracks': 'A', 'location': 'Nozzle neck or branch, circumferential', 'solutions': ['KCTCC1', 'KCTCC2', 'KCSCCL3', 'KCSCCE3', 'KCECCL', 'KCECCE'],
     'implemented': ['KCTCC1', 'KCTCC2', 'KCSCCL3', 'KCSCCE3', 'KCECCL', 'KCECCE']},
    {'cracks': 'B', 'location': 'Nozzle neck or branch, longitudinal', 'solutions': ['KCTCL', 'KCSCLL3', 'KCSCLE3', 'KCECLL', 'KCECLE'],
     'implemented': ['KCTCL', 'KCSCLL3', 'KCSCLE3', 'KCECLL', 'KCECLE']},
    {'cracks': 'D and F', 'location': 'Shell or run pipe', 'solutions': ['KPTC', 'KPSCE3', 'KPECL', 'KPECE2'], 'implemented': ['KPTC', 'KPSCE3', 'KPECL', 'KPECE2']},
    {'cracks': 'E and C', 'location': 'Shell or run pipe', 'solutions': ['KPTC', 'KPSCE3', 'KPECL', 'KPECE2'], 'implemented': ['KPTC', 'KPSCE3', 'KPECL', 'KPECE2']},
    {'cracks': 'G', 'location': 'Inside corner', 'solutions': ['KNCC1', 'KNCC2'], 'implemented': ['KNCC1', 'KNCC2']}]


def _limit(clause, condition, value, satisfied, note=''):
    return {'clause': clause, 'condition': condition, 'value': value, 'satisfied': bool(satisfied), 'note': note}


def solution_limits(spec, reference):
    """The printed notes of 9B.8.1.2/9B.8.2.2 and 9C.8.1.2/9C.8.2.2 evaluated for the inputs (0.98.11)."""
    a, t, tn = spec.depth, spec.thickness, spec.nozzle_thickness
    membrane = spec.loading == 'membrane'
    out = [_limit('9B.8.1.2(a) / 9B.8.2.2(a)', 'crack G of Figure 9B.26; component and crack geometry of Figure 9B.27', None, True, 'drawn with the result')]
    if membrane:
        out += [_limit('9B.8.1.2(b)', 'ktn = σmax/σnom, the theoretical stress concentration factor at the corner (Eq. 9B.223)', spec.scf, spec.scf >= 1, 'entered by the engineer'),
                _limit('9B.8.1 (no printed limits)', 'a/t and a/tn against the KNCC2 limits of 9B.8.2.2(b) for information', max(a/t, a/tn), True,
                       'exceeds the KNCC2 range' if (a/t > 0.5 or a/tn > 0.5) else 'within the KNCC2 range')]
    else:
        out += [_limit('9B.8.2.2(b)(1)', '0 ≤ a/t ≤ 0.5', a/t, 0 <= a/t <= 0.5 + 1e-12),
                _limit('9B.8.2.2(b)(2)', '0 ≤ a/tn ≤ 0.5', a/tn, 0 <= a/tn <= 0.5 + 1e-12),
                _limit('9B.8.2.2(b)(3)', 'φ = π/4 (the bisector)', 'bisector', True, 'one crack-front point'),
                _limit('9B.8.2.2(c)', 'σ(x) = σ0 + σ1x + σ2x² + σ3x³ along the bisector, x not normalised (Eq. 9B.225)', spec.loading, True, 'supplied by the engineer')]
    out += [_limit('9C.8.1.2(b) / 9C.8.2.2(b)', 'Pm is the primary membrane stress at the nozzle; the stress concentration is neglected in σref (localized)',
                   reference['pm_basis'], True, 'Eq. 9C.4 equivalent membrane for the cubic form (EDR-C55)' if not membrane else ''),
            _limit('9C.8.1.1', 'Eqs. 9C.111–9C.113 with rn = (dn − tn)/2 (dn between the wall mid-planes, EDR-C53)', reference['rn'], reference['net_area'] > 0,
                   'net area positive')]
    return out


def b_exponent(shell, tn, dn):
    """Eqs. 9B.220-9B.222: B = B0 − 2√(tn/dn), B0 = 2 (sphere), 2.7 (cylinder), 3.3 (plate)."""
    return B_CONSTANT[shell] - 2*math.sqrt(tn/dn)


def kncc1_factors(a, t, tn, dn, ktn, shell, phi):
    """Eqs. 9B.217-9B.219 at the crack-front angle φ."""
    s = math.sin(phi) + math.cos(phi)
    mf = 1.43 - 0.24*s                                                                         # 9B.217
    mb = 1 + 0.15*(a/math.sqrt(t**2 + tn**2))**2                                               # 9B.218
    b = b_exponent(shell, tn, dn)
    kta = 1 + (ktn - 1)*(1 + math.pi*a*s/(2*(dn - tn)))**(-b)                                  # 9B.219
    return {'phi': phi, 'sin_plus_cos': s, 'mf': mf, 'mb': mb, 'b': b, 'kta': kta}


def kncc2_terms(stress, a, pc=0.0):
    """Eq. 9B.224 without √(πa): 0.706(σ0 + pc) + 0.537(2a/π)σ1 + 0.448(a²/2)σ2 + 0.393(4a³/3π)σ3."""
    s0, s1, s2, s3 = stress
    return [0.706*(s0 + pc), 0.537*(2*a/math.pi)*s1, 0.448*(a**2/2)*s2, 0.393*(4*a**3/(3*math.pi))*s3]


def equivalent_membrane(stress, t):
    """Eq. 9C.4 for σ(x) = σ0 + σ1x + σ2x² + σ3x³ written as P(x) = Σ Pi (x/t)^i, Pi = σi t^i: Pm = σ0 + σ1t/2 + σ2t²/3 + σ3t³/4 (EDR-C55)."""
    return sum(s*t**i/(i + 1) for i, s in enumerate(stress))


def nozzle_reference(pm, a, t, tn, dn):
    """Eqs. 9C.111-9C.113: σref = Pm·A/(A − πa²/4), A = 2.5tn² + (q − rn)t, q = max[2rn, rn + tn + t], rn = (dn − tn)/2."""
    rn = (dn - tn)/2                                                                           # 9C.113
    q = max(2*rn, rn + tn + t)                                                                 # 9C.112
    area = 2.5*tn**2 + (q - rn)*t
    net = area - 0.25*math.pi*a**2
    if net <= 0:
        raise ValueError('The corner crack area reaches the reinforcement area of Eq. 9C.111 (net area ≤ 0); the reference stress is undefined.')
    return {'rn': rn, 'q': q, 'area': area, 'net_area': net, 'pm': pm, 'sigma_ref': pm*area/net}


def nozzle(spec):
    si = spec.unit_system == 'SI'
    kf = 1/math.sqrt(1000) if si else 1.0
    a, t, tn, dn = spec.depth, spec.thickness, spec.nozzle_thickness, spec.nozzle_diameter
    pc = spec.crack_face_pressure
    notes = []
    if not tn < dn:
        raise ValueError('The nozzle diameter dn (between wall mid-planes, Figure 9B.27) must exceed the nozzle thickness tn.')
    if not a < min(t, tn):
        raise ValueError('The corner crack radius a must be less than both the shell thickness t and the nozzle thickness tn.')
    root = 2*math.sqrt(math.pi*a)/math.pi
    if spec.loading == 'membrane':
        if spec.scf < 1:
            raise ValueError('The stress concentration factor ktn = σmax/σnom (Eq. 9B.223) must be at least 1.')
        if a/t > 0.5 or a/tn > 0.5:
            notes.append(f'a/t = {a/t:.3g}, a/tn = {a/tn:.3g}: 9B.8.1 states no limits; the KNCC2 limits (a/t, a/tn ≤ 0.5, 9B.8.2.2(b)) are exceeded.')
        sigma_r = spec.residual_stress
        sigma_s = getattr(spec, 'secondary_stress', 0.0) or 0.0                                  # engine use only (EDR-C57)
        points = []
        for position, phi in (('bisector', math.pi/4), ('surface', 0.0)):
            f = kncc1_factors(a, t, tn, dn, spec.scf, spec.shell, phi)
            kp = f['mf']*f['mb']*(f['kta']*spec.nominal_stress + pc)*root                         # 9B.216
            kr = f['mf']*f['mb']*sigma_r*root                                                     # residual: local stress, kta = 1 (EDR-C54)
            points.append({'position': position, 'factors': f, 'kp': kp, 'k_residual': kr, 'k_secondary': f['mf']*f['mb']*sigma_s*root, 'fad_length': a})
        pm = spec.nominal_stress if spec.reference_membrane_stress is None else spec.reference_membrane_stress
        pm_basis = 'σnom (9C.8.1.2(b): stress concentration neglected)' if spec.reference_membrane_stress is None else 'entered'
        solution, k_equation = 'KNCC1 / RNCC1', '9B.216'
        notes.append('K at the bisector (φ = π/4, base) and at the wall surfaces (φ = 0 and π/2 give the same value, edge); '
                     'Mf and kta are largest at the surfaces.')
    else:
        stress = list(spec.stress)
        if a/t > 0.5 + 1e-12 or a/tn > 0.5 + 1e-12:
            raise ValueError(f'KNCC2 requires a/t ≤ 0.5 and a/tn ≤ 0.5 (9B.8.2.2(b)); a/t = {a/t:.4g}, a/tn = {a/tn:.4g}.')
        terms = kncc2_terms(stress, a, pc)
        kp = sum(terms)*math.sqrt(math.pi*a)                                                      # 9B.224
        rterms = kncc2_terms(list(spec.residual_profile or [0.0]*4), a)
        sterms = kncc2_terms(list(getattr(spec, 'secondary_profile', None) or [0.0]*4), a)   # engine use only (EDR-C57)
        points = [{'position': 'bisector', 'factors': {'phi': math.pi/4, 'terms': terms, 'residual_terms': rterms, 'secondary_terms': sterms},
                   'kp': kp, 'k_residual': sum(rterms)*math.sqrt(math.pi*a), 'k_secondary': sum(sterms)*math.sqrt(math.pi*a), 'fad_length': a}]
        if spec.reference_membrane_stress is None:
            pm, pm_basis = equivalent_membrane(stress, t), 'Eq. 9C.4 over the shell thickness t (EDR-C55)'
        else:
            pm, pm_basis = spec.reference_membrane_stress, 'entered'
        solution, k_equation = 'KNCC2 / RNCC2', '9B.224'
        notes.append('KNCC2 applies at φ = π/4 only (9B.8.2.2(b)(3)): one crack-front point on the bisector.')
    if pm < 0:
        raise ValueError('Compressive primary membrane stress is outside the reference-stress branch implemented here.')
    if any(pt['kp'] < 0 or pt['k_residual'] < 0 or pt.get('k_secondary', 0.0) < 0 for pt in points):
        raise ValueError('Negative primary, secondary or residual stress intensity at a crack-front point is outside the tensile interaction branch implemented here.')
    reference = {**nozzle_reference(pm, a, t, tn, dn), 'pm_basis': pm_basis, 'equations': ['9C.111', '9C.112', '9C.113'] + (['9C.4'] if 'Eq. 9C.4' in pm_basis else [])}
    ref = reference['sigma_ref']
    if not (math.isfinite(ref) and ref > 0):
        raise ValueError('The reference stress is not positive and finite for these inputs.')
    lr = ref/spec.yield_strength
    limit = fad_ordinate(lr) if lr <= spec.lr_max else None
    for pt in points:
        constraint = spec.tip_constraint if pt['position'] == 'surface' else spec.deepest_constraint
        divisor = 6 if constraint == 'plane_strain' else 2
        pt['constraint'] = constraint
        kp, ksr, length = pt['kp'], pt['k_residual'], pt['fad_length']
        eff = length + (ksr/spec.yield_strength)**2/(divisor*math.pi)
        phi0 = math.sqrt(eff/length)
        xi, source, missing, x = 1.0, 'No residual stress: interaction contribution is zero.', None, None
        if ksr > 0:
            if kp == 0:
                source = 'K-primary = 0: Φ = Φ0 (9.4.3.2(j)(3)).'
            else:
                x = phi0*ksr*lr/kp
                try:
                    xi, source = lookup_xi(lr, x)['xi'], 'Table 9.3 (automatic, bilinear interpolation pending review)'
                except InteractionUnavailable as exc:
                    xi, missing = None, str(exc)
        phi = phi0*xi if xi is not None else None
        kr = (kp + phi*ksr)*kf/spec.toughness if phi is not None else None
        pt.update(kp=kp*kf, k_residual=ksr*kf, k_secondary=pt.get('k_secondary', 0.0)*kf, fad={'effective_length': eff, 'phi0': phi0, 'x': x, 'xi': xi, 'xi_source': source, 'missing': missing,
                                                      'phi': phi, 'kr': kr, 'kr_limit': limit,
                                                      'within_envelope': None if kr is None or limit is None else kr <= limit})
    krs = [pt['fad']['kr'] for pt in points]
    if lr > spec.lr_max or any(k is not None and limit is not None and k > limit for k in krs):
        status = 'outside_envelope'
    elif any(k is None for k in krs):
        status = 'incomplete'
    else:
        status = 'within_envelope'
    governing = max(points, key=lambda pt: pt['fad']['kr'] or 0)['position'] if status != 'incomplete' else None
    notes += ['dn is the nozzle diameter between the wall mid-planes (Figure 9B.27), so rn = (dn − tn)/2 is the inside radius (EDR-C53).',
              'Crack-face pressure pc is added to the stress in K (Eqs. 9B.216/9B.224); it is not part of Pm for the reference stress.',
              'The stress at the corner must come from a stress analysis of the uncracked nozzle (9B.8.3); the workbench does not compute it.',
              'Applicability, load classification, toughness basis and engineering review are not established by this calculator.']
    return {'calculator_version': CALCULATOR_VERSION, 'solution': solution, 'limits': solution_limits(spec, reference), 'loading': spec.loading, 'shell': spec.shell, 'k_equation': k_equation,
            'a_over_t': a/t, 'a_over_tn': a/tn, 'points': points,
            'k_unit': 'MPa√m' if si else 'psi√in', 'stress_unit': 'MPa' if si else 'psi', 'length_unit': 'mm' if si else 'in',
            'reference_stress': reference, 'lr': lr, 'lr_max': spec.lr_max, 'fad_status': status, 'governing_point': governing,
            'constraints': {'deepest': spec.deepest_constraint, 'surface': spec.tip_constraint}, 'general_solution': GENERAL_SOLUTION,
            'disposition': 'not_evaluated', 'notes': notes, 'source_pdf_pages': [557, 558, 559, 767, 768, 775, 796]}
