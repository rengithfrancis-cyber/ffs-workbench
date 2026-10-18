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

CALCULATOR_VERSION = '1.0.0'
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
            if w is not None and not c/w < 1:
                raise ValueError('Plate semi-elliptical solutions require 0 < c/W < 1.')
            q = q_factor(a, c)                                                                 # 9B.15 / 9B.16
            fw = width_factor(c, a, t, w)                                                      # 9B.19
            root = math.sqrt(math.pi*a/q)
            # Residual (and polynomial primary) influence coefficients: Table 9B.12 at t/Ri = 0 (9B.3.5.2(h)), G2-G4 from 9B.14.3.
            if not 0.03125 - 1e-12 <= ac <= 2.0 + 1e-12:
                raise ValueError('The polynomial plate solution (Table 9B.12 at t/Ri = 0) covers 0.03125 ≤ a/c ≤ 2.0.')
            if spec.loading == 'polynomial' and ac > 1.0 + 1e-12:
                raise ValueError('KPSCE2 is limited to a/c ≤ 1.0 (9B.3.5.2(f)); use the membrane and bending form (KPSCE1, a/c ≤ 2.0).')
            a0, a1, lookup = lookup_coefficients('inside', {'t_over_ri': 0.0, 'a_over_c': ac, 'a_over_t': a/t})
            gpts = {}
            for position, deepest in (('deepest', True), ('surface', False)):
                g0, g1 = (sum(a0), sum(a1)) if deepest else (a0[0], a1[0])
                gpts[position] = [g0, g1, *g2_g4(g0, g1, q, deepest)]
            points = []
            for position, phi in (('deepest', math.pi/2), ('surface', 0.0)):
                gi = gpts[position]
                kr = sum(gi[i]*residual[i]*(a/t)**i for i in range(5))*root*fw
                if spec.loading == 'membrane_bending':
                    nr = newman_raju(a, c, t, phi, fw)
                    sm, sb, pc = spec.membrane_stress, spec.bending_stress, spec.crack_face_pressure
                    kp = (nr['mm']*(sm + pc) + nr['mb']*sb)*root                                    # 9B.14
                    g = {**{f'G{i}': gi[i] for i in range(5)}, 'Mm': nr['mm'], 'Mb': nr['mb'], 'H': nr['h']}
                else:
                    s = list(spec.stress)
                    pc = spec.crack_face_pressure
                    kp = (gi[0]*(s[0] + pc) + sum(gi[i]*s[i]*(a/t)**i for i in range(1, 5)))*root*fw   # 9B.43
                    g = {f'G{i}': gi[i] for i in range(5)}
                points.append({'position': position, 'g': g, 'kp': kp, 'k_residual': kr, 'fad_length': a if position == 'deepest' else c})
            if spec.loading == 'membrane_bending':
                pm, pb = spec.membrane_stress, spec.bending_stress
                solution, k_equation = 'KPSCE1 / RPSCE1', '9B.14'
                notes.append('Mm and Mb by Eqs. 9B.17–9B.40 (Ms = 1, fw by Eq. 9B.19); residual stress uses the polynomial solution (Table 9B.12 at t/Ri = 0).')
            else:
                pm, pb = membrane_bending(list(spec.stress))
                solution, k_equation = 'KPSCE2 / RPSCE2', '9B.43'
                notes.append('G0, G1 from Table 9B.12 at t/Ri = 0 (9B.3.5.2(h)), G2–G4 from 9B.14.3, times fw (Eq. 9B.19) as in Eq. 9B.43.')
            reference = plate_reference(spec, pm, pb)
            coefficients = {'table_9b_12_t_over_ri_0': {'corners': [{'ratios': cn['ratios'], 'weight': cn['weight'], 'pdf_page': cn['pdf_page']}
                                                                    for cn in lookup['corners']], 'dataset_sha256': lookup['dataset_sha256']},
                            'fw': fw}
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
    return {'calculator_version': CALCULATOR_VERSION, 'solution': solution, 'shape': spec.shape, 'loading': spec.loading, 'k_equation': k_equation, 'q': q,
            'a_over_t': (spec.depth/t if spec.shape != 'through_wall' else None),
            'a_over_c': (spec.depth/spec.half_length if spec.shape == 'semi_elliptical' else None),
            'c_over_w': (spec.half_length/w if (w and spec.shape != 'infinite') else None), 'points': points,
            'k_unit': 'MPa√m' if si else 'psi√in', 'stress_unit': 'MPa' if si else 'psi', 'length_unit': 'mm' if si else 'in',
            'reference_stress': reference, 'lr': lr, 'lr_max': spec.lr_max, 'fad_status': status, 'governing_point': governing,
            'constraints': {'deepest': spec.deepest_constraint, 'surface': spec.tip_constraint}, 'coefficients': coefficients,
            'disposition': 'not_evaluated', 'notes': notes,
            'source_pdf_pages': [528, 529, 530, 531, 532, 533, 582, 599, 781, 782]}
