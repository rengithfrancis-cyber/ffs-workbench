"""Annex 9F.2 / 9F.3 — Charpy V-notch data and fracture toughness parameters as a stateless tool (0.98.15, EDR-C126).

Blocks (any combination): the sub-size Charpy corrections for plates (9F.2.2(b), Eqs. 9F.1–9F.4) and the pipeline procedure (9F.2.2(c),
Eqs. 9F.5–9F.13, US units as printed); the hyperbolic-tangent transition curve fitted to entered CVN data (9F.2.3, Eqs. 9F.14–9F.21);
the exemption-curve transition and reference temperatures (9F.2.4.2–9F.2.4.5, Eqs. 9F.22–9F.35) with the Part 9 Table 9.2 comparison;
the J / CTOD / K relationships (9F.3.2, Eqs. 9F.36–9F.39); the ASME VIII toughness (9F.3.5, Eqs. 9F.40–9F.43); the "equivalent to the
minimum of three tests" selection (Table 9F.1); the Table 9F.3 J-R data listing (9F.3.3.3). The scope and testing clauses (9F.1, 9F.2.1,
9F.2.2(a), 9F.2.4.1, 9F.3.1, 9F.3.3, 9F.3.4) are stated with every result. Equations read on the rendered pages PDF 872–880.
Nothing here evaluates acceptance; the toughness used in an assessment is chosen on the Material & stress view.
"""
import math

from .toughness_9f import D_EXEMPTION, C_TANH, CV_DEFAULT, asme_viii_toughness, charpy_tref, check_specified_yield, cv_lower, cv_upper, subsize_charpy

CHARPY_VERSION = '1.1.0'   # 1.1.0 (0.99.33): errata 23-879 item 16, the 9F.3/9F.4 sign
PIPELINE_CA = {'1/4': 22.0, '1/3': 28.0, '1/2': 36.0, '2/3': 41.0, 'full': 50.0}      # 9F.2.2(c) STEP 1 table
PIPELINE_CB = {'1/4': 19.0, '1/3': 24.0, '1/2': 30.0, '2/3': 32.0, 'full': 33.0}
MINIMUM_OF_THREE = [(3, 5, 1), (6, 10, 2), (11, 15, 3), (16, 20, 4), (21, 25, 5), (26, 30, 6)]   # Table 9F.1: n-th lowest value
GUIDANCE = {
    '9F.1': 'Annex 9F gives fracture toughness for an FFS assessment of crack-like flaws: the ASME XI lower-bound equations, the Master Curve '
            '(deterministic and probabilistic) and the toughness consistent with ASME VIII Divisions 1 and 2 for Level 3 brittle-fracture assessments; '
            'properties are to reflect in-service change or degradation.',
    '9F.2.1': 'The Charpy V-notch test measures the energy absorbed in fracture at high strain rate: a comparative measure of notch toughness and of '
              'the ductile-brittle transition, not a direct toughness measurement.',
    '9F.2.2(a)': 'A sub-size CVN specimen absorbs less energy on the shelves than a standard 10 mm specimen, while its reduced constraint moves the '
                 'fracture-mode transition to lower temperatures, so the trend can reverse in the transition region.',
    '9F.2.4.1': 'The ASME VIII Divisions 1 and 2 toughness rules (adopted in a variant by B31.3 and implemented in Part 3) rest on exemption curves A–D '
                'built from Charpy transition curves and a fracture toughness model: D the highest expected toughness, A the lowest.',
    '9F.3.1': 'Fracture toughness measures resistance to crack initiation and propagation; K_IC, J_crit and CTOD (δ_crit) may each be used.',
    '9F.3.3.1': 'Heat-specific toughness samples come from the component in service, from a retired component in similar service (heat-to-heat '
                'variation cautions) or from a test plate welded at fabrication with the same heat, procedure, consumables and PWHT.',
    '9F.3.3.2': 'Test methods: ASTM E1820 (K, J, CTOD), ASTM E1921 (T0); a minimum of three specimens per condition and temperature or the Table 9F.1 '
                'equivalent; more than ten results may be fitted to the Master Curve; ISO 15653:2018 for weldments; laboratory specimens are highly '
                'constrained and usually underestimate component toughness.',
    '9F.3.3.3': 'The J-R curve measures tearing resistance against stable ductile tearing (ASTM E1820); loading rate changes it, so dynamic J-R data '
                'are used under dynamic loading.',
    '9F.3.4': 'Charpy data indicate rather than measure toughness; the recommended Charpy-based estimates are those of 9F.4 (9F.4.2 lower bound, '
              '9F.4.3 transition region, 9F.4.4 upper shelf), not the older correlations.',
}


# ---------------------------------------------------------------------------------------------------------------------
# 9F.2.2(c): pipeline sub-size procedure (ft·lb, in, °F as printed)
# ---------------------------------------------------------------------------------------------------------------------
def pipeline_subsize(spec):
    ca, cb = PIPELINE_CA[spec.specimen_size], PIPELINE_CB[spec.specimen_size]
    t = spec.temperature
    cv, us, sa, tc = spec.cv_ss, spec.cv_us_ss, spec.sa_ss, spec.tc_ss
    known = sum(v is not None for v in (cv, us, sa, tc))
    if known < 2:
        raise ValueError('9F.2.2(c) STEP 2: at least two of C_V-ss, C_V-US-ss, SA_ss and T_c-ss are needed; with one quantity the transformation cannot be performed.')
    derived = []
    for _ in range(4):
        if sa is None and cv is not None and us is not None:
            sa, _d = 1.1*(cv/us - 0.1), '9F.5'; derived.append(('SA_ss', _d))
        if us is None and cv is not None and sa is not None:
            if 0.9*sa + 0.1 <= 0:
                raise ValueError('Eq. 9F.6 needs 0.9·SA_ss + 0.1 > 0.')
            us, _d = cv/(0.9*sa + 0.1), '9F.6'; derived.append(('C_V-US-ss', _d))
        if sa is None and tc is not None:
            sa, _d = 1/(1 + math.exp(-((t - tc) + ca)/cb)), '9F.7'; derived.append(('SA_ss', _d))
        if tc is None and sa is not None and 0 < sa < 1:
            tc, _d = t - cb*math.log(sa/(1 - sa)) + ca, '9F.8'; derived.append(('T_c-ss', _d))
        if cv is None and us is not None and sa is not None:
            cv, _d = us*(0.9*sa + 0.1), '9F.6 (inverted)'; derived.append(('C_V-ss', _d))
    lower_shelf = sa is not None and cv is not None and sa < 0.05
    if lower_shelf and tc is None:
        # On the lower shelf Eq. 9F.13 needs only C_V-ss; T_c-ss cannot follow from 9F.8 when SA_ss ≤ 0, so STEPs 3 and 4 are not reported.
        us_full = us*(spec.t_std/spec.t_ss) if us is not None else None
        return {'specimen_size': spec.specimen_size, 'c_a': ca, 'c_b': cb, 'cv_ss': cv, 'cv_us_ss': us, 'sa_ss': sa, 'tc_ss': None, 'derived': derived,
                'tc_full': None, 'sa_full': None, 'cv_us_full': us_full, 'cv_full': cv*(spec.t_std/spec.t_ss), 'lower_shelf': True, 'cv_equation': '9F.13',
                'units': {'energy': 'ft·lb', 'thickness': 'in', 'temperature': '°F'}, 'equations': ['9F.5', '9F.6'] + (['9F.11'] if us is not None else []) + ['9F.13'],
                'notes': ['9F.2.2(c): C_V-ss is on the lower shelf (SA_ss < 5 %), so the full-size energy follows Eq. 9F.13; T_c-ss is not determined by Eq. 9F.8 '
                          'from a shear area at or below zero, so the SATT steps (9F.9, 9F.10) are not reported.']}
    if None in (cv, us, sa, tc):
        if tc is None and sa is not None and not 0 < sa < 1:
            raise ValueError('Eq. 9F.8 needs 0 < SA_ss < 1 to solve for T_c-ss; enter T_c-ss, or a lower-shelf C_V-ss (SA_ss < 5 %) for Eq. 9F.13.')
        raise ValueError('9F.2.2(c) STEP 2: the entered quantities do not determine the remaining ones.')
    t_c = tc + 66*spec.t_nwt**0.55*(spec.t_ss**-0.7 - spec.t_std**-0.7)                                    # 9F.9
    sa_full = 1/(1 + math.exp(-((t - t_c) + 50)/33))                                                       # 9F.10
    us_full = us*(spec.t_std/spec.t_ss)                                                                     # 9F.11
    if lower_shelf:
        cv_full, equation = cv*(spec.t_std/spec.t_ss), '9F.13'
    else:
        cv_full, equation = us_full*(0.9*sa_full + 0.1), '9F.12'
    return {'specimen_size': spec.specimen_size, 'c_a': ca, 'c_b': cb, 'cv_ss': cv, 'cv_us_ss': us, 'sa_ss': sa, 'tc_ss': tc, 'derived': derived,
            'tc_full': t_c, 'sa_full': sa_full, 'cv_us_full': us_full, 'cv_full': cv_full, 'lower_shelf': lower_shelf, 'cv_equation': equation,
            'units': {'energy': 'ft·lb', 'thickness': 'in', 'temperature': '°F'},
            'equations': ['9F.5', '9F.6', '9F.7', '9F.8', '9F.9', '9F.10', '9F.11', equation],
            'notes': ['9F.2.2(c): statistical correlation for plain carbon and low-alloy pipeline steels (reference [2]); not exact, scatter in the transition region.',
                      'Eq. 9F.13 is used when C_V-ss is on the lower shelf (SA_ss < 5 %); the printed additional condition "t_ss < t_c" compares a thickness '
                      'with a temperature and is read as part of the lower-shelf statement (EDR-C126).']}


# ---------------------------------------------------------------------------------------------------------------------
# 9F.2.3: hyperbolic-tangent transition curve fitted to CVN data
# ---------------------------------------------------------------------------------------------------------------------
def tanh_curve(params, t):
    a, b, c, d = params
    return a + b*math.tanh((t - d)/c)                                                                       # 9F.14


def fit_transition(points):
    """Least-squares fit of Eq. 9F.14 (A, B, C, D) to (T, C_V) points by damped Gauss–Newton with a numerical Jacobian (project method, EDR-C126)."""
    ts = [p[0] for p in points]
    cvs = [p[1] for p in points]
    lo, hi = min(cvs), max(cvs)
    if hi <= lo:
        raise ValueError('The CVN data need a spread of energies to fit a transition curve.')
    a, b = (hi + lo)/2, (hi - lo)/2
    # D: temperature where the data cross the mid energy (linear interpolation on the sorted points); C: a quarter of the temperature span.
    order = sorted(range(len(ts)), key=lambda i: ts[i])
    d = None
    for i, j in zip(order, order[1:]):
        if (cvs[i] - a)*(cvs[j] - a) <= 0 and cvs[j] != cvs[i]:
            d = ts[i] + (a - cvs[i])*(ts[j] - ts[i])/(cvs[j] - cvs[i]); break
    if d is None:
        d = sum(ts)/len(ts)
    c = max((max(ts) - min(ts))/4, 1e-6)
    params = [a, b, c, d]

    def residuals(p):
        return [tanh_curve(p, t) - cv for t, cv in zip(ts, cvs)]

    def sse(p):
        return sum(r*r for r in residuals(p))

    lam = 1e-3
    current = sse(params)
    for _ in range(200):
        r = residuals(params)
        jac = []
        for k in range(4):
            step = 1e-6*max(abs(params[k]), 1.0)
            bumped = list(params); bumped[k] += step
            rb = residuals(bumped)
            jac.append([(y - x)/step for x, y in zip(r, rb)])
        # normal equations (J^T J + λ diag) δ = −J^T r
        n = 4
        ata = [[sum(jac[i][m]*jac[j][m] for m in range(len(r))) for j in range(n)] for i in range(n)]
        atr = [sum(jac[i][m]*r[m] for m in range(len(r))) for i in range(n)]
        improved = False
        for _try in range(8):
            m = [[ata[i][j] + (lam*ata[i][i] if i == j else 0.0) for j in range(n)] for i in range(n)]
            try:
                delta = _solve(m, [-v for v in atr])
            except ZeroDivisionError:
                lam *= 10; continue
            trial = [p + dd for p, dd in zip(params, delta)]
            if trial[2] <= 0:
                trial[2] = params[2]/2
            value = sse(trial)
            if value < current:
                params, current, lam, improved = trial, value, max(lam/10, 1e-12), True
                break
            lam *= 10
        if not improved or max(abs(dd) for dd in delta) < 1e-10*max(1.0, max(abs(p) for p in params)):
            break
    a, b, c, d = params
    rms = math.sqrt(current/len(points))
    return {'A': a, 'B': b, 'C': c, 'D': d, 'cv_upper_shelf': a + b, 'cv_lower_shelf': a - b, 'rms_error': rms,
            'max_abs_error': max(abs(x) for x in residuals(params)), 'points': len(points),
            'equations': ['9F.14', '9F.15', '9F.16', '9F.17', '9F.18'], 'method': 'damped Gauss–Newton least squares on Eq. 9F.14 (EDR-C126)'}


def _solve(m, b):
    n = len(b)
    a = [row[:] + [b[i]] for i, row in enumerate(m)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda i: abs(a[i][col]))
        if abs(a[pivot][col]) < 1e-300:
            raise ZeroDivisionError
        a[col], a[pivot] = a[pivot], a[col]
        for i in range(n):
            if i != col:
                f = a[i][col]/a[col][col]
                for j in range(col, n + 1):
                    a[i][j] -= f*a[col][j]
    return [a[i][n]/a[i][i] for i in range(n)]


def temperature_for_energy(fit, cv, epsilon):
    """Eqs. 9F.19–9F.21: T for a given C_V from the fitted curve (ε_CVN for the shelf values)."""
    us, ls, c, d = fit['cv_upper_shelf'], fit['cv_lower_shelf'], fit['C'], fit['D']
    if ls < cv < us:
        return d + c/2*math.log((cv - ls)/(us - cv)), '9F.19'
    if math.isclose(cv, ls, rel_tol=1e-9, abs_tol=1e-12):
        return d + c/2*math.log(epsilon/(1 - epsilon)), '9F.20'
    if math.isclose(cv, us, rel_tol=1e-9, abs_tol=1e-12):
        return d + c/2*math.log((1 - epsilon)/epsilon), '9F.21'
    raise ValueError('The requested C_V lies outside the fitted shelves (C_V-LS to C_V-US).')


# ---------------------------------------------------------------------------------------------------------------------
# 9F.2.4: exemption-curve transition and reference temperatures
# ---------------------------------------------------------------------------------------------------------------------
def shelf_equations(sigma, sulfur, si):
    """The 9F.4.3.2 Option B shelves and slope the 9F.2.4.4/9F.2.4.5 text cites: C_V-LS (9F.60/9F.61), C_V-US (9F.64–9F.67), C (9F.68/9F.69)."""
    lower = 2.50 + (sigma/460)**2 if si else 1.84 + 0.738*(sigma/66.7)**2
    upper = {('low', True): 200.0, ('low', False): 147.6, ('high', True): 100.0, ('high', False): 73.8}[(sulfur, si)]
    c = 34 + sigma/35.1 - upper/14.3 if si else 61 + sigma/2.83 - upper/5.86
    return lower, upper, c, ['9F.60' if si else '9F.61', {('low', True): '9F.64', ('low', False): '9F.65', ('high', True): '9F.66', ('high', False): '9F.67'}[(sulfur, si)],
                             '9F.68' if si else '9F.69']


def level1_reference(curve, lower, upper, c, cv, si):
    """9F.30–9F.35: T = D + (C/4)·ln[(C_V − C_V-LS)/(C_V-US − C_V)] at the Level 1 or Part 12 energy (the slope carries the printed margin of 2)."""
    d = D_EXEMPTION[curve][0 if si else 1]
    if not lower < cv < upper:
        raise ValueError(f'The reference energy {cv:g} must lie between the shelves ({lower:.4g} and {upper:.4g}).')
    return d + c/4*math.log((cv - lower)/(upper - cv))


def exemption_block(spec, si):
    sigma = check_specified_yield(spec.specified_yield, si)/(1.0 if si else 1000.0)   # 0.99.50 (R-75)          # MPa or ksi
    tref, detail = charpy_tref(spec.curve, sigma, spec.steel_type, spec.charpy_energy, si)   # 9F.22–9F.29
    lower, upper, c, eqs = shelf_equations(sigma, spec.sulfur, si)
    energies = {'carbon': (20.0, 15.0), 'low_alloy': (27.0, 20.0)}[spec.steel_type]
    cv_l1 = energies[0 if si else 1]
    cv_p12 = 40.0 if si else 30.0
    level1 = level1_reference(spec.curve, lower, upper, c, cv_l1, si)
    part12 = level1_reference(spec.curve, lower, upper, c, cv_p12, si)
    l1_eq = {('carbon', True): '9F.30', ('carbon', False): '9F.31', ('low_alloy', True): '9F.32', ('low_alloy', False): '9F.33'}[(spec.steel_type, si)]
    out = {'tref': tref, 'tref_detail': detail, 'shelves_as_printed': {'cv_lower': lower, 'cv_upper': upper, 'C': c, 'sulfur': spec.sulfur, 'equations': eqs},
           'level1_reference_temperature': level1, 'level1_energy': cv_l1, 'level1_equation': l1_eq,
           'part12_reference_temperature': part12, 'part12_energy': cv_p12, 'part12_equation': '9F.34' if si else '9F.35',
           'temperature_unit': '°C' if si else '°F', 'energy_unit': 'J' if si else 'ft·lb',
           'equations': detail['equations'] + [l1_eq, '9F.34' if si else '9F.35'] + eqs}
    # Comparison with the printed Part 9 Table 9.2 (level1.py) and with the combination that reproduces it (EDR-C126).
    try:
        from .level1 import reference_temperature
        table_value, lookup = reference_temperature('SI' if si else 'US', spec.steel_type, spec.curve, sigma)
        repro_lower = cv_lower(si)                                                                           # 9F.24/9F.25
        repro_upper = 100.0 if si else 73.8                                                                  # 9F.66/9F.67 (high sulfur)
        repro_c = 34 + sigma/35.1 - repro_upper/14.3 if si else 61 + sigma/2.83 - repro_upper/5.86          # 9F.68/9F.69
        repro = level1_reference(spec.curve, repro_lower, repro_upper, repro_c, cv_l1, si)
        out['table_9_2'] = {'value': table_value, 'lookup': lookup, 'difference_as_printed': level1 - table_value,
                            'reproduction': repro, 'reproduction_difference': repro - table_value,
                            'reproduction_basis': 'C_V-LS from Eq. 9F.24/9F.25, C_V-US from Eq. 9F.66/9F.67 (high sulfur), C from Eq. 9F.68/9F.69 with that shelf',
                            'note': 'The clause text cites Eqs. 9F.61 and 9F.64–9F.67 for the shelves; with those the Table 9.2 values are not reproduced, '
                                    'with the exemption-curve lower shelf and the 73.8 ft·lb (100 J) upper shelf they are (within about 1 °F to 80 ksi). Recorded for '
                                    'independent review (EDR-C126).'}
    except ValueError as exc:
        out['table_9_2'] = {'unavailable': str(exc)}
    return out


# ---------------------------------------------------------------------------------------------------------------------
# 9F.3.2, 9F.3.5, Table 9F.1, Table 9F.3
# ---------------------------------------------------------------------------------------------------------------------
def parameters_block(spec, si):
    e, nu = spec.modulus, spec.poisson
    out = {'equations': [], 'k_unit': 'MPa√m' if si else 'psi√in'}
    scale = 1/math.sqrt(1000) if si else 1.0                                                                # kJ/m²·MPa → MPa²·m... (MPa√m) / in·lb/in²·psi → psi√in
    if spec.j is not None:
        out['k_jc'] = math.sqrt(spec.j*e/(1 - nu**2))*scale; out['equations'].append('9F.36')                 # 9F.36
    if spec.ctod is not None:
        if spec.yield_strength is None or spec.tensile_strength is None:
            raise ValueError('The CTOD relationships (9F.37/9F.38) need the yield and tensile strengths for the flow stress (9F.39).')
        flow = (spec.yield_strength + spec.tensile_strength)/2                                               # 9F.39
        j = spec.m_ctod*flow*spec.ctod                                                                       # 9F.37
        out.update(flow_stress=flow, j_from_ctod=j, k_dc=math.sqrt(spec.m_ctod*flow*spec.ctod*e/(1 - nu**2))*scale)   # 9F.38
        out['equations'] += ['9F.37', '9F.38', '9F.39']
    if not out['equations']:
        raise ValueError('Enter J_crit and/or CTOD for the 9F.3.2 relationships.')
    return out


def viii_block(spec, si):
    sigma = check_specified_yield(spec.specified_yield, si)/(1.0 if si else 1000.0)   # 0.99.50 (R-75)
    out = {'k_unit': 'MPa√m' if si else 'ksi√in', 'equations': []}
    for rate in ('dynamic', 'static'):
        k, detail = asme_viii_toughness(spec.temperature, spec.curve, sigma, rate, si)
        out[rate] = {'k': k, **detail}; out['equations'].append(detail['equation'])
    return out


def minimum_of_three(values, kind):
    n = len(values)
    ordered = sorted(values)
    for lo, hi, rank in MINIMUM_OF_THREE:
        if lo <= n <= hi:
            chosen = ordered[rank - 1]
            break
    else:
        raise ValueError('Table 9F.1 covers 3 to 30 fracture toughness tests.')
    out = {'count': n, 'rank': rank, 'equivalent_minimum': chosen, 'ordered': ordered, 'table': '9F.1',
           'note': 'Table 9F.1 note 1: results assumed similar (same microstructure and fracture mode, thickness representative of the component).'}
    if n == 3:
        avg = sum(values)/3
        low_f, high_f = (0.7, 1.4) if kind == 'K' else (0.5, 2.0)
        excessive = ordered[0] < low_f*avg or ordered[-1] > high_f*avg
        out.update(scatter_excessive=excessive, scatter_note=('Table 9F.1 note 2: ' + ('scatter is excessive (minimum below %g × average or maximum above %g × average); additional test data are necessary.'
                                                                                        % (low_f, high_f) if excessive else 'scatter within the %g–%g × average bounds.' % (low_f, high_f))))
    return out


def jr_table(si):
    from .tearing import TABLE_9F3, TABLE_NOTE
    rows = [{'key': key, 'material': name, 'temperature': (sim if si else us)[0], 'thickness': (sim if si else us)[1],
             'j_initiation': (sim if si else us)[2], 'c_r': (sim if si else us)[3], 'n_r': (sim if si else us)[4]} for key, (name, us, sim) in TABLE_9F3.items()]
    return {'table': '9F.3M' if si else '9F.3', 'rows': rows, 'note': TABLE_NOTE, 'form': 'J_R = C_R·(Δa)^n_R',
            'units': {'temperature': '°C' if si else '°F', 'thickness': 'mm' if si else 'in', 'j': 'kJ/m²' if si else 'in·lb/in²'}}


def charpy_toughness(request):
    si = request.unit_system == 'SI'
    out = {'charpy_version': CHARPY_VERSION, 'unit_system': request.unit_system, 'equations': [], 'notes': [], 'guidance': [{'clause': k, 'statement': v} for k, v in GUIDANCE.items()],
           'disposition': 'not_evaluated'}
    if request.subsize_plate is not None:
        s = request.subsize_plate
        out['subsize_plate'] = subsize_charpy(s.cv_ss, s.tt_ss, s.t_ss, si); out['equations'] += out['subsize_plate']['equations']
    if request.subsize_pipeline is not None:
        out['subsize_pipeline'] = pipeline_subsize(request.subsize_pipeline); out['equations'] += out['subsize_pipeline']['equations']
    if request.transition is not None:
        fit = fit_transition([tuple(p) for p in request.transition.points])
        if request.transition.target_cv is not None:
            t, eq = temperature_for_energy(fit, request.transition.target_cv, request.transition.epsilon_cvn)
            fit.update(target_cv=request.transition.target_cv, temperature_for_target=t, temperature_equation=eq, epsilon_cvn=request.transition.epsilon_cvn)
            fit['equations'].append(eq)
        out['transition'] = fit; out['equations'] += fit['equations']
    if request.exemption is not None:
        out['exemption'] = exemption_block(request.exemption, si); out['equations'] += out['exemption']['equations']
    if request.parameters is not None:
        out['parameters'] = parameters_block(request.parameters, si); out['equations'] += out['parameters']['equations']
    if request.viii is not None:
        out['viii'] = viii_block(request.viii, si); out['equations'] += out['viii']['equations']
    if request.minimum_of_three is not None:
        out['minimum_of_three'] = minimum_of_three(list(request.minimum_of_three.values), request.minimum_of_three.kind)
    if request.include_jr_table:
        out['jr_table'] = jr_table(si)
    seen = []
    for e in out['equations']:
        if e not in seen:
            seen.append(e)
    out['equations'] = seen
    out['notes'] += ['Charpy and toughness helpers of Annex 9F.2/9F.3; the toughness used in an assessment is chosen on the Material & stress view and nothing here evaluates acceptance.',
                     'US inputs: ft·lb, in, °F, psi (yield), in·lb/in² (J); SI: J, mm, °C, MPa, kJ/m².']
    return out
