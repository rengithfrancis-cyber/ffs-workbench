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
    """0.99.50 (Codex R-72, EDR-H93): the crack-front length L of Eq. 9F.83 (and 9H.15) from the geometry of the route, never from a
    half-length the route does not take. A finite (semi-elliptical) crack: 2c. A 360° crack: the circumference at the crack front. An
    infinite-length crack: beyond the 9F.83 cap. A quarter-circular nozzle corner crack of radius a: its arc πa/2. A bar of diameter D:
    the chord 2√(a(D − a)) of a straight front, the arc πa of a semi-circular front, or the circumference of a 360° or thread-root crack.
    Returns (length in the input length unit, basis); the caller applies the 100 mm / 4 in cap."""
    from .relevance import geometry
    i, g = request.inputs, geometry(request)
    opt = None if g == 'cylinder' else getattr(request, g)
    cap, a, t, ri = (100.0 if i.unit_system == 'SI' else 4.0), i.depth, i.thickness, i.inside_radius
    shape, family, surface = getattr(opt, 'shape', None), getattr(opt, 'family', ''), getattr(opt, 'surface', 'inside')
    infinite = (g == 'cylinder' and getattr(request, 'crack_length', 'finite') == 'infinite') or (g in ('plate', 'embedded') and shape == 'infinite') \
        or (g == 'arbitrary' and family.endswith('infinite'))
    if infinite:
        return cap, 'infinite-length crack: L at the 9F.83 cap'
    def circle(r, what):
        return 2*math.pi*r, f'{what}: circumference 2π·r at the crack front, r = {r:g}'
    if (g in ('circumferential', 'sphere') and shape == '360') or (g == 'arbitrary' and family in ('cyl_circ_360', 'sphere_360')):
        return circle(ri + a if surface == 'inside' else ri + t - a, '360° crack')
    if g == 'ring':
        return circle(ri + t/2, '360° crack at the ring (mean radius)')
    if g == 'nozzle':
        return math.pi*a/2, 'quarter-circular corner crack of radius a: arc πa/2'
    if g == 'bar':
        if shape == 'straight':
            return 2*math.sqrt(max(a*(t - a), 0.0)), 'straight-fronted crack in a bar of diameter D: chord 2√(a(D − a))'
        if shape == 'semi_circular':
            return math.pi*a, 'semi-circular crack in a bar: arc πa'
        return circle(t/2 - a, '360° or thread-root crack in a bar or bolt')
    if i.half_length is None:
        raise ValueError('Master Curve needs the crack-front length L (Eq. 9F.83): enter the crack half-length c.')
    return 2*i.half_length, 'semi-elliptical crack: 2c'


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
