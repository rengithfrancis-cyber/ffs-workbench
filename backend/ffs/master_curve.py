"""9F.4.3 Fracture Toughness Master Curve (supplied 2021 PDF 882–888).

T0 is supplied (for example from ASTM E1921 testing, Options B–D) or estimated with
Option A from the ASME exemption curve (Eqs. 9F.54–9F.59, which include a 27 °C shift).
KJc at cumulative probability Pf follows Eq. 9F.84 (SI) or 9F.85 (US) with
L = min[2c, 100 mm (4 in)] (Eq. 9F.83). Each unit system uses its own printed equation.
"""
import math

MPA_PER_PSI = 0.006894757293168361
# Eq. 9F.56/9F.59: C_T0 by exemption curve, (°C, °F) as printed.
C_T0 = {'low': {'A': (-18.9, -2.0), 'B': (-40.1, -40.2), 'C': (-61.2, -78.2), 'D': (-75.6, -104.1)},
        'high': {'A': (-14.8, 5.4), 'B': (-36.0, -32.8), 'C': (-57.1, -70.8), 'D': (-71.4, -96.5)}}
SLOPE = {'low': (0.0958, 1.1899), 'high': (0.1021, 1.2629)}  # °C/MPa (9F.54/57), °F/ksi (9F.55/58)


def option_a_t0(curve, sulfur, specified_yield, si):
    """T0 in the input temperature unit from the specified minimum yield in the input stress unit."""
    c_si, c_us = C_T0[sulfur][curve]
    slope_si, slope_us = SLOPE[sulfur]
    equations = {'low': ('9F.54', '9F.55', '9F.56'), 'high': ('9F.57', '9F.58', '9F.59')}[sulfur]
    if si:
        return c_si + slope_si*specified_yield, [equations[0], equations[2]]
    return c_us + slope_us*specified_yield/1000, [equations[1], equations[2]]


def crack_front_length(request):
    """0.99.50/0.99.51 (Codex R-72, R-77; EDR-H93/H94): the length parameter L of Eq. 9F.83, L = min[2c, 100 mm (4 in)], read literally:
    2c is the flaw's length at the surface it breaks, never a half-length the route does not take. Finite (semi-elliptical) crack: 2c.
    360° crack in a shell: the circumference of the cracked surface. Infinite-length crack: beyond the cap. Round bar of diameter D:
    the surface chord 2√(a(D − a)) of a straight front, 2a of a semi-circular front (Figure 9B.31), πD of a 360° crack (Figure 9B.30).
    Refused, with the reason, where the figure leaves 2c undefined: a bolt (KBSC, Figure 9B.32: a semi-circular or straight-front crack
    at the thread root without stating which) and a quarter-circular nozzle corner crack (two surfaces). Returns (L before the cap, in
    the input length unit, basis, literal), literal False where the reading is pending PE confirmation (EDR-H94).

    0.99.52 (Codex R-80; EDR-H95): an embedded crack's `shape == 'infinite'` is one label for two geometries. In a plate or a longitudinal
    cylinder crack (KPECL, KCECLL) it is an infinite-length crack; in a circumferential cylinder crack or a sphere (KCECCL, KSECCL,
    9B.5.17 / 9B.6.8) it is a 360° ring inside the wall. An embedded flaw breaks no surface, so its 2c is its length in its own plane
    (Figure 9B.5 for the elliptical crack, 2c as entered): for the ring, the circumference of the crack plane. The request does not record
    which surface x = 0 is (EDR-C48), so the ring's radius is one of Ri + d1 and Ri + t − d1; the larger, 2π(Ri + max(d1, t − d1)), is
    read (the longer L and so the lower KJc), warned and recorded. Both lie inside the wall; nothing reaches the cap by assumption."""
    from .relevance import geometry
    i, g = request.inputs, geometry(request)
    opt = None if g == 'cylinder' else getattr(request, g)
    cap, a, t, ri = (100.0 if i.unit_system == 'SI' else 4.0), i.depth, i.thickness, i.inside_radius
    shape, family, surface = getattr(opt, 'shape', None), getattr(opt, 'family', ''), getattr(opt, 'surface', 'inside')
    if g == 'embedded':
        ring = opt.component == 'sphere' or (opt.component == 'cylinder' and opt.orientation == 'circumferential')
        if shape == 'infinite' and ring:
            d_far = max(opt.d1, t - opt.d1)
            solution = 'KSECCL, 9B.6.8, Figure 9B.24' if opt.component == 'sphere' else 'KCECCL, 9B.5.17, Figure 9B.18'
            return 2*math.pi*(ri + d_far), (f'embedded 360° crack ({solution}): 2c = the circumference of the crack plane, read at the farther of its '
                                            f'two possible radii Ri + d1 and Ri + t − d1 because the request does not record which surface x = 0 is '
                                            f'(EDR-C48), 2π·{ri + d_far:g}'), False
        if shape == 'infinite':
            return cap, 'infinite-length embedded crack: 2c beyond the 9F.83 cap', True
        if i.half_length is None:
            raise ValueError('Master Curve needs the crack-front length L (Eq. 9F.83): enter the crack half-length c.')
        return 2*i.half_length, 'elliptical embedded crack (Figure 9B.5): 2c', True
    infinite = (g == 'cylinder' and getattr(request, 'crack_length', 'finite') == 'infinite') or (g == 'plate' and shape == 'infinite') \
        or (g == 'arbitrary' and family.endswith('infinite'))
    if infinite:
        return cap, 'infinite-length crack: 2c beyond the 9F.83 cap', True
    if (g in ('circumferential', 'sphere') and shape == '360') or (g == 'arbitrary' and family in ('cyl_circ_360', 'sphere_360')):
        r = ri if surface == 'inside' else ri + t
        return 2*math.pi*r, f'360° crack: 2c = the circumference of the {surface} surface, 2π·{r:g}', False
    if g == 'ring':
        external = bool(getattr(opt, 'external', False))
        r = ri + t if external else ri
        return 2*math.pi*r, f'360° crack at the ring: 2c = the circumference of the {"outside" if external else "inside"} surface, 2π·{r:g}', False
    if g == 'nozzle':
        raise ValueError('Master Curve needs the flaw length 2c of Eq. 9F.83; a quarter-circular nozzle corner crack meets two surfaces and the '
                         'standard does not define 2c for it. Use a supplied toughness or the indexed curve for this route.')
    if g == 'bar':
        if shape == 'bolt':
            raise ValueError('Master Curve needs the flaw length 2c of Eq. 9F.83; the bolt solution (KBSC, 9B.11.4, Figure 9B.32) covers a '
                             'semi-circular or straight-front crack at the thread root without stating which. Use the round-bar route with '
                             'the crack front stated, or a supplied toughness.')
        if shape == 'straight':
            return 2*math.sqrt(max(a*(t - a), 0.0)), 'straight-fronted crack in a bar of diameter D (Figure 9B.31): 2c = the surface chord 2√(a(D − a))', False
        if shape == 'semi_circular':
            return 2*a, 'semi-circular crack of radius a in a bar (Figure 9B.31): 2c = 2a at the surface', False
        return math.pi*t, '360° crack in a bar of diameter D (Figure 9B.30): 2c = the circumference πD', False
    if i.half_length is None:
        raise ValueError('Master Curve needs the crack-front length L (Eq. 9F.83): enter the crack half-length c.')
    return 2*i.half_length, 'semi-elliptical crack: 2c', True


def master_curve_kjc(temperature, t0, probability, crack_length, si):
    """KJc from Eq. 9F.84/9F.85 in MPa√m (SI) or ksi√in (US); crack_length = 2c in mm or in."""
    limit = 100.0 if si else 4.0
    length = min(crack_length, limit)
    scatter = math.log(1/(1-probability))
    if si:
        value = 20 + (11 + 77*math.exp(0.0190*(temperature-t0)))*(scatter*(25/length))**0.25
    else:
        value = 18.2 + (9.9 + 70.1*math.exp(0.0106*(temperature-t0)))*(scatter*(1/length))**0.25
    return value, length, ('9F.84' if si else '9F.85')


# ---- 9F.4.3.2 Options B–D (supplied 2021 PDF 884–887) -------------------------------------
DELTA_T0 = (18.0, 32.4)  # Level 2 shift on T0, °C and °F (9F.4.3.2(b)/(c))


def charpy_t28(spec, si):
    """Option B STEPS 1–5: T28J (SI, °C, J) or T20ft-lb (US, °F, ft-lb) from one average CVN result."""
    target = 28.0 if si else 20.0
    yield_value = spec.specified_yield  # MPa (SI) or psi (US input)
    sigma = yield_value if si else yield_value/1000
    notes, equations = [], []
    if spec.cv_lower_shelf is not None:
        lower = spec.cv_lower_shelf
    else:
        lower = 2.50 + (sigma/460)**2 if si else 1.84 + 0.738*(sigma/66.7)**2
        equations.append('9F.60' if si else '9F.61')
    if spec.cv_upper_shelf is not None:
        upper = spec.cv_upper_shelf
    elif spec.shear_area is not None:
        exponent = 0.72 if spec.microstructure == 'ferritic' else 2.0
        upper = spec.cv/(0.05 + 0.95*(spec.shear_area/100)**exponent)
        equations.append('9F.62' if spec.microstructure == 'ferritic' else '9F.63')
    else:
        upper = {('low', True): 200.0, ('low', False): 147.6, ('high', True): 100.0, ('high', False): 73.8}[(spec.sulfur, si)]
        equations.append({('low', True): '9F.64', ('low', False): '9F.65', ('high', True): '9F.66', ('high', False): '9F.67'}[(spec.sulfur, si)])
    if spec.tanh_c is not None:
        c, beta_known = spec.tanh_c, True
    else:
        c = 34 + sigma/35.1 - upper/14.3 if si else 61 + sigma/2.83 - upper/5.86
        beta_known = False
        equations.append('9F.68' if si else '9F.69')
    if not c > 0:
        raise ValueError('The tanh fitting parameter C must be positive.')
    if not upper > target:
        raise ValueError('Option B needs an upper-shelf Charpy energy above the 28 J (20 ft-lb) reference energy.')
    if spec.cv >= upper:
        # Upper-shelf data only: Eq. 9F.72/9F.73 at the minimum test temperature.
        t_ref = spec.cv_temperature - (c/4)*math.log(19*(upper-target)/target)
        equations.append('9F.72' if si else '9F.73')
        notes.append('The average Charpy energy is at or above the upper shelf: the upper-shelf-only estimate is used, '
                     'with the test temperature taken as the minimum test temperature.')
        beta = None
    else:
        if not spec.cv > lower:
            raise ValueError('The average Charpy energy is at or below the lower shelf; Option B cannot estimate the reference temperature.')
        # The 2021 printing compared energy with temperature ("CV ≥ T28"); errata 23-879 item 18 corrects it to CV ≥ 28 J (20 ft-lb),
        # the reading this code already applied (EDR-A06).
        beta = 0.5 if beta_known else (0.25 if spec.cv >= target else 1.0)
        t_ref = spec.cv_temperature - beta*c*math.log((spec.cv-lower)*(upper-target)/((target-lower)*(upper-spec.cv)))
        equations.append('9F.70' if si else '9F.71')
        notes.append(f'β = {beta:g} ' + ('(C known from a tanh fit).' if beta_known else
                     '(CV ≥ 28 J / 20 ft-lb, as corrected by errata 23-879 item 18).'))
    if spec.cv < (13.5 if si else 10.0):
        notes.append('CVN energy below 13.5 J (10 ft-lb): the source warns the reference-temperature estimate may be inaccurate.')
    if upper > (200.0 if si else 147.0):
        notes.append('Upper-shelf energy above 200 J (147 ft-lb): the source states Option B/C are not validated in this range.')
    return t_ref, {'cv_lower_shelf': lower, 'cv_upper_shelf': upper, 'tanh_c': c, 'beta': beta,
                   'reference_energy': target, 't_reference': t_ref}, equations, notes


def t0_from_charpy_reference(t_ref, specified_yield, upper, si):
    """Eqs. 9F.74/9F.75 with the Level 2 shift ΔT0 = +18 °C (+32.4 °F)."""
    if si:
        return t_ref - 79 + specified_yield/9 - upper/59 + DELTA_T0[0], '9F.74'
    return t_ref - 142 + (specified_yield/1000)/0.725 - upper/24.2 + DELTA_T0[1], '9F.75'


def t0_from_toughness_test(spec, si):
    """Option D: lowest of three tests at temperature T → Kmat(25 mm / 1 in) → T0 (Eqs. 9F.76–9F.82)."""
    equations = []
    if spec.test_input == 'k':
        k = spec.test_toughness
    elif spec.test_input == 'j':
        # J in kJ/m² (SI) or in·lb/in² (US); E in MPa or psi.
        j = spec.test_j/1000 if si else spec.test_j
        k = math.sqrt(j*spec.test_modulus/(1-spec.test_poisson**2))
        k = k if si else k/1000
        equations.append('9F.76')
    else:
        flow = (spec.test_yield + spec.test_tensile)/2
        k = math.sqrt(spec.test_m*flow*spec.test_modulus*spec.test_ctod/(1-spec.test_poisson**2))
        k = k/math.sqrt(1000) if si else k/1000  # MPa·mm → MPa√m; psi·in → ksi√in
        equations += ['9F.77', '9F.78']
    reference = 25.0 if si else 1.0
    k_min = 20.0 if si else 18.2
    adjusted = k_min + (k - k_min)*(spec.test_thickness/reference)**0.25
    equations.append('9F.79' if si else '9F.80')
    a, b, slope = (30, 70, 0.0190) if si else (27, 64, 0.0106)
    if not adjusted > a:
        raise ValueError('The size-adjusted toughness must exceed the Master Curve median floor (30 MPa√m / 27 ksi√in) to give T0.')
    t0 = spec.test_temperature - (1/slope)*math.log((adjusted-a)/b)
    equations.append('9F.81' if si else '9F.82')
    return t0, {'test_toughness': k, 'size_adjusted_toughness': adjusted}, equations
