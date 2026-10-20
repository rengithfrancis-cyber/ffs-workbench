"""Through-wall cracks in a cylinder: longitudinal (KCTCL / RCTCL) and circumferential (KCTCC1, KCTCC2 / RCTCC1, RCTCC2).

Sources (supplied 2021 PDF, equations checked on the rendered pages):
- Longitudinal: 9B.5.1 Eqs. 9B.157–9B.161 and Tables 9B.6/9B.7 (PDF 545–546, 591–592); 9C.5.1 Eqs. 9C.47–9C.50
  with Mt from Eq. 9C.8 (PDF 776, 785).
- Circumferential: 9B.5.2/9B.5.3 Eqs. 9B.162–9B.175 and Tables 9B.8/9B.9 (PDF 546–547, 593–594); 9C.5.2 Eqs.
  9C.51–9C.60 with U from Eqs. 9C.99/9C.100 (PDF 785–786, 791); 9C.5.3 Eqs. 9C.61–9C.63 (PDF 786–787).

A stateless calculator: K at the inside and outside surfaces, an optional membrane/bending residual stress, the
reference stress and a FAD point at each surface. Sign convention: σb > 0 is tension at the inside surface.
"""
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

from .fad import fad_ordinate
from .interaction_table import InteractionUnavailable, lookup_xi

CALCULATOR_VERSION = '1.2.0'   # 1.2.0 (0.98.7): the printed notes and limits recorded with every result
DATASETS = {'longitudinal': ('table_9b_6_7_2021.json', 'bf6c37f43e126d69b9b3133ca19b264c008e57268f6cc933773c0db17d1ced5a',
                             ('9B.6', '9B.7'), ('G0', 'G1', 'Gp')),
            'circumferential': ('table_9b_8_9_2021.json', '94ca8a99db108e5674441c253314c7787d181812db06fdafdd57003456344bab',
                                ('9B.8', '9B.9'), ('G0', 'G1', 'G5'))}
LAMBDA_MAX = 9.0  # longitudinal project limit: no λ range is printed (see the dataset's project_limit)
DATASET = DATASETS['longitudinal'][:2]  # backward-compatible alias


@lru_cache(maxsize=2)
def _dataset(orientation='longitudinal'):
    filename, expected, tables, _ = DATASETS[orientation]
    raw = Path(__file__).with_name('data').joinpath(filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f'Table {tables[0]}/{tables[1]} dataset integrity check failed.')
    return json.loads(raw)


def rational(a, lam):
    """Eqs. 9B.160 / 9B.165 / 9B.171."""
    denominator = 1 + a[4]*lam + a[5]*lam**2 + a[6]*lam**3
    if denominator <= 0:
        raise ValueError(f'The through-wall influence-coefficient fit is not defined at λ = {lam:.6g} (non-positive denominator).')
    return (a[0] + a[1]*lam + a[2]*lam**2 + a[3]*lam**3)/denominator


def _corners(rows, t_over_ri, tables):
    axis = [r['t_over_ri'] for r in rows]
    exact = [r for r in rows if math.isclose(r['t_over_ri'], t_over_ri, rel_tol=1e-12, abs_tol=1e-14)]
    if exact:
        return [(exact[0], 1.0)]
    if not axis[0] <= t_over_ri <= axis[-1]:
        raise ValueError(f't/Ri = {t_over_ri:.6g} is outside Tables {tables[0]}/{tables[1]} ({axis[0]:g} to {axis[-1]:g}); '
                         'extrapolation is not supported.')
    high = next(i for i, v in enumerate(axis) if v > t_over_ri)
    w = (t_over_ri - axis[high-1])/(axis[high] - axis[high-1])
    return [(rows[high-1], 1-w), (rows[high], w)]


def lambda_limit(t_over_ri, orientation='longitudinal'):
    """Largest λ accepted at this t/Ri (both surfaces)."""
    if orientation == 'longitudinal':
        return LAMBDA_MAX
    data = _dataset(orientation)
    tables = DATASETS[orientation][2]
    return min(row['lambda_max'] for surface in ('inside', 'outside') for row, _ in _corners(data['rows'][surface], t_over_ri, tables))


def influence(surface, t_over_ri, lam, orientation='longitudinal'):
    """Influence coefficients at one surface: each evaluated at its bracketing t/Ri rows, then interpolated linearly in t/Ri."""
    data = _dataset(orientation)
    _, sha, tables, keys = DATASETS[orientation]
    corners = _corners(data['rows'][surface], t_over_ri, tables)
    limit = min(row.get('lambda_max', LAMBDA_MAX) for row, _ in corners)
    if not 0 < lam <= limit*(1+1e-12):
        raise ValueError(f'λ = {lam:.6g} is outside the project limit 0 < λ ≤ {limit:g} for Tables {tables[0]}/{tables[1]} at '
                         f't/Ri = {t_over_ri:.6g} (no λ range is printed).')
    g = {key: sum(weight*rational(row[key], lam) for row, weight in corners) for key in keys}
    evidence = {'table': tables[0] if surface == 'inside' else tables[1], 'surface': surface, 'lambda': lam, 'lambda_limit': limit,
                'corners': [{'t_over_ri': row['t_over_ri'], 'label': row['label'], 'weight': weight, 'pdf_page': row['pdf_page'],
                             **{key: rational(row[key], lam) for key in keys}} for row, weight in corners],
                'dataset_sha256': sha, 'interpolation': data['interpolation']}
    return g, evidence


def folias_mt(lam):
    """Eq. 9C.8 (recommended for all assessments, 9C.2.3.2(a)(1))."""
    return math.sqrt((1.02 + 0.4411*lam**2 + 0.006124*lam**4)/(1.0 + 0.02642*lam**2 + 1.533e-6*lam**4))


def u_factor(ri_over_t):
    """Eqs. 9C.99/9C.100 evaluated with a/t = 1 for a through-wall crack; Ri/t > 20 uses 20; 1 < Ri/t < 2 interpolates."""
    def u2(r):
        return 1.3068 - 0.495 + (0.055 - 0.026)*r                                # Eq. 9C.99, a/t = 1
    u1 = 1.601 - 0.550                                                             # Eq. 9C.100, a/t = 1
    r = min(ri_over_t, 20.0)
    if r >= 2:
        return u2(r)
    if r <= 1:
        return u1
    return u1 + (u2(2.0) - u1)*(r - 1)


def _circumferential_reference(spec, pressure_mode):
    ri, t = spec.inside_radius, spec.thickness
    ro, rm, c = ri + t, ri + t/2, spec.half_length
    theta = c/rm                                                                    # Eqs. 9C.55 / 9C.63
    alpha = c/(math.pi*rm)                                                          # Eq. 9C.56
    tau = t/ro                                                                      # Eq. 9C.53
    psi = math.acos(math.sin(theta)/2)                                              # Eq. 9C.54
    z = math.pi*(ro**2 - ri**2)/((2 - tau)*ro*t*(2*psi - theta))                    # Eq. 9C.52
    area = math.pi*(ro**2 - ri**2)
    record = {'theta': theta, 'alpha': alpha, 'tau': tau, 'psi': psi, 'z': z}
    if pressure_mode:
        sigma_ml = spec.pressure*ri**2/(ro**2 - ri**2) + spec.axial_force/area          # Eq. 9C.57
        sigma_mc = spec.pressure*ri/t                                                   # Eq. 9C.58
        pm_eq = math.sqrt(((sigma_mc - sigma_ml)**2 + sigma_mc**2 + sigma_ml**2)/2)     # Eq. 9C.59
        u = u_factor(ri/t)
        pm, pb = u*pm_eq, 0.0                                                           # 9C.5.2.2(c), Eq. 9C.60
        record.update(sigma_ml=sigma_ml, sigma_mc=sigma_mc, pm_eq=pm_eq, u=u)
        equations = ['9C.51', '9C.52', '9C.53', '9C.54', '9C.55', '9C.56', '9C.57', '9C.58', '9C.59', '9C.60', '9C.99/9C.100 (a/t = 1)']
    else:
        pm, pb = spec.membrane_stress, spec.bending_stress
        equations = ['9C.51', '9C.52', '9C.53', '9C.54', '9C.55', '9C.56']
    if pm <= 0:
        raise ValueError('A compressive or zero primary membrane stress is outside this reference-stress branch.')
    ref = (pb + math.sqrt(pb**2 + 9*(z*pm*(1 - alpha)**2)**2))/(3*(1 - alpha)**2)       # Eq. 9C.51
    record.update(pm=pm, pb=pb, sigma_ref_9c52=ref)
    if spec.moment > 0:
        # Eq. 9C.61 (RCTCC2) with β from Eq. 9C.62.
        sy, p = spec.yield_strength, spec.pressure
        beta = (sy*rm*t*theta + spec.axial_force/2)/(2*sy*rm*t - p*rm**2)               # Eq. 9C.62
        denominator = 2*sy*rm**2*t*(2*math.cos(beta) - math.sin(theta)) - 2*p*rm**3*math.cos(beta)
        if not (2*sy*rm*t - p*rm**2) > 0 or not denominator > 0:
            raise ValueError('The Eq. 9C.61 net-section moment capacity is not positive for these inputs (collapse of the cracked section).')
        ref = spec.moment/denominator*sy + ref
        record.update(beta=beta, moment_denominator=denominator, sigma_ref_moment=spec.moment/denominator*sy)
        equations += ['9C.61', '9C.62', '9C.63']
    record.update(equations=equations, sigma_ref=ref, branch='RCTCC2' if spec.moment > 0 else 'RCTCC1')
    return record


def _limit(clause, condition, value, satisfied, note=''):
    return {'clause': clause, 'condition': condition, 'value': value, 'satisfied': bool(satisfied), 'note': note}


def solution_limits(spec, orientation, pressure_mode, moment, lam, limit):
    """The printed notes of 9B.5.1–9B.5.3 and 9C.5.1–9C.5.3 evaluated for the entered inputs (0.98.7)."""
    ri, t = spec.inside_radius, spec.thickness
    linear = getattr(spec, 'linear_stress', None) is not None
    if orientation == 'longitudinal':
        return [_limit('9B.5.1.2(b)', 'G0, G1, Gp by Eq. 9B.160 with the Table 9B.6/9B.7 constants; λ by Eq. 9B.161', lam, lam <= limit*(1 + 1e-12),
                       f'tables interpolated in t/Ri (project choice); project limit λ ≤ {limit:g}'),
                _limit('9B.5.1.1', 'membrane/bending form Eq. 9B.157, linear form Eq. 9B.158 (σ0 + σ1·x/t) or pressure form Eq. 9B.159', spec.loading,
                       True, 'linear form entered (σm = σ0 + σ1/2, σb = −σ1/2, EDR-C103)' if linear else ('pressure form' if pressure_mode else 'membrane and bending form')),
                _limit('9C.5.1.2(b)', 'Pm, Pb per 9C.2.2.3; for pressure Pm = pRi/t (9C.48), Pb = p/2 (9C.49; −p/2 for an external crack, 9C.50)', None, True,
                       'pressure: Pm = pRi/t, Pb = +p/2 (through-wall crack, internal reading)' if pressure_mode else 'entered Pm, Pb'),
                _limit('9C.5.1.2(c)', 'Mt per 9C.2.3 (Eq. 9C.8 data fit recommended)', None, True)]
    out = [_limit('9B.5.2.2(b) / 9B.5.3.2(b)', 'G0, G1 (and G5) by Eq. 9B.165/9B.171 with the Table 9B.8/9B.9 constants; λ by Eq. 9B.166/9B.172', lam,
                  lam <= limit*(1 + 1e-12), f'tables interpolated in t/Ri (project choice); per-row project limit λ ≤ {limit:g}'),
           _limit('9B.5.2.1 / 9B.5.3.1', 'membrane/bending form Eq. 9B.162, linear form Eq. 9B.163, pressure forms Eqs. 9B.164 and 9B.170', spec.loading, True,
                  'linear form entered (EDR-C103)' if linear else ('pressure form' + (' with net-section bending (KCTCC2)' if moment else '') if pressure_mode else 'membrane and bending form')),
           _limit('9B.5.2.2(c) / 9B.5.3.2(c)', 'pressure with a net-section axial force: σm by Eq. 9B.167/9B.173, σb = 0 (9B.168/9B.174), σgb by Eq. 9B.175', None, True,
                  'applied' if pressure_mode else 'not used (membrane and bending entered)'),
           _limit('θ = c/Rm < π', 'the crack is shorter than half the mean circumference', spec.half_length/(ri + t/2)/math.pi, spec.half_length < math.pi*(ri + t/2)),
           _limit('9C.5.2.2(b)/(c)', 'Pm, Pb per 9C.2.2.3; with pressure and axial force Pm = U·Pm,eq (Eqs. 9C.57–9C.60), U per 9C.5.13.1 at a/t = 1 (project reading)', None, True,
                  'applied' if pressure_mode else 'entered Pm, Pb'),
           _limit('9C.5.3.2(b)', 'zero net-section moment: the 9C.5.2 solution', spec.moment, True, 'RCTCC2 term added' if moment else 'RCTCC1 used')]
    return out


def through_wall(spec):
    si = spec.unit_system == 'SI'
    orientation = getattr(spec, 'orientation', 'longitudinal')
    circumferential = orientation == 'circumferential'
    axial_force, moment = getattr(spec, 'axial_force', 0.0), getattr(spec, 'moment', 0.0)
    ri, t, c = spec.inside_radius, spec.thickness, spec.half_length
    ro = ri + t
    t_over_ri = t/ri
    lam = 1.818*c/math.sqrt(ri*t)                                                    # Eqs. 9B.161 / 9B.166 / 9B.172
    root = math.sqrt(math.pi*c)
    pressure_mode = spec.loading == 'pressure'
    if pressure_mode and (spec.membrane_stress or spec.bending_stress or spec.crack_face_pressure):
        raise ValueError('Membrane, bending and crack-face pressure inputs apply to the membrane/bending mode only.')
    if not pressure_mode and spec.pressure:
        raise ValueError('In membrane/bending mode enter σm, σb and the crack-face pressure; leave internal pressure at 0.')
    if not circumferential and (axial_force or moment):
        raise ValueError('An axial force or net-section bending moment applies to circumferential through-wall cracks only.')
    if circumferential and not pressure_mode and (axial_force or moment):
        raise ValueError('The axial force and net-section moment are entered with the pressure loading (9B.5.2.2(c), 9B.5.3); '
                         'in membrane/bending mode include them in σm.')
    if circumferential and c >= math.pi*(ri + t/2):
        raise ValueError('The circumferential crack half-length must be less than half the mean circumference (θ = c/Rm < π).')
    sigma_gb = moment*ro/(0.25*math.pi*(ro**4 - ri**4)) if circumferential else 0.0   # Eq. 9B.175
    points, kf = [], (1/math.sqrt(1000) if si else 1.0)                              # MPa√mm → MPa√m
    for surface in ('inside', 'outside'):
        g, evidence = influence(surface, t_over_ri, lam, orientation)
        if circumferential and pressure_mode:
            sigma_m = spec.pressure*ri**2/(ro**2 - ri**2) + axial_force/(math.pi*(ro**2 - ri**2))   # Eqs. 9B.167 / 9B.173
            kp = ((sigma_m + spec.pressure)*g['G0'] + sigma_gb*g['G5'])*root            # Eqs. 9B.164 / 9B.170 (crack-face p included)
            equation = '9B.170' if moment else ('9B.164' if not axial_force else '9B.162 with 9B.167')
        elif circumferential:
            kp = ((spec.membrane_stress + spec.crack_face_pressure)*g['G0'] + spec.bending_stress*(g['G0'] - 2*g['G1']))*root  # 9B.162
            equation = '9B.162'
        elif pressure_mode:
            kp = spec.pressure*ro/t*g['Gp']*root                                        # Eq. 9B.159
            equation = '9B.159'
        else:
            kp = ((spec.membrane_stress + spec.crack_face_pressure)*g['G0'] + spec.bending_stress*(g['G0'] - 2*g['G1']))*root  # 9B.157
            equation = '9B.157'
        k_residual = (spec.residual_membrane*g['G0'] + spec.residual_bending*(g['G0'] - 2*g['G1']))*root
        points.append({'surface': surface, 'g': g, 'lookup': evidence, 'kp': kp, 'k_residual': k_residual, 'equation': equation})
    if any(p['kp'] < 0 or p['k_residual'] < 0 for p in points):
        raise ValueError('Negative primary or residual stress intensity at a surface is outside the tensile interaction branch implemented here.')
    if circumferential:
        reference = _circumferential_reference(spec, pressure_mode)
        reference['sigma_gb'] = sigma_gb
    else:
        # Eq. 9C.47 with Mt from Eq. 9C.8.
        if pressure_mode:
            pm, pb, ref_equations = spec.pressure*ri/t, spec.pressure/2, ['9C.47', '9C.48', '9C.49', '9C.8']
        else:
            pm, pb, ref_equations = spec.membrane_stress, spec.bending_stress, ['9C.47', '9C.8']
        if pm <= 0:
            raise ValueError('A compressive or zero primary membrane stress is outside this reference-stress branch.')
        mt = folias_mt(lam)
        reference = {'equations': ref_equations, 'pm': pm, 'pb': pb, 'mt': mt,
                     'sigma_ref': (pb + math.sqrt(pb**2 + 9*(mt*pm)**2))/3, 'branch': 'RCTCL'}
    ref = reference['sigma_ref']
    lr = ref/spec.yield_strength
    limit = fad_ordinate(lr) if lr <= spec.lr_max else None
    divisor = 6 if spec.constraint == 'plane_strain' else 2
    for p in points:
        kp, ksr = p['kp'], p['k_residual']
        c_eff = c + (ksr/spec.yield_strength)**2/(divisor*math.pi)
        phi0 = math.sqrt(c_eff/c)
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
        p.update(kp=kp*kf, k_residual=ksr*kf, fad={'phi0': phi0, 'x': x, 'xi': xi, 'xi_source': source, 'missing': missing,
                                                   'phi': phi, 'kr': kr, 'kr_limit': limit})
    if not all(math.isfinite(v) for v in (ref, lr, *[p['kp'] for p in points], *[p['k_residual'] for p in points])):
        raise ValueError('Inputs exceed the supported numerical range.')
    krs = [p['fad']['kr'] for p in points]
    if lr > spec.lr_max or any(k is not None and limit is not None and k > limit for k in krs):
        status = 'outside_envelope'
    elif any(k is None for k in krs):
        status = 'incomplete'
    else:
        status = 'within_envelope'
    governing = max(points, key=lambda p: p['fad']['kr'] or 0)['surface'] if status != 'incomplete' else None
    if circumferential:
        solution = 'KCTCC2 / RCTCC2' if moment else 'KCTCC1 / RCTCC1'
        notes = ['K at the inside and outside surfaces of a circumferential through-wall crack of half-length c (Figure 9B.12).',
                 ('Internal pressure with the end-cap axial stress, any net-section axial force and crack-face pressure (Eqs. 9B.164/9B.167)'
                  + (', plus net-section bending σgb·G5 (Eqs. 9B.170/9B.175).' if moment else '.')) if pressure_mode else
                 'Membrane and through-wall bending stress with crack-face pressure (Eq. 9B.162); σb > 0 is tension at the inside surface.',
                 ('Reference stress Eq. 9C.51 with Pm = U·Pm,eq (9C.57–9C.59), U from Eqs. 9C.99/9C.100 at a/t = 1 (project reading for a '
                  'through-wall crack), Pb = 0' if pressure_mode else 'Reference stress Eq. 9C.51 with the entered Pm and Pb')
                 + ('; the net-section moment adds the Eq. 9C.61 term (RCTCC2).' if moment else '.'),
                 'Gi from Tables 9B.8/9B.9 interpolated linearly in t/Ri (project choice); per-row λ project limits (no range printed).']
    else:
        solution = 'KCTCL / RCTCL'
        notes = ['K at the inside and outside surfaces of a through-wall longitudinal crack of half-length c (Figure 9B.11).',
                 ('Internal pressure with crack-face pressure included (Eq. 9B.159); reference stress uses Pm = pRi/t and Pb = p/2 (9C.48/9C.49).'
                  if pressure_mode else
                  'Membrane and through-wall bending stress with crack-face pressure (Eq. 9B.157); σb > 0 is tension at the inside surface.'),
                 f'Gi from Tables 9B.6/9B.7 interpolated linearly in t/Ri (project choice); project limit λ ≤ {LAMBDA_MAX:g} (no range printed).',
                 'Mt from Eq. 9C.8, the data fit recommended for all assessments (9C.2.3.2(a)(1)).']
    notes[2:2] = ['Residual stress as membrane and bending components (without crack-face pressure), entering with the Table 9.3 interaction.']
    notes.append('Applicability, load classification, toughness basis and engineering review are not established by this calculator.')
    return {'calculator_version': CALCULATOR_VERSION, 'solution': solution, 'orientation': orientation, 'loading': spec.loading,
            't_over_ri': t_over_ri, 'lambda': lam, 'lambda_max': lambda_limit(t_over_ri, orientation), 'points': points,
            'limits': solution_limits(spec, orientation, pressure_mode, moment, lam, lambda_limit(t_over_ri, orientation)),
            'k_unit': 'MPa√m' if si else 'psi√in', 'stress_unit': 'MPa' if si else 'psi',
            'reference_stress': reference, 'lr': lr, 'lr_max': spec.lr_max, 'fad_status': status, 'governing_surface': governing,
            'constraint': spec.constraint, 'disposition': 'not_evaluated', 'notes': notes,
            'source_pdf_pages': [546, 547, 593, 594, 785, 786, 787, 791] if circumferential else [545, 546, 591, 592, 776, 785]}
