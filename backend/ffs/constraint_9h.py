"""Annex 9H (0.90.1, EDR-C102/B21): constraint-modified Master Curve toughness for surface flaws in carbon and low-alloy steels in
the ductile-brittle transition region. STEPs 1–10 of 9H.1.3 (PDF 958–959); T-stress Tables 9H.1–9H.5 (PDF 962–966)."""
import json
import math
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parent/'data'/'table_9h.json').read_text())
TABLES = DATA['tables']
SUSPECT = {(c['table'], c['c_over_a'], c['a_over_t'], c['t_over_ri']) for c in DATA['suspect_cells']}


def _bracket(axis, x, name, log=False):
    lo, hi = axis[0], axis[-1]
    if x < lo - 1e-12 or x > hi + 1e-12:
        raise ValueError(f'Annex 9H: {name} = {x:.4g} is outside the table range {lo:g}–{hi:g}; the T-stress tables do not extrapolate.')
    x = min(max(x, lo), hi)
    for i in range(len(axis) - 1):
        if axis[i] <= x <= axis[i + 1]:
            a, b = (math.log(axis[i]), math.log(axis[i + 1])) if log else (axis[i], axis[i + 1])
            v = math.log(x) if log else x
            w = 0.0 if b == a else (v - a)/(b - a)
            return [(i, 1 - w), (i + 1, w)]
    return [(len(axis) - 1, 1.0)]


def tau(table, c_over_a, a_over_t, t_over_ri=None):
    """Interpolated (τm, τb), each floored at −1 (9H.1.3 STEP 2). Linear in a/t, linear in ln(c/a) and ln(t/Ri) (project choice)."""
    t = TABLES[table]
    ca = _bracket(t['c_over_a'], c_over_a, 'c/a', log=True)
    at = _bracket(t['a_over_t'], a_over_t, 'a/t')
    tr = _bracket(t['t_over_ri'], t_over_ri, 't/Ri', log=True) if t['t_over_ri'] else [(None, 1.0)]
    out, corners = [], []
    for grid in (t['tau_m'], t['tau_b']):
        total = 0.0
        for i, wi in ca:
            for j, wj in at:
                for k, wk in tr:
                    w = wi*wj*wk
                    if w <= 1e-12:
                        continue
                    cell = grid[i][j] if k is None else grid[i][j][k]
                    key = (table, t['c_over_a'][i], t['a_over_t'][j], None if k is None else t['t_over_ri'][k])
                    if cell is None:
                        raise ValueError(f'Annex 9H: {t["title"]} has no printed value at c/a = {key[1]:g}, a/t = {key[2]:g}, t/Ri = {key[3]:g}.')
                    if key in SUSPECT:
                        raise ValueError(f'Annex 9H: the printed {t["title"]} values at c/a = {key[1]:g}, a/t = {key[2]:g}, t/Ri = {key[3]:g} break the '
                                         'trend of their neighbours and are not used (EDR-B21); the flaw falls in their interpolation cell.')
                    total += w*cell
                    corners.append(key)
        out.append(max(total, -1.0))
    return out[0], out[1], sorted(set(corners), key=str)


def linearise(coefficients, a, t):
    """Eqs. 9H.1/9H.2 from σ(x) = Σ σi (x/t)^i over 0 ≤ x ≤ a; returns (σm, σb, max deviation of the profile from the line / peak)."""
    s = lambda x: sum(c*(x/t)**i for i, c in enumerate(coefficients))
    s0, sa = s(0.0), s(a)
    sm = (s0*(2 - t/a) + (t/a)*sa)/2
    sb = (s0 - sa)/2*(t/a)
    samples = [k/50*a for k in range(51)]
    peak = max(abs(s(x)) for x in samples) or 1.0
    dev = max(abs(s(x) - (s0 + (sa - s0)*x/a)) for x in samples)/peak
    return sm, sb, dev


def table_for(request):
    if request.plate is not None:
        return 'plate', None
    if request.circumferential is not None:
        return ('circumferential_internal' if request.circumferential.surface == 'inside' else 'circumferential_external'), request.inputs.thickness/request.inputs.inside_radius
    from .examples import ROUTES
    surface = ROUTES[request.example_id]['surface']
    return ('axial_internal' if surface == 'inside' else 'axial_external'), request.inputs.thickness/request.inputs.inside_radius


def eligible(request):
    # 0.99.12 (Codex R-21, EDR-H51): default-deny. Only the flat plate, circumferential and longitudinal cylinder surface routes have a
    # Table 9H.1–9H.5 dispatch; every other component block (including the 0.99.8 holes and the 0.99.9 arbitrary-stress families) is refused
    # instead of falling through to the longitudinal cylinder table.
    from .engine import active_components
    unsupported = [k for k in active_components(request) if k not in ('plate', 'circumferential')]
    if unsupported:
        raise ValueError('Annex 9H covers semi-elliptical surface flaws in flat plates and in cylinders (axial or circumferential, '
                         f'Tables 9H.1–9H.5); the {unsupported[0]} route has no T-stress table dispatch here and is not covered.')
    if request.plate is not None:
        if request.plate.shape != 'semi_elliptical':
            raise ValueError('Annex 9H applies to surface-breaking flaws (9H.1.2); the flat plate crack must be semi-elliptical.')
        return
    if request.circumferential is not None:
        if request.circumferential.shape != 'semi_elliptical':
            raise ValueError('Annex 9H Tables 9H.4/9H.5 are for semi-elliptical circumferential surface cracks.')
        return
    if request.crack_type != 'surface' or request.crack_length != 'finite':
        raise ValueError('Annex 9H covers semi-elliptical surface flaws in flat plates and in cylinders (axial or circumferential, '
                         'Tables 9H.1–9H.5); this flaw geometry is not covered.')


def primary_coefficients(request):
    """The primary stress profile σ(x) = Σ σi (x/t)^i on the flaw plane (input units), or None when it must be supplied."""
    if request.plate is not None:
        p = request.plate
        if p.loading == 'polynomial':
            return list(p.stress)
        return [p.membrane_stress + p.bending_stress, -2*p.bending_stress, 0, 0, 0]
    if request.circumferential is not None:
        c = request.circumferential
        if c.loading == 'polynomial' and not any((c.axial_force, c.moment, c.moment_x, c.moment_y)):
            return list(c.axial_stress)
        return None
    # 0.99.12 (Codex R-20, EDR-H51): the pressure routes (KCSCLE1, inside or outside) derive primary K from pressure; the stored polynomial
    # is unused there, so it is not linearised. The engineer supplies σm^P/σb^P with their basis (refused otherwise). Only the polynomial
    # routes (KCSCLE2), whose primary K is the polynomial, linearise it.
    from .examples import ROUTES
    if ROUTES[request.example_id]['method'] != 'KCSCLE2':
        return None
    return list(request.inputs.primary_stress)


def apply_9h(request, profiles, material_record, si):
    """STEPs 1–10: returns (K_mat in input units, record)."""
    spec = request.material.constraint_9h
    eligible(request)
    adj = request.material.t0_adjustments
    if adj is not None and adj.loading_rate != 'static':
        raise ValueError('Annex 9H adjusts the quasi-static Master Curve toughness for brittle fracture; it is not combined with the dynamic or arrest shifts.')
    from .master_curve import crack_front_length
    i = request.inputs
    a, t, c = i.depth, i.thickness, i.half_length
    table, t_over_ri = table_for(request)
    tm, tb, corners = tau(table, c/a, a/t, t_over_ri)
    steps = {}
    prim = primary_coefficients(request)
    if spec.primary_membrane is not None:
        pm, pb, pdev, pbasis = spec.primary_membrane, spec.primary_bending or 0.0, None, f'supplied: {spec.primary_basis}'
    elif prim is None:
        raise ValueError('Annex 9H needs the primary stress linearised over the crack depth: enter σm^P and σb^P (Eqs. 9H.1/9H.2) with their basis '
                         'for this loading. A pressure route takes its primary K from pressure, so its stored stress polynomial is not used for 9H.')
    else:
        pm, pb, pdev = linearise(prim, a, t); pbasis = 'linearised from the primary stress profile over 0 ≤ x ≤ a'
    steps['primary'] = {'membrane': pm, 'bending': pb, 'deviation': pdev, 'basis': pbasis}
    ts = {}
    for kind in ('secondary', 'residual'):
        coeffs = (profiles.get(kind) or {}).get('coefficients') or [0, 0, 0, 0, 0]
        sm, sb, dev = linearise(coeffs, a, t)
        steps[kind] = {'membrane': sm, 'bending': sb, 'deviation': dev}
        ts[kind] = tm*sm + tb*sb                                                     # 9H.4 / 9H.5
    tp = tm*pm + tb*pb                                                               # 9H.3
    ys = i.yield_strength
    tsr = max(ts['secondary'] + ts['residual'], -0.4*ys)                             # 9H.6
    t_sigma = tp + tsr                                                               # 9H.7
    if si:
        d_t0 = t_sigma/10.0 if t_sigma < 0 else 0.0                                  # 9H.8 / 9H.9
    else:
        d_t0 = (t_sigma/1000.0)/0.806 if t_sigma < 0 else 0.0                        # 9H.10 / 9H.11 (psi → ksi)
    t0 = material_record['reference_temperature']
    t0_cm = t0 + d_t0                                                                # 9H.12
    T = i.temperature
    if si:
        k_med = 30 + 70*math.exp(0.019*(T - t0_cm))                                  # 9H.13 (MPa√m)
        L = min(crack_front_length(request)[0], 100.0)                               # 9H.15 (0.99.50: the route's flaw length)
        k_mat = 20 + (k_med - 20)*((25/L)*math.log(1/(1 - spec.probability))/math.log(2))**0.25   # 9H.16
    else:
        k_med = 27 + 64*math.exp(0.0106*(T - t0_cm))                                 # 9H.14 (ksi√in)
        L = min(crack_front_length(request)[0], 4.0)
        k_mat = (18 + (k_med - 18)*((1/L)*math.log(1/(1 - spec.probability))/math.log(2))**0.25)*1000   # 9H.17 → psi√in
    cap = material_record['upper_shelf_toughness']
    used = min(k_mat, cap)
    worst = max(d for d in (steps['primary']['deviation'], steps['secondary']['deviation'], steps['residual']['deviation']) if d is not None)
    record = {'table': TABLES[table]['title'], 'c_over_a': c/a, 'a_over_t': a/t, 't_over_ri': t_over_ri, 'tau_m': tm, 'tau_b': tb,
              'corners': [list(k[1:]) for k in corners], 'interpolation': 'linear in a/t, linear in ln(c/a) and ln(t/Ri); τ floored at −1 (project choice, EDR-B21)',
              'stresses': steps, 't_primary': tp, 't_secondary': ts['secondary'], 't_residual': ts['residual'], 't_secondary_residual': tsr,
              't_sigma': t_sigma, 'delta_t0': d_t0, 't0': t0, 't0_cm': t0_cm, 'k_median': k_med if si else k_med*1000, 'crack_front_length': L,
              'probability': spec.probability, 'k_mat': k_mat, 'k_mat_used': used, 'cap_applied': used < k_mat, 'max_linearisation_deviation': worst,
              'equations': ['9H.1', '9H.2', '9H.3', '9H.4', '9H.5', '9H.6', '9H.7', '9H.8' if si else '9H.10', '9H.12', '9H.13' if si else '9H.14', '9H.15',
                            '9H.16' if si else '9H.17'],
              'statements': {'material': spec.material_note, 'linearity': spec.linearity_note},
              'limits': '9H.1.2: carbon and low-alloy steels in the ductile-brittle transition region, no weld overlay or cladding, surface-breaking '
                        'flaws, stresses representable by membrane and bending over 0 ≤ x ≤ a, brittle fracture only (not local crack growth).'}
    return used, record
