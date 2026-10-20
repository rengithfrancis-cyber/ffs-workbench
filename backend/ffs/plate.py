"""Cracks in a flat plate: through-wall KPTC/RPTC, infinite-length surface KPSCL1/RPSCL1, and semi-elliptical surface
KPSCE1/RPSCE1 (membrane and bending, Newman-Raju) and KPSCE2/RPSCE2 (fourth-order polynomial).

Sources (supplied 2021 PDF, equations read on the rendered pages):
- 9B.3.1 Eqs. 9B.8-9B.11, 9B.3.2 Eqs. 9B.12/9B.13 with Table 9B.2, 9B.3.4 Eqs. 9B.14-9B.40, 9B.3.5 Eq. 9B.43 (PDF 528-533, 582).
- KPSCE2 influence coefficients: 9B.3.5.2(h) permits the 9B.5.11 solution with t/Ri = 0, i.e. Table 9B.12 (PDF 599), with G2-G4 from
  9B.14.3; the finite-width factor fw of Eq. 9B.19 is applied as in Eq. 9B.43.
- 9C.3.1 Eqs. 9C.27/9C.28, 9C.3.2 (Eq. 9C.31 with α = a/t), 9C.3.4 Eqs. 9C.30-9C.34, 9C.3.5 (PDF 781-782).

W is the half-width of the plate measured from the crack centre line (Figures 9B.1/9B.2); W = None means an infinite plate (fw = 1).
A stateless calculator in consistent units (US in, psi, psi√in; SI mm, MPa, MPa√m). Interpretations: register EDR-C42 to EDR-C45; Table 9B.2 EDR-B15.
"""
import math

from .circumferential import g2_g4, membrane_bending, q_factor
from .cylinder_tables import lookup_coefficients
from .fad import fad_ordinate
from .interaction_table import InteractionUnavailable, lookup_xi

CALCULATOR_VERSION = '1.1.0'   # 1.1.0 (0.98.5): Table 9B.3 fits, Eqs. 9B.41/9B.42 and 9B.46/9B.47, the 9B.3.4.2(d) shell modification, limits
# Table 9B.3 (PDF 583): constants C0-C10 of Eqs. 9B.44 (φ = 0°) and 9B.45 (φ = 90°) for G0-G4, 0.2 ≤ a/c ≤ 1.0 (text layer and render, 0.98.5).
TABLE_9B_3 = {
    'surface': {   # φ = 0°, Eq. 9B.44 (rational in a/t and a/2c)
        'G0': [0.27389, -0.79900, -0.26714, 1.4761, 3.7226, 0.16033, 0.64383, -1.7330, -2.5867, 0.55987, -0.54503],
        'G1': [0.028002, -1.1022, -0.033521, 0.22057, 0.52258, 0.10846, 0.065941, -3.1077, -0.93098, 2.4443, 0.18878],
        'G2': [0.012675, -1.1481, -0.015221, -0.082355, 0.13759, 0.041064, 0.019569, -1.9848, -0.22151, 2.9522, 0.16896],
        'G3': [7.3602e-3, -1.1544, -6.5361e-3, -0.36173, 0.049133, 0.044540, 8.9574e-3, -1.4999, -0.081464, 3.0826, 0.10436],
        'G4': [4.9892e-3, -1.2132, -4.3696e-3, -0.46223, 0.020326, 0.068641, 4.1052e-3, -1.1912, -0.033493, 3.2003, 0.074990]},
    'deepest': {   # φ = 90°, Eq. 9B.45 (polynomial in a/t and ln(a/2c)); C10 is printed 0.0
        'G0': [0.79807, 0.041621, -0.55195, 0.94721, -0.33668, 0.52973, -0.93391, -0.064536, 0.28786, -0.22806, 0.0],
        'G1': [0.82407, 0.023018, 0.14705, 0.15481, 0.048556, 0.16795, -0.12109, 7.2007e-3, 0.093079, -0.094413, 0.0],
        'G2': [0.75607, 1.8397e-3, 0.28788, 0.023688, 0.12715, 0.066900, 0.012227, 0.021628, 0.041800, -0.051236, 0.0],
        'G3': [0.68582, -1.6499e-3, 0.30738, -0.033522, 0.13604, 0.029992, 0.072309, 0.022755, 0.022788, -0.030355, 0.0],
        'G4': [0.63097, 8.4876e-3, 0.30584, -0.067862, 0.13547, 0.025147, 0.092532, 0.022520, 0.015831, -0.029806, 0.0]}}
# Table 9B.2 (PDF 582): tabulated G0-G4 by a/t and the equation-form constants C0-C4 of Eq. 9B.13.
TABLE_9B_2 = {
    'a_over_t': [0.0, 0.1, 0.2, 0.4, 0.6, 0.8],
    'g': [[1.120000, 0.682000, 0.524500, 0.440400, 0.379100], [1.180400, 0.702800, 0.535200, 0.447300, 0.383600],
          [1.358700, 0.773200, 0.575300, 0.474100, 0.404300], [2.099000, 1.052600, 0.728500, 0.574100, 0.479800],
          [4.008200, 1.745900, 1.099800, 0.812100, 0.652600], [11.827200, 4.479200, 2.524400, 1.706900, 1.275400]],
    'c': [[1.1202, 6.0061, -1.3891, 7.9260, 31.914], [0.68109, 2.3137, -0.71895, 3.1140, 10.702], [0.52360, 1.3006, -0.56913, 2.1463, 5.0660],
          [0.43970, 0.86873, -0.52507, 1.7131, 2.8443], [0.37831, 0.64919, -0.28777, 0.87481, 2.2063]]}


def g_infinite(a_over_t):
    """Eq. 9B.13: Gi = C0 + C1(a/t)^2 + C2(a/t)^4 + C3(a/t)^6 + C4(a/t)^8, constants from Table 9B.2."""
    return [sum(c*a_over_t**(2*j) for j, c in enumerate(row)) for row in TABLE_9B_2['c']]


def g_table_9b_3(a_over_t, a_over_c):
    """Eqs. 9B.44/9B.45 with Table 9B.3: G0-G4 at the surface point (φ = 0°) and the deepest point (φ = 90°), 0.2 ≤ a/c ≤ 1.0."""
    if not 0.2 - 1e-12 <= a_over_c <= 1.0 + 1e-12:
        raise ValueError('Table 9B.3 covers 0.2 ≤ a/c ≤ 1.0 (9B.3.5.2(c)); below 0.2 use Eqs. 9B.46/9B.47 (9B.3.5.2(d)).')
    x, y = a_over_t, a_over_c/2
    out = {'surface': [], 'deepest': []}
    for name in ('G0', 'G1', 'G2', 'G3', 'G4'):
        c = TABLE_9B_3['surface'][name]
        num = c[0] + c[2]*x + c[4]*y + c[6]*x**2 + c[8]*y**2 + c[10]*x*y
        den = 1.0 + c[1]*x + c[3]*y + c[5]*x**2 + c[7]*y**2 + c[9]*x*y
        out['surface'].append(num/den)                                                       # 9B.44
        c = TABLE_9B_3['deepest'][name]
        ln = math.log(y)
        out['deepest'].append(c[0] + c[1]*x + c[2]*ln + c[3]*x**2 + c[4]*ln**2 + c[5]*x*ln + c[6]*x**3 + c[7]*ln**3 + c[8]*x*ln**2 + c[9]*x**2*ln)   # 9B.45
    return out


def g_from_newman_raju(a, c, t, phi, fw):
    """Eqs. 9B.46/9B.47 (9B.3.5.2(d), a/c < 0.2): G0 = Mm/fw and G1 = (t/a)((Mm − Mb)/2)/fw from the KPSCE1 factors."""
    nr = newman_raju(a, c, t, phi, fw)
    return nr['mm']/fw, (t/a)*((nr['mm'] - nr['mb'])/2)/fw


def width_factor_membrane(c, a, t, w, phi):
    """Eqs. 9B.41/9B.42 (9B.3.4.2(e)): the finite-width factor for the membrane term of KPSCE1 at the parametric angle φ."""
    if w is None:
        raise ValueError('Eq. 9B.41 needs the plate half-width W; for an infinite plate the factor is 1 (Eq. 9B.19).')
    fb = 1 + 0.38*(a/c)*(a/t)*(c/w)**2*math.cos(phi)                                           # 9B.42
    arg = math.pi*c/(2*w)*math.sqrt((a/t)*(1 - 0.6*math.sin(phi)))
    if arg >= math.pi/2:
        raise ValueError('The Eq. 9B.41 finite-width factor is undefined: its secant argument reaches π/2.')
    return fb*math.sqrt(1/math.cos(arg))                                                        # 9B.41


def shell_surface_correction(shell, ri, t, a, c):
    """9B.3.4.2(d)(1): Ms for a plate solution applied to a cylinder or sphere (Ri/t > 10), net-section form of 9C.2.3.3 (9B.2.3.2)."""
    from .sphere import mt_sphere
    from .stress_analysis import mt_cylinder_circumferential, mt_cylinder_longitudinal, ms_net_section, shell_parameter_depth
    if ri is None or ri/t <= 10:
        raise ValueError('The plate solution approximates a cylinder or sphere only for Ri/t > 10 (9B.3.4.2(d)); enter the inside radius.')
    lam_a = shell_parameter_depth(c, ri, a)                                                     # 9C.19
    mt = {'cylinder_longitudinal': lambda l: mt_cylinder_longitudinal(l, 'fit'), 'cylinder_circumferential': mt_cylinder_circumferential,
          'sphere': mt_sphere}[shell](lam_a)
    return {'lambda_a': lam_a, 'mt_lambda_a': mt, 'ms': ms_net_section(a/t, mt), 'equations': ['9C.19', '9C.18'],
            'basis': 'net-section surface correction (9C.18, recommended by 9B.2.3.2) applied to the membrane term; fw = 1; crack-face pressure in the membrane stress'}


def width_factor(c, a, t, w):
    """Eq. 9B.19 (surface crack) fw = [sec(πc/2W·√(a/t))]^0.5; W = None gives 1."""
    if w is None:
        return 1.0
    arg = math.pi*c/(2*w)*math.sqrt(a/t)
    if arg >= math.pi/2:
        raise ValueError('The finite-width factor (Eq. 9B.19) is undefined: πc/(2W)·√(a/t) reaches π/2.')
    return math.sqrt(1/math.cos(arg))


def newman_raju(a, c, t, phi, fw):
    """Eqs. 9B.17-9B.40: membrane and bending correction factors Mm, Mb at the parametric angle φ (Ms = 1, Eq. 9B.18)."""
    at, ac = a/t, a/c
    s = math.sin(phi)
    if ac <= 1:
        m1, m2 = 1.13 - 0.09*ac, 0.89/(0.2 + ac) - 0.54
        m3 = 0.5 - 1/(0.65 + ac) + 14*(1 - ac)**24
        g = 1 + (0.1 + 0.35*at**2)*(1 - s)**2
        f_phi = (ac**2*math.cos(phi)**2 + s**2)**0.25
        q = 0.2 + ac + 0.6*at
        h1 = 1 - 0.34*at - 0.11*ac*at
        g1, g2 = -1.22 - 0.12*ac, 0.55 - 1.05*ac**0.75 + 0.47*ac**1.5
    else:
        ca = c/a
        m1, m2, m3 = ca**0.5*(1 + 0.04*ca), 0.2*ca**4, -0.11*ca**4
        g = 1 + (0.1 + 0.35*ca*at**2)*(1 - s)**2
        f_phi = (ca**2*s**2 + math.cos(phi)**2)**0.25
        q = 0.2 + ca + 0.6*at
        h1 = 1 - (0.04 + 0.41*ca)*at + (0.55 - 1.93*ca**0.75 + 1.38*ca**1.5)*at**2
        g1, g2 = -2.11 + 0.77*ca, 0.55 - 0.72*ca**0.75 + 0.14*ca**1.5
    mm = 1.0*(m1 + m2*at**2 + m3*at**4)*g*f_phi*fw                                             # 9B.17
    h2 = 1 + g1*at + g2*at**2                                                                  # 9B.32
    h = h1 + (h2 - h1)*s**q                                                                    # 9B.31
    return {'m1': m1, 'm2': m2, 'm3': m3, 'g': g, 'f_phi': f_phi, 'q_exp': q, 'h1': h1, 'h2': h2, 'h': h, 'mm': mm, 'mb': mm*h}   # 9B.30


def plate_reference(spec, pm, pb):
    t, a, c, w = spec.thickness, spec.depth, spec.half_length, spec.half_width
    if spec.shape == 'through_wall':
        alpha = c/w if w else 0.0                                                              # 9C.28
        ref = (pb + math.sqrt(pb**2 + 9*pm**2))/(3*(1 - alpha))                                # 9C.27
        return {'branch': 'RPTC', 'pm': pm, 'pb': pb, 'alpha': alpha, 'sigma_ref': ref, 'equations': ['9C.27', '9C.28']}
    if spec.shape == 'infinite':
        alpha = a/t                                                                            # 9C.29
        restraint = 'pin_jointed'
    else:
        alpha = (a/t)/(1 + t/c) if (w is None or w >= c + t) else (a/t)*(c/w)                  # 9C.33 / 9C.34
        restraint = spec.restraint
    if restraint == 'pin_jointed':
        x = pb + 3*pm*alpha
        ref = (x + math.sqrt(x**2 + 9*pm**2*(1 - alpha)**2))/(3*(1 - alpha)**2)                 # 9C.31
        g, equations = None, ['9C.31', '9C.29' if spec.shape == 'infinite' else ('9C.33' if (w is None or w >= c + t) else '9C.34')]
    else:
        g = 1.0 if restraint == 'normal_restraint' else 1 - 20*(min(a/(2*c), 0.5))**0.75*alpha**3   # 9C.32 (a > c: a/2c = 0.5)
        ref = (g*pb + math.sqrt((g*pb)**2 + 9*pm**2*(1 - alpha)**2))/(3*(1 - alpha)**2)         # 9C.30
        equations = ['9C.30', '9C.32' if restraint == 'bending_restraint' else '9C.3.4.2(c) g = 1', '9C.33' if (w is None or w >= c + t) else '9C.34']
    branch = 'RPSCL1' if spec.shape == 'infinite' else ('RPSCE1' if spec.loading == 'membrane_bending' else 'RPSCE2')
    return {'branch': branch, 'pm': pm, 'pb': pb, 'alpha': alpha, 'restraint': restraint, **({'g': g} if g is not None else {}),
            'sigma_ref': ref, 'equations': equations}


def _limit(clause, condition, value, satisfied, note=''):
    return {'clause': clause, 'condition': condition, 'value': value, 'satisfied': bool(satisfied), 'note': note}


def solution_limits(spec, solution, t, w):
    """The printed crack and geometry limits of the selected 9B.3 solution and the 9C.3 notes, evaluated for the entered inputs (0.98.5)."""
    code = solution.split(' ')[0]
    out = []
    if code == 'KPTC':
        c = spec.half_length
        out.append(_limit('9B.3.1.2(b)', '0 < c/W < 1', c/w if w else None, (0 < c/w < 1) if w else True, 'W → ∞: fw = 1' if not w else ''))
        out.append(_limit('9B.3.1.2(c) / 9C.3.1.2(b)', 'σm, σb from strength-of-materials stress equations; Pm, Pb per 9C.2.2.3', None, True))
        return out
    a = spec.depth
    at = a/t
    if code == 'KPSCL1':
        out.append(_limit('9B.3.2.2(d)', '0 < a/t ≤ 0.8', at, 0 < at <= 0.8 + 1e-12))
        out.append(_limit('9B.3.2.2(e)', 'no restraint on the ends of the plate', None, True, 'stated; the engineer confirms the end condition'))
        out.append(_limit('9C.3.2.2(b)', 'Pm, Pb per 9C.2.3.3 (equivalent membrane and bending of the polynomial)', None, True))
        return out
    c = spec.half_length
    ac = a/c
    if code == 'KPSCE1':
        out += [_limit('9B.3.4.2(b)(1)', 'a/t ≤ 0.8 for a/c ≤ 0.2', at, at <= 0.8 + 1e-12 if ac <= 0.2 else True, '' if ac <= 0.2 else 'does not apply (a/c > 0.2)'),
                _limit('9B.3.4.2(b)(2)', 'a/t ≤ 1.0 for 0.2 < a/c ≤ 2.0', at, at <= 1.0 if ac > 0.2 else True,
                       'the product evaluates a/t ≤ 0.8 (EDR-C43)' if ac > 0.2 else 'does not apply (a/c ≤ 0.2)'),
                _limit('9B.3.4.2(b)(3)', '0 < a/c ≤ 2.0', ac, 0 < ac <= 2.0 + 1e-12),
                _limit('9B.3.4.2(b)(4)', '0 < c/W < 1', c/w if w else None, (0 < c/w < 1) if w else True, 'W → ∞: fw = 1' if not w else ''),
                _limit('9B.3.4.2(b)(5)', '0 ≤ φ ≤ π', 'deepest π/2, surface 0', True),
                _limit('9B.3.4.2(c)', 'c ≫ a approaches the edge-crack solution (Part 9, Figure 9.1(d))', ac, True, 'information'),
                _limit('9B.3.4.2(d)', 'shell use needs Ri/t > 10 with Ms, fw = 1 and crack-face pressure in σm', getattr(spec, 'shell', None) or 'none', True,
                       'applied' if (getattr(spec, 'shell', None) or 'none') != 'none' else 'not used (plate)')]
    elif code == 'KPSCE2':
        out += [_limit('9B.3.5.2(f)(1)', '0 < a/t ≤ 0.8', at, 0 < at <= 0.8 + 1e-12),
                _limit('9B.3.5.2(f)(2)', '0 < a/c ≤ 1.0', ac, 0 < ac <= 1.0 + 1e-12),
                _limit('9B.3.5.2(f)(3)', '0 < c/W < 1', c/w if w else None, (0 < c/w < 1) if w else True, 'W → ∞: fw = 1' if not w else ''),
                _limit('9B.3.5.2(f)(4)', 'φ ≤ π/2; K(φ) = K(π − φ) beyond', 'deepest π/2, surface 0', True),
                _limit('9B.3.5.2(c)', 'Table 9B.3 fits for 0.2 ≤ a/c ≤ 1.0 (within 3 % of the XI data)', ac, True,
                       'used' if (getattr(spec, 'coefficients', None) == 'table_9b_3' and ac >= 0.2) else 'not used: ' + ('Eqs. 9B.46/9B.47 (a/c < 0.2)' if getattr(spec, 'coefficients', None) == 'table_9b_3' else 'note (h) Table 9B.12 route (EDR-C44)'))]
    out.append(_limit('9C.3.4.2(c)-(e)', 'restraint: pin-jointed (conservative) unless the restraint is known; bending restraint without justification only for a small crack '
                      'surface and a < t/2; g = 1 for normal restraint; g at a/2c = 0.5 when a > c', spec.restraint, True,
                      'pin-jointed selected (conservative)' if spec.restraint == 'pin_jointed' else
                      ('bending restraint: ' + ('a < t/2 holds' if a < t/2 else 'a ≥ t/2 — justify the restraint (9C.3.4.2(e))'))))
    return out


def plate(spec):
    si = spec.unit_system == 'SI'
    kf = 1/math.sqrt(1000) if si else 1.0
    t, w = spec.thickness, spec.half_width
    residual = list(spec.residual_profile or [0.0]*5)
    notes = []
    if spec.shape == 'through_wall':
        c = spec.half_length
        if w is not None and not c/w < 1:
            raise ValueError('KPTC requires 0 < c/W < 1 (9B.3.1.2(b)).')
        fw = math.sqrt(1/math.cos(math.pi*c/(2*w))) if w else 1.0                                # 9B.11
        psi = t/(c*math.sqrt(10))                                                              # 9B.10
        mb = (0.302327 + 70.50193*psi + 110.305*psi**2)/(1 + 110.960*psi + 98.7089*psi**2 + 0.753594*psi**3)   # 9B.9
        root = math.sqrt(math.pi*c)*fw
        sm, sb, pc = spec.membrane_stress, spec.bending_stress, spec.crack_face_pressure
        kp = ((sm + pc) + mb*sb)*root                                                          # 9B.8
        rm, rb = membrane_bending(residual)
        kr = (rm + mb*rb)*root
        points = [{'position': 'tip', 'g': {'Mb': mb, 'fw': fw, 'psi': psi}, 'kp': kp, 'k_residual': kr, 'fad_length': c}]
        reference = plate_reference(spec, sm, sb)
        solution, k_equation, coefficients, q = 'KPTC / RPTC', '9B.8', {'closed_form': ['9B.9', '9B.10', '9B.11']}, None
    else:
        a = spec.depth
        if not 0 < a/t <= 0.8 + 1e-12:
            raise ValueError('Plate surface-crack solutions are evaluated for 0 < a/t ≤ 0.8 (9B.3.2.2(d), 9B.3.5.2(f); the residual term uses '
                             'Table 9B.12, so the KPSCE1 extension to a/t ≤ 1.0 is not used, register EDR-C43).')
        if spec.shape == 'infinite':
            g = g_infinite(a/t)                                                                # 9B.13
            root = math.sqrt(math.pi*a)
            s = list(spec.stress)
            pc = spec.crack_face_pressure
            kp = (g[0]*(s[0] + pc) + sum(g[i]*s[i]*(a/t)**i for i in range(1, 5)))*root          # 9B.12
            kr = sum(g[i]*residual[i]*(a/t)**i for i in range(5))*root
            points = [{'position': 'deepest', 'g': {f'G{i}': g[i] for i in range(5)}, 'kp': kp, 'k_residual': kr, 'fad_length': a}]
            pm, pb = membrane_bending(s)
            reference = plate_reference(spec, pm, pb)
            solution, k_equation, coefficients, q = 'KPSCL1 / RPSCL1', '9B.12', {'table_9b_2_equation_form': TABLE_9B_2['c']}, None
            notes.append('G0–G4 from the equation form of Table 9B.2 (Eq. 9B.13); the solution is for no restraint on the plate ends (9B.3.2.2(e)).')
        else:
            c = spec.half_length
            ac = a/c
            source = getattr(spec, 'coefficients', None) or 'note_h_table_9b_12'
            width_correction = getattr(spec, 'width_correction', None) or 'eq_9b_19'
            shell = getattr(spec, 'shell', None) or 'none'
            if w is not None and not c/w < 1:
                raise ValueError('Plate semi-elliptical solutions require 0 < c/W < 1.')
            if shell != 'none':
                if w is not None:
                    raise ValueError('With the 9B.3.4.2(d) shell modification the finite-width factor is 1: leave the half-width blank.')
                shell_record = shell_surface_correction(shell, getattr(spec, 'inside_radius', None), t, a, c)
                ms = shell_record['ms']
            else:
                shell_record, ms = None, 1.0
            if width_correction == 'eq_9b_41' and (spec.loading != 'membrane_bending' or w is None):
                raise ValueError('The Eq. 9B.41/9B.42 finite-width factor applies to the KPSCE1 membrane term of a finite-width plate (9B.3.4.2(e)).')
            q = q_factor(a, c)                                                                 # 9B.15 / 9B.16
            fw = width_factor(c, a, t, w)                                                      # 9B.19
            root = math.sqrt(math.pi*a/q)
            if spec.loading == 'polynomial' and ac > 1.0 + 1e-12:
                raise ValueError('KPSCE2 is limited to a/c ≤ 1.0 (9B.3.5.2(f)); use the membrane and bending form (KPSCE1, a/c ≤ 2.0).')
            gpts, coefficients = {}, {'fw': fw}
            if source == 'table_9b_3' and (spec.loading == 'polynomial' or any(residual)) and ac <= 1.0 + 1e-12:
                # 9B.3.5.2(c)/(d): Table 9B.3 fits for 0.2 ≤ a/c ≤ 1.0, Eqs. 9B.46/9B.47 (from KPSCE1) below, G2-G4 from 9B.14.3 in that case.
                if ac >= 0.2 - 1e-12:
                    g3 = g_table_9b_3(a/t, ac)
                    gpts = {'deepest': g3['deepest'], 'surface': g3['surface']}
                    coefficients['table_9b_3'] = {'equations': ['9B.44', '9B.45'], 'a_over_t': a/t, 'a_over_2c': ac/2}
                    notes.append('G0–G4 from the Table 9B.3 fits (Eqs. 9B.44 at the surface, 9B.45 at the deepest point; 9B.3.5.2(c)).')
                else:
                    for position, phi, deepest in (('deepest', math.pi/2, True), ('surface', 0.0, False)):
                        g0, g1 = g_from_newman_raju(a, c, t, phi, fw)
                        gpts[position] = [g0, g1, *g2_g4(g0, g1, q, deepest)]
                    coefficients['eqs_9b_46_9b_47'] = True
                    notes.append('a/c < 0.2: G0 and G1 from the KPSCE1 factors by Eqs. 9B.46/9B.47, G2–G4 from 9B.14.3 (9B.3.5.2(d)).')
            else:
                # Note (h): the 9B.5.11 solution at t/Ri = 0, i.e. Table 9B.12 (EDR-C44), G2-G4 from 9B.14.3.
                if not 0.03125 - 1e-12 <= ac <= 2.0 + 1e-12:
                    raise ValueError('The polynomial plate solution (Table 9B.12 at t/Ri = 0) covers 0.03125 ≤ a/c ≤ 2.0.')
                a0, a1, lookup = lookup_coefficients('inside', {'t_over_ri': 0.0, 'a_over_c': ac, 'a_over_t': a/t})
                for position, deepest in (('deepest', True), ('surface', False)):
                    g0, g1 = (sum(a0), sum(a1)) if deepest else (a0[0], a1[0])
                    gpts[position] = [g0, g1, *g2_g4(g0, g1, q, deepest)]
                coefficients['table_9b_12_t_over_ri_0'] = {'corners': [{'ratios': cn['ratios'], 'weight': cn['weight'], 'pdf_page': cn['pdf_page']}
                                                                       for cn in lookup['corners']], 'dataset_sha256': lookup['dataset_sha256']}
                if source == 'table_9b_3':
                    notes.append('a/c > 1: Table 9B.3 does not apply; the residual term uses Table 9B.12 at t/Ri = 0 (9B.3.5.2(h)).')
            points = []
            for position, phi in (('deepest', math.pi/2), ('surface', 0.0)):
                gi = gpts[position]
                kr = sum(gi[i]*residual[i]*(a/t)**i for i in range(5))*root*fw
                if spec.loading == 'membrane_bending':
                    nr = newman_raju(a, c, t, phi, fw)
                    sm, sb, pc = spec.membrane_stress, spec.bending_stress, spec.crack_face_pressure
                    mm = nr['mm']*ms                                                                 # 9B.17 with Ms (9B.3.4.2(d)(1))
                    g = {**{f'G{i}': gi[i] for i in range(5)}, 'Mm': mm, 'Mb': nr['mb'], 'H': nr['h']}
                    if width_correction == 'eq_9b_41':
                        fwm = width_factor_membrane(c, a, t, w, phi)
                        mm = nr['mm']/fw*fwm*ms
                        g.update(Mm=mm, fwm=fwm)
                    if shell != 'none':
                        g['Ms'] = ms
                    kp = (mm*(sm + pc) + nr['mb']*sb)*root                                            # 9B.14
                else:
                    s = list(spec.stress)
                    pc = spec.crack_face_pressure
                    kp = (gi[0]*ms*(s[0] + pc) + sum(gi[i]*s[i]*(a/t)**i for i in range(1, 5)))*root*fw   # 9B.43 (Ms on the membrane term, note (g))
                    g = {f'G{i}': gi[i] for i in range(5)}
                    if shell != 'none':
                        g['Ms'] = ms
                points.append({'position': position, 'g': g, 'kp': kp, 'k_residual': kr, 'fad_length': a if position == 'deepest' else c})
            if spec.loading == 'membrane_bending':
                pm, pb = spec.membrane_stress, spec.bending_stress
                solution, k_equation = 'KPSCE1 / RPSCE1', '9B.14'
                notes.append('Mm and Mb by Eqs. 9B.17–9B.40 (' + ('Ms = 1, ' if shell == 'none' else '') + ('fw by Eq. 9B.19' if width_correction == 'eq_9b_19' else
                             'the membrane term with the Eq. 9B.41/9B.42 finite-width factor and the bending term with Eq. 9B.19 (EDR-C110)') +
                             '); residual stress uses the polynomial solution' + (' (Table 9B.12 at t/Ri = 0).' if 'table_9b_12_t_over_ri_0' in coefficients else '.'))
            else:
                pm, pb = membrane_bending(list(spec.stress))
                solution, k_equation = 'KPSCE2 / RPSCE2', '9B.43'
                if 'table_9b_12_t_over_ri_0' in coefficients:
                    notes.append('G0, G1 from Table 9B.12 at t/Ri = 0 (9B.3.5.2(h)), G2–G4 from 9B.14.3, times fw (Eq. 9B.19) as in Eq. 9B.43.')
            if shell != 'none':
                pm = pm*ms   # 9C.1.4: the plate reference stress approximates the shell through the surface correction factor (EDR-C111)
                notes.append(f"Shell modification 9B.3.4.2(d): Ms = {ms:.5g} ({shell_record['basis']}); Pm·Ms in the plate reference stress (9C.1.4, EDR-C111).")
            reference = plate_reference(spec, pm, pb)
            if shell_record:
                coefficients['shell_correction'] = shell_record
        if reference['pm'] < 0:
            raise ValueError('Compressive primary membrane stress is outside the reference-stress branch implemented here.')
    if any(pt['kp'] < 0 or pt['k_residual'] < 0 for pt in points):
        raise ValueError('Negative primary or residual stress intensity at a crack-front point is outside the tensile interaction branch implemented here.')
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
        pt.update(kp=kp*kf, k_residual=ksr*kf, fad={'effective_length': eff, 'phi0': phi0, 'x': x, 'xi': xi, 'xi_source': source, 'missing': missing,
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
    notes += [('Finite width: W is the half-width from the crack centre line (Figures 9B.1/9B.2).' if w else 'Infinite plate width: fw = 1.'),
              'Crack-face pressure pc is added to the membrane stress (σ0) in K; it is not part of Pm for the reference stress.',
              'Applicability, load classification, toughness basis and engineering review are not established by this calculator.']
    limits = solution_limits(spec, solution, t, w)
    return {'calculator_version': CALCULATOR_VERSION, 'solution': solution, 'shape': spec.shape, 'loading': spec.loading, 'k_equation': k_equation, 'q': q,
            'limits': limits, 'coefficient_source': getattr(spec, 'coefficients', None) or 'note_h_table_9b_12',
            'width_correction': getattr(spec, 'width_correction', None) or 'eq_9b_19', 'shell': getattr(spec, 'shell', None) or 'none',
            'a_over_t': (spec.depth/t if spec.shape != 'through_wall' else None),
            'a_over_c': (spec.depth/spec.half_length if spec.shape == 'semi_elliptical' else None),
            'c_over_w': (spec.half_length/w if (w and spec.shape != 'infinite') else None), 'points': points,
            'k_unit': 'MPa√m' if si else 'psi√in', 'stress_unit': 'MPa' if si else 'psi', 'length_unit': 'mm' if si else 'in',
            'reference_stress': reference, 'lr': lr, 'lr_max': spec.lr_max, 'fad_status': status, 'governing_point': governing,
            'constraints': {'deepest': spec.deepest_constraint, 'surface': spec.tip_constraint}, 'coefficients': coefficients,
            'disposition': 'not_evaluated', 'notes': notes,
            'source_pdf_pages': [528, 529, 530, 531, 532, 533, 582, 599, 781, 782]}
