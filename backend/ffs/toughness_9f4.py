"""Annex 9F.4 — fracture toughness estimation as a stateless tool (0.98.16, EDR-C127).

Blocks (any combination): the ASME Section XI lower-bound curves with their truncation (9F.4.2, Eqs. 9F.44–9F.47, Figure 9F.3 drawn);
the Master Curve with T0 by Options A–D, the Weibull forms (9F.48–9F.53), the prediction at a cumulative probability (9F.83–9F.85,
Figure 9F.4 drawn) and the 9F.4.5–9F.4.7 index-temperature adjustments (Figure 9F.5 drawn for dynamic and arrest loading); the upper-shelf
toughness (9F.4.4, Eqs. 9F.86–9F.92) and the 9F.4.9 capping (9F.126); electroslag welds (9F.4.8, Eqs. 9F.122–9F.125); warm pre-stress
(9F.4.10, Eqs. 9F.127–9F.129, conditions 9F.4.10.4 listed); the Charpy-based J-R curve (9F.4.13, Eqs. 9F.130–9F.133); the austenitic
Table 9F.2 values (9F.4.12). The overview, degradation and brittle-fracture clauses are stated with every result. Equations read on the
rendered pages PDF 881–898. Nothing here sets the toughness of an assessment; that remains the Material & stress choice.
"""
import math

from .master_curve import DELTA_T0, charpy_t28, master_curve_kjc, option_a_t0, t0_from_charpy_reference, t0_from_toughness_test
from .properties import TABLE_9F_2, k_from_j
from .t0_shifts import adjust_t0
from .toughness_9f import charpy_tref, check_specified_yield

ESTIMATION_VERSION = '1.1.0'   # 1.1.0 (0.99.33): errata 23-879 items 17-19 (truncation reference, beta note, post-1990 J = 100)
XI_TRUNCATION = {'unknown': (110.0, 100.0), 'qualified': (220.0, 200.0)}      # 9F.4.2.1(e): MPa√m, ksi√in
GUIDANCE = {
    '9F.4.1': 'Toughness for an FFS assessment should come from tests on the material of interest (9F.3.3); when heat-specific data are not '
              'available, the 9F.4 methods give conservative estimates.',
    '9F.4.2.1': 'Indexing: ferritic toughness-temperature curves have similar shapes and collapse on a common trend when plotted against '
                'T − T_ref (Figure 9F.2); the ASME XI RT_NDT is the greater of the drop-weight NDT and the Charpy temperature for 0.89 mm '
                '(35 mils) lateral expansion and 68 J (50 ft·lb) minus 33 °C (60 °F); K_IC is the lower envelope of quasi-static data and K_IR '
                'of static, dynamic and arrest data (Figure 9F.3); validated also for carbon-steel plates and weldments and several 2.25Cr-1Mo '
                'heats; the curves are truncated in accordance with 9F.4.4.2(b) unless data show a higher shelf (errata 23-879 item 17): '
                '110 MPa√m (100 ksi√in) for unknown chemistry, 220 MPa√m (200 ksi√in) for low-sulfur carbon steel, 1.25Cr-0.5Mo with X̄ ≤ 15 '
                'or 2.25Cr-1Mo with J ≤ 150.',
    '9F.4.3.1': 'The Master Curve models the lower shelf and transition of ferritic steels: scatter follows one characteristic distribution '
                '(three-parameter Weibull, slope four) and the curve shape is the same for all ferritic steels, only its position on the '
                'temperature axis differs; standardised in ASTM E1921; service degradation is represented by shifting the curve to higher '
                'temperature (Figure 9F.4).',
    '9F.4.3.4': 'Modern Cr-Mo steels to API 934-A/C/E are made to higher toughness requirements (54 J / 40 ft·lb), so Option A is conservative; '
                'T0 may be estimated with Option B from the known Charpy energies or the minimum requirement of the API 934 standard.',
    '9F.4.4.1': 'The Master Curve increases without bound with temperature, so an upper-shelf model caps it: Option A (Wallin J_1mm correlation, '
                'J_crit = 0.7·J_1mm) or Option B (the 9F.4.2.1(e) bounds).',
    '9F.4.5.1': 'Dynamic toughness measures resistance to crack initiation under rapid loading; crack-arrest toughness the ability to stop a '
                'running crack; dynamic problems are complicated by inertia, rate dependence and reflected stress waves.',
    '9F.4.6.1': 'Service environments reduce toughness: hydrogen, strain aging, temper embrittlement, 885 °F embrittlement, sigma phase; a '
                'lower toughness accounting for the loss shall be used.',
    '9F.4.6.2(b)': 'Flaws in hydrogen-charged material need extreme caution: subcritical growth in the charging environment can take an '
                   'acceptable flaw to a critical size, and long exposure can produce irreversible damage below the arrest toughness.',
    '9F.4.6.3': 'Embrittlement types: strain-age embrittlement of carbon and C-Mo steels (149–260 °C near strained crack tips; Al > 0.015 % '
                'killed steels not susceptible, PWHT alleviates); loss of toughness of 1.25Cr-0.5Mo aged at 371–593 °C (X̄ factor); temper '
                'embrittlement of 2.25Cr-1Mo at 343–593 °C (J factor base metal, X̄ weld metal); 885 °F embrittlement of ferritic and duplex '
                'stainless steels at 299–349 °C; sigma phase in austenitic stainless steels (649–760 °C with ferrite, or 593–816 °C prolonged); '
                'embrittled toughness can be extremely low and should be measured on samples where possible.',
    '9F.4.7.1': 'Cr-Mo temper embrittlement is characterised by T0 from chemistry: if the embrittled estimate is higher than the 9F.4.3/9F.4.4 '
                'estimate it has no effect; if lower, the lower toughness is used.',
    '9F.4.9': 'The toughness-temperature curve is the transition estimate capped by the upper-shelf value, K_mat = min[K_mat-TR, K_mat-US] '
              '(Eq. 9F.126).',
    '9F.4.10.1': 'Warm pre-stress: a prior load below the toughness at a higher temperature raises the apparent toughness on reloading at a lower '
                 'temperature by altering the crack-tip stress field (Figure 9F.6 transients); the greatest benefit comes from the LCF transient '
                 'and the least from LUCF with full unloading (9F.4.10.2).',
    '9F.4.10.4': 'Conditions for a WPS argument: (a) cleavage or intergranular brittle fracture at service; (b) flow properties increase between '
                 'WPS and service; (c) no significant subcritical growth between them; (d) K_1-WPS exceeds K_mat at reload; (e) small-scale '
                 'yielding at the pre-load; (f) pre-load and reload in the same direction.',
    '9F.4.11': 'Toughness estimation for Part 3 Level 3 brittle-fracture assessments of carbon and low-alloy steels may use 9F.3.5, 9F.4.2, '
               '9F.4.3, 9F.4.4, 9F.4.5, 9F.4.6, 9F.4.7, 9F.4.8 or 9F.4.10.',
    '9F.4.12': 'Austenitic stainless steels usually have high toughness without a ductile-brittle transition unless degraded or high in ferrite '
               '(castings, embrittled condition); Table 9F.2 values may be used when no specific data exist and no transition is exhibited.',
    '9F.4.13': 'J-R data in Table 9F.3 may be used for undegraded material; alternatively the Charpy-based J-R curve of Eqs. 9F.130–9F.133.',
}
# Table 9F.2 / 9F.2M dJ/da columns (ksi; MPa) read on the rendered page PDF 917 (0.98.16); the Jc columns are TABLE_9F_2 (properties.py).
TABLE_9F_2_DJDA = {'US': {'wrought': {'mean': (508.8, 457.2), 'lower_bound': (102.0, 132.0)},
                          'gta_weld': {'mean': (679.2, 534.0), 'lower_bound': (241.2, 186.0)},
                          'sa_weld': {'mean': (261.6, None), 'lower_bound': (120.0, None)}},
                   'SI': {'wrought': {'mean': (292.0, 263.0), 'lower_bound': (59.0, 79.0)},
                          'gta_weld': {'mean': (390.0, 307.0), 'lower_bound': (139.0, 107.0)},
                          'sa_weld': {'mean': (150.0, None), 'lower_bound': (72.0, None)}}}


# ---------------------------------------------------------------------------------------------------------------------
# 9F.4.2: ASME Section XI lower-bound curves
# ---------------------------------------------------------------------------------------------------------------------
def xi_curves(delta, si):
    """K_IC and K_IR for T − T_ref (Eqs. 9F.44–9F.47), untruncated."""
    if si:
        return 36.5 + 3.084*math.exp(0.036*(delta + 56)), 29.5 + 1.344*math.exp(0.0260*(delta + 89))
    return 33.2 + 2.806*math.exp(0.02*(delta + 100)), 26.8 + 1.223*math.exp(0.0144*(delta + 160))


def asme_xi_block(spec, temperature, si):
    if spec.rt_ndt is not None:
        tref, basis, eqs = spec.rt_ndt, 'RT_NDT supplied (STEP 1)', []
    else:
        sigma = check_specified_yield(spec.specified_yield, si)/(1.0 if si else 1000.0)   # 0.99.50 (R-75)
        tref, detail = charpy_tref(spec.curve, sigma, spec.steel_type, spec.charpy_energy, si)
        basis, eqs = f'T_ref from 9F.2.4.3 for exemption curve {spec.curve} (STEPs 2–3)', detail['equations']
    delta = temperature - tref
    kic, kir = xi_curves(delta, si)
    cap = XI_TRUNCATION[spec.chemistry][0 if si else 1]
    sweep = []
    for i in range(0, 61):
        d = (-150 + 5*i) if si else (-250 + (500/60)*i)
        a, b = xi_curves(d, si)
        sweep.append({'delta': d, 'kic': min(a, cap), 'kir': min(b, cap)})
    return {'t_ref': tref, 't_ref_basis': basis, 'delta': delta, 'kic_untruncated': kic, 'kir_untruncated': kir, 'kic': min(kic, cap), 'kir': min(kir, cap),
            'truncation': cap, 'chemistry': spec.chemistry, 'truncated': {'kic': kic > cap, 'kir': kir > cap}, 'k_unit': 'MPa√m' if si else 'ksi√in',
            'equations': eqs + (['9F.44', '9F.46'] if si else ['9F.45', '9F.47']), 'figure': '9F.3', 'sweep': sweep,
            'notes': ['9F.4.2.2 STEPs 1–4: RT_NDT when known, otherwise the exemption curve (Part 3 Table 3.2) and the 9F.2.4.3 reference temperature; '
                      'the 9F.4.2.1(e) truncation applies unless data show a higher shelf.']}


# ---------------------------------------------------------------------------------------------------------------------
# 9F.4.3: Master Curve
# ---------------------------------------------------------------------------------------------------------------------
def median_kjc(temperature, t0, si):
    return 30 + 70*math.exp(0.0190*(temperature - t0)) if si else 27 + 64*math.exp(0.0106*(temperature - t0))      # 9F.52 / 9F.53


def cumulative_probability(kjc, k0, length, si):
    """Eqs. 9F.50/9F.51 with K_min = 20 MPa√m (18.2 ksi√in); length L in mm or in."""
    kmin = 20.0 if si else 18.2
    if kjc <= kmin:
        return 0.0
    factor = length/25.0 if si else length
    return 1 - math.exp(-factor*((kjc - kmin)/(k0 - kmin))**4)


def weibull_probability(kjc, k0, kmin, thickness, si):
    """Eqs. 9F.48/9F.49 with a general threshold K_min and specimen thickness B."""
    if kjc <= kmin:
        return 0.0
    factor = thickness/25.0 if si else thickness
    return 1 - math.exp(-factor*((kjc - kmin)/(k0 - kmin))**4)


def scale_k0(temperature, t0, si):
    """K0 of the 25 mm (1 in) reference from the median (Pf = 0.5 at L = 25 mm / 1 in): K0 = K_min + (K_med − K_min)/(ln 2)^¼."""
    kmin = 20.0 if si else 18.2
    return kmin + (median_kjc(temperature, t0, si) - kmin)/math.log(2)**0.25


def resolve_t0(mc, yield_input, si):
    detail, notes = {}, []
    if mc.t0_method == 'supplied':
        t0, eqs = mc.reference_temperature, []
    elif mc.t0_method == 'exemption_curve':
        t0, eqs = option_a_t0(mc.exemption_curve, mc.sulfur, check_specified_yield(mc.specified_yield, si), si)
        notes.append('Option A includes an upward shift of 1.5 standard deviations (27 °C / 48.6 °F) above the mean T0 estimate (WRC 562).')
    elif mc.t0_method in ('cvn_single', 'cvn_t28'):
        if mc.t0_method == 'cvn_single':
            t_ref, detail, eqs, notes = charpy_t28(mc, si)
            upper = detail['cv_upper_shelf']
        else:
            t_ref, upper, eqs = mc.t_reference, mc.cv_upper_shelf, []
            detail = {'t_reference': t_ref, 'cv_upper_shelf': upper}
        t0, eq = t0_from_charpy_reference(t_ref, check_specified_yield(mc.specified_yield, si), upper, si)
        eqs = eqs + [eq]
        detail['delta_t0'] = DELTA_T0[0 if si else 1]
        notes.append('Level 2 shift ΔT0 = +18 °C (+32.4 °F), one standard deviation on T0 from the Charpy reference temperature (9F.4.3.2(c)).')
    else:
        t0, detail, eqs = t0_from_toughness_test(mc, si)
    if not math.isfinite(t0):
        raise ValueError('Master Curve T0 must be finite.')
    adjustment = None
    if mc.t0_adjustments is not None:
        if mc.t0_adjustments.loading_rate in ('dynamic', 'arrest') and yield_input is None:
            raise ValueError('The 9F.4.5 shifts need the yield strength at the assessment temperature; none was entered.')
        t0_static = t0
        t0, adjustment = adjust_t0(t0, mc.t0_adjustments, yield_input if yield_input is not None else 0.0, si)
        adjustment['t0_static'] = t0_static
    return t0, {'method': mc.t0_method, 'detail': detail, 'equations': eqs, 'notes': notes, 'adjustment': adjustment}


def curve_points(t0, length, si, probabilities=(0.05, 0.5, 0.95)):
    span = 100.0 if si else 180.0
    out = []
    for i in range(0, 41):
        t = t0 - span + 2*span*i/40
        row = {'temperature': t, 'median_9f_52_53': median_kjc(t, t0, si)}
        for p in probabilities:
            row[f'p{int(round(p*100)):02d}'] = master_curve_kjc(t, t0, p, length, si)[0]
        out.append(row)
    return out


def master_curve_block(mc, temperature, crack_length, yield_input, si):
    t0, t0_record = resolve_t0(mc, yield_input, si)
    kjc, length, eq = master_curve_kjc(temperature, t0, mc.probability, crack_length, si)
    k0 = scale_k0(temperature, t0, si)
    k0_84 = (31 + 77*math.exp(0.0190*(temperature - t0))) if si else (28.1 + 70.1*math.exp(0.0106*(temperature - t0)))   # the 9F.84/9F.85 scale at Pf = 0.632, L = 25 mm (1 in)
    pf_check = cumulative_probability(kjc, k0, length, si)
    median = median_kjc(temperature, t0, si)
    out = {'t0': t0, 't0_record': t0_record, 'probability': mc.probability, 'crack_front_length': length, 'length_unit': 'mm' if si else 'in',
           'kjc': kjc, 'median_kjc': median, 'k0_from_median': k0, 'k0_from_9f_84_85': k0_84, 'probability_check_9f_50_51': pf_check, 'k_unit': 'MPa√m' if si else 'ksi√in',
           'equations': t0_record['equations'] + (['9F.50', '9F.52', '9F.83', '9F.84'] if si else ['9F.51', '9F.53', '9F.83', '9F.85']),
           'figure': '9F.4', 'curves': curve_points(t0, length, si),
           'notes': ['9F.4.3.3: K_mat-TR = K_Jc at the assessment temperature for the chosen cumulative probability (5 % lower bound recommended) with '
                     'L = min[2c, 100 mm (4 in)] (9F.83); the 9F.50/9F.51 probability of the predicted K_Jc with K0 from the 9F.52/9F.53 median '
                     '(K0 = K_min + (K_med − K_min)/(ln 2)^¼) is reported as the consistency check between the printed forms: the 9F.84/9F.85 scale '
                     '(11 + 77·e^(0.019ΔT)) and the median-derived one (10.97 + 76.76·e^(0.019ΔT)) agree within about 0.3 % (EDR-C127).']}
    if mc.t0_adjustments is not None and t0_record['adjustment'] and t0_record['adjustment']['loading_rate'] in ('dynamic', 'arrest'):
        t0_static = t0_record['adjustment']['t0_static']
        out['figure_9f_5'] = {'t0_static': t0_static, 't0_shifted': t0, 'loading_rate': t0_record['adjustment']['loading_rate'],
                              'static': curve_points(t0_static, length, si, (0.05, 0.5)), 'shifted': curve_points(t0, length, si, (0.05, 0.5))}
    if mc.upper_shelf_toughness is not None:
        out['supplied_upper_shelf'] = mc.upper_shelf_toughness
    if mc.modern_cr_mo:
        out['notes'].append(GUIDANCE['9F.4.3.4'])
    return out


# ---------------------------------------------------------------------------------------------------------------------
# 9F.4.4 upper shelf, 9F.4.9 capping
# ---------------------------------------------------------------------------------------------------------------------
def j1mm(cv, correlation, si):
    if si:
        factor, eq = (0.74, '9F.86') if correlation == 'median' else (0.53, '9F.88')
    else:
        factor, eq = (6.248, '9F.87') if correlation == 'median' else (4.482, '9F.89')
    return factor*cv**1.28, eq, factor


def upper_shelf_block(spec, si):
    if spec.option == 'B':
        k = {('unknown', True): 110.0, ('unknown', False): 100.0, ('qualified', True): 220.0, ('qualified', False): 200.0}[(spec.chemistry, si)]
        return {'option': 'B', 'chemistry': spec.chemistry, 'k_us': k, 'k_unit': 'MPa√m' if si else 'ksi√in', 'equations': ['9F.92' if spec.chemistry == 'qualified' else '9F.91'],
                'notes': ['9F.4.4.2 Option B: 9F.91 for unknown chemistry; 9F.92 for low-sulfur carbon steel, 1.25Cr-0.5Mo with X̄ ≤ 15 or 2.25Cr-1Mo with J ≤ 150. '
                          'Errata 23-879 item 17 makes 9F.4.2.1(e) refer here, retiring its X̄ ≤ 12 / J ≤ 120 limits (EDR-C127, EDR-H72).']}
    j1, eq, factor = j1mm(spec.cv_upper_shelf, spec.correlation, si)
    jcrit = 0.7*j1
    k = k_from_j(jcrit, spec.modulus, spec.poisson, si)
    k = k if si else k/1000.0                                                 # psi√in → ksi√in
    return {'option': 'A', 'correlation': spec.correlation, 'cv_upper_shelf': spec.cv_upper_shelf, 'j1mm': j1, 'j_crit': jcrit, 'factor': factor,
            'j_unit': 'kJ/m²' if si else 'in·lb/in²', 'k_us': k, 'k_unit': 'MPa√m' if si else 'ksi√in', 'equations': [eq, '9F.90'],
            'notes': ['9F.4.4.2 Option A (Wallin): J_1mm from the full-size upper-shelf Charpy energy (17 % COV), J_crit = 0.7·J_1mm, K by Eq. 9F.76/9F.90; '
                      'K_mat-US varies with temperature through E.']}


# ---------------------------------------------------------------------------------------------------------------------
# 9F.4.8 electroslag welds, 9F.4.10 warm pre-stress, 9F.4.13 J-R curve, 9F.4.12 Table 9F.2
# ---------------------------------------------------------------------------------------------------------------------
def electroslag_block(spec, si):
    sigma = check_specified_yield(spec.specified_yield, si)/(1.0 if si else 1000.0)   # 0.99.50 (R-75)
    t54 = spec.fatt - (7.0 if si else 12.6)
    limit = 170.0 if si else 340.0
    t28 = (spec.fatt - 7.0) - 0.26*(26.3 + sigma/35.1) if si else (spec.fatt - 12.6) - 0.26*(47.34 + sigma/2.828)        # 9F.124 / 9F.125
    t0, eq = t0_from_charpy_reference(t28, spec.specified_yield, spec.cv_upper_shelf, si)                                 # 9F.74 / 9F.75
    return {'fatt': spec.fatt, 't54j': t54, 't54j_reported_limit': limit, 'above_reported_limit': t54 > limit, 't28j': t28, 't0': t0,
            'delta_t0': DELTA_T0[0 if si else 1], 'cv_upper_shelf': spec.cv_upper_shelf, 'temperature_unit': '°C' if si else '°F',
            'equations': (['9F.122', '9F.124'] if si else ['9F.123', '9F.125']) + [eq],
            'notes': ['9F.4.8: electroslag welds in 2.25Cr-1Mo reactors; the 54 J (40 ft·lb) temperature is reported up to 170 °C (340 °F); T_54J = FATT − 7 °C '
                      '(T_40 = FATT − 12.6 °F) assumed; T_28J by Eq. 9F.124/9F.125 then T0 by 9F.74/9F.75 with the Level 2 ΔT0.']}


def warm_prestress_block(spec):
    k1, k2, kmat = spec.k1_wps, spec.k2, spec.k_mat
    out = {'k1_wps': k1, 'k2_entered': k2, 'k_mat': kmat, 'equations': []}
    if k2 >= k1 - kmat:
        k2 = k1; out['equations'].append('9F.127'); out['k2_rule'] = 'K2 ≥ K1-WPS − K_mat: K2 set equal to K1-WPS (9F.127)'
    else:
        out['k2_rule'] = 'K2 < K1-WPS − K_mat: the entered K2 is used'
    out['k2'] = k2; out['decrement'] = k1 - k2
    kf = 0.15*kmat + math.sqrt(kmat*(k1 - k2)) + k2
    if kf > kmat:
        out['equations'].append('9F.128'); out['kf'] = kf; out['kf_rule'] = 'K_f > K_mat: Eq. 9F.128'
    else:
        out['equations'].append('9F.129'); out['kf'] = kmat; out['kf_rule'] = 'K_f ≤ K_mat: K_f = K_mat (9F.129)'
    out['kf_unrounded_9f_128'] = kf
    out['condition_d_met'] = k1 > kmat
    out['conditions'] = GUIDANCE['9F.4.10.4']
    out['notes'] = ['9F.4.10.3: K_f is the stress intensity factor at failure after the warm pre-stress; the 9F.4.10.4 conditions (a)–(f) must be confirmed by '
                    'the engineer; (d) K_1-WPS > K_mat is checked here' + ('' if k1 > kmat else ' and is NOT met with the entered values') + '.']
    return out


def jr_block(spec, si):
    sigma = spec.yield_strength if si else spec.yield_strength/1000.0
    if spec.j1mm is not None:
        j1, j_eq = spec.j1mm, None
    else:
        j1, j_eq, _ = j1mm(spec.cv_upper_shelf, spec.correlation, si)
    if spec.m is not None:
        m, m_eq = spec.m, None
    else:
        m = 0.432*(spec.cv_upper_shelf/100.0)**0.256 - sigma/4664 + 0.03 if si else 0.432*(spec.cv_upper_shelf/73.7)**0.256 - sigma/676 + 0.03   # 9F.132 / 9F.133
        m_eq = '9F.132' if si else '9F.133'
    if m <= 0:
        raise ValueError('The J-R exponent m must be positive (Eq. 9F.132/9F.133 gives m ≤ 0 for these inputs).')
    points = [{'delta_a': da, 'j_r': j1*(da**m if si else (da/0.039)**m)} for da in spec.delta_a]
    return {'j1mm': j1, 'm': m, 'cv_upper_shelf': spec.cv_upper_shelf, 'points': points, 'j_unit': 'kJ/m²' if si else 'in·lb/in²', 'length_unit': 'mm' if si else 'in',
            'equations': [e for e in (j_eq, m_eq, '9F.130' if si else '9F.131') if e],
            'notes': ['9F.4.13: J_R = J_1mm·(Δa)^m with Δa in mm (US: (Δa/0.039)^m, in); m is the conservative 15th-percentile estimate from the upper-shelf Charpy energy; '
                      'for material not degraded by the environment (see 9F.4.4.2(a)).']}


def austenitic_block(spec, si):
    table = TABLE_9F_2['SI' if si else 'US']
    djda = TABLE_9F_2_DJDA['SI' if si else 'US']
    rows = []
    for condition in ('wrought', 'gta_weld', 'sa_weld'):
        for bound in ('mean', 'lower_bound'):
            for i, band in enumerate(table['bands']):
                rows.append({'condition': condition, 'bound': bound, 'band': band, 'jc': table[condition][bound][i], 'djda': djda[condition][bound][i]})
    out = {'table': '9F.2M' if si else '9F.2', 'rows': rows, 'units': {'temperature': '°C' if si else '°F', 'jc': 'kJ/m²' if si else 'in·lb/in²',
           'djda': 'MPa' if si else 'ksi'}, 'equations': [],
           'notes': ['Table 9F.2: J_c and dJ/da for Types 304, 308, 309, 316, 321 and 347; wrought base metal, gas-tungsten-arc (GTA) and submerged-arc (SA) welds; '
                     'the SA-weld high-temperature band is not printed; note 3 allows linear interpolation between 257 °F and 752 °F (125 °C and 400 °C); '
                     'note 4: the lower bound is the 90/95 % tolerance limit; note 1: K_JC by Eq. 9F.36.']}
    if spec.temperature is not None and spec.condition is not None:
        t = spec.temperature
        (lo1, hi1), (lo2, hi2) = table['bands']
        jcs, ds = table[spec.condition][spec.bound], djda[spec.condition][spec.bound]
        if lo1 <= t <= hi1:
            jc, d, basis = jcs[0], ds[0], f'band {lo1:g}–{hi1:g}'
        elif lo2 <= t <= hi2:
            jc, d, basis = jcs[1], ds[1], f'band {lo2:g}–{hi2:g}'
        elif hi1 < t < lo2:
            if None in jcs:
                raise ValueError('Table 9F.2 prints no high-temperature value for a submerged-arc weld, so no interpolation is possible there.')
            w = (t - hi1)/(lo2 - hi1)
            jc, d, basis = jcs[0] + w*(jcs[1] - jcs[0]), ds[0] + w*(ds[1] - ds[0]), f'linear interpolation between {hi1:g} and {lo2:g} (note 3)'
        else:
            raise ValueError('The temperature lies outside the Table 9F.2 range; the table gives no value there.')
        if jc is None:
            raise ValueError('Table 9F.2 prints no value for a submerged-arc weld in the high-temperature band.')
        out.update(selected={'condition': spec.condition, 'bound': spec.bound, 'basis': basis, 'jc': jc, 'djda': d})
        if spec.modulus is not None:
            k = k_from_j(jc, spec.modulus, spec.poisson, si)
            out['selected']['k_jc'] = k if si else k/1000.0
            out['selected']['k_unit'] = 'MPa√m' if si else 'ksi√in'; out['equations'].append('9F.36')
    return out


def toughness_estimation(request):
    si = request.unit_system == 'SI'
    out = {'estimation_version': ESTIMATION_VERSION, 'unit_system': request.unit_system, 'temperature': request.temperature,
           'temperature_unit': '°C' if si else '°F', 'equations': [], 'notes': [], 'guidance': [{'clause': k, 'statement': v} for k, v in GUIDANCE.items()],
           'disposition': 'not_evaluated'}
    if request.asme_xi is not None:
        out['asme_xi'] = asme_xi_block(request.asme_xi, request.temperature, si); out['equations'] += out['asme_xi']['equations']
    if request.master_curve is not None:
        out['master_curve'] = master_curve_block(request.master_curve, request.temperature, request.crack_length, request.yield_strength, si)
        out['equations'] += out['master_curve']['equations']
        if out['master_curve']['t0_record']['adjustment']:
            for step in out['master_curve']['t0_record']['adjustment']['steps']:
                out['equations'] += step.get('equations', [])
    if request.upper_shelf is not None:
        out['upper_shelf'] = upper_shelf_block(request.upper_shelf, si); out['equations'] += out['upper_shelf']['equations']
    if request.master_curve is not None:
        k_tr = out['master_curve']['kjc']
        k_us = out['upper_shelf']['k_us'] if request.upper_shelf is not None else request.master_curve.upper_shelf_toughness
        if k_us is not None:
            out['k_mat'] = {'k_tr': k_tr, 'k_us': k_us, 'k_mat': min(k_tr, k_us), 'cap_applied': k_us < k_tr, 'equation': '9F.126',
                            'k_unit': 'MPa√m' if si else 'ksi√in', 'basis': '9F.4.4.2 ' + ('Option ' + out['upper_shelf']['option'] if request.upper_shelf is not None else 'supplied upper-shelf value')}
            out['equations'].append('9F.126')
    if request.electroslag is not None:
        out['electroslag'] = electroslag_block(request.electroslag, si); out['equations'] += out['electroslag']['equations']
    if request.warm_prestress is not None:
        out['warm_prestress'] = warm_prestress_block(request.warm_prestress); out['equations'] += out['warm_prestress']['equations']
    if request.jr_curve is not None:
        out['jr_curve'] = jr_block(request.jr_curve, si); out['equations'] += out['jr_curve']['equations']
    if request.austenitic is not None:
        out['austenitic'] = austenitic_block(request.austenitic, si); out['equations'] += out['austenitic']['equations']
    seen = []
    for e in out['equations']:
        if e not in seen:
            seen.append(e)
    out['equations'] = seen
    out['notes'] += ['Annex 9F.4 toughness estimation helpers; the toughness used in an assessment is chosen on the Material & stress view and nothing here evaluates acceptance.',
                     'US inputs: °F, ksi√in, in, ft·lb, in·lb/in², psi (yield); SI: °C, MPa√m, mm, J, kJ/m², MPa.']
    return out
